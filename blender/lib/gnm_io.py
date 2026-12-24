from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
GNM_DIR = REPO_ROOT / "assets" / "gnm"
FACIAL_GROUP_SPEC = json.loads((REPO_ROOT / "schema" / "facial-groom-groups.json").read_text(encoding="utf-8"))


# The exporter writes these numeric types in little-endian form. Do not accept
# arbitrary NumPy dtypes from an external manifest.
_DTYPES = {
    "float32": np.dtype("<f4"),
    "uint32": np.dtype("<u4"),
    "uint16": np.dtype("<u2"),
    "int16": np.dtype("<i2"),
    "uint8": np.dtype("u1"),
}


def _read_chunk(blob: bytes, spec: dict) -> np.ndarray:
    if not isinstance(spec, dict):
        raise ValueError("Invalid GNM chunk specification")
    dtype = _DTYPES.get(spec.get("dtype"))
    start, size, shape = spec.get("offset"), spec.get("bytes"), spec.get("shape")
    if dtype is None or type(start) is not int or type(size) is not int:
        raise ValueError("Invalid GNM chunk dtype or byte range")
    if not isinstance(shape, list) or not 1 <= len(shape) <= 3 or any(
        type(dim) is not int or dim < 0 for dim in shape
    ):
        raise ValueError("Invalid GNM chunk shape")
    if (
        start < 0 or size < 0 or start % dtype.itemsize
        or math.prod(shape) * dtype.itemsize != size
        or start + size > len(blob)
    ):
        raise ValueError("GNM chunk is misaligned, truncated, or inconsistent with its shape")
    return np.frombuffer(blob, dtype=dtype, count=math.prod(shape), offset=start).reshape(shape).copy()


def _optional_facial_groups(manifest: dict, chunks: dict, vertices: int):
    """No partial or inferred facial groups: absence is a valid legacy pack."""
    prefix = FACIAL_GROUP_SPEC["prefix"]
    names = FACIAL_GROUP_SPEC["groups"]
    supplied = {name for name in chunks if name.startswith(prefix)}
    if "facialGroomGroups" not in manifest:
        if supplied:
            raise ValueError("Unexpected undeclared facial groom group chunks")
        return None
    if (manifest["facialGroomGroups"] != names
            or manifest.get("sourceWeightsSha256") != FACIAL_GROUP_SPEC["sourceWeightsSha256"]
            or supplied != {prefix + name for name in names}):
        raise ValueError("Incomplete or incompatible facial groom group declaration")
    result = {}
    for name in names:
        mask = chunks[prefix + name]
        if (mask.dtype != _DTYPES["uint8"] or mask.shape != (vertices,)
                or np.any(mask > 1) or not np.any(mask)):
            raise ValueError(f"Invalid facial groom group selection: {name}")
        result[name] = mask.astype(bool)
    return result


def load_gnm_asset(directory: Path | None = None) -> dict:
    root = Path(directory) if directory else GNM_DIR
    required = ("body.json", "body.bin", "parts.bin", "rig.json")
    missing = [name for name in required if not (root / name).is_file()]
    if missing:
        raise FileNotFoundError(
            f"Missing GNM runtime files: {', '.join(missing)}. "
            "Run tools/export_gnm.py with verified official Body 4.0 weights."
        )
    try:
        manifest = json.loads((root / "body.json").read_text(encoding="utf-8"))
        if manifest["schema"] != "morphstage.gnm.v1":
            raise ValueError("Unsupported GNM manifest schema")
        vertices, triangles, joints = (
            manifest["vertexCount"], manifest["triangleCount"], manifest["jointCount"]
        )
        if any(type(count) is not int or count <= 0 for count in (vertices, triangles, joints)):
            raise ValueError("Invalid GNM manifest counts")
        blob = (root / "body.bin").read_bytes()
        parts_blob = (root / "parts.bin").read_bytes()
        chunks = {name: _read_chunk(blob, spec) for name, spec in manifest["chunks"].items()}
        if any(not name.startswith("idx_") for name in manifest["parts"]):
            raise ValueError("Invalid GNM part names")
        parts = {name[4:]: _read_chunk(parts_blob, spec) for name, spec in manifest["parts"].items()}
        rig = json.loads((root / "rig.json").read_text(encoding="utf-8"))

        def check(name: str, dtype: str, shape: tuple[int, ...]) -> np.ndarray:
            array = chunks[name]
            if array.dtype != _DTYPES[dtype] or array.shape != shape:
                raise ValueError(f"Invalid GNM array layout: {name}")
            if dtype == "float32" and not np.isfinite(array).all():
                raise ValueError(f"Non-finite GNM array: {name}")
            return array

        positions = check("positions", "float32", (vertices, 3))
        normals = check("normals", "float32", (vertices, 3))
        uvs = check("uvs", "float32", (vertices, 2))
        indices = check("indices", "uint32", (triangles * 3,))
        skin_index = check("skinIndex", "uint16", (vertices, 4))
        skin_weight = check("skinWeight", "float32", (vertices, 4))
        joint_bind = check("jointBind", "float32", (joints, 3))
        joint_parent = check("jointParent", "int16", (joints,))
        bone_orient = check("boneOrient", "float32", (joints, 3, 3))
        if np.any(indices >= vertices) or np.any(skin_index >= joints):
            raise ValueError("GNM vertex or skin index is outside its declared range")
        if joint_parent[0] != -1 or np.any(joint_parent[1:] < 0) or np.any(
            joint_parent[1:] >= np.arange(1, joints)
        ):
            raise ValueError("Invalid GNM joint hierarchy")
        names = manifest["jointNames"]
        if (
            not isinstance(names, list) or len(names) != joints
            or any(not isinstance(name, str) or not name for name in names)
            or len(set(names)) != joints or rig["jointNames"] != names
        ):
            raise ValueError("GNM manifest and rig joint names do not agree")
        if rig["parents"] != joint_parent.tolist():
            raise ValueError("GNM manifest and rig joint hierarchy do not agree")
        if not isinstance(rig["rom"], dict) or not isinstance(rig["scapulohumeral"], dict):
            raise ValueError("Invalid GNM rig control metadata")

        for group in ("morphs", "correctives", "anatomy"):
            values = manifest[group]
            if (
                not isinstance(values, list) or not values
                or any(not isinstance(name, str) or not name for name in values)
                or len(set(values)) != len(values)
            ):
                raise ValueError(f"Invalid GNM names: {group}")
        morphs = {name: check(f"morph_{name}", "float32", (vertices, 3)) for name in manifest["morphs"]}
        correctives = {name: check(f"corr_{name}", "float32", (vertices, 3)) for name in manifest["correctives"]}
        anatomy = {name: check(f"anat_{name}", "float32", (vertices,)) for name in manifest["anatomy"]}
        masks = {
            name: check(f"mask_{name}", "uint8", (vertices,)).astype(bool)
            for name in ("skin", "eye", "cornea", "teeth", "tongue", "iris", "head")
        }
        if np.any(check("mask_iris", "uint8", (vertices,)) > 1) or np.any(masks["iris"] & ~masks["eye"]):
            raise ValueError("GNM iris is outside the eye interior")
        if "mask_pupil" in chunks:
            pupil = check("mask_pupil", "uint8", (vertices,))
            if np.any(pupil > 1) or not np.any(pupil) or np.any(pupil.astype(bool) & ~masks["iris"]):
                raise ValueError("Invalid GNM pupil source mask")
            masks["pupil"] = pupil.astype(bool)
        facial_groom_groups = _optional_facial_groups(manifest, chunks, vertices)
        for name in ("skin", "eye", "cornea", "teeth", "tongue"):
            part = parts[name]
            if part.dtype != _DTYPES["uint32"] or part.ndim != 1 or part.size % 3 or np.any(part >= vertices):
                raise ValueError(f"Invalid GNM part indices: {name}")
        eye_bind = None
        if "eyeBindDeltas" in chunks:
            if "jointMorphs" in manifest or any(key.startswith("joint_morph_") for key in chunks):
                raise ValueError("Ambiguous full-rig and ocular bind extensions")
            eye_ids = [names.index(name) for name in ("left_eye", "right_eye")]
            if np.any(np.isin(joint_parent, eye_ids)):
                raise ValueError("Eye pivot must belong to a leaf joint")
            ocular = masks["eye"] | masks["cornea"]
            visible = np.zeros(vertices, dtype=bool)
            for part in ("eye", "cornea"):
                visible[parts[part]] = True
            if (not np.array_equal(ocular, visible) or
                    any(ocular[parts[part]].any() for part in ("skin", "teeth", "tongue"))):
                raise ValueError("Ocular masks disagree with rendered part geometry")
            for i in eye_ids:
                used = ((skin_index == i) & (skin_weight != 0)).any(axis=1)
                if not used.any() or np.any(used & ~ocular):
                    raise ValueError("Eye pivot weights must only affect ocular geometry")
            eye_bind = (eye_ids, check("eyeBindDeltas", "float32", (len(morphs), 2, 3)), joint_bind)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise ValueError(
            "Invalid or incomplete GNM runtime pack. "
            "Re-export verified official Body 4.0 weights with tools/export_gnm.py."
        ) from exc
    return {
        "manifest": manifest,
        "rig": rig,
        "positions": positions,
        "normals": normals,
        "uvs": uvs,
        "indices": indices,
        "skin_index": skin_index,
        "skin_weight": skin_weight,
        "joint_bind": joint_bind,
        "eye_bind": eye_bind,
        "joint_parent": joint_parent,
        "bone_orient": bone_orient,
        "morphs": morphs,
        "correctives": correctives,
        "anatomy": anatomy,
        "masks": masks,
        **({"facial_groom_groups": facial_groom_groups} if facial_groom_groups is not None else {}),
        "parts": parts,
        "root": root,
    }

FACE_RELIEF = {"face_depth", "brow_depth", "nose_projection", "cheek_prominence", "jaw_sharpness"}
TORSO_BIPOLAR = {"chest_volume", "bust_size", "pectoral_definition", "ribcage_width", "waist_hip_ratio"}
BIPOLAR = FACE_RELIEF | TORSO_BIPOLAR


def neutral_joint_bind(asset: dict) -> np.ndarray:
    """Bind landmarks measured against immutable source positions, not actor eyes."""
    ocular = asset.get("eye_bind")
    return ocular[2] if ocular is not None else asset["joint_bind"]


def groom_source_asset(evaluated: dict) -> dict:
    """Neutral source identity for every groom; reject a mismatched actor view."""
    source, actor = evaluated["source_asset"], evaluated["asset"]
    if source is not actor and (
        set(source) != set(actor)
        or any(source[k] is not actor[k] for k in source if k != "joint_bind")
        or neutral_joint_bind(actor) is not source["joint_bind"]
    ):
        raise ValueError("Groom source and actor asset do not correspond")
    return source


def actor_eye_asset(asset: dict, morphs: dict[str, float]) -> dict:
    """Use one matched bind for both FK and inverse bind skinning, without mutating cache."""
    if asset.get("eye_bind") is None:
        return asset
    ids, deltas, neutral = asset["eye_bind"]
    bind = neutral.copy()
    # Individual finite f32 endpoints can still overflow when combined.
    with np.errstate(over="ignore", invalid="ignore"):
        for name, delta in zip(asset["manifest"]["morphs"], deltas, strict=True):
            x = float(morphs.get(name, 0.5 if name in BIPOLAR else 0.0))
            weight = np.float32((x - 0.5) * 2 if name in BIPOLAR else x)
            if not np.isfinite(weight):
                raise ValueError("Non-finite GNM eye bind weight")
            if weight:
                bind[ids] += delta * weight
    if not np.isfinite(bind).all():
        raise ValueError("Non-finite GNM actor eye bind")
    return {**asset, "joint_bind": bind}


def apply_morphs(asset: dict, morphs: dict[str, float], extras: dict[str, float] | None = None) -> np.ndarray:
    posed = asset["positions"].astype(np.float32).copy()
    for name, delta in asset["morphs"].items():
        weight = float(morphs.get(name, 0.5 if name in BIPOLAR else 0.0))
        # Facial relief and torso proportion sliders are bipolar around the exported mean.
        signed = (weight - 0.5) * 2.0 if name in BIPOLAR else weight
        if signed:
            posed += delta * signed
    if extras:
        for name, delta in asset["correctives"].items():
            weight = float(extras.get(name, 0.0))
            if weight:
                posed += delta * weight
    return posed
