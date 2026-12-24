"""Fit the athletic neckline to its existing anatomical source boundary."""
from __future__ import annotations

import heapq
import numpy as np
from .collide import BODY_CLEARANCE
from .lbs import recompute_normals
from .sport_pattern import sport_neck_cut_mask

COLLAR_TARGET_M = BODY_CLEARANCE + .004


def collar_sources(asset, face_mask):
    """Find a single closed top boundary following the existing head/neck cut."""
    tris = np.asarray(asset["indices"], np.int32).reshape(-1, 3)
    face_mask = np.asarray(face_mask, dtype=bool)
    if face_mask.shape != (len(tris),):
        raise ValueError("Sport collar face mask does not match the neutral mesh")
    skin = np.asarray(asset["masks"]["skin"], bool)
    cut = sport_neck_cut_mask(asset)

    def edges(t):
        return np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1)

    boundary, count = np.unique(edges(tris[face_mask]), axis=0, return_counts=True)
    adjacent_cut = (~face_mask) & skin[tris].all(axis=1) & cut[tris].any(axis=1)
    cut_edges = set(map(tuple, edges(tris[adjacent_cut])))
    collar = [tuple(int(v) for v in edge) for edge in boundary[count == 1] if tuple(edge) in cut_edges]
    if len(collar) < 3:
        return np.empty(0, np.int32)
    adj = {}
    for a, b in collar:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    if any(len(v) != 2 for v in adj.values()) or len(adj) != len(collar):
        return np.empty(0, np.int32)
    seen = set()
    stack = [min(adj)]
    while stack:
        i = stack.pop()
        if i not in seen:
            seen.add(i)
            stack.extend(adj[i] - seen)
    if len(seen) != len(adj):
        return np.empty(0, np.int32)
    return np.array(sorted(seen), np.int32)


def collar_blend(asset, layer, face_mask, width):
    """Geodesic falloff on the neutral material graph, independent of pose."""
    seeds = collar_sources(asset, face_mask)
    src = layer["sources"]
    if not len(seeds) or width <= 0:
        return np.zeros(len(src), np.float32)
    lookup = {int(s): i for i, s in enumerate(src)}
    if not all(int(s) in lookup for s in seeds):
        return np.zeros(len(src), np.float32)
    tri = layer["indices"].reshape(-1, 3)
    edges = np.unique(np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1), axis=0)
    neutral = asset["positions"][src].astype(np.float64)
    adj = [[] for _ in src]
    for a, b in edges:
        weight = float(np.linalg.norm(neutral[a] - neutral[b]))
        adj[a].append((int(b), weight))
        adj[b].append((int(a), weight))
    distance = np.full(len(src), np.inf)
    queue = []
    for seed in seeds:
        i = lookup[int(seed)]
        distance[i] = 0
        heapq.heappush(queue, (0., i))
    while queue:
        d, a = heapq.heappop(queue)
        if d != distance[a] or d >= width:
            continue
        for b, step in adj[a]:
            nd = d + step
            if nd < width and nd < distance[b]:
                distance[b] = nd
                heapq.heappush(queue, (nd, b))
    u = np.minimum(distance / width, 1.)
    return (1. - u*u*(3.-2.*u)).astype(np.float32)


def fit_sport_collar(asset, rest, layer, face_mask, offset):
    """Taper the free shell/fold offset to a fitted but still external collar."""
    blend = collar_blend(asset, layer, face_mask, 2. * offset)
    ids = np.flatnonzero(blend > 0)
    if not len(ids):
        return layer["positions"]
    source = layer["sources"][ids]
    orig = layer["positions"][ids].astype(np.float64)
    body = np.asarray(rest[source], np.float64)
    normal = np.asarray(asset["normals"][source], np.float64)
    # Only faces incident on the fitted band contribute to its source normals.
    # Keep original triangle order, so these normals are exactly the same as
    # the full mesh recomputation without the extra whole-body work.
    tris = np.asarray(asset["indices"]).reshape(-1, 3)
    incident = tris[np.isin(tris, source).any(axis=1)].reshape(-1)
    geo = np.asarray(recompute_normals(rest, incident)[source], np.float64)
    ln = np.linalg.norm(normal, axis=1)
    lg = np.linalg.norm(geo, axis=1)
    n = normal / np.maximum(ln[:, None], 1e-10)
    g = geo / np.maximum(lg[:, None], 1e-10)
    cosine = np.sum(n*g, axis=1)
    direction = n+g
    direction /= np.maximum(np.linalg.norm(direction, axis=1)[:, None], 1e-10)
    agree = np.minimum(np.sum(direction*n, axis=1), np.sum(direction*g, axis=1))
    length = COLLAR_TARGET_M / np.maximum(agree, 1e-10)
    valid = (ln > 1e-8) & (lg > 1e-8) & (cosine >= .5) & (length < np.linalg.norm(orig-body, axis=1))
    target = body+direction*length[:, None]
    out = layer["positions"].copy()
    chosen = ids[valid]
    if len(chosen):
        a = blend[chosen].astype(np.float64)[:, None]
        out[chosen] = ((1-a)*orig[valid]+a*target[valid]).astype(np.float32)
    return out
