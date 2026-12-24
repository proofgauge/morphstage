"""Bounded CMU-style ASCII ASF/AMC intake, not a motion retargeter.

This independent prototype performs no I/O, network access, FK or execution
of file contents. Coordinates remain native/unverified; source angles are
degrees and lengths are CMU's documented 0.45-scaled inches.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import math
import re
from typing import Mapping

MAX_BYTES = 2_000_000
MAX_LINES = 100_000
MAX_LINE = 4096
MAX_BONES = 256
MAX_FRAMES = 20_000
MAX_VALUES = 400_000
MAX_MAGNITUDE = 1e9
CMU_LENGTH_SCALE = 0.45
METRES_PER_SOURCE_UNIT = 0.0254 / CMU_LENGTH_SCALE
CMU_FPS = 120

_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_.-]{0,63}\Z")
_INTEGER = re.compile(r"[0-9]{1,9}\Z")
_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z")
_LIMIT = re.compile(r"\(\s*([^()\s]+)\s+([^()\s]+)\s*\)")
_RX = frozenset(("rx", "ry", "rz"))
_TX = frozenset(("tx", "ty", "tz"))


class IntakeError(ValueError):
    """Rejected input; no partial capture is returned."""


@dataclass(frozen=True)
class CaptureMetadata:
    """Caller-declared catalogue identity; not verification of authenticity."""

    source_kind: str  # 'synthetic' or 'official-cmu'
    trial: str
    fps: int  # explicit catalogue metadata, NOT inferred from AMC
    coordinate_system: str = "asf-native-unverified"

    def __post_init__(self) -> None:
        if self.source_kind not in ("synthetic", "official-cmu"):
            raise IntakeError("unknown source kind")
        if not isinstance(self.trial, str) or not self.trial or len(self.trial) > 128:
            raise IntakeError("missing/bounded trial identifier required")
        if any(ord(c) < 32 or ord(c) > 126 for c in self.trial):
            raise IntakeError("invalid trial identifier")
        if type(self.fps) is not int or self.fps != CMU_FPS:
            raise IntakeError("explicit 120 Hz catalogue metadata required")
        if self.coordinate_system != "asf-native-unverified":
            raise IntakeError("coordinate basis not verified by this parser")


@dataclass(frozen=True)
class Bone:
    name: str
    id: int | None
    direction: tuple[float, float, float]
    length_native: float
    axis_degrees: tuple[float, float, float]
    axis_order: str
    dof: tuple[str, ...]
    limits_degrees: tuple[tuple[float, float], ...]

    @property
    def length_metres(self) -> float:
        return self.length_native * METRES_PER_SOURCE_UNIT


@dataclass(frozen=True)
class Skeleton:
    name: str
    version: str
    mass_unit: float
    length_unit: float
    angle_unit: str
    root_order: tuple[str, ...]
    root_axis_order: str
    root_position_native: tuple[float, float, float]
    root_orientation_degrees: tuple[float, float, float]
    bones: tuple[Bone, ...]
    parents: tuple[tuple[str, str], ...]  # child, parent

    @property
    def channels(self) -> tuple[tuple[str, tuple[str, ...]], ...]:
        return (("root", self.root_order),) + tuple(
            (bone.name, bone.dof) for bone in self.bones if bone.dof
        )


@dataclass(frozen=True)
class Frame:
    id: int
    time_seconds: float
    values: tuple[tuple[float, ...], ...]  # aligned to Skeleton.channels


@dataclass(frozen=True)
class Capture:
    metadata: CaptureMetadata
    skeleton: Skeleton
    frames: tuple[Frame, ...]
    asf_sha256: str
    amc_sha256: str
    asf_bytes: int
    amc_bytes: int

    def root_translation_metres(self, index: int) -> tuple[float, float, float]:
        # Only unit conversion. Not a stage-axis or FK conversion.
        row = dict(zip(self.skeleton.root_order, self.frames[index].values[0]))
        return tuple(row[ch] * METRES_PER_SOURCE_UNIT for ch in ("tx", "ty", "tz"))


def _lines(raw: bytes, label: str) -> list[tuple[int, str]]:
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_BYTES:
        raise IntakeError(f"{label}: byte limit or non-bytes input")
    raw = raw.replace(b"\r\n", b"\n")
    if raw.count(b"\n") + 1 > MAX_LINES:
        raise IntakeError(f"{label}: line limit")
    if any(c not in (9, 10) and not 32 <= c <= 126 for c in raw):
        raise IntakeError(f"{label}: non-ASCII/control byte")
    out = []
    for i, line in enumerate(raw.decode("ascii").split("\n"), 1):
        if len(line) > MAX_LINE:
            raise IntakeError(f"{label}: line {i} exceeds limit")
        clean = line.split("#", 1)[0].strip()
        if clean:
            out.append((i, clean))
    return out


def _numeric(token: str) -> float:
    if len(token) > 64 or not _NUMBER.fullmatch(token):
        raise IntakeError("invalid numeric token")
    value = float(token)
    if not math.isfinite(value) or abs(value) > MAX_MAGNITUDE:
        raise IntakeError("non-finite or unbounded numeric token")
    return value


def _integer(token: str) -> int:
    if not _INTEGER.fullmatch(token) or int(token) < 1:
        raise IntakeError("invalid positive integer")
    return int(token)


def _vector(tokens: list[str]) -> tuple[float, float, float]:
    if len(tokens) != 3:
        raise IntakeError("expected xyz vector")
    return (_numeric(tokens[0]), _numeric(tokens[1]), _numeric(tokens[2]))


def _axis(token: str) -> str:
    order = token.lower()
    if len(order) != 3 or set(order) != set("xyz"):
        raise IntakeError("invalid axis order")
    return order


def _fields(lines: list[tuple[int, str]], keys: set[str]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for i, line in lines:
        key, *values = line.split()
        key = key.lower()
        if key not in keys or key in out or not values:
            raise IntakeError(f"line {i}: unknown, repeated or empty field")
        out[key] = values
    if set(out) != keys:
        raise IntakeError("missing required section field")
    return out


def _one(values: list[str]) -> str:
    if len(values) != 1:
        raise IntakeError("expected one field value")
    return values[0]


def _sections(lines: list[tuple[int, str]]) -> dict[str, list[tuple[int, str]]]:
    sections: dict[str, list[tuple[int, str]]] = {}
    current = None
    required = (":version", ":name", ":units", ":root", ":bonedata", ":hierarchy")
    allowed = set(required) | {":documentation"}
    for i, line in lines:
        if line.startswith(":"):
            key, *rest = line.split(maxsplit=1)
            key = key.lower()
            if key not in allowed or key in sections:
                raise IntakeError(f"line {i}: unsupported or duplicate ASF section")
            sections[key] = []
            current = key
            if key in (":version", ":name"):
                if not rest:
                    raise IntakeError(f"line {i}: missing section value")
                sections[key].append((i, rest[0]))
            elif rest:
                raise IntakeError(f"line {i}: unexpected inline section contents")
        elif current is None or current in (":version", ":name"):
            raise IntakeError(f"line {i}: content outside section")
        else:
            sections[current].append((i, line))
    if tuple(k for k in sections if k != ":documentation") != required:
        raise IntakeError("ASF sections missing or out of order")
    return sections


def _parse_bone(lines: list[tuple[int, str]]) -> Bone:
    fields: dict[str, list[str]] = {}
    required = {"name", "direction", "length", "axis"}
    allowed = required | {"id", "dof", "limits"}
    last = None
    for i, line in lines:
        key, *rest = line.split()
        if line.startswith("(") and last == "limits":
            fields["limits"].append(line)
            continue
        key = key.lower()
        if key not in allowed or key in fields:
            raise IntakeError(f"line {i}: unsupported/repeated bone field")
        fields[key] = [" ".join(rest)] if key == "limits" else rest
        last = key
    if not required <= fields.keys():
        raise IntakeError("missing bone fields")
    name = _one(fields["name"])
    if not _NAME.fullmatch(name) or name.lower() == "root":
        raise IntakeError("invalid bone name")
    bone_id = _integer(_one(fields["id"])) if "id" in fields else None
    direction = _vector(fields["direction"])
    length = _numeric(_one(fields["length"]))
    # Zero-length dummy bones may have either a zero or unit direction.
    norm = math.hypot(*direction)
    if length < 0 or (abs(norm - 1.0) > 0.002 and not (length == 0 and norm == 0)):
        raise IntakeError("invalid bone length or direction")
    axis = fields["axis"]
    if len(axis) != 4:
        raise IntakeError("invalid bone axis")
    dof = tuple(x.lower() for x in fields.get("dof", []))
    if ("dof" in fields and not dof) or len(set(dof)) != len(dof) or not set(dof) <= _RX:
        raise IntakeError("unsupported bone DOF (rotation only)")
    if bool(dof) != ("limits" in fields):
        raise IntakeError("explicit finite limit pairs required for animated bone")
    limits = []
    if dof:
        rest = " ".join(fields["limits"]).strip()
        while rest:
            match = _LIMIT.match(rest)
            if match is None:
                raise IntakeError("malformed DOF limits")
            lo, hi = map(_numeric, match.groups())
            if lo > hi:
                raise IntakeError("reversed DOF limits")
            limits.append((lo, hi))
            rest = rest[match.end():].lstrip()
            if len(limits) > len(dof):
                raise IntakeError("too many DOF limit pairs")
        if len(limits) != len(dof):
            raise IntakeError("DOF/limits count mismatch")
    return Bone(name, bone_id, direction, length, _vector(axis[:3]), _axis(axis[3]), dof, tuple(limits))


def _bones(lines: list[tuple[int, str]]) -> tuple[Bone, ...]:
    out = []
    current = None
    seen = set()
    ids = set()
    for i, line in lines:
        if line == "begin":
            if current is not None:
                raise IntakeError("nested bone block")
            current = []
        elif line == "end":
            if current is None or len(out) >= MAX_BONES:
                raise IntakeError("unmatched end or bone count limit")
            bone = _parse_bone(current)
            key = bone.name.casefold()
            if key in seen or (bone.id is not None and bone.id in ids):
                raise IntakeError("duplicate bone name/id")
            seen.add(key)
            if bone.id is not None:
                ids.add(bone.id)
            out.append(bone)
            current = None
        elif current is None:
            raise IntakeError(f"line {i}: outside bone block")
        else:
            current.append((i, line))
    if current is not None or not out:
        raise IntakeError("unclosed or empty bone data")
    return tuple(out)


def _hierarchy(lines: list[tuple[int, str]], bones: tuple[Bone, ...]) -> tuple[tuple[str, str], ...]:
    if len(lines) < 3 or lines[0][1] != "begin" or lines[-1][1] != "end":
        raise IntakeError("invalid hierarchy block")
    names = {bone.name for bone in bones}
    parents: dict[str, str] = {}
    rows = set()
    for i, line in lines[1:-1]:
        parent, *children = line.split()
        if (parent not in names | {"root"} or parent in rows or not children
                or len(set(children)) != len(children)):
            raise IntakeError(f"line {i}: invalid parent row")
        rows.add(parent)
        for child in children:
            if child not in names or child in parents or child == parent:
                raise IntakeError(f"line {i}: unknown, repeated or self parent child")
            parents[child] = parent
    if set(parents) != names:
        raise IntakeError("incomplete hierarchy")
    for name in names:
        ancestor = name
        seen = set()
        while ancestor != "root":
            if ancestor in seen:
                raise IntakeError("hierarchy cycle")
            seen.add(ancestor)
            ancestor = parents[ancestor]
    return tuple((bone.name, parents[bone.name]) for bone in bones)


def parse_asf(raw: bytes) -> Skeleton:
    """Strict CMU-shaped subset; no axis conversion or FK."""
    sections = _sections(_lines(raw, "ASF"))
    version = sections[":version"][0][1]
    name = sections[":name"][0][1]
    if version != "1.10" or not 0 < len(name) <= 128:
        raise IntakeError("unsupported ASF version or name")
    fields = _fields(sections[":units"], {"mass", "length", "angle"})
    mass = _numeric(_one(fields["mass"]))
    length = _numeric(_one(fields["length"]))
    angle = _one(fields["angle"]).lower()
    if mass <= 0 or length != CMU_LENGTH_SCALE or angle != "deg":
        raise IntakeError("unsupported CMU units (positive mass, .45 length, deg required)")
    root = _fields(sections[":root"], {"order", "axis", "position", "orientation"})
    order = tuple(x.lower() for x in root["order"])
    if len(order) != 6 or set(order) != _TX | _RX:
        raise IntakeError("root requires exactly six unique translation/rotation channels")
    bones = _bones(sections[":bonedata"])
    parents = _hierarchy(sections[":hierarchy"], bones)
    return Skeleton(name, version, mass, length, angle, order, _axis(_one(root["axis"])),
                    _vector(root["position"]), _vector(root["orientation"]), bones, parents)


def _frames(raw: bytes, skeleton: Skeleton, metadata: CaptureMetadata) -> tuple[Frame, ...]:
    lines = _lines(raw, "AMC")
    headers = {":FULLY-SPECIFIED", ":DEGREES"}
    seen = set()
    while lines and lines[0][1].startswith(":"):
        keyword = lines[0][1].upper()
        if keyword not in headers or keyword in seen:
            raise IntakeError("unsupported/repeated AMC header")
        seen.add(keyword)
        lines = lines[1:]
    if seen != headers or not lines:
        raise IntakeError("AMC requires full specification and degrees")
    expected = dict(skeleton.channels)
    frames = []
    first = None
    cur = None
    values: dict[str, tuple[float, ...]] = {}
    total_values = 0

    def finish() -> None:
        if cur is None:
            return
        if set(values) != set(expected) or len(frames) >= MAX_FRAMES:
            raise IntakeError("incomplete frame or frame count limit")
        assert first is not None
        frames.append(Frame(cur, (cur - first) / metadata.fps,
                            tuple(values[name] for name in expected)))

    for i, line in lines:
        tokens = line.split()
        if len(tokens) == 1 and _INTEGER.fullmatch(tokens[0]):
            fid = _integer(tokens[0])
            if cur is not None and fid != cur + 1:
                raise IntakeError(f"line {i}: nonconsecutive frame ID")
            finish()
            if first is None:
                first = fid
            cur = fid
            values = {}
            continue
        name, *data = tokens
        if cur is None or name not in expected or name in values:
            raise IntakeError(f"line {i}: unknown/repeated joint or missing frame ID")
        if len(data) != len(expected[name]):
            raise IntakeError(f"line {i}: wrong channel count")
        total_values += len(data)
        if total_values > MAX_VALUES:
            raise IntakeError("AMC numeric value budget")
        # Limits are descriptive. Never clip measured channel values.
        values[name] = tuple(_numeric(x) for x in data)
    finish()
    if not frames:
        raise IntakeError("no AMC frames")
    return tuple(frames)


def parse_cmu_pair(asf: bytes, amc: bytes, metadata: CaptureMetadata) -> Capture:
    """Return complete validated numeric tables and exact input byte hashes."""
    if not isinstance(metadata, CaptureMetadata):
        raise IntakeError("explicit catalogue metadata required")
    skeleton = parse_asf(asf)
    frames = _frames(amc, skeleton, metadata)
    return Capture(metadata, skeleton, frames, hashlib.sha256(asf).hexdigest(),
                   hashlib.sha256(amc).hexdigest(), len(asf), len(amc))


# Intended anatomical lower-body anchor names, subject-specific source tree
# not yet observed. No automatic retarget or positional inference.
_LOWER_MAP = (
    ("root", "hips", None, None),
    ("lfemur", "left_leg", "root", "hips"),
    ("ltibia", "left_knee", "lfemur", "left_leg"),
    ("lfoot", "left_foot", "ltibia", "left_knee"),
    ("ltoes", "left_toe_base", "lfoot", "left_foot"),
    ("rfemur", "right_leg", "root", "hips"),
    ("rtibia", "right_knee", "rfemur", "right_leg"),
    ("rfoot", "right_foot", "rtibia", "right_knee"),
    ("rtoes", "right_toe_base", "rfoot", "right_foot"),
)


@dataclass(frozen=True)
class MappingDiagnostic:
    lower_schema_compatible: bool  # names/ancestry/DOF only
    matches: tuple[tuple[str, str, tuple[str, ...]], ...]
    issues: tuple[str, ...]
    unmapped_animated_source: tuple[str, ...]
    # Rig geometry, rotation basis, actual ankle/toe axes, ROM, source capture
    # and retargeting are NOT validated here.


def diagnose_lower_mapping(skeleton: Skeleton, rig: Mapping[str, object]) -> MappingDiagnostic:
    """Use the actual GNM rig metadata when available; no geometry/pose needed."""
    if not isinstance(rig, Mapping):
        raise IntakeError("invalid target joint metadata")
    names, parents = rig.get("jointNames"), rig.get("parents")
    if (not isinstance(names, list) or not isinstance(parents, list)
            or not 0 < len(names) == len(parents) <= MAX_BONES
            or not all(isinstance(n, str) and n for n in names)
            or len(set(names)) != len(names)):
        raise IntakeError("invalid target joint metadata")
    if any(type(p) is not int or p < -1 or p >= i for i, p in enumerate(parents)):
        raise IntakeError("invalid target parent order")
    if parents.count(-1) != 1:
        raise IntakeError("target rig must have one root")
    target_parents = {n: names[p] if p != -1 else None for n, p in zip(names, parents)}
    source_parents = dict(skeleton.parents)
    source_nodes = set(source_parents) | {"root"}
    animated = dict(skeleton.channels)
    matches = []
    issues = []
    for source, target, parent_source, parent_target in _LOWER_MAP:
        if source not in source_nodes or target not in target_parents:
            issues.append(f"missing source/target joint: {source}/{target}")
            continue
        dof = animated.get(source, ())
        matches.append((source, target, dof))
        if not dof:
            issues.append(f"no animated channels: {source}")
        if target_parents[target] != parent_target:
            issues.append(f"unexpected target parent: {target}")
        if parent_source is not None:
            ancestor = source_parents[source]
            intermediates = []
            while ancestor != parent_source and ancestor != "root":
                intermediates.append(ancestor)
                ancestor = source_parents[ancestor]
            if ancestor != parent_source:
                issues.append(f"unexpected source ancestry: {source}")
            elif any(b in animated for b in intermediates):
                issues.append(f"animated intermediate link needs composition: {source}")
    mapped = {source for source, _, _ in matches}
    return MappingDiagnostic(not issues, tuple(matches), tuple(issues),
                             tuple(name for name in animated if name not in mapped))
