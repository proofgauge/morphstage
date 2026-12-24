"""Evaluate the authored sport-tee hem inside garment material triangles.

Only a display surface changes. The fitted shirt, shorts and body remain
the collision/simulation authority; every frame uses their actual poses.
"""
from __future__ import annotations

import numpy as np

from .sport_folded_collar import _edges_and_loops


def build_plan(asset, top, bottom):
    """Cacheable neutral interpolation/winding; contains no posed geometry."""
    ts = np.asarray(top["sources"], dtype=np.int64)
    bs = np.asarray(bottom["sources"], dtype=np.int64)
    points = np.asarray(asset["positions"], dtype=np.float64)
    tm = {s: i for i, s in enumerate(ts)}
    bm = {s: i for i, s in enumerate(bs)}
    tris, _, loops = _edges_and_loops(top["indices"], len(ts))
    shared = set(ts) & set(bs)
    candidates = [loop for loop in loops if all(s in shared for s in ts[loop])]
    if len(candidates) != 1:
        raise ValueError("Expected one shirt-opening loop supported by shorts")
    waist = candidates[0]

    # Exactly the existing sport-pattern height; do not raise it to the
    # highest jagged source corner simply to hide the discontinuity.
    names = asset["manifest"]["jointNames"]
    joints = asset["joint_bind"]
    hip, spine = names.index("hips"), names.index("spine_1")
    height = float(joints[hip, 1]) + .45 * float(joints[spine, 1] - joints[hip, 1])

    # Body *connectivity* identifies adjacent material cells, not body
    # positions to be rendered. Include only cells crossing the authored
    # cut and touching the original waist. The actual body is never altered.
    connectivity = np.asarray(asset["parts"]["skin"], dtype=np.int64).reshape(-1, 3)
    sides = points[connectivity, 1] >= height
    local = sides.any(1) & ~sides.all(1) & np.isin(connectivity, ts[waist]).any(1)
    originals = {tuple(sorted(face)) for face in ts[tris]}
    patch = np.asarray([face for face in connectivity[local]
                        if tuple(sorted(face)) not in originals], dtype=np.int64).reshape(-1, 3)
    missing = np.asarray(sorted(set(patch.flat) - set(ts)), dtype=np.int64)
    overlap = np.asarray(sorted(shared), dtype=np.int64)
    if len(overlap) < 4 or any(s not in bm for s in missing):
        raise ValueError("Missing lower material support")
    donors = np.empty((len(missing), 4), dtype=np.int64)
    weights = np.empty(donors.shape, dtype=np.float64)
    for i, source in enumerate(missing):
        distance = np.linalg.norm(points[overlap] - points[source], axis=1)
        nearest = np.argsort(distance, kind="stable")[:4]
        donors[i] = overlap[nearest]
        w = 1. / np.maximum(1e-8, distance[nearest])**2
        weights[i] = w / w.sum()
    ext = np.asarray([bm[s] for s in missing], dtype=np.int64)
    ot = np.asarray([[tm[s] for s in row] for row in donors], dtype=np.int64).reshape(-1, 4)
    ob = np.asarray([[bm[s] for s in row] for row in donors], dtype=np.int64).reshape(-1, 4)

    full = np.r_[ts, missing]
    row = {source: i for i, source in enumerate(full)}
    new_cells = np.asarray([[row[s] for s in face] for face in patch], dtype=np.int64).reshape(-1, 3)
    augmented = np.concatenate((tris, new_cells))
    y = points[full, 1]
    edge_keys, cut, faces, source_face = {}, [], [], []
    for fid, face in enumerate(augmented):
        above = y[face] >= height
        if above.all():
            faces.append(tuple(face)); source_face.append(fid)
            continue
        if not above.any():
            continue
        polygon = []
        for k in range(3):
            u, v = int(face[k-1]), int(face[k])
            if above[k-1] != above[k]:
                a, b = sorted((u, v))
                # One cut point per undirected edge, shared by both cells.
                key = (a, b)
                if key not in edge_keys:
                    edge_keys[key] = len(full) + len(cut)
                    cut.append((a, b, (height-y[a])/(y[b]-y[a])))
                polygon.append(edge_keys[key])
            if above[k]:
                polygon.append(v)
        for k in range(1, len(polygon)-1):
            faces.append((polygon[0], polygon[k], polygon[k+1]))
            source_face.append(fid)

    faces = np.asarray(faces, dtype=np.uint32)
    _, _, display_loops = _edges_and_loops(faces, len(full)+len(cut))
    new_waists = [ring for ring in display_loops if np.all(ring >= len(full))]
    if len(display_loops) != len(loops) or len(new_waists) != 1:
        raise ValueError("The continuous cut did not make one waist opening")
    # Internal lower reference corners and cut-away old rows are not loose
    # vertices in the rendered/exportable mesh.
    display_rows, compact = np.unique(faces.reshape(-1), return_inverse=True)
    return dict(ext=ext, ot=ot, ob=ob, weight=weights, cut=np.asarray(cut), faces=faces,
                loop=new_waists[0], waist=waist, display_rows=display_rows,
                display_indices=compact.astype(np.uint32), augmented=augmented,
                source_face=np.asarray(source_face), top_count=len(ts), patch_count=len(patch))


def apply_plan(plan, top, bottom):
    """Move missing support corners with the shorts plus local upper/lower
    displacement; then interpolate the same fixed edge at every frame."""
    separation = top[plan["ot"]] - bottom[plan["ob"]]
    ext = bottom[plan["ext"]] + np.sum(plan["weight"][:, :, None] * separation, axis=1)
    material = np.concatenate((top, ext))
    a, b, blend = plan["cut"].T
    cut = ((1-blend[:, None])*material[a.astype(int)]
           + blend[:, None]*material[b.astype(int)])
    return np.concatenate((material, cut)).astype(top.dtype)


# Neutral connectivity and interpolation only. Never cache posed points.
_CACHE = None


def sport_hem_surface(asset, wardrobe, layers):
    """Resolve a display-only shell after placement/collision; legacy is untouched."""
    global _CACHE
    if wardrobe.get("preset") != "sport_set" or not asset.get("joint_morphs"):
        return None
    top = next((layer for layer in layers if layer["name"] == "top"), None)
    lower = next((layer for layer in layers if layer["name"] == "bottom"), None)
    if top is None or lower is None or "sources" not in top or "sources" not in lower:
        return None
    if (_CACHE is not None and _CACHE[0] is asset["positions"]
            and _CACHE[1] is asset["parts"]["skin"]
            and np.array_equal(_CACHE[2], top["indices"])
            and np.array_equal(_CACHE[3], top["sources"])
            and np.array_equal(_CACHE[4], lower["sources"])):
        plan = _CACHE[5]
    else:
        plan = build_plan(asset, top, lower)
        _CACHE = (asset["positions"], asset["parts"]["skin"], top["indices"].copy(),
                  top["sources"].copy(), lower["sources"].copy(), plan)
    points = apply_plan(plan, top["posed"], lower["posed"])
    return points[plan["display_rows"]], plan["display_indices"]
