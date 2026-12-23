from __future__ import annotations

import json
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
GNM_DIR = REPO_ROOT / "assets" / "gnm"


def _read_chunk(blob: bytes, spec: dict) -> np.ndarray:
    dtype = np.dtype(spec["dtype"])
    start = int(spec["offset"])
    end = start + int(spec["bytes"])
    array = np.frombuffer(blob[start:end], dtype=dtype)
    return array.reshape(spec["shape"]).copy()


def load_gnm_asset(directory: Path | None = None) -> dict:
    root = Path(directory) if directory else GNM_DIR
    manifest = json.loads((root / "body.json").read_text(encoding="utf-8"))
    blob = (root / "body.bin").read_bytes()
    parts_blob = (root / "parts.bin").read_bytes()
    chunks = {name: _read_chunk(blob, spec) for name, spec in manifest["chunks"].items()}
    parts = {name[4:]: _read_chunk(parts_blob, spec) for name, spec in manifest["parts"].items()}
    rig = json.loads((root / "rig.json").read_text(encoding="utf-8"))
    morphs = {name: chunks[f"morph_{name}"] for name in manifest["morphs"]}
    correctives = {name: chunks[f"corr_{name}"] for name in manifest["correctives"]}
    anatomy = {name: chunks[f"anat_{name}"] for name in manifest["anatomy"]}
    return {
        "manifest": manifest,
        "rig": rig,
        "positions": chunks["positions"],
        "normals": chunks["normals"],
        "uvs": chunks["uvs"],
        "indices": chunks["indices"],
        "skin_index": chunks["skinIndex"],
        "skin_weight": chunks["skinWeight"],
        "joint_bind": chunks["jointBind"],
        "joint_parent": chunks["jointParent"],
        "bone_orient": chunks["boneOrient"],
        "morphs": morphs,
        "correctives": correctives,
        "anatomy": anatomy,
        "masks": {
            "skin": chunks["mask_skin"].astype(bool),
            "eye": chunks["mask_eye"].astype(bool),
            "cornea": chunks["mask_cornea"].astype(bool),
            "teeth": chunks["mask_teeth"].astype(bool),
            "tongue": chunks["mask_tongue"].astype(bool),
            "iris": chunks["mask_iris"].astype(bool),
            "head": chunks["mask_head"].astype(bool),
        },
        "parts": parts,
        "root": root,
    }


FACE_RELIEF = {"face_depth", "brow_depth", "nose_projection", "cheek_prominence", "jaw_sharpness"}
TORSO_BIPOLAR = {"chest_volume", "bust_size", "pectoral_definition", "ribcage_width", "waist_hip_ratio"}
BIPOLAR = FACE_RELIEF | TORSO_BIPOLAR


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
