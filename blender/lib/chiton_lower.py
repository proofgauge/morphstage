"""Experimental continuous lower chiton, using the actual morphed skin envelope."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

SPEC = json.loads((Path(__file__).resolve().parents[2] / "schema" / "chiton-lower-experiment.json").read_text(encoding="utf-8"))
LOWER_JOINTS = (
    "hips", "spine_1", "spine_2",
    "left_leg", "left_knee", "left_foot", "left_toe_base",
    "right_leg", "right_knee", "right_foot", "right_toe_base",
)


def _smooth01(value: float) -> float:
    u = min(1.0, max(0.0, value))
    return u * u * (3.0 - 2.0 * u)


def build_chiton_lower(asset: dict, positions: np.ndarray, hem_y: float, drape: float, offset: float, *, bind_joints: np.ndarray | None = None):
    """An open-top, open-hem single cloth surface with hips/spine support.

    No per-leg shell, no copied body triangles, no body replacement. The
    directional loft measures morphed skin in each band and retains a common
    hip/knee fullness, instead of shrinking inward around each separate leg.
    """
    names = asset["manifest"]["jointNames"]
    hips, spine = names.index("hips"), names.index("spine_1")
    neutral_hip = np.asarray(asset["joint_bind"][hips], dtype=np.float64)
    hip = neutral_hip if bind_joints is None else np.asarray(bind_joints[hips], dtype=np.float64)
    bind = np.asarray(asset["positions"], dtype=np.float64)
    morphed = np.asarray(positions, dtype=np.float64)
    if morphed.shape != bind.shape:
        raise ValueError("Chiton profile needs corresponding bind and morphed vertices")
    ids = [names.index(name) for name in LOWER_JOINTS if name in names]
    lower_weight = (np.asarray(asset["skin_weight"], dtype=np.float64) * np.isin(asset["skin_index"], ids)).sum(axis=1)
    eligible = np.asarray(asset["masks"]["skin"], dtype=bool) & (lower_weight >= SPEC["lower_weight_min"])
    if not np.any(eligible):
        raise ValueError("Chiton profile has no lower-body skin samples")
    points = morphed[eligible]
    bind_y = bind[eligible, 1]
    center = hip[[0, 2]]
    relatives = points[:, [0, 2]] - center

    segments, stacks = SPEC["segments"], SPEC["stacks"]
    top_y = float(hip[1]) + SPEC["top_overlap_m"]
    hem_y = float(hem_y)
    if not top_y > hem_y:
        raise ValueError("Chiton hem must be below its waist attachment")
    spacing = (top_y - hem_y) / stacks
    band = max(SPEC["minimum_band_m"], spacing * SPEC["spacing_band_factor"])
    angles = np.arange(segments, dtype=np.float64) * (2.0 * math.pi / segments)
    normals = np.stack([np.cos(angles), np.sin(angles)], axis=1)
    projections = relatives @ normals.T

    def support_at(y):
        delta = np.abs(points[:, 1] - y)
        selected = delta <= band
        if not np.any(selected):
            # A sparse/shifted slice uses the nearest actual eligible skin
            # band rather than inventing a profile or substituting a mesh.
            selected = delta <= float(delta.min()) + band
        return projections[selected].max(axis=0)

    hip_mask = np.abs(bind_y - neutral_hip[1]) <= SPEC["hip_bind_halfspan_m"]
    knee_y = [float(asset["joint_bind"][names.index(name), 1]) for name in ("left_knee", "right_knee")]
    knee_mask = np.minimum(np.abs(bind_y - knee_y[0]), np.abs(bind_y - knee_y[1])) <= SPEC["knee_bind_halfspan_m"]
    if not np.any(hip_mask) or not np.any(knee_mask):
        raise ValueError("Chiton profile needs genuine hip and knee section samples")
    waist = support_at(top_y)
    fullness = np.maximum(projections[hip_mask].max(axis=0), projections[knee_mask].max(axis=0))

    vertices = []
    skin_i = []
    skin_w = []
    step = 2.0 * math.pi / segments
    determinant = math.sin(step)
    for row in range(stacks + 1):
        v = row / stacks
        y = top_y + (hem_y - top_y) * v
        gather = _smooth01(v / SPEC["gather_end"])
        envelope = np.maximum(support_at(y), (1.0 - gather) * waist + gather * fullness)
        envelope += offset + SPEC["overlap_ease_m"] + SPEC["hem_extra_ease_m"] * v
        spine_share = SPEC["top_spine_share"] * (1.0 - gather)
        amplitude = drape * (SPEC["waist_fold_m"] + (SPEC["hem_fold_m"] - SPEC["waist_fold_m"]) * v)
        for j in range(segments):
            nxt = (j + 1) % segments
            # Adjacent outward support lines produce a common cloth boundary,
            # including both legs. Then add nonnegative free fabric folds.
            h, hn = float(envelope[j]), float(envelope[nxt])
            nx, nz = normals[j]
            mx, mz = normals[nxt]
            x = (h * mz - hn * nz) / determinant
            z = (nx * hn - mx * h) / determinant
            theta = (j + 0.5) * step
            fold = amplitude * (0.5 + 0.5 * math.cos(SPEC["pleat_count"] * theta + 0.4 * math.sin(3 * theta) + 0.35 * v)) ** 2
            drop = drape * SPEC["hem_drop_m"] * v ** 4 * (0.5 + 0.5 * math.sin(5 * theta + 0.3))
            vertices.append([center[0] + x + fold * math.cos(theta), max(0.02, y - drop), center[1] + z + fold * math.sin(theta)])
            skin_i.append([hips, spine, 0, 0])
            skin_w.append([1.0 - spine_share, spine_share, 0.0, 0.0])
    faces = []
    for row in range(stacks):
        for j in range(segments):
            a = row * segments + j
            b = row * segments + (j + 1) % segments
            c = (row + 1) * segments + j
            d = (row + 1) * segments + (j + 1) % segments
            faces.extend([a, b, c, b, d, c])
    return (
        np.asarray(vertices, dtype=np.float32), np.asarray(faces, dtype=np.uint32),
        np.asarray(skin_i, dtype=np.uint16), np.asarray(skin_w, dtype=np.float32),
    )
