"""Strict crossing diagnostic copied from the independently checked optional
shape-fit preflight (415e164), scoped to offline checks. Not a solver."""
import math
from collections import defaultdict
import numpy as np
CELL_M=.04
MAX_CELLS=4096
def _segment_hits(start, end, triangles):
    """Strict segment-to-interior crossing, in metres; vectorized both ways."""
    first, second = triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]
    direction = end - start
    cross = np.cross(direction, second)
    det = np.einsum("ij,ij->i", first, cross)
    ok = np.abs(det) > 1e-12
    inv = np.divide(1., det, out=np.zeros_like(det), where=ok)
    offset = start - triangles[:, 0]
    u = np.einsum("ij,ij->i", offset, cross) * inv
    q = np.cross(offset, first)
    v = np.einsum("ij,ij->i", q, np.broadcast_to(direction, q.shape)) * inv
    t = np.einsum("ij,ij->i", second, q) * inv
    eps = 1e-6
    return ok & (u > eps) & (v > eps) & (u+v < 1-eps) & (t > eps) & (t < 1-eps)


def _cells(lower, upper):
    # Python ints avoid int64 overflow from unusually translated input.
    lo = tuple(math.floor(float(x) / CELL_M) for x in lower)
    hi = tuple(math.floor(float(x) / CELL_M) for x in upper)
    if math.prod(b-a+1 for a, b in zip(lo, hi)) > MAX_CELLS:
        return None
    return ((x, y, z) for x in range(lo[0], hi[0]+1)
            for y in range(lo[1], hi[1]+1) for z in range(lo[2], hi[2]+1))


def strict_crossing_pairs(body, triangles, first_mask, second_mask):
    """Canonical unique face-id pairs, excluding shared vertices and coplanar contact.

    Every overlapping closed AABB shares at least one bucket. Oversized
    triangles use exact AABB scanning, not a truncated spatial search.
    """
    body = np.asarray(body, dtype=np.float64)
    raw_triangles = np.asarray(triangles)
    if (body.ndim != 2 or body.shape[1] != 3 or not np.isfinite(body).all()
            or raw_triangles.ndim != 2 or raw_triangles.shape[1] != 3
            or raw_triangles.dtype.kind not in "iu" or np.any(raw_triangles < 0)
            or np.any(raw_triangles >= len(body))):
        raise ValueError("Invalid or non-finite skin geometry")
    triangles = raw_triangles.astype(np.int64, copy=False)
    first_mask, second_mask = np.asarray(first_mask, bool), np.asarray(second_mask, bool)
    if first_mask.shape != (len(triangles),) or second_mask.shape != first_mask.shape:
        raise ValueError("Face selection must match the skin topology")
    if not len(body):
        return []
    pos = body[triangles] - body[0]
    lower, upper = pos.min(axis=1), pos.max(axis=1)
    if not np.isfinite(lower).all() or not np.isfinite(upper).all():
        raise ValueError("Skin geometry outside numeric range")
    second_ids = np.flatnonzero(second_mask)
    buckets = defaultdict(list)
    oversized = []
    for face in second_ids:
        cells = _cells(lower[face], upper[face])
        if cells is None:
            oversized.append(int(face))
        else:
            for cell in cells:
                buckets[cell].append(int(face))

    pairs = set()
    for face in np.flatnonzero(first_mask):
        cells = _cells(lower[face], upper[face])
        if cells is None:
            candidates = second_ids
        else:
            ids = set(oversized)
            for cell in cells:
                ids.update(buckets.get(cell, ()))
            if not ids:
                continue
            candidates = np.fromiter(sorted(ids), dtype=np.int64)
        candidates = candidates[(lower[candidates] <= upper[face]).all(axis=1)
                                & (upper[candidates] >= lower[face]).all(axis=1)]
        candidates = candidates[~np.isin(triangles[candidates], triangles[face]).any(axis=1)]
        if not len(candidates):
            continue
        p, q = pos[face], pos[candidates]
        hits = np.zeros(len(candidates), bool)
        target = np.broadcast_to(p, q.shape)
        for a, b in ((0, 1), (1, 2), (2, 0)):
            hits |= _segment_hits(p[a], p[b], q)
            hits |= _segment_hits(q[:, a], q[:, b], target)
        pairs.update(tuple(sorted((int(face), int(other)))) for other in candidates[hits])
    return sorted(pairs)


