#!/usr/bin/env python3
"""Read-only structural preflight for the two Morphstage GNM runtime packs.

Never downloads, generates, repairs, replaces, or authenticates a body mesh.
A structural PASS is not proof of Google provenance, anatomy, rigging, or
visual quality; separately verify the official model and run real-asset tests.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_COUNTS = (37105, 74000, 64)
# Fixed prototype runtime contract from the original body.json at 3cafbfe.
# These expectations are independent of the pack being examined.
EXPECTED_GROUPS = {
    "morphs": (
        "weight", "muscle", "height", "age", "gender", "shoulder", "hip", "belly",
        "chest_volume", "bust_size", "pectoral_definition", "ribcage_width",
        "waist_hip_ratio", "limb_length", "posture_slouch", "face_depth", "brow_depth",
        "nose_projection", "cheek_prominence", "jaw_sharpness",
    ),
    "correctives": (
        "flex_elbow_l", "flex_elbow_r", "flex_knee_l", "flex_knee_r", "raise_arm_l",
        "raise_arm_r", "crouch_compress", "jaw_open", "smile", "blink",
    ),
    "anatomy": (
        "bone", "muscle", "fat", "landmark", "clavicle", "sternum", "ribcage",
        "scapula", "iliac", "spine", "zygomatic", "brow", "mandible", "scm",
        "trapezius", "deltoid", "pectoralis", "rectus", "oblique", "biceps",
        "triceps", "quadriceps", "gastrocnemius", "facial",
    ),
}
EXPECTED_PART_INDICES = {
    "idx_skin": 190488, "idx_eye": 4464, "idx_cornea": 4608,
    "idx_teeth": 16968, "idx_tongue": 5472,
}
OFFICIAL_WEIGHTS_SHA256 = "262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
REQUIRED_FILES = (
    "body.json", "rig.json", "body.bin", "parts.bin", "gnm_body.glb", "LICENSE.GNM.txt",
)
DTYPE_BYTES = {"float32": 4, "uint32": 4, "uint16": 2, "int16": 2, "uint8": 1}


def _sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _is_int(value: object) -> bool:
    return type(value) is int


def _object_file(directory: Path, name: str, errors: list[str]) -> dict | None:
    try:
        value = json.loads((directory / name).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        errors.append(f"{directory / name}: invalid JSON: {exc}")
        return None
    if not isinstance(value, dict):
        errors.append(f"{directory / name}: expected a JSON object")
        return None
    return value


def _check_chunk_table(
    directory: Path, filename: str, table: object, errors: list[str],
) -> dict[str, tuple[str, list[int]]]:
    path = directory / filename
    if not isinstance(table, dict) or not table:
        errors.append(f"{path}: missing or empty manifest chunk table")
        return {}
    size = path.stat().st_size
    valid: dict[str, tuple[str, list[int]]] = {}
    spans: list[tuple[int, int, str]] = []
    for name, spec in table.items():
        if not isinstance(spec, dict):
            errors.append(f"{path}: invalid chunk {name!r}")
            continue
        offset, length = spec.get("offset"), spec.get("bytes")
        dtype, shape = spec.get("dtype"), spec.get("shape")
        if (
            not _is_int(offset) or offset < 0 or offset % 4
            or not _is_int(length) or length < 0
            or not isinstance(dtype, str) or dtype not in DTYPE_BYTES
            or not isinstance(shape, list) or not shape
            or any(not _is_int(dimension) or dimension < 0 for dimension in shape)
        ):
            errors.append(f"{path}: invalid offset, byte count, dtype or shape for {name!r}")
            continue
        if math.prod(shape) * DTYPE_BYTES[dtype] != length or offset + length > size:
            errors.append(f"{path}: byte count/range does not match {name!r}")
            continue
        valid[name] = (dtype, shape)
        spans.append((offset, offset + length, name))
    last_end = 0
    for start, end, name in sorted(spans):
        if start < last_end and end > start:
            errors.append(f"{path}: overlapping nonempty chunk {name!r}")
        elif start > last_end + 3:
            errors.append(f"{path}: unexplained gap before {name!r}")
        last_end = max(last_end, end)
    if last_end != size:
        errors.append(f"{path}: file length {size} does not equal declared end {last_end}")
    return valid


def check_pack(
    directory: Path, expected_counts: tuple[int, int, int] = EXPECTED_COUNTS,
    *, expected_groups: dict[str, tuple[str, ...]] = EXPECTED_GROUPS,
    expected_part_indices: dict[str, int] = EXPECTED_PART_INDICES,
) -> tuple[dict[str, str], list[str]]:
    """Return hashes and structural diagnostics; explicit contracts allow tiny test fixtures."""
    errors: list[str] = []
    hashes: dict[str, str] = {}
    if directory.is_symlink():
        return hashes, [f"{directory}: symlink directory is not a self-contained runtime pack"]
    for name in REQUIRED_FILES:
        path = directory / name
        if path.is_symlink() or not path.is_file():
            errors.append(f"{path}: required regular file is missing or a symlink")
            continue
        try:
            if path.stat().st_size == 0:
                errors.append(f"{path}: required file is empty")
            hashes[name] = _sha256(path)
        except OSError as exc:
            errors.append(f"{path}: cannot read: {exc}")
    if len(hashes) != len(REQUIRED_FILES):
        return hashes, errors

    manifest = _object_file(directory, "body.json", errors)
    rig = _object_file(directory, "rig.json", errors)
    if manifest is not None:
        if (manifest.get("schema"), manifest.get("source"), manifest.get("license")) != (
            "morphstage.gnm.v1", "google/GNM Body v4", "Apache-2.0",
        ):
            errors.append(f"{directory}: unexpected runtime schema/source/license label")
        claimed_digest = manifest.get("sourceWeightsSha256")
        if claimed_digest is not None and claimed_digest != OFFICIAL_WEIGHTS_SHA256:
            errors.append(f"{directory}: sourceWeightsSha256 differs from the expected official weights")
        counts = tuple(manifest.get(name) for name in ("vertexCount", "triangleCount", "jointCount"))
        if any(not _is_int(count) for count in counts) or counts != expected_counts:
            errors.append(f"{directory}: mesh counts {counts!r}; expected {expected_counts!r}")
        vertices, triangles, joints = expected_counts
        names = manifest.get("jointNames")
        valid_joint_names = (
            isinstance(names, list) and len(names) == joints
            and all(isinstance(name, str) and name for name in names)
            and len(set(names)) == joints
        )
        if not valid_joint_names:
            errors.append(f"{directory}: invalid jointNames list")
        if rig is not None:
            parents = rig.get("parents")
            if (
                rig.get("jointNames") != names or not isinstance(parents, list)
                or len(parents) != joints
                or any(not _is_int(parent) or parent < -1 or parent >= joints for parent in parents)
            ):
                errors.append(f"{directory}: rig joint names/parent count or range mismatch")

        chunks = _check_chunk_table(directory, "body.bin", manifest.get("chunks"), errors)
        parts = _check_chunk_table(directory, "parts.bin", manifest.get("parts"), errors)
        required = {
            "positions": ("float32", [vertices, 3]), "normals": ("float32", [vertices, 3]),
            "uvs": ("float32", [vertices, 2]), "indices": ("uint32", [triangles * 3]),
            "skinIndex": ("uint16", [vertices, 4]), "skinWeight": ("float32", [vertices, 4]),
            "jointBind": ("float32", [joints, 3]), "jointParent": ("int16", [joints]),
            "boneOrient": ("float32", [joints, 3, 3]),
        }
        for group, prefix, shape in (
            ("morphs", "morph_", [vertices, 3]),
            ("correctives", "corr_", [vertices, 3]),
            ("anatomy", "anat_", [vertices]),
        ):
            entries = manifest.get(group)
            if (
                not isinstance(entries, list) or not entries
                or any(not isinstance(name, str) or not name for name in entries)
                or len(set(entries)) != len(entries)
            ):
                errors.append(f"{directory}: invalid {group} list")
            elif tuple(entries) != expected_groups[group]:
                expected_names = set(expected_groups[group])
                missing = sorted(expected_names - set(entries))
                extra = sorted(set(entries) - expected_names)
                errors.append(
                    f"{directory}: {group} differs from the fixed runtime control names/order "
                    f"(missing={missing}, extra={extra})"
                )
            required.update({prefix + name: ("float32", shape) for name in expected_groups[group]})
        for mask in ("skin", "eye", "cornea", "teeth", "tongue", "iris", "head"):
            required["mask_" + mask] = ("uint8", [vertices])
        # Optional ocular bind only: rows follow the already validated morph order.
        if "eyeBindDeltas" in chunks:
            expected_eye = ("float32", [len(expected_groups["morphs"]), 2, 3])
            required["eyeBindDeltas"] = expected_eye
            if ("jointMorphs" in manifest or any(k.startswith("joint_morph_") for k in chunks)
                    or not valid_joint_names or not {"left_eye", "right_eye"}.issubset(names)):
                errors.append(f"{directory}: ambiguous or invalid ocular bind joint contract")
            if chunks["eyeBindDeltas"] == expected_eye:
                with (directory / "body.bin").open("rb") as stream:
                    stream.seek(manifest["chunks"]["eyeBindDeltas"]["offset"])
                    data = stream.read(len(expected_groups["morphs"]) * 24)
                if any(not math.isfinite(v) for (v,) in struct.iter_unpack("<f", data)):
                    errors.append(f"{directory}: non-finite ocular bind")
        # Pupil mask is also optional.
        # Old verified packs remain usable; a new claim must be validated.
        has_pupil = isinstance(manifest.get("chunks"), dict) and "mask_pupil" in manifest["chunks"]
        if has_pupil:
            required["mask_pupil"] = ("uint8", [vertices])
        optical_names = ("eyeOpticalDirs", "eyeOpticalAngles")
        raw_chunks = manifest.get("chunks")
        has_optics = isinstance(raw_chunks,dict) and any(name in raw_chunks for name in optical_names)
        if has_optics:
            required.update({"eyeOpticalDirs":("float32",[770,3]), "eyeOpticalAngles":("float32",[2])})
            try:
                sys.path.insert(0,str(ROOT))
                import numpy as np
                from blender.lib.eye_optics import SPEC, validate_eye_optics
                def read(name, filename, table, layout, dtype):
                    if table.get(name)!=layout:
                        raise ValueError(f"Invalid optical chunk {name}")
                    spec=manifest["chunks" if filename=="body.bin" else "parts"][name]
                    with (directory/filename).open("rb") as stream:
                        stream.seek(spec["offset"]);data=stream.read(spec["bytes"])
                    return np.frombuffer(data,dtype=dtype).reshape(layout[1])
                masks={key:read("mask_"+key,"body.bin",chunks,("uint8",[vertices]),"u1")
                       for key in SPEC["maskOrder"]}
                subparts={key[4:]:read(key,"parts.bin",parts,("uint32",[count]),"<u4")
                          for key,count in expected_part_indices.items()}
                validate_eye_optics(
                    read("eyeOpticalDirs","body.bin",chunks,required["eyeOpticalDirs"],"<f4"),
                    read("eyeOpticalAngles","body.bin",chunks,required["eyeOpticalAngles"],"<f4"),
                    masks,subparts,claimed_digest)
            except (OSError,ValueError,KeyError,TypeError) as exc:
                errors.append(f"{directory}: invalid optional optical boundary: {exc}")
        for name, expected in required.items():
            if chunks.get(name) != expected:
                errors.append(f"{directory}: missing or wrong dtype/shape for {name}")
        if has_pupil and all(chunks.get("mask_" + n) == ("uint8", [vertices]) for n in ("eye", "iris", "pupil")):
            values = {}
            with (directory / "body.bin").open("rb") as stream:
                for n in ("eye", "iris", "pupil"):
                    spec = manifest["chunks"]["mask_" + n]
                    stream.seek(spec["offset"])
                    values[n] = stream.read(vertices)
            eye, iris, pupil = (values[n] for n in ("eye", "iris", "pupil"))
            if (any(v not in (0, 1) for mask in (eye, iris, pupil) for v in mask)
                or not any(pupil) or any((i and not e) or (p and not i) for e, i, p in zip(eye, iris, pupil, strict=True))):
                errors.append(f"{directory}: invalid optional pupil/iris/eye source mask containment")
            elif expected_counts == EXPECTED_COUNTS and sum(pupil) != 98:
                errors.append(f"{directory}: pupil mask must contain 98 source vertices for official BODY 4.0")
        unexpected_chunks = sorted(set(chunks) - set(required))
        if unexpected_chunks:
            errors.append(f"{directory}: unexpected body chunks: {unexpected_chunks}")
        part_total = 0
        for name, expected_length in expected_part_indices.items():
            item = parts.get(name)
            if item != ("uint32", [expected_length]):
                errors.append(f"{directory}: {name} does not match the expected {expected_length} indices")
            if item is not None and item[0] == "uint32" and len(item[1]) == 1:
                part_total += item[1][0]
        if set(parts) != set(expected_part_indices):
            errors.append(f"{directory}: unexpected or missing part index chunks")
        if part_total != triangles * 3:
            errors.append(f"{directory}: part index total {part_total}; expected {triangles * 3}")

    glb = directory / "gnm_body.glb"
    try:
        with glb.open("rb") as stream:
            header = stream.read(12)
        if len(header) != 12:
            errors.append(f"{glb}: truncated GLB header")
        else:
            magic, version, length = struct.unpack("<4sII", header)
            if magic != b"glTF" or version != 2 or length != glb.stat().st_size or length < 20:
                errors.append(f"{glb}: invalid GLB 2.0 header or declared length")
    except OSError as exc:
        errors.append(f"{glb}: cannot inspect GLB header: {exc}")
    return hashes, errors


def check_runtime_packs(root: Path) -> list[str]:
    source = root / "assets" / "gnm"
    studio = root / "packages" / "studio" / "public" / "gnm"
    source_hashes, errors = check_pack(source)
    studio_hashes, studio_errors = check_pack(studio)
    errors.extend(studio_errors)
    for name in REQUIRED_FILES:
        if name in source_hashes and name in studio_hashes:
            if source_hashes[name] != studio_hashes[name]:
                errors.append(f"GNM runtime copies differ: {name} (assets/gnm vs studio/public/gnm)")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Morphstage checkout to inspect")
    args = parser.parse_args(argv)
    try:
        errors = check_runtime_packs(args.root)
    except OSError as exc:
        errors = [f"GNM preflight cannot read the requested checkout: {exc}"]
    if errors:
        for message in errors:
            print(f"ERROR: {message}")
        print("GNM pack is not ready. See docs/gnm-recovery.md; no files were changed.")
        return 1
    print("GNM runtime packs: structural checks and duplicate hashes match.")
    print("This does not verify provenance, topology, skinning, rendering, or asset licensing.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
