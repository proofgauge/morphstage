"""Candidate post-collision relief for an arm-supported business shell.

The pre-collision posed edge lengths are the reference, never the bind or
diagnostic track. The old projected mesh is the safety baseline/fallback.
This is bounded, stateless fitting, not a temporal cloth simulation.
"""
from __future__ import annotations

import math
import numpy as np

_PASSES = 10
_STEP = 0.002
_LIMIT = 0.020
_BAND = 0.03
_EPS = 1e-5
_MOVED = 1e-7


def _smooth(value):
    t = np.clip(value, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def raised_upper_arm_mobility(skin_index, skin_weight, joints, names):
    """Only shoulder/upper-arm-dominant vertices of physically elevated arms."""
    mobility = np.zeros(len(skin_index), dtype=np.float64)
    if joints is None or names is None or not all(name in names for name in ("neck", "hips")):
        return mobility
    torso = np.asarray(joints[names.index("neck")] - joints[names.index("hips")], dtype=np.float64)
    length = float(np.linalg.norm(torso))
    if not math.isfinite(length) or length < 1e-8:
        return mobility
    up = torso / length
    for side in ("left", "right"):
        shoulder, arm, elbow = (f"{side}_{part}" for part in ("shoulder", "arm", "elbow"))
        if not all(name in names for name in (shoulder, arm, elbow)):
            continue
        span = np.asarray(joints[names.index(elbow)] - joints[names.index(arm)], dtype=np.float64)
        length = float(np.linalg.norm(span))
        if not math.isfinite(length) or length < 1e-8:
            continue
        elevation = math.degrees(math.acos(float(np.clip(-np.dot(up, span / length), -1, 1))))
        raised = _smooth((elevation - 90.0) / 30.0)
        if raised <= 0:
            continue
        # Keep the torso and forearm/cuff anchored. No clip-name special case.
        weight = np.sum(np.where(np.isin(skin_index, [names.index(shoulder), names.index(arm)]), skin_weight, 0), axis=1)
        mobility = np.maximum(mobility, raised * _smooth((weight - 0.5) / 0.5))
    return mobility


def _cap(vectors, limit):
    lengths = np.linalg.norm(vectors, axis=1)
    return vectors * np.minimum(1, limit / np.maximum(lengths, 1e-12))[:, None]


def _edges(triangles):
    pairs = np.concatenate([triangles[:, [0, 1]], triangles[:, [1, 2]], triangles[:, [2, 0]]], axis=0)
    pairs = np.unique(np.sort(pairs, axis=1), axis=0)
    return pairs[pairs[:, 0] != pairs[:, 1]]


def relax_sleeve_strain(reference, baseline, indices, mobility, vertex_ok, sample_ok):
    """Propose an edge-aware local relaxation, accepting only guarded changes.

    Callbacks check source/inner-shell clearance at vertices and the existing
    nearest-body signed distance rule at both vertices and triangle samples.
    If no guarded improvement exists, return the unmodified old projection.
    """
    old = np.asarray(baseline, dtype=np.float64)
    ref = np.asarray(reference, dtype=np.float64)
    weights = np.asarray(mobility, dtype=np.float64)
    tris = np.asarray(indices, dtype=np.int64).reshape(-1, 3)
    if not len(tris) or not np.any(weights > 0) or not np.isfinite(old).all() or not np.isfinite(ref).all():
        return baseline
    edges = _edges(tris)
    edges = edges[np.any(weights[edges] > 0, axis=1)]
    a, b = edges[:, 0], edges[:, 1]
    target = np.linalg.norm(ref[b] - ref[a], axis=1)
    prior = np.linalg.norm(old[b] - old[a], axis=1)
    low, high = target * (1 - _BAND), target * (1 + _BAND)
    # Never create a worse compressed or stretched edge than the old solver.
    safe_low, safe_high = np.minimum(prior, low), np.maximum(prior, high)
    denom = np.maximum(weights[a] + weights[b], 1e-12)
    current = old.copy()
    for _ in range(_PASSES):
        vector = current[b] - current[a]
        length = np.linalg.norm(vector, axis=1)
        error = length - np.clip(length, low, high)
        spring = vector * (0.6 * error / np.maximum(length, 1e-12))[:, None]
        push = np.zeros_like(current)
        count = np.zeros(len(old), dtype=np.float64)
        active = (np.abs(error) > 1e-8) & (target > 1e-8) & (length > 1e-8)
        if np.any(active):
            ia, ib = a[active], b[active]
            correction = spring[active]
            np.add.at(push, ia, correction * (weights[ia] / denom[active])[:, None])
            np.add.at(push, ib, -correction * (weights[ib] / denom[active])[:, None])
            np.add.at(count, ia, 1)
            np.add.at(count, ib, 1)
        # The small tether removes isolated collision bulges even without a
        # stretched neighboring edge. It never changes the posed reference.
        push /= np.maximum(count, 1)[:, None]
        push += (ref - current) * (0.12 * weights)[:, None]
        current += _cap(push, _STEP)
        current = old + _cap(current - old, _LIMIT)

    def objective(points):
        length = np.linalg.norm(points[b] - points[a], axis=1)
        error = length - np.clip(length, low, high)
        tether = (points - ref) * (weights > 0)[:, None]
        return float(np.dot(error, error) + 0.1 * np.sum(tether * tether))

    baseline_energy = objective(old)
    # Backtracking and a monotone frozen-vertex set: revert each rejected
    # vertex/triangle rather than transplanting clearances from its neighbors.
    # Every returned mesh has passed the checks *after* all reverts.
    for scale in (1.0, 0.5, 0.25, 0.125):
        out = np.asarray(old + scale * (current - old), dtype=np.float32).astype(np.float64)
        for i in np.flatnonzero(np.linalg.norm(out - old, axis=1) > _MOVED):
            if not vertex_ok(int(i), old[i], out[i]):
                out[i] = old[i]
        for _ in range(8):
            moved = np.linalg.norm(out - old, axis=1) > _MOVED
            if not moved.any():
                break
            length = np.linalg.norm(out[b] - out[a], axis=1)
            bad = (length < safe_low - _EPS) | (length > safe_high + _EPS)
            rejected = np.unique(edges[bad].reshape(-1))
            rejected = rejected[moved[rejected]]
            if len(rejected):
                out[rejected] = old[rejected]
                continue
            rejected = set()
            for tri in tris[np.any(moved[tris], axis=1)]:
                before, after = old[tri], out[tri]
                old_cross = np.cross(before[1] - before[0], before[2] - before[0])
                new_cross = np.cross(after[1] - after[0], after[2] - after[0])
                old_area = float(np.linalg.norm(old_cross))
                if old_area > 1e-10 and (np.dot(old_cross, new_cross) <= 0 or np.linalg.norm(new_cross) < old_area * 0.5):
                    rejected.update(map(int, tri))
                    continue
                samples = ((before.mean(axis=0), after.mean(axis=0)), *(
                    ((before[i] + before[j]) * 0.5, (after[i] + after[j]) * 0.5) for i, j in ((0, 1), (1, 2), (2, 0))
                ))
                if any(np.linalg.norm(new - old_sample) > _MOVED and not sample_ok(old_sample, new) for old_sample, new in samples):
                    rejected.update(map(int, tri))
            if rejected:
                frozen = np.asarray(sorted(rejected), dtype=np.int64)
                out[frozen] = old[frozen]
                continue
            if objective(out) < baseline_energy - 1e-12:
                return np.asarray(out, dtype=np.float32)
            break
    return baseline
