"""Stable, business-only sleeve source selection on the native bind topology."""
from __future__ import annotations

import numpy as np

# Skin-weight dominance is an explicit pattern classification, not a
# clinical anatomical boundary. A shell may never cover a dominant hand.
DOMINANCE = 0.5


def _arm_progress(points: np.ndarray, joints: np.ndarray) -> np.ndarray:
    spans = np.diff(joints, axis=0)
    lengths = np.linalg.norm(spans, axis=1)
    if np.any(lengths < 1e-8):
        raise ValueError("Business sleeve requires nondegenerate arm and forearm bind joints")
    progress, distances = [], []
    for segment in range(2):
        axis = spans[segment] / lengths[segment]
        along = (points - joints[segment]) @ axis
        nearest = joints[segment] + np.clip(along, 0.0, lengths[segment])[:, None] * axis
        distances.append(np.sum((points - nearest) ** 2, axis=1))
        # Do not clamp progress: a point beyond the wrist is distal to the cuff.
        progress.append((along + (lengths[0] if segment else 0.0)) / lengths.sum())
    return np.where(distances[0] <= distances[1], progress[0], progress[1])


def business_top_faces(asset: dict, sleeve_length: float) -> np.ndarray:
    """A fixed source pattern: body morphs/correctives change cloth shape, not which triangles exist."""
    names = asset["manifest"]["jointNames"]
    points = np.asarray(asset["positions"], dtype=np.float64)
    joints = np.asarray(asset["joint_bind"], dtype=np.float64)
    tris = np.asarray(asset["indices"], dtype=np.int32).reshape(-1, 3)
    skin_index = asset["skin_index"]
    weights = np.asarray(asset["skin_weight"], dtype=np.float64)
    sleeve = float(np.clip(sleeve_length, 0.0, 1.0))
    allowed = np.asarray(asset["masks"]["skin"], dtype=bool).copy()
    sleeve_faces = np.zeros(len(tris), dtype=bool)

    def weight_of(group: set[str]) -> np.ndarray:
        return np.sum(np.where(np.isin(skin_index, [names.index(name) for name in group]), weights, 0.0), axis=1)

    for side in ("left", "right"):
        hand = {name for name in names if name == f"{side}_hand" or name.startswith(f"{side}_hand_")}
        distal = hand | {f"{side}_arm", f"{side}_elbow"}
        sleeve_group = distal | {f"{side}_shoulder"}
        hand_w = weight_of(hand)
        distal_w = weight_of(distal)
        sleeve_w = weight_of(sleeve_group)
        chain = joints[[names.index(f"{side}_{part}") for part in ("arm", "elbow", "hand")]]
        progress = _arm_progress(points, chain)
        # Enforce per-vertex exclusions, rather than testing a face centroid
        # and accidentally retaining a hand corner on a mixed triangle.
        allowed &= (hand_w < DOMINANCE) & ~((distal_w >= DOMINANCE) & (progress > sleeve + 1e-8))
        sleeve_faces |= sleeve_w[tris].mean(axis=1) >= DOMINANCE

    center = points[tris].mean(axis=1)
    x, y, z = center.T
    torso = (
        (y > 1.02) & (y < 1.488) & (np.abs(x) < 0.27)
        & ~((y > 1.455) & (np.abs(x) < 0.072) & (z > -0.01))
    )
    return (torso | sleeve_faces) & allowed[tris].all(axis=1)
