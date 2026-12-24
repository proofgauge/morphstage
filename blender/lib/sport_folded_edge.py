"""Experimental local folded garment edge, source shell unchanged.

Neutral material iso-lines split only the display region at the existing
neckline and cuffs. The outside band and folded inside return are connected
at the original opening; the return ends on the inside like seam allowance.
This is a textile geometry proxy rather than cloth simulation.
"""
from __future__ import annotations

import heapq
import numpy as np

from .lbs import recompute_normals
from .sport_collar import collar_sources
from .sport_pattern import sport_pattern_faces

# Engineering visual assumptions, not measurements of a particular garment.
COLLAR_WIDTH_M = .012
CUFF_WIDTH_M = .016
# Normalized distance across the folded band; thickness in metres.
LEVELS = (0., .15, .70, .85, 1.)
HEIGHTS = (.00085, .0013, .0013, .00065, 0.)
RETURN_END = .85


def _edges_and_loops(indices, n):
    triangles = np.asarray(indices, dtype=np.int64).reshape(-1, 3)
    if not len(triangles) or np.any(triangles < 0) or np.any(triangles >= n):
        raise ValueError("Invalid sport shell")
    if np.any((triangles[:, 0] == triangles[:, 1]) | (triangles[:, 1] == triangles[:, 2])
              | (triangles[:, 2] == triangles[:, 0])):
        raise ValueError("Degenerate shell face ids")
    oriented = np.concatenate((triangles[:, [0, 1]], triangles[:, [1, 2]], triangles[:, [2, 0]]))
    unoriented = np.sort(oriented, axis=1)
    edges, inverse, counts = np.unique(unoriented, axis=0, return_inverse=True, return_counts=True)
    signs = np.where(oriented[:, 0] < oriented[:, 1], 1, -1)
    winding = np.bincount(inverse, weights=signs, minlength=len(edges))
    if np.any(counts > 2) or np.any((counts == 2) & (winding != 0)):
        raise ValueError("Sport shell edge is not consistently oriented manifold")
    boundary = oriented[counts[inverse] == 1]
    next_vertex = {}
    previous = {}
    for a, b in boundary:
        if int(a) in next_vertex or int(b) in previous:
            raise ValueError("Sport shell boundary is not loops")
        next_vertex[int(a)], previous[int(b)] = int(b), int(a)
    if not next_vertex or set(next_vertex) != set(previous):
        raise ValueError("Open boundary chain")
    unseen = set(next_vertex)
    loops = []
    while unseen:
        start = min(unseen)
        loop = []
        v = start
        while v in unseen:
            unseen.remove(v)
            loop.append(v)
            v = next_vertex[v]
        if v != start or len(loop) < 3:
            raise ValueError("Sport shell boundary is not a closed loop")
        loops.append(np.array(loop, dtype=np.int64))
    return triangles, edges, loops


def _distances(neutral, edges, seeds, max_distance):
    adj = [[] for _ in neutral]
    for a, b in edges:
        distance = float(np.linalg.norm(neutral[a] - neutral[b]))
        adj[a].append((int(b), distance)); adj[b].append((int(a), distance))
    result = np.full(len(neutral), np.inf)
    queue = []
    for seed in seeds:
        result[seed] = 0.
        heapq.heappush(queue, (0., int(seed)))
    while queue:
        d, a = heapq.heappop(queue)
        if d != result[a]:
            continue
        for b, w in adj[a]:
            nd = d + w
            if nd < max_distance and nd < result[b]:
                result[b] = nd
                heapq.heappush(queue, (nd, b))
    return result


def build_edge_pattern(asset, layer, sleeve):
    """Determine fixed true collar and cuff loops; no absolute posed Y cuts."""
    source = np.asarray(layer["sources"], dtype=np.int64)
    neutral = np.asarray(asset["positions"][source], dtype=np.float64)
    tri, edges, loops = _edges_and_loops(layer["indices"], len(source))
    top_faces, _ = sport_pattern_faces(asset, sleeve)
    collar = set(int(i) for i in collar_sources(asset, top_faces))
    names = asset["manifest"]["jointNames"]
    weights = asset["skin_weight"][source]
    index = asset["skin_index"][source]
    left = np.sum(np.where(np.isin(index, [names.index(x) for x in ("left_arm", "left_elbow")]), weights, 0.), axis=1)
    right = np.sum(np.where(np.isin(index, [names.index(x) for x in ("right_arm", "right_elbow")]), weights, 0.), axis=1)
    families = {}
    for loop in loops:
        selected = set(source[loop].tolist())
        if selected == collar:
            family = "collar"
        elif float(left[loop].mean()) >= .75 and float(right[loop].mean()) < .15:
            family = "left_cuff"
        elif float(right[loop].mean()) >= .75 and float(left[loop].mean()) < .15:
            family = "right_cuff"
        else:
            family = "other"
        if family in families:
            raise ValueError("Ambiguous sport edge family")
        families[family] = loop
    if set(families) != {"collar", "left_cuff", "right_cuff", "other"}:
        raise ValueError("Sport shell does not have the expected neckline, sleeves and waist")
    fields = []
    for family in ("collar", "left_cuff", "right_cuff"):
        width = COLLAR_WIDTH_M if family == "collar" else CUFF_WIDTH_M
        fields.append(_distances(neutral, edges, families[family], np.inf) / width)
    fields = np.stack(fields, axis=1)
    if np.any((fields < 1.).sum(axis=1) > 1):
        raise ValueError("Folded bands overlap")
    distance = fields.min(axis=1)
    if not np.isfinite(distance).all():
        raise ValueError("Disconnected sport pattern")
    return _split_pattern(tri, families, distance)


def _split_pattern(tri, families, distance):
    """Fixed shared-edge interpolation; no per-pose cut or new skin sources."""
    n = len(distance)
    start = list(range(n))
    end = list(range(n))
    blend = [0.] * n
    scalar = distance.tolist()
    lookup = {}
    new_tri = []
    face_sources = []
    returns = []

    def cut(a, b, threshold):
        if a > b:
            a, b = b, a
        key = (int(a), int(b), float(threshold))
        if key not in lookup:
            w = (threshold-distance[a])/(distance[b]-distance[a])
            lookup[key] = len(start)
            start.append(int(a)); end.append(int(b)); blend.append(float(w)); scalar.append(threshold)
        return lookup[key]

    # For a scalar linear within a triangle, each interval is convex and its
    # polygon runs along original triangle edges. Adjacent triangles reuse
    # the same edge/level point (no cracked seams).
    bounds = [*LEVELS, np.inf]
    for face_id, face in enumerate(tri):
        mn, mx = distance[face].min(), distance[face].max()
        for lo, hi in zip(bounds[:-1], bounds[1:]):
            if mx < lo or mn > hi or (mx == mn == hi and hi != np.inf):
                continue
            polygon = []
            for a, b in zip(face, np.roll(face, -1)):
                da, db = distance[a], distance[b]
                if lo <= da <= hi:
                    polygon.append(int(a))
                levels = [level for level in (lo, hi) if min(da, db) < level < max(da, db)]
                levels.sort(reverse=da>db)
                polygon.extend(cut(a, b, level) for level in levels)
            polygon = list(dict.fromkeys(polygon))
            for i in range(1, len(polygon)-1):
                new_tri.append([polygon[0], polygon[i], polygon[i+1]])
                face_sources.append(face_id)
                if hi <= RETURN_END:
                    returns.append(len(new_tri)-1)
    outer = np.array(new_tri, dtype=np.int64)
    inside = outer[np.array(returns, dtype=np.int64)]
    inside_points = np.unique(inside)
    inner_map = {int(v): len(start)+i for i, v in enumerate(inside_points)}
    inner = np.array([[inner_map[int(v)] for v in f[::-1]] for f in inside], dtype=np.int64)
    walls = []
    for label, loop in families.items():
        if label == "other":
            continue
        for a, b in zip(loop, np.roll(loop, -1)):
            walls.extend(([b, a, inner_map[int(a)]], [b, inner_map[int(a)], inner_map[int(b)]]))
    wall_faces = np.asarray(walls, dtype=np.int64)
    return {"start":np.array(start), "end":np.array(end), "blend":np.array(blend, dtype=np.float64),
            "scalar":np.array(scalar), "loops":families, "depth":np.interp(scalar, LEVELS, HEIGHTS),
            "triangles":tri, "outer_face_count":len(outer), "outer_points":len(start),
            "inside_points":inside_points, "return_face_count":len(inner),
            "return_to_outer":np.array(returns, dtype=np.int64),
            "indices":np.concatenate((outer,inner,wall_faces)),
            "face_sources":np.concatenate((np.array(face_sources), np.array(face_sources)[returns],
                                           np.full(len(wall_faces), -1, dtype=np.int64)))}


def folded_edge_surface(posed, pattern):
    """Outer knit band and connected inner return from the solved surface."""
    posed = np.asarray(posed, dtype=np.float32)
    if posed.shape != (int(pattern["triangles"].max())+1, 3) or not np.isfinite(posed).all():
        raise ValueError("Invalid posed sport shell")
    tri = pattern["triangles"]
    normals = recompute_normals(posed, tri.reshape(-1)).astype(np.float64)
    a, b, w = pattern["start"], pattern["end"], pattern["blend"][:,None]
    p = posed[a].astype(np.float64) * (1.-w) + posed[b].astype(np.float64)*w
    n = normals[a] * (1.-w) + normals[b]*w
    mag = np.linalg.norm(n, axis=1)
    active = pattern["depth"] > 0
    if np.any(mag[active] < 1e-8) or not np.isfinite(n).all():
        raise ValueError("Folded band has undefined geometric normals")
    outer = p.copy()
    outer[active] += n[active]/mag[active,None]*pattern["depth"][active,None]
    inside = p[pattern["inside_points"]]
    return np.concatenate((outer, inside)).astype(np.float32), pattern["indices"], p.astype(np.float32)
