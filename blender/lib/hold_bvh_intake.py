"""Strict bounded local BVH/declared-order FK for an isolated measured-source lab.

Never downloads, executes supplied bytes, retargets, writes, or changes actor
state. BVH positions remain in native units/axes. The pinned HOLD reference
must be independently acquired and licensed before local parsing.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import math
import re

import numpy as np

MAX_BYTES = 4 * 1024 * 1024
MAX_JOINTS = 256
MAX_DEPTH = 64
MAX_LINES = 40_000
MAX_LINE = 16_384
MAX_FRAMES = 20_000
MAX_CHANNELS = 1024
MAX_VALUES = 2_000_000
MAX_FK_TRANSFORMS = 2_000_000
HOLD_REVISION = "f80b04d384d4ec8922c88deada878c88597a3cf9"
HOLD_PATH = "data/bvh/100_percent_scale/Walk_Random_Take_004.bvh"
HOLD_BYTES = 3_052_341
HOLD_SHA256 = "b06a93b3b3f885f13792e27bcd63c3e3a6697e75e9ce21683ad8d9fa79540576"
HOLD_FRAMES = 3824
HOLD_CHANNELS = 90
HOLD_DT = .008333
HOLD_REFERENCES = {
    # id: exact first-party LFS size, SHA-256, parsed frame count at HOLD_DT
    "002": (3_113_381, "4b8c308a98816e31fca3b735d1c027b15e318b355d48d547dcc8e0c0762cbc9f", 3900),
    "004": (HOLD_BYTES, HOLD_SHA256, HOLD_FRAMES),
    "007": (3_053_134, "a9313b4f054054dfbd2779da404b63ec3ede4b305394521b6cedd1a059043df4", 3816),
}
_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_.:-]{0,127}\Z")
_NUM = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z")
_INT = re.compile(r"[0-9]{1,9}\Z")
_FRAME = re.compile(r"Frames:\s*([0-9]{1,9})\Z")
_TIME = re.compile(r"Frame Time:\s*(\S+)\Z")
_POS = {axis + "position" for axis in "XYZ"}
_ROT = {axis + "rotation" for axis in "XYZ"}


class BvhIntakeError(ValueError):
    pass


@dataclass(frozen=True)
class BvhJoint:
    name: str
    parent: int
    offset: tuple[float, float, float]
    channels: tuple[str, ...]
    first_channel: int
    end_offsets: tuple[tuple[float, float, float], ...]


@dataclass(frozen=True)
class BvhClip:
    joints: tuple[BvhJoint, ...]
    values: np.ndarray
    frame_time_s: float
    original_bytes: int
    sha256: str

    @property
    def frame_count(self) -> int:
        return int(self.values.shape[0])

    @property
    def channel_count(self) -> int:
        return int(self.values.shape[1])


def _number(token: str) -> float:
    if len(token) > 64 or not _NUM.fullmatch(token):
        raise BvhIntakeError("invalid numeric token")
    val = float(token)
    if not math.isfinite(val) or abs(val) > 1e9:
        raise BvhIntakeError("nonfinite or unbounded numeric token")
    return val


def _uint(token: str) -> int:
    if not _INT.fullmatch(token):
        raise BvhIntakeError("invalid nonnegative integer")
    return int(token)


class _Hierarchy:
    def __init__(self, tokens: list[str]):
        self.tokens, self.cursor = tokens, 0
        self.joints: list[BvhJoint | None] = []
        self.names: set[str] = set()
        self.channel_count = 0
        self.end_count = 0

    def take(self, expected: str | None = None) -> str:
        if self.cursor >= len(self.tokens):
            raise BvhIntakeError("truncated hierarchy")
        value = self.tokens[self.cursor]
        self.cursor += 1
        if expected is not None and value != expected:
            raise BvhIntakeError("unexpected hierarchy token")
        return value

    def peek(self):
        if self.cursor >= len(self.tokens):
            raise BvhIntakeError("truncated hierarchy")
        return self.tokens[self.cursor]

    def vector(self):
        self.take("OFFSET")
        return _number(self.take()), _number(self.take()), _number(self.take())

    def node(self, parent: int, depth: int):
        if depth >= MAX_DEPTH or len(self.joints) >= MAX_JOINTS:
            raise BvhIntakeError("hierarchy depth/joint budget")
        self.take("ROOT" if parent < 0 else "JOINT")
        name = self.take()
        if not _NAME.fullmatch(name) or name.casefold() in self.names:
            raise BvhIntakeError("invalid or duplicate joint")
        self.names.add(name.casefold())
        self.take("{")
        offset = self.vector()
        self.take("CHANNELS")
        n = _uint(self.take())
        if n not in (0, 3, 6) or self.channel_count + n > MAX_CHANNELS:
            raise BvhIntakeError("unsupported or excessive channel count")
        channels = tuple(self.take() for _ in range(n))
        # Explicit supported subset: zero, unique three rotations, or
        # translations (three) followed by unique three rotations.
        # Do not guess arbitrary channel/interleaved-transform conventions.
        if ((n == 3 and set(channels) != _ROT)
                or (n == 6 and (set(channels[:3]) != _POS or set(channels[3:]) != _ROT))):
            raise BvhIntakeError("unsupported or repeated channel order")
        i, start = len(self.joints), self.channel_count
        self.channel_count += n
        self.joints.append(None)
        endpoints = []
        while self.peek() != "}":
            next_token = self.peek()
            # This verified HOLD file preserves original endpoints next to
            # estimated toe children and two (possibly identical) endpoints per hand.
            if next_token == "JOINT":
                self.node(i, depth+1)
            elif next_token == "End":
                if len(endpoints) >= 8 or self.end_count >= MAX_JOINTS:
                    raise BvhIntakeError("End Site budget")
                self.take("End"); self.take("Site"); self.take("{")
                end = self.vector()
                self.take("}")
                endpoints.append(end)  # preserve listed endpoints, not inferred fingers
                self.end_count += 1
            else:
                raise BvhIntakeError("unknown joint contents")
        self.take("}")
        self.joints[i] = BvhJoint(name, parent, offset, channels, start, tuple(endpoints))

    def parse(self) -> tuple[BvhJoint, ...]:
        self.take("HIERARCHY")
        self.node(-1, 0)
        if self.cursor != len(self.tokens) or self.channel_count <= 0 or any(j is None for j in self.joints):
            raise BvhIntakeError("incomplete hierarchy")
        return tuple(j for j in self.joints if j is not None)


def parse_bvh_native(raw: bytes) -> BvhClip:
    """Bounded ASCII BVH subset; exact row counts, no silent truncation."""
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_BYTES:
        raise BvhIntakeError("input must be bounded bytes")
    normalized = raw.replace(b"\r\n", b"\n")
    if normalized.count(b"\n") + 1 > MAX_LINES:
        raise BvhIntakeError("line count exceeds intake budget")
    if any(c not in (9, 10) and not 32 <= c <= 126 for c in normalized):
        raise BvhIntakeError("non-ASCII/control byte")
    lines = normalized.decode("ascii").split("\n")
    if any(len(line) > MAX_LINE for line in lines):
        raise BvhIntakeError("line exceeds intake budget")
    lines = [line.strip() for line in lines if line.strip()]
    markers = [i for i, line in enumerate(lines) if line == "MOTION"]
    if len(markers) != 1:
        raise BvhIntakeError("expected one MOTION section")
    marker = markers[0]
    header = " ".join(lines[:marker]).replace("{", " { ").replace("}", " } ").split()
    hierarchy = _Hierarchy(header)
    joints = hierarchy.parse()
    rows = lines[marker+1:]
    if len(rows) < 3:
        raise BvhIntakeError("incomplete motion section")
    count_match, time_match = _FRAME.fullmatch(rows[0]), _TIME.fullmatch(rows[1])
    if count_match is None or time_match is None:
        raise BvhIntakeError("missing frame count or time")
    frames = _uint(count_match[1])
    dt = _number(time_match[1])
    width = hierarchy.channel_count
    if (not 1 <= frames <= MAX_FRAMES or not 1e-5 <= dt <= 1.
            or frames*width > MAX_VALUES or len(rows)-2 != frames
            or frames*len(joints) > MAX_FK_TRANSFORMS):
        raise BvhIntakeError("frame count/time/array budget")
    values = np.empty((frames, width), dtype=np.float64)
    for i, line in enumerate(rows[2:]):
        tokens = line.split()
        if len(tokens) != width:
            raise BvhIntakeError("frame channel count mismatch")
        values[i] = [_number(token) for token in tokens]
    values.flags.writeable = False
    return BvhClip(joints, values, dt, len(raw), hashlib.sha256(raw).hexdigest())


def reference_id_for_clip(clip: BvhClip) -> str:
    for reference, (size,digest,frames) in HOLD_REFERENCES.items():
        if (clip.original_bytes == size and clip.sha256 == digest
                and clip.frame_count == frames and clip.channel_count == HOLD_CHANNELS
                and clip.frame_time_s == HOLD_DT):
            return reference
    raise BvhIntakeError("clip is not a pinned HOLD reference")


def parse_hold_reference(raw: bytes, reference_id: str = "004") -> BvhClip:
    """Only the three explicitly approved original, full-scale HUMAN clips."""
    if type(reference_id) is not str or reference_id not in HOLD_REFERENCES:
        raise BvhIntakeError("unknown HOLD reference id")
    size,digest,frames = HOLD_REFERENCES[reference_id]
    if (type(raw) is not bytes or len(raw) != size or hashlib.sha256(raw).hexdigest() != digest):
        raise BvhIntakeError("HOLD reference size/hash mismatch")
    clip = parse_bvh_native(raw)
    names = {joint.name: i for i, joint in enumerate(clip.joints)}
    if (clip.frame_count != frames or clip.channel_count != HOLD_CHANNELS
            or clip.frame_time_s != HOLD_DT or len(clip.joints) != 29
            or sum(len(j.end_offsets) for j in clip.joints) != 11
            or clip.joints[0].name != "Z_UP_WORLD_ORIGIN"
            or names.get("Hips") != 1 or clip.joints[1].parent != 0):
        raise BvhIntakeError("HOLD reference structure mismatch")
    for side in ("Left", "Right"):
        chain = ("Hips", side+"UpLeg", side+"Leg", side+"Foot", side+"ToeBase")
        for parent, child in zip(chain, chain[1:]):
            if child not in names or clip.joints[names[child]].parent != names[parent]:
                raise BvhIntakeError("HOLD reference leg chain mismatch")
        for child, parent in ((side+"SoleHeel_Estimated", side+"Foot"),
                              (side+"SoleToe_Estimated", side+"ToeBase")):
            if child not in names or clip.joints[names[child]].parent != names[parent]:
                raise BvhIntakeError("HOLD reference estimated sole chain mismatch")
    return clip


def _axis_rotation(degrees: np.ndarray, axis: str) -> np.ndarray:
    angle = np.deg2rad(degrees)
    c, s = np.cos(angle), np.sin(angle)
    mat = np.repeat(np.eye(3)[None], len(degrees), axis=0)
    i, j = {"X": (1, 2), "Y": (2, 0), "Z": (0, 1)}[axis]
    mat[:, i, i] = mat[:, j, j] = c
    mat[:, i, j], mat[:, j, i] = -s, s
    return mat


def evaluate_native_fk(clip: BvhClip) -> tuple[np.ndarray, np.ndarray]:
    """Column-vector, declared-order local FK; no source-axis/unit conversion.

    BVH's documented ZXY rotation channels correspond to local Rz@Rx@Ry
    in column convention (row-vector equivalent Ry@Rx@Rz). Header order
    is used separately for each joint. Position channels add to its
    OFFSET, allowing the actual HOLD child Hips translation.
    """
    n, jn = clip.frame_count, len(clip.joints)
    if n*jn > MAX_FK_TRANSFORMS:
        raise BvhIntakeError("FK transform budget")
    p = np.empty((n, jn, 3), dtype=np.float64)
    r = np.empty((n, jn, 3, 3), dtype=np.float64)
    for i, q in enumerate(clip.joints):
        local = np.repeat(np.eye(3)[None], n, axis=0)
        shift = np.repeat(np.asarray(q.offset)[None], n, axis=0)
        for k, channel in enumerate(q.channels):
            values = clip.values[:, q.first_channel+k]
            if channel.endswith("position"):
                shift[:, "XYZ".index(channel[0])] += values
            else:
                local = local @ _axis_rotation(values, channel[0])
        if q.parent == -1:
            p[:, i], r[:, i] = shift, local
        else:
            p[:, i] = p[:, q.parent] + np.einsum("nij,nj->ni", r[:, q.parent], shift)
            r[:, i] = r[:, q.parent] @ local
    if not np.isfinite(p).all() or not np.isfinite(r).all():
        raise BvhIntakeError("nonfinite FK")
    return p, r
