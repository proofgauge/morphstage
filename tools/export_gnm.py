#!/usr/bin/env python3
"""Export Google GNM Body (Apache-2.0) into morphstage runtime assets.

The exporter evaluates the real GNM Body model. It never substitutes capsules,
cylinders, or other primitive stand-ins. Runtime files are written to
assets/gnm/ and copied to packages/studio/public/gnm/.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import struct
import sys
from pathlib import Path

import numpy as np

if __package__:
    from .gnm_license import LICENSE_NAME, license_metadata, select_export_license
    from .gnm_face_controls import FACE_CONTROL_NAMES, face_control_coefficients
    from .knee_corrective_scope import localize_authored_knees
else:
    from gnm_license import LICENSE_NAME, license_metadata, select_export_license
    from gnm_face_controls import FACE_CONTROL_NAMES, face_control_coefficients
    from knee_corrective_scope import localize_authored_knees

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "assets" / "gnm"
STUDIO_DIR = ROOT / "packages" / "studio" / "public" / "gnm"
DEFAULT_WEIGHTS = Path.home() / ".cache" / "gnm" / "models" / "v4_0" / "gnm_body.npz"
# Google publishes this checksum for BODY 4.0 in its official model card.
MODEL_CARD = "https://huggingface.co/google/gnm-v4"
BODY_V4_SHA256 = "262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"

MORPH_NAMES = [
    "weight",
    "muscle",
    "height",
    "age",
    "gender",
    "shoulder",
    "hip",
    "belly",
    "chest_volume",
    "bust_size",
    "pectoral_definition",
    "ribcage_width",
    "waist_hip_ratio",
    "limb_length",
    "posture_slouch",
    "face_depth",
    "brow_depth",
    "nose_projection",
    "cheek_prominence",
    "jaw_sharpness",
]

TORSO_BIPOLAR = {
    "chest_volume",
    "bust_size",
    "pectoral_definition",
    "ribcage_width",
    "waist_hip_ratio",
}

POSE_CORRECTIVES = [
    "flex_elbow_l",
    "flex_elbow_r",
    "flex_knee_l",
    "flex_knee_r",
    "raise_arm_l",
    "raise_arm_r",
    "crouch_compress",
    "jaw_open",
    "smile",
    "blink",
]

ANATOMY_CHANNELS = [
    "bone",
    "muscle",
    "fat",
    "landmark",
    "clavicle",
    "sternum",
    "ribcage",
    "scapula",
    "iliac",
    "spine",
    "zygomatic",
    "brow",
    "mandible",
    "scm",
    "trapezius",
    "deltoid",
    "pectoralis",
    "rectus",
    "oblique",
    "biceps",
    "triceps",
    "quadriceps",
    "gastrocnemius",
    "facial",
]


def _assert_pickle_free_weights(weights: Path = DEFAULT_WEIGHTS) -> Path:
    """Verify the exact official local Body 4.0 archive before loading it."""
    path = Path(weights).expanduser().resolve()
    if not path.is_file():
        raise SystemExit(
            f"Missing local GNM Body 4.0 weights: {path}. "
            f"Obtain the official archive separately from {MODEL_CARD} "
            "and use --weights /path/to/gnm_body.npz; this exporter does not download it."
        )
    try:
        with path.open("rb") as handle:
            digest = hashlib.file_digest(handle, "sha256").hexdigest()
        if digest != BODY_V4_SHA256:
            raise SystemExit("GNM Body 4.0 SHA-256 mismatch; refusing to load unverified weights")
        # Reading a member (not just listing the keys) exercises the pickle-free
        # NumPy decoder. The full pinned archive is then read by the trusted
        # upstream local-file API, whose NumPy loader also disables pickle.
        with np.load(path, allow_pickle=False) as archive:
            template = archive["template_vertex_positions"]
            if template.shape != (37105, 3) or not np.isfinite(template).all():
                raise SystemExit("GNM Body 4.0 template vertices are invalid")
    except (OSError, KeyError, ValueError, TypeError) as exc:
        raise SystemExit("Could not read the verified GNM Body archive without pickle") from exc
    return path


def _load_gnm(weights: Path = DEFAULT_WEIGHTS):
    verified = _assert_pickle_free_weights(weights)
    try:
        from gnm.shape import gnm_numpy
    except ImportError as exc:
        raise SystemExit(
            "GNM is required to export. Use the official google/GNM source and set PYTHONPATH, "
            "for example: PYTHONPATH=/path/to/GNM python tools/export_gnm.py"
        ) from exc
    model = gnm_numpy.GNM.from_custom_file(str(verified))
    if model.variant != gnm_numpy.GNMVariant.BODY or model.num_vertices != 37105:
        raise SystemExit("GNM loader did not return the expected Body 4.0 topology")
    return model


def _identity_index(model) -> dict[str, int]:
    return {str(name): i for i, name in enumerate(model.identity_names)}


def _expression_index(model) -> dict[str, int]:
    return {str(name): i for i, name in enumerate(model.expression_names)}


def _group(model, name: str) -> np.ndarray:
    return np.asarray(model.vertex_group_mask(name), dtype=bool)


def _eval(model, identity=None, expression=None) -> np.ndarray:
    kwargs = {}
    if identity is not None:
        kwargs["identity"] = identity.astype(np.float32)
    if expression is not None:
        kwargs["expression"] = expression.astype(np.float32)
    return np.asarray(model(**kwargs), dtype=np.float32)


def _compute_normals(positions: np.ndarray, indices: np.ndarray) -> np.ndarray:
    normals = np.zeros_like(positions)
    tris = indices.reshape(-1, 3)
    p0 = positions[tris[:, 0]]
    p1 = positions[tris[:, 1]]
    p2 = positions[tris[:, 2]]
    face = np.cross(p1 - p0, p2 - p0)
    for i in range(3):
        np.add.at(normals, tris[:, i], face)
    lens = np.linalg.norm(normals, axis=1, keepdims=True)
    lens = np.maximum(lens, 1e-8)
    return (normals / lens).astype(np.float32)


def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / max(1e-6, edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _gauss(points: np.ndarray, center: np.ndarray, sigma: float) -> np.ndarray:
    d2 = np.sum((points - center) ** 2, axis=1)
    return np.exp(-d2 / (2.0 * sigma * sigma)).astype(np.float32)


def _segment_weight(points: np.ndarray, a: np.ndarray, b: np.ndarray, radius: float) -> np.ndarray:
    ab = b - a
    denom = float(np.dot(ab, ab)) + 1e-8
    t = np.clip(((points - a) @ ab) / denom, 0.0, 1.0)
    closest = a + t[:, None] * ab
    dist = np.linalg.norm(points - closest, axis=1)
    return np.clip(1.0 - dist / radius, 0.0, 1.0).astype(np.float32) ** 1.4


BODY_LANDMARK_CHANNELS = ("clavicle", "sternum", "ribcage", "scapula", "iliac", "spine")
BODY_MUSCLE_CHANNELS = (
    "scm", "trapezius", "deltoid", "pectoralis", "rectus", "oblique",
    "biceps", "triceps", "quadriceps", "gastrocnemius",
)


def _body_fat_weights(positions: np.ndarray, normals: np.ndarray, skin: np.ndarray) -> np.ndarray:
    """The existing trunk/hip/thigh fat channels, excluding facial pads."""
    x, y = positions[:, 0], positions[:, 1]
    return np.maximum.reduce((
        ((y > 0.92) & (y < 1.12) & (np.abs(x) < 0.12) & (normals[:, 2] > 0.1) & skin).astype(np.float32),
        ((y > 0.78) & (y < 0.98) & (np.abs(x) > 0.08) & skin).astype(np.float32) * 0.85,
        ((y > 0.55) & (y < 0.82) & skin).astype(np.float32) * 0.45,
    ))


def body_relief_channels(positions: np.ndarray, normals: np.ndarray, skin: np.ndarray,
                         anatomy: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Body slider relief must not extrude GNM facial anatomy.

    Keep facial classifications in the original anatomy map for écorché
    visualization and preserve genuine GNM identity/pose deltas. Only the
    added geometric relief for weight, muscle, and age uses these body
    channels. The underlying orbital, ocular and oral source geometry is
    never painted over, scaled or replaced.
    """
    return {
        "landmark": np.maximum.reduce([anatomy[k] for k in BODY_LANDMARK_CHANNELS]),
        "muscle": np.maximum.reduce([anatomy[k] for k in BODY_MUSCLE_CHANNELS]),
        "fat": _body_fat_weights(positions, normals, skin),
    }


def classify_anatomy(model, positions: np.ndarray, normals: np.ndarray) -> dict[str, np.ndarray]:
    joints = {str(name): np.asarray(model.template_joint_positions[i], dtype=np.float32) for i, name in enumerate(model.joint_names)}
    skin = _group(model, "skin")
    head = _group(model, "head")
    n = positions.shape[0]
    ch = {name: np.zeros(n, dtype=np.float32) for name in ANATOMY_CHANNELS}

    def add(name: str, weight: np.ndarray) -> None:
        ch[name] = np.maximum(ch[name], weight.astype(np.float32))

    # Facial bony landmarks and expression musculature from GNM semantic groups.
    face_map = {
        "brow": ["left_brow_region", "middle_brow_region", "right_brow_region", "forehead_region"],
        "zygomatic": ["left_zygomatic_region", "right_zygomatic_region"],
        "mandible": ["chin_region", "left_parotid_region", "right_parotid_region"],
        "facial": [
            "left_brow_region",
            "right_brow_region",
            "middle_brow_region",
            "left_orbital_region",
            "right_orbital_region",
            "left_cheek_region",
            "right_cheek_region",
            "upper_lip_region",
            "lower_lip_region",
            "chin_region",
            "nose_region",
        ],
    }
    for channel, groups in face_map.items():
        mask = np.zeros(n, dtype=bool)
        for group_name in groups:
            mask |= _group(model, group_name)
        add(channel, mask.astype(np.float32))
        add("landmark" if channel != "facial" else "muscle", mask.astype(np.float32) * (0.95 if channel != "facial" else 0.7))

    # Body landmarks from joint frames and surface facing.
    neck = joints["neck"]
    l_sho = joints["left_shoulder"]
    r_sho = joints["right_shoulder"]
    spine3 = joints["spine_3"]
    spine2 = joints["spine_2"]
    spine1 = joints["spine_1"]
    hips = joints["hips"]
    # Shoulder joints sit near the spine; the clavicle runs out to the arm joint.
    l_arm = joints["left_arm"]
    r_arm = joints["right_arm"]
    add("clavicle", np.maximum(_segment_weight(positions, neck, l_arm, 0.10), _segment_weight(positions, neck, r_arm, 0.10)) * (normals[:, 2] > -0.2) * skin)
    sternum_line = _segment_weight(
        positions,
        np.array([0.0, float(spine3[1]) + 0.02, 0.15], np.float32),
        np.array([0.0, float(spine1[1]) + 0.04, 0.14], np.float32),
        0.038,
    )
    add("sternum", sternum_line * (normals[:, 2] > 0.25) * (np.abs(positions[:, 0]) < 0.04) * skin)
    rib = skin & (positions[:, 1] > 1.08) & (positions[:, 1] < 1.34) & (np.abs(positions[:, 0]) > 0.06) & (np.abs(positions[:, 0]) < 0.16)
    add("ribcage", rib.astype(np.float32) * _smoothstep(0.0, 0.4, np.abs(normals[:, 0]) + np.maximum(normals[:, 2], 0)))
    scap_l = _gauss(positions, joints["left_arm"] + np.array([-0.02, 0.02, -0.06], np.float32), 0.055)
    scap_r = _gauss(positions, joints["right_arm"] + np.array([0.02, 0.02, -0.06], np.float32), 0.055)
    add("scapula", np.maximum(scap_l, scap_r) * (normals[:, 2] < 0.05) * skin)
    spine = _segment_weight(positions, joints["head"] * np.array([0, 1, 0]) + np.array([0, 0, -0.04], np.float32), hips + np.array([0, 0.04, -0.05], np.float32), 0.03)
    add("spine", spine * (normals[:, 2] < -0.05) * skin)
    iliac_l = _gauss(positions, hips + np.array([0.11, 0.02, 0.01], np.float32), 0.045)
    iliac_r = _gauss(positions, hips + np.array([-0.11, 0.02, 0.01], np.float32), 0.045)
    add("iliac", np.maximum(iliac_l, iliac_r) * skin)

    # Major muscle groups.
    add("scm", np.maximum(
        _segment_weight(positions, joints["head"] + np.array([0.03, -0.04, 0.03], np.float32), neck + np.array([0.04, -0.02, 0.02], np.float32), 0.028),
        _segment_weight(positions, joints["head"] + np.array([-0.03, -0.04, 0.03], np.float32), neck + np.array([-0.04, -0.02, 0.02], np.float32), 0.028),
    ) * skin)
    add("trapezius", np.maximum(
        _segment_weight(positions, neck + np.array([0, 0.02, -0.03], np.float32), l_sho + np.array([0.02, 0.0, -0.03], np.float32), 0.05),
        _segment_weight(positions, neck + np.array([0, 0.02, -0.03], np.float32), r_sho + np.array([-0.02, 0.0, -0.03], np.float32), 0.05),
    ) * (normals[:, 2] < 0.25) * skin)
    add("deltoid", np.maximum(_gauss(positions, joints["left_arm"], 0.085), _gauss(positions, joints["right_arm"], 0.085)) * skin)
    pec = skin & (positions[:, 1] > 1.16) & (positions[:, 1] < 1.38) & (np.abs(positions[:, 0]) < 0.16) & (normals[:, 2] > 0.15)
    add("pectoralis", pec.astype(np.float32) * _smoothstep(0.02, 0.1, np.abs(positions[:, 0]) + 0.04))
    rect = skin & (positions[:, 1] > 0.96) & (positions[:, 1] < 1.22) & (np.abs(positions[:, 0]) < 0.055) & (normals[:, 2] > 0.25)
    add("rectus", rect.astype(np.float32))
    obl = skin & (positions[:, 1] > 0.96) & (positions[:, 1] < 1.22) & (np.abs(positions[:, 0]) > 0.05) & (np.abs(positions[:, 0]) < 0.13) & (normals[:, 2] > -0.1)
    add("oblique", obl.astype(np.float32))
    add("biceps", np.maximum(
        _segment_weight(positions, joints["left_arm"], joints["left_elbow"], 0.11),
        _segment_weight(positions, joints["right_arm"], joints["right_elbow"], 0.11),
    ) * (normals[:, 2] > -0.15) * skin)
    add("triceps", np.maximum(
        _segment_weight(positions, joints["left_arm"], joints["left_elbow"], 0.11),
        _segment_weight(positions, joints["right_arm"], joints["right_elbow"], 0.11),
    ) * (normals[:, 2] < 0.1) * skin)
    add("quadriceps", np.maximum(
        _segment_weight(positions, joints["left_leg"], joints["left_knee"], 0.16),
        _segment_weight(positions, joints["right_leg"], joints["right_knee"], 0.16),
    ) * (normals[:, 2] > -0.05) * skin)
    add("gastrocnemius", np.maximum(
        _segment_weight(positions, joints["left_knee"], joints["left_foot"], 0.12),
        _segment_weight(positions, joints["right_knee"], joints["right_foot"], 0.12),
    ) * (normals[:, 2] < 0.15) * skin)

    bone = np.maximum.reduce([ch[k] for k in (*BODY_LANDMARK_CHANNELS, "zygomatic", "brow", "mandible")])
    muscle = np.maximum.reduce([ch[k] for k in (*BODY_MUSCLE_CHANNELS, "facial")])
    fat = _body_fat_weights(positions, normals, skin)
    fat = np.maximum(fat, (_group(model, "left_cheek_region") | _group(model, "right_cheek_region")).astype(np.float32) * 0.8)
    fat = np.maximum(fat, ((positions[:, 1] > 1.42) & (positions[:, 1] < 1.50) & (positions[:, 2] > 0.02) & head).astype(np.float32) * 0.7)
    ch["bone"] = bone
    ch["muscle"] = np.maximum(muscle, ch["muscle"])
    ch["fat"] = fat
    ch["landmark"] = np.maximum(ch["landmark"], bone)
    for key in ch:
        ch[key] = np.clip(ch[key], 0.0, 1.0)
        ch[key][~skin & ~head] *= 0.15
    return ch


def _set_skel(identity: np.ndarray, index: dict[str, int], names: list[str], value: float) -> None:
    for name in names:
        if name in index:
            identity[index[name]] = value


def morph_identity(model, morph: str, amount: float) -> tuple[np.ndarray, np.ndarray]:
    """Return identity and expression for a morph evaluated at `amount` in [0, 1]."""
    ident = np.zeros(model.identity_dim, dtype=np.float32)
    expr = np.zeros(model.expression_dim, dtype=np.float32)
    idx = _identity_index(model)
    # amount 0 is the slim / low extreme used as the morph basis.
    t = float(amount)
    if morph == "weight":
        ident[idx["body_000"]] = t * 2.6
        ident[idx["body_001"]] = t * 1.1
        ident[idx["body_002"]] = t * 0.6
    elif morph == "muscle":
        ident[idx["body_006"]] = t * 2.8
        ident[idx["body_022"]] = t * 2.2
        ident[idx["body_085"]] = t * 1.8
        ident[idx["body_009"]] = t * 1.2
    elif morph == "height":
        scale = (t - 0.0) * 0.16
        _set_skel(ident, idx, [n for n in idx if n.startswith("skel_spine") or n.startswith("skel_left_leg") or n.startswith("skel_right_leg") or n in {"skel_left_knee", "skel_right_knee", "skel_neck"}], scale)
    elif morph == "age":
        ident[idx["face_000"]] = t * 2.4
        ident[idx["face_003"]] = t * 1.6
        ident[idx["body_001"]] = t * 0.7
    elif morph == "gender":
        ident[idx["face_001"]] = (t - 0.5) * 3.2
        ident[idx["face_002"]] = (t - 0.5) * 2.4
        ident[idx["body_015"]] = (t - 0.5) * 1.4
    elif morph == "belly":
        ident[idx["body_000"]] = t * 1.8
        ident[idx["body_013"]] = t * 1.2
    elif morph == "chest_volume":
        signed = (t - 0.5) * 2.0
        ident[idx["body_000"]] = signed * 0.35
        ident[idx["body_006"]] = signed * 0.55
        ident[idx["body_001"]] = signed * 0.28
    elif morph == "bust_size":
        signed = (t - 0.5) * 2.0
        ident[idx["body_001"]] = signed * 0.45
        ident[idx["body_016"]] = signed * 0.4
    elif morph == "pectoral_definition":
        signed = (t - 0.5) * 2.0
        ident[idx["body_006"]] = signed * 0.7
        ident[idx["body_022"]] = signed * 0.5
    elif morph == "ribcage_width":
        signed = (t - 0.5) * 2.0
        ident[idx["body_006"]] = signed * 0.4
        ident[idx["body_009"]] = signed * 0.55
    elif morph == "waist_hip_ratio":
        signed = (t - 0.5) * 2.0
        ident[idx["body_013"]] = -signed * 0.45
    elif morph == "limb_length":
        scale = t * 0.14
        _set_skel(
            ident,
            idx,
            [
                "skel_left_leg",
                "skel_right_leg",
                "skel_left_knee",
                "skel_right_knee",
                "skel_left_arm",
                "skel_right_arm",
                "skel_left_elbow",
                "skel_right_elbow",
            ],
            scale,
        )
    elif morph == "shoulder":
        ident[idx["body_006"]] = (t - 0.5) * 0.8
    elif morph == "hip":
        ident[idx["body_015"]] = (t - 0.5) * 1.1
    elif morph == "posture_slouch":
        pass
    elif morph in FACE_CONTROL_NAMES:
        # Official residual identity modes calibrated together so simultaneous
        # signed face controls remain in the reserved PCA coefficient budget.
        for i, coefficient in enumerate(face_control_coefficients(morph, t)):
            ident[idx[f"face_{i:03d}"]] = coefficient
    return ident, expr


def apply_proportion_warp(
    positions: np.ndarray, morphs: dict[str, float], joints: dict[str, np.ndarray],
    *, head_mask: np.ndarray | None = None,
) -> np.ndarray:
    """Retain body proportions without imposing hard facial masks on GNM's head.

    Export passes the immutable official source head mask. Older standalone
    calls without that mask retain their original behavior. The historical
    non-head coordinate warps are intentionally unchanged in this face-only
    correction; they require separate body-proportion validation.
    """
    protected_head = np.zeros(len(positions), dtype=bool) if head_mask is None else np.asarray(head_mask, dtype=bool)
    if protected_head.shape != (len(positions),):
        raise ValueError("The official head mask must match the source vertex count")
    out = positions.copy()
    shoulder = (morphs.get("shoulder", 0.5) - 0.5) * 2.0
    hip = (morphs.get("hip", 0.5) - 0.5) * 2.0
    gender = (morphs.get("gender", 0.5) - 0.5) * 2.0
    age = morphs.get("age", 0.0)
    y = out[:, 1]
    x = out[:, 0]
    # Shoulder breadth
    shoulder_band = _smoothstep(1.22, 1.34, y) * (1.0 - _smoothstep(1.40, 1.48, y))
    out[:, 0] += x * shoulder * 0.10 * shoulder_band
    # Pelvis breadth
    hip_band = _smoothstep(0.82, 0.90, y) * (1.0 - _smoothstep(1.00, 1.08, y))
    out[:, 0] += x * hip * 0.09 * hip_band
    # Gender: narrower waist / wider pelvis when feminine
    waist = _smoothstep(1.00, 1.08, y) * (1.0 - _smoothstep(1.18, 1.26, y))
    out[:, 0] *= 1.0 - gender * 0.045 * waist
    out[:, 0] += x * gender * 0.035 * hip_band
    # Preserve the historical non-head path, but never classify protected
    # face, eyeball, teeth or tongue vertices by a moving world-coordinate box.
    jaw = (y > 1.46) & (y < 1.54) & (out[:, 2] > 0.02) & ~protected_head
    out[jaw, 0] *= 1.0 - gender * 0.06
    brow = (y > 1.60) & (y < 1.66) & (out[:, 2] > 0.06) & ~protected_head
    out[brow, 2] += (0.5 - morphs.get("gender", 0.5)) * 0.006
    # Keep the legacy non-head compatibility term only; the actual face uses GNM PCA.
    out[jaw, 1] -= age * 0.006
    # Torso sliders are bipolar around the classical mean and stay smooth on both sexes.
    chest = (morphs.get("chest_volume", 0.5) - 0.5) * 2.0
    bust = (morphs.get("bust_size", 0.5) - 0.5) * 2.0
    pec = (morphs.get("pectoral_definition", 0.5) - 0.5) * 2.0
    rib = (morphs.get("ribcage_width", 0.5) - 0.5) * 2.0
    whr = (morphs.get("waist_hip_ratio", 0.5) - 0.5) * 2.0
    chest_band = _smoothstep(1.12, 1.20, y) * (1.0 - _smoothstep(1.36, 1.44, y))
    out[:, 0] += x * chest * 0.048 * chest_band
    out[:, 2] += np.clip(out[:, 2] / 0.11, -1.0, 1.0) * chest * 0.026 * chest_band
    rib_band = _smoothstep(1.10, 1.18, y) * (1.0 - _smoothstep(1.32, 1.40, y)) * (np.abs(x) < 0.20)
    out[:, 0] += x * rib * 0.075 * rib_band
    front = _smoothstep(0.015, 0.09, out[:, 2])
    lobe = np.maximum(
        _gauss(out, np.array([0.058, 1.268, 0.105], np.float32), 0.058),
        _gauss(out, np.array([-0.058, 1.268, 0.105], np.float32), 0.058),
    )
    bust_w = lobe * front * chest_band
    out[:, 2] += bust * 0.034 * bust_w
    out[:, 0] += np.sign(x) * bust * 0.010 * bust_w
    out[:, 1] -= bust * 0.005 * bust_w
    pec_mask = chest_band * front * ((np.abs(x) > 0.028) & (np.abs(x) < 0.135)).astype(np.float32)
    sternum = chest_band * front * (np.abs(x) < 0.026).astype(np.float32)
    out[:, 2] += pec * 0.014 * pec_mask
    out[:, 2] -= pec * 0.010 * sternum
    shelf = (pec_mask > 0.15) & (y < 1.245)
    out[shelf, 1] += pec * 0.004
    waist = _smoothstep(0.98, 1.04, y) * (1.0 - _smoothstep(1.12, 1.20, y))
    # Higher waist-to-hip ratio widens the waist toward the hip breadth.
    out[:, 0] += x * whr * 0.070 * waist
    out[:, 2] += np.clip(out[:, 2] / 0.10, -1.0, 1.0) * whr * 0.014 * waist
    return out


def landmark_relief(positions: np.ndarray, normals: np.ndarray, anatomy: dict[str, np.ndarray], muscle: float, fat: float, age: float) -> np.ndarray:
    """Accentuate or soften bony landmarks as muscle, fat, and age change."""
    definition = np.clip(muscle * 1.15 - fat * 0.95 - age * 0.35, -0.6, 1.0)
    relief = anatomy["landmark"] * definition * 0.0045
    # Muscle bellies gain volume; fat pads inflate and cover landmarks.
    muscle_vol = anatomy["muscle"] * muscle * 0.006
    fat_vol = anatomy["fat"] * fat * 0.009
    cover = anatomy["landmark"] * fat * -0.003
    delta = (relief + muscle_vol + fat_vol + cover)[:, None] * normals
    return delta.astype(np.float32)


def build_pose_correctives(
    positions: np.ndarray, normals: np.ndarray, anatomy: dict[str, np.ndarray], model,
    *, raw_neutral: np.ndarray | None = None,
) -> dict[str, np.ndarray]:
    n = positions.shape[0]
    out = {name: np.zeros((n, 3), dtype=np.float32) for name in POSE_CORRECTIVES}
    left = positions[:, 0] > 0.02
    right = positions[:, 0] < -0.02

    def bulge(mask: np.ndarray, amount: float) -> np.ndarray:
        return (mask.astype(np.float32) * amount)[:, None] * normals

    out["flex_elbow_l"] = bulge(anatomy["biceps"] * left, 0.010) + bulge(anatomy["triceps"] * left, -0.003)
    out["flex_elbow_r"] = bulge(anatomy["biceps"] * right, 0.010) + bulge(anatomy["triceps"] * right, -0.003)
    out["flex_knee_l"] = bulge(anatomy["quadriceps"] * left, 0.009) + bulge(anatomy["gastrocnemius"] * left, 0.006)
    out["flex_knee_r"] = bulge(anatomy["quadriceps"] * right, 0.009) + bulge(anatomy["gastrocnemius"] * right, 0.006)
    out["raise_arm_l"] = bulge(anatomy["deltoid"] * left, 0.008) + bulge(anatomy["trapezius"] * left, 0.005)
    out["raise_arm_r"] = bulge(anatomy["deltoid"] * right, 0.008) + bulge(anatomy["trapezius"] * right, 0.005)
    compress = (anatomy["rectus"] + anatomy["oblique"] + anatomy["fat"] * 0.6).clip(0, 1)
    out["crouch_compress"] = (-compress * 0.012)[:, None] * normals
    # Expression correctives are measured entirely in the GNM model's
    # neutral identity space. Subtracting the warped runtime basis instead
    # would add the inverse proportion warp even at unrelated body vertices.
    eidx = _expression_index(model)
    base = _eval(model) if raw_neutral is None else raw_neutral
    smile = np.zeros(model.expression_dim, dtype=np.float32)
    smile[eidx["lower_face_region_000"]] = 2.2
    smile[eidx["lower_face_region_001"]] = 1.4
    jaw = np.zeros(model.expression_dim, dtype=np.float32)
    jaw[eidx["lower_face_region_002"]] = 2.4
    blink = np.zeros(model.expression_dim, dtype=np.float32)
    blink[eidx["left_eye_region_001"]] = 2.6
    if "right_eye_region_001" in eidx:
        blink[eidx["right_eye_region_001"]] = 2.6
    out["smile"] = _eval(model, expression=smile) - base
    out["jaw_open"] = _eval(model, expression=jaw) - base
    out["blink"] = _eval(model, expression=blink) - base
    return out


def top4_skin(weights: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    # weights: (J, V)
    j, v = weights.shape
    order = np.argsort(-weights, axis=0)[:4]
    joints = order.T.astype(np.uint16)
    gathered = np.take_along_axis(weights, order, axis=0).T
    gathered = np.maximum(gathered, 0.0)
    denom = np.maximum(gathered.sum(axis=1, keepdims=True), 1e-8)
    gathered = (gathered / denom).astype(np.float32)
    return joints, gathered


def write_bin(path: Path, arrays: dict[str, np.ndarray]) -> dict:
    blob = bytearray()
    chunks = {}
    for name, array in arrays.items():
        raw = np.ascontiguousarray(array)
        pad = (4 - (len(blob) % 4)) % 4
        blob.extend(b"\x00" * pad)
        chunks[name] = {
            "offset": len(blob),
            "bytes": raw.nbytes,
            "dtype": str(raw.dtype),
            "shape": list(raw.shape),
        }
        blob.extend(raw.tobytes())
    path.write_bytes(blob)
    return chunks


def write_glb(path: Path, positions, normals, uvs, indices, morphs: dict[str, np.ndarray], joints, weights) -> None:
    """Minimal skinned GLB with morph targets for interchange."""
    blob = bytearray()
    views = []
    accessors = []

    def add(array: np.ndarray, typ: str, component: int, target: int | None = None) -> int:
        raw = np.ascontiguousarray(array)
        pad = (4 - (len(blob) % 4)) % 4
        blob.extend(b"\x00" * pad)
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": raw.nbytes, **({"target": target} if target else {})})
        blob.extend(raw.tobytes())
        acc = {
            "bufferView": len(views) - 1,
            "componentType": component,
            "count": int(raw.shape[0]),
            "type": typ,
        }
        if typ == "VEC3" and raw.dtype == np.float32:
            acc["min"] = raw.min(axis=0).astype(float).tolist()
            acc["max"] = raw.max(axis=0).astype(float).tolist()
        accessors.append(acc)
        return len(accessors) - 1

    pos_i = add(positions.astype(np.float32), "VEC3", 5126, 34962)
    nrm_i = add(normals.astype(np.float32), "VEC3", 5126, 34962)
    uv_i = add(uvs.astype(np.float32), "VEC2", 5126, 34962)
    idx_i = add(indices.astype(np.uint32), "SCALAR", 5125, 34963)
    j_i = add(joints.astype(np.uint16), "VEC4", 5123, 34962)
    w_i = add(weights.astype(np.float32), "VEC4", 5126, 34962)
    targets = []
    target_names = []
    for name, delta in morphs.items():
        targets.append({"POSITION": add(delta.astype(np.float32), "VEC3", 5126, 34962)})
        target_names.append(name)

    gltf = {
        "asset": {"version": "2.0", "generator": "morphstage export_gnm"},
        "buffers": [{"byteLength": len(blob)}],
        "bufferViews": views,
        "accessors": accessors,
        "meshes": [
            {
                "name": "GNM_Body",
                "primitives": [
                    {
                        "attributes": {
                            "POSITION": pos_i,
                            "NORMAL": nrm_i,
                            "TEXCOORD_0": uv_i,
                            "JOINTS_0": j_i,
                            "WEIGHTS_0": w_i,
                        },
                        "indices": idx_i,
                        "targets": targets,
                    }
                ],
                "weights": [0.0] * len(targets),
                "extras": {"targetNames": target_names},
            }
        ],
        "nodes": [{"name": "GNM_Body", "mesh": 0}],
        "scenes": [{"nodes": [0]}],
        "scene": 0,
    }
    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    json_bytes += b" " * ((4 - (len(json_bytes) % 4)) % 4)
    blob_bytes = bytes(blob) + (b"\x00" * ((4 - (len(blob) % 4)) % 4))
    total = 12 + 8 + len(json_bytes) + 8 + len(blob_bytes)
    path.write_bytes(
        struct.pack("<4sII", b"glTF", 2, total)
        + struct.pack("<I4s", len(json_bytes), b"JSON")
        + json_bytes
        + struct.pack("<I4s", len(blob_bytes), b"BIN\x00")
        + blob_bytes
    )


def slouch_endpoint(points: np.ndarray) -> np.ndarray:
    """Exact existing posture_slouch mesh endpoint; blend its delta, not its angle."""
    pitched = points.copy()
    pivot_y = 1.05
    cy, sy = np.cos(0.28), np.sin(0.28)
    mask = pitched[:, 1] > pivot_y
    y = pitched[mask, 1] - pivot_y
    z = pitched[mask, 2]
    pitched[mask, 1] = pivot_y + y * cy - z * sy
    pitched[mask, 2] = y * sy + z * cy
    return pitched


def eye_bind_endpoints(model) -> np.ndarray:
    """Official left/right ocular pivot deltas in the exact runtime morph order."""
    names = list(map(str, model.joint_names))
    eyes = [names.index(name) for name in ("left_eye", "right_eye")]
    neutral = model.joint_positions_bind_pose(np.zeros(model.identity_dim, np.float32))
    if not np.array_equal(neutral, model.template_joint_positions):
        raise ValueError("Official neutral bind differs from the exported rig")
    neutral = np.asarray(neutral[eyes], dtype=np.float32)
    deltas = []
    for name in MORPH_NAMES:
        identity, _ = morph_identity(model, name, 1.0)
        endpoint = np.asarray(model.joint_positions_bind_pose(identity)[eyes], dtype=np.float32)
        if name == "posture_slouch":
            endpoint = slouch_endpoint(endpoint)
        deltas.append(endpoint - neutral)
    return np.stack(deltas)


def export(
    out_dir: Path, weights: Path = DEFAULT_WEIGHTS, *, license_file: Path | None = None,
    eye_pivots: bool = False, research_distal_arm_warp: bool = False,
) -> None:
    # The opt-in is isolated, never enabled by the production CLI/default.
    if type(research_distal_arm_warp) is not bool:
        raise ValueError("explicit distal arm warp research boolean required")
    # Verify an explicitly supplied license before model evaluation or writes.
    license_bytes = select_export_license(license_file)
    model = _load_gnm(weights)
    out_dir.mkdir(parents=True, exist_ok=True)
    triangles = np.asarray(model.triangles, dtype=np.uint32).reshape(-1)
    uvs = np.asarray(model.vertex_uvs, dtype=np.float32)
    joints_w = np.asarray(model.skinning_weights, dtype=np.float32)
    skin_joints, skin_weights = top4_skin(joints_w)

    zero = {name: 0.0 for name in MORPH_NAMES}
    for name in TORSO_BIPOLAR:
        zero[name] = 0.5
    base_ident, base_expr = morph_identity(model, "weight", 0.0)
    # Basis mesh: unidirectional morphs at 0, torso sliders at the classical mean.
    raw_neutral = _eval(model, identity=np.zeros(model.identity_dim, np.float32), expression=base_expr)
    joint_map = {str(n): np.asarray(model.template_joint_positions[i], dtype=np.float32) for i, n in enumerate(model.joint_names)}
    official_head = _group(model, "head")
    basis = apply_proportion_warp(raw_neutral, zero, joint_map, head_mask=official_head)
    distal_scope = None
    if research_distal_arm_warp:
        if __package__:
            from .distal_arm_warp_scope import (official_geodesic_distal_warp_scope,
                blend_legacy_warp,retain_legacy_endpoint_offset)
        else:
            from distal_arm_warp_scope import (official_geodesic_distal_warp_scope,
                blend_legacy_warp,retain_legacy_endpoint_offset)
        distal_scope,_geodesic_evidence=official_geodesic_distal_warp_scope(model)
        scoped_basis=blend_legacy_warp(raw_neutral,basis,distal_scope)
    normals = _compute_normals(basis, triangles)
    anatomy = classify_anatomy(model, basis, normals)
    body_relief = body_relief_channels(basis, normals, _group(model, "skin"), anatomy)

    morph_deltas = {}
    for name in MORPH_NAMES:
        ident, expr = morph_identity(model, name, 1.0)
        posed = _eval(model, identity=ident, expression=expr)
        if distal_scope is not None:
            original_raw_endpoint=posed
        state = dict(zero)
        state[name] = 1.0
        posed = apply_proportion_warp(posed, state, joint_map, head_mask=official_head)
        if distal_scope is not None:
            legacy_warped_endpoint=posed
            scoped_warped_endpoint=blend_legacy_warp(original_raw_endpoint,posed,distal_scope)
        if name == "muscle":
            posed = posed + landmark_relief(posed, _compute_normals(posed, triangles), body_relief, 1.0, 0.0, 0.0)
        if name == "weight":
            posed = posed + landmark_relief(posed, _compute_normals(posed, triangles), body_relief, 0.0, 1.0, 0.0)
        if name == "age":
            posed = posed + landmark_relief(posed, _compute_normals(posed, triangles), body_relief, 0.15, 0.45, 1.0)
        if name == "posture_slouch":
            # Geometric thoracic flexion so the slider remains visible even before pose.
            posed = slouch_endpoint(posed)
        morph_deltas[name] = (posed - basis).astype(np.float32)
        if distal_scope is not None:
            support=distal_scope>0.
            if name=="posture_slouch":
                # Same existing slouch operation, independently applied to
                # scoped source warp; non-target rows remain the old result.
                scoped_endpoint=slouch_endpoint(scoped_warped_endpoint)
            else:
                # Preserve original downstream authored relief displacement.
                scoped_endpoint=retain_legacy_endpoint_offset(
                    posed,legacy_warped_endpoint,scoped_warped_endpoint,distal_scope)
            morph_deltas[name][support]=(scoped_endpoint[support]-scoped_basis[support]).astype(np.float32)
        mag = float(np.linalg.norm(morph_deltas[name], axis=1).sum())
        print(f"morph {name}: magnitude {mag:.3f}")
        if mag < 0.05:
            raise SystemExit(f"Morph {name} is too weak; refusing to export a dead control")

    correctives = build_pose_correctives(basis, normals, anatomy, model, raw_neutral=raw_neutral)
    # Only the authored knee bulge is localized. Full official control
    # weights determine where it can act; other source/mesh arrays stay.
    correctives = localize_authored_knees(
        basis, model.template_joint_positions, joints_w, model.joint_names,
        correctives, trained_pose_correctives=model.pose_correctives_regressor is not None,
    )

    if distal_scope is not None:
        # Deliberately isolate this shape-only research change after the
        # original anatomy/corrective build. No other array is rebuilt.
        basis=scoped_basis
        support=distal_scope>0.
        new_normals=_compute_normals(basis,triangles)
        normals=normals.copy()
        normals[support]=new_normals[support]
    arrays = {
        "positions": basis.astype(np.float32),
        "normals": normals.astype(np.float32),
        "uvs": uvs.astype(np.float32),
        "indices": triangles.astype(np.uint32),
        "skinIndex": skin_joints.astype(np.uint16),
        "skinWeight": skin_weights.astype(np.float32),
        "jointBind": np.asarray(model.template_joint_positions, dtype=np.float32),
        "jointParent": np.asarray(model.joint_parent_indices, dtype=np.int16),
        "boneOrient": np.asarray(model.bone_aligned_template_joint_orientations, dtype=np.float32),
    }
    for name, delta in morph_deltas.items():
        arrays[f"morph_{name}"] = delta
    for name, delta in correctives.items():
        arrays[f"corr_{name}"] = delta.astype(np.float32)
    for name, values in anatomy.items():
        arrays[f"anat_{name}"] = values.astype(np.float32)

    # Component masks for materials
    arrays["mask_skin"] = _group(model, "skin").astype(np.uint8)
    arrays["mask_eye"] = (_group(model, "eye_interiors")).astype(np.uint8)
    arrays["mask_cornea"] = (_group(model, "eye_exteriors")).astype(np.uint8)
    arrays["mask_teeth"] = (_group(model, "teeth") | _group(model, "gums")).astype(np.uint8)
    arrays["mask_tongue"] = _group(model, "tongue").astype(np.uint8)
    arrays["mask_iris"] = _group(model, "irises").astype(np.uint8)
    arrays["mask_head"] = official_head.astype(np.uint8)
    # Optional extension at the end preserves every prior chunk offset.
    # The official pupil group is a strict subset of the official iris.
    arrays["mask_pupil"] = _group(model, "pupils").astype(np.uint8)

    if eye_pivots:
        arrays["eyeBindDeltas"] = eye_bind_endpoints(model)
    chunks = write_bin(out_dir / "body.bin", arrays)
    triangles_by_part = {}
    tris = triangles.reshape(-1, 3)
    masks = {
        "skin": arrays["mask_skin"].astype(bool),
        "eye": arrays["mask_eye"].astype(bool),
        "cornea": arrays["mask_cornea"].astype(bool),
        "teeth": arrays["mask_teeth"].astype(bool),
        "tongue": arrays["mask_tongue"].astype(bool),
    }
    for part, mask in masks.items():
        sel = mask[tris].all(axis=1)
        triangles_by_part[part] = tris[sel].reshape(-1).astype(np.uint32)
        print(f"part {part}: {int(sel.sum())} tris")

    part_arrays = {f"idx_{k}": v for k, v in triangles_by_part.items()}
    part_chunks = write_bin(out_dir / "parts.bin", part_arrays)

    manifest = {
        "schema": "morphstage.gnm.v1",
        "source": "google/GNM Body v4",
        "sourceWeightsSha256": BODY_V4_SHA256,
        "license": "Apache-2.0",
        **license_metadata(license_bytes),
        "derivedBy": "morphstage: exported GNM geometry, morphs, anatomy and rig metadata",
        "vertexCount": int(basis.shape[0]),
        "triangleCount": int(triangles.size // 3),
        "jointCount": int(model.num_joints),
        "jointNames": [str(n) for n in model.joint_names],
        "morphs": MORPH_NAMES,
        "correctives": POSE_CORRECTIVES,
        "anatomy": ANATOMY_CHANNELS,
        "chunks": chunks,
        "parts": part_chunks,
        "height_m": float(basis[:, 1].max() - basis[:, 1].min()),
        "up": "Y",
        "forward": "+Z",
    }
    (out_dir / "body.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    write_glb(
        out_dir / "gnm_body.glb",
        basis,
        normals,
        uvs,
        triangles,
        {**morph_deltas, **correctives},
        skin_joints,
        skin_weights,
    )

    # Rig / ROM used by the motion system
    rom = {
        "hips": {"flex": [-25, 80], "yaw": [-40, 40], "roll": [-25, 25]},
        "spine_1": {"flex": [-15, 25], "yaw": [-20, 20], "roll": [-12, 12]},
        "spine_2": {"flex": [-15, 30], "yaw": [-25, 25], "roll": [-15, 15]},
        "spine_3": {"flex": [-12, 22], "yaw": [-20, 20], "roll": [-12, 12]},
        "neck": {"flex": [-40, 45], "yaw": [-60, 60], "roll": [-30, 30]},
        "head": {"flex": [-30, 35], "yaw": [-70, 70], "roll": [-25, 25]},
        "left_shoulder": {"flex": [-20, 25], "yaw": [-20, 25], "roll": [-15, 30]},
        "right_shoulder": {"flex": [-20, 25], "yaw": [-25, 20], "roll": [-30, 15]},
        "left_arm": {"flex": [-50, 170], "yaw": [-90, 60], "roll": [-80, 90]},
        "right_arm": {"flex": [-50, 170], "yaw": [-60, 90], "roll": [-90, 80]},
        "left_elbow": {"flex": [0, 150], "yaw": [-5, 5], "roll": [-80, 80]},
        "right_elbow": {"flex": [0, 150], "yaw": [-5, 5], "roll": [-80, 80]},
        "left_leg": {"flex": [-20, 120], "yaw": [-35, 40], "roll": [-30, 40]},
        "right_leg": {"flex": [-20, 120], "yaw": [-40, 35], "roll": [-40, 30]},
        "left_knee": {"flex": [0, 150], "yaw": [-5, 5], "roll": [-8, 8]},
        "right_knee": {"flex": [0, 150], "yaw": [-5, 5], "roll": [-8, 8]},
        "left_foot": {"flex": [-40, 30], "yaw": [-20, 20], "roll": [-15, 15]},
        "right_foot": {"flex": [-40, 30], "yaw": [-20, 20], "roll": [-15, 15]},
    }
    rig = {
        "jointNames": manifest["jointNames"],
        "parents": [int(x) for x in np.asarray(model.joint_parent_indices)],
        "rom": rom,
        "scapulohumeral": {"onset_deg": 30, "ratio": 0.33},
        "support": {
            "stand": ["left_foot", "right_foot", "left_toe_base", "right_toe_base"],
            "kneel": ["left_knee", "right_knee", "left_foot", "right_foot"],
            "sit": ["hips", "left_foot", "right_foot"],
        },
    }
    (out_dir / "rig.json").write_text(json.dumps(rig, indent=2) + "\n", encoding="utf-8")
    (out_dir / LICENSE_NAME).write_bytes(license_bytes)
    if license_file is None:
        print("Warning: only a GNM attribution reminder is included; not a distribution-ready license.")
    print(f"Wrote GNM assets to {out_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Export GNM Body assets for morphstage")
    parser.add_argument("--out", default=str(OUT_DIR))
    parser.add_argument("--weights", default=str(DEFAULT_WEIGHTS), type=Path,
                        help="Local official Body 4.0 NPZ; SHA-256 checked, no automatic download")
    parser.add_argument("--license-file", type=Path, default=None,
                        help="Exact LICENSE from the pinned official GNM source checkout")
    ocular = parser.add_mutually_exclusive_group()
    ocular.add_argument("--eye-pivots", dest="eye_pivots", action="store_true",
                        help="Generate the verified per-actor ocular bind extension (default)")
    ocular.add_argument("--legacy-eye-pivots", dest="eye_pivots", action="store_false",
                        help="Generate the legacy v1 pack without the optional ocular extension")
    parser.set_defaults(eye_pivots=True)
    args = parser.parse_args()
    out = Path(args.out)
    export(out, args.weights, license_file=args.license_file, eye_pivots=args.eye_pivots)
    ocular_spec = json.loads((out / "body.json").read_text(encoding="utf-8"))["chunks"].get("eyeBindDeltas")
    if args.eye_pivots:
        if (ocular_spec is None or ocular_spec["shape"] != [len(MORPH_NAMES), 2, 3]
                or ocular_spec["bytes"] != len(MORPH_NAMES) * 24):
            raise ValueError("Export omitted the requested ocular extension")
        print("GNM ocular bind extension:", ocular_spec["shape"], ocular_spec["bytes"], "bytes")
    elif ocular_spec is not None:
        raise ValueError("Legacy exporter generated an unexpected ocular extension")
    STUDIO_DIR.mkdir(parents=True, exist_ok=True)
    for name in ("body.bin", "body.json", "parts.bin", "rig.json", "gnm_body.glb", LICENSE_NAME):
        shutil.copy2(out / name, STUDIO_DIR / name)
    print(f"Copied studio assets to {STUDIO_DIR}")


if __name__ == "__main__":
    main()
