"""Neutral source patterns for the sport tee and shorts.

The old absolute posed-rest Y cuts could turn lowered hands into gloves and
cut off shoulders on taller morphs. These anatomical source families and
bind-local length rules define a pattern, not clinical anatomy or sewn cloth.
"""
from __future__ import annotations

import numpy as np

from .business_sleeve import DOMINANCE, _arm_progress


def sport_neck_cut_mask(asset: dict) -> np.ndarray:
    """The neutral neck/head exclusion, shared by cutting and fitting."""
    names = asset["manifest"]["jointNames"]
    ids = [names.index(name) for name in ("neck", "head", "left_eye", "right_eye")]
    weights = np.asarray(asset["skin_weight"], dtype=np.float64)
    neck = np.sum(np.where(np.isin(asset["skin_index"], ids), weights, 0.0), axis=1)
    return np.asarray(asset["masks"]["head"], dtype=bool) | (neck >= DOMINANCE)


def sport_pattern_faces(asset: dict, sleeve_length: float) -> tuple[np.ndarray, np.ndarray]:
    """Return face masks for the sport top/bottom on the fixed neutral mesh."""
    names = asset["manifest"]["jointNames"]
    points = np.asarray(asset["positions"], dtype=np.float64)
    joints = np.asarray(asset["joint_bind"], dtype=np.float64)
    tris = np.asarray(asset["indices"], dtype=np.int32).reshape(-1, 3)
    skin_index = asset["skin_index"]
    weights = np.asarray(asset["skin_weight"], dtype=np.float64)
    skin = np.asarray(asset["masks"]["skin"], dtype=bool)
    head = np.asarray(asset["masks"]["head"], dtype=bool)

    def weight_of(group: set[str]) -> np.ndarray:
        return np.sum(np.where(np.isin(skin_index, [names.index(name) for name in group]), weights, 0.0), axis=1)

    sleeve = float(np.clip(sleeve_length, 0.0, 1.0))
    top_allowed = skin & ~sport_neck_cut_mask(asset)
    sleeve_faces = np.zeros(len(tris), dtype=bool)
    upper_group: set[str] = set()
    for side in ("left", "right"):
        hand = {name for name in names if name == f"{side}_hand" or name.startswith(f"{side}_hand_")}
        distal = hand | {f"{side}_arm", f"{side}_elbow"}
        upper = distal | {f"{side}_shoulder"}
        upper_group.update(upper)
        chain = joints[[names.index(f"{side}_{part}") for part in ("arm", "elbow", "hand")]]
        progress = _arm_progress(points, chain)
        top_allowed &= (weight_of(hand) < DOMINANCE) & ~(
            (weight_of(distal) >= DOMINANCE) & (progress > sleeve + 1e-8)
        )
        sleeve_faces |= weight_of(upper)[tris].mean(axis=1) >= DOMINANCE

    center_y = points[tris, 1].mean(axis=1)
    hip_y = joints[names.index("hips"), 1]
    waist_span = joints[names.index("spine_1"), 1] - hip_y
    if waist_span <= 1e-8:
        raise ValueError("Sport pattern requires a nondegenerate upright hips/spine bind span")
    # Overlap the tee and shorts at the waist, on the same neutral topology.
    # These style fractions maintain the actual athletic preset's old overlap
    # without an absolute world-height cut or a pose-dependent topology.
    tee_hem = hip_y + 0.45 * waist_span
    shorts_waist = hip_y + 0.82 * waist_span
    torso = weight_of({"hips", "spine_1", "spine_2", "spine_3", "left_shoulder", "right_shoulder"})
    torso_faces = (torso[tris].mean(axis=1) >= DOMINANCE) & (center_y > tee_hem)
    top = (torso_faces | sleeve_faces) & top_allowed[tris].all(axis=1)

    bottom_allowed = skin & ~head & (weight_of(upper_group) < DOMINANCE)
    for side in ("left", "right"):
        thigh = joints[[names.index(f"{side}_{part}") for part in ("leg", "knee")]]
        span = thigh[1] - thigh[0]
        length_sq = float(np.dot(span, span))
        if length_sq < 1e-16:
            raise ValueError("Sport shorts require nondegenerate thigh bind joints")
        progress = ((points - thigh[0]) @ span) / length_sq
        lower = weight_of({f"{side}_{part}" for part in ("leg", "knee", "foot", "toe_base")})
        # Short sports trousers end above the knee, not at a fixed global Y;
        # exclude every distal leg corner, just as for the shirt cuffs.
        bottom_allowed &= ~((lower >= DOMINANCE) & (progress > 0.8 + 1e-8))
    lower_torso = weight_of({"hips", "spine_1", "left_leg", "right_leg", "left_knee", "right_knee"})
    bottom = (
        (center_y < shorts_waist)
        & (lower_torso[tris].mean(axis=1) >= DOMINANCE)
        & bottom_allowed[tris].all(axis=1)
    )
    return top, bottom
