"""Rest shirt-over-shorts material ease for the morph-aware sport outfit.

The previous source shell used coincident rest positions on shared waist
sources, then added the same 14 mm gap only after pose deformation. Assign
that existing physical layer clearance to the rest pattern and fade it into
adjacent material. No change to topology, skin weights or collision gates.
"""
from __future__ import annotations

import heapq
import numpy as np

from .collide import SHELL_LAYER_CLEARANCE

# Engineering material transition, not a measured fabric modulus.
FADE_M = 3. * SHELL_LAYER_CLEARANCE
# Official loaded assets are treated as immutable. Cache only the last
# neutral profile; never cache rest geometry or pose-dependent offsets.
_PROFILE = None


def _waist_profile(asset, src, bs, indices):
    global _PROFILE
    positions = asset["positions"]
    cacheable = asset["manifest"].get("schema") == "morphstage.gnm.v1"
    if cacheable and _PROFILE is not None:
        pos, ts, bsrc, ti, seeds, bidx, blend = _PROFILE
        if (pos is positions and np.array_equal(ts, src)
                and np.array_equal(bsrc, bs) and np.array_equal(ti, indices)):
            return seeds, bidx, blend

    lookup = {int(s): i for i, s in enumerate(bs)}
    seeds = np.asarray([i for i, s in enumerate(src) if int(s) in lookup], np.int64)
    bidx = np.asarray([lookup[int(src[i])] for i in seeds], np.int64)
    if not len(seeds):
        return seeds, bidx, np.zeros(len(src), np.float64)
    tri = indices.reshape(-1, 3)
    edges = np.unique(np.sort(np.concatenate([
        tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]],
    ]), axis=1), axis=0)
    neutral = np.asarray(positions[src], np.float64)
    adj = [[] for _ in src]
    for a, b in edges:
        d = float(np.linalg.norm(neutral[a] - neutral[b]))
        adj[a].append((int(b), d))
        adj[b].append((int(a), d))
    distances = np.full(len(src), np.inf)
    queue = []
    for i in seeds:
        distances[i] = 0.
        heapq.heappush(queue, (0., int(i)))
    while queue:
        d, i = heapq.heappop(queue)
        if d != distances[i]:
            continue
        for j, step in adj[i]:
            nd = d + step
            if nd < FADE_M and nd < distances[j]:
                distances[j] = nd
                heapq.heappush(queue, (nd, j))
    u = np.clip(distances / FADE_M, 0., 1.)
    blend = 1. - u*u*(3. - 2.*u)
    if cacheable:
        _PROFILE = (positions, src.copy(), bs.copy(), indices.copy(), seeds, bidx, blend)
    return seeds, bidx, blend


def fit_sport_waist_ease(asset, body, top, bottom):
    src = np.asarray(top["sources"], np.int64)
    bs = np.asarray(bottom["sources"], np.int64)
    indices = np.asarray(top["indices"], np.int64)
    old = np.asarray(top["positions"], np.float32)
    under = np.asarray(bottom["positions"], np.float32)
    seeds, bidx, blend = _waist_profile(asset, src, bs, indices)
    if not len(seeds):
        return old.copy(), {"shared": 0, "moved": 0}

    normals = np.asarray(asset["normals"][src], np.float64)
    anchor = np.asarray(body[src], np.float64)
    inner_gap = np.einsum("ij,ij->i", under[bidx].astype(np.float64) - anchor[seeds], normals[seeds])
    outer_gap = np.einsum("ij,ij->i", old[seeds].astype(np.float64) - anchor[seeds], normals[seeds])
    required = np.maximum(0., inner_gap + SHELL_LAYER_CLEARANCE - outer_gap)
    # Keep the exact source-specific gap in the overlap; adjacent material
    # eases smoothly to its original rest shell instead of snapping out.
    amount = float(required.max()) * blend
    amount[seeds] = required
    active = amount > 1e-7
    out = old.copy()
    out[active] = (old[active].astype(np.float64) + normals[active]*amount[active,None]).astype(np.float32)
    return out, {
        "shared": len(seeds),
        "shared_coincident_before": int(np.all(old[seeds] == under[bidx], axis=1).sum()),
        "moved": int(active.sum()),
        "required_min_mm": float(required.min()*1000),
        "required_max_mm": float(required.max()*1000),
        "max_displacement_mm": float(np.linalg.norm(out-old, axis=1).max()*1000),
        "shared_rest_gap_min_mm": float(np.einsum("ij,ij->i", out[seeds].astype(np.float64) -
                                               under[bidx], normals[seeds]).min()*1000),
    }


def material_reference(original, fitted, skin_index, skin_weight):
    """Keep original rest and LBS inputs only for rows moved by the rest fit."""
    rows = np.flatnonzero(np.any(original != fitted, axis=1))
    if not len(rows):
        return None
    return rows, original[rows], skin_index[rows], skin_weight[rows]


def wind_on_material(reference, skinned, bind, joints, rotations, wind):
    """Sample once on pre-fit material; keep unaffected rows bit-exact."""
    from .lbs import linear_blend_skin

    rows, rest, index, weight = reference
    source = skinned.copy()
    source[rows] = linear_blend_skin(rest, bind, index, weight, joints, rotations)
    blown = wind(source)
    delta = blown - source
    moved = blown.copy()
    moved[rows] = skinned[rows] + delta[rows]
    # Subtracting skinned from moved again can change the carry by one ULP.
    return moved, delta
