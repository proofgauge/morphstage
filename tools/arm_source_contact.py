"""Read-only strict skin triangle/contact helpers for arm source studies."""
from collections import Counter
from itertools import product
import numpy as np

def strict_skin_pairs(positions, triangles):
    """Strict noncoplanar interior crossings of nonadjacent skin faces only.

    Uniform-grid AABB then exact overlapping boxes and segment/triangle
    tests. Shared topology, coplanar/tangent/continuous contact, eyes,
    corneas, teeth, tongue and garments are excluded from this metric.
    """
    triangles = np.asarray(triangles, dtype=np.int64).reshape(-1, 3)
    xyz = np.asarray(positions, dtype=np.float64)[triangles]
    low, high = xyz.min(1), xyz.max(1)
    cell = .014
    grid, cells = {}, []
    for i, (lo, hi) in enumerate(zip(np.floor(low / cell).astype(int), np.floor(high / cell).astype(int), strict=True)):
        keys = list(product(*(range(int(x), int(y) + 1) for x, y in zip(lo, hi, strict=True))))
        cells.append(keys)
        for key in keys:
            grid.setdefault(key, []).append(i)

    def segment(start, end, target):
        e1, e2 = target[:, 1] - target[:, 0], target[:, 2] - target[:, 0]
        d = end - start
        cross = np.cross(d, e2)
        det = np.einsum("ij,ij->i", e1, cross)
        good = np.abs(det) > 1e-12
        inv = np.divide(1., det, out=np.zeros_like(det), where=good)
        off = start - target[:, 0]
        u = np.einsum("ij,ij->i", off, cross) * inv
        q = np.cross(off, e1)
        v = np.einsum("ij,ij->i", q, d) * inv
        phase = np.einsum("ij,ij->i", e2, q) * inv
        eps = 1e-6
        return good & (u > eps) & (v > eps) & (u + v < 1 - eps) & (phase > eps) & (phase < 1 - eps)

    hits, aa, bb = set(), [], []

    def flush():
        if not aa:
            return
        fi, fj = np.asarray(aa), np.asarray(bb)
        p, q = xyz[fi], xyz[fj]
        found = np.zeros(len(fi), bool)
        for i, j in ((0, 1), (1, 2), (2, 0)):
            found |= segment(p[:, i], p[:, j], q) | segment(q[:, i], q[:, j], p)
        hits.update(zip(fi[found].tolist(), fj[found].tolist()))
        aa.clear()
        bb.clear()

    for i, keys in enumerate(cells):
        ids = {j for key in keys for j in grid[key] if j > i}
        if not ids:
            continue
        ids = np.asarray(sorted(ids))
        ids = ids[((low[i] <= high[ids]) & (high[i] >= low[ids])).all(1)]
        ids = ids[~(triangles[ids, :, None] == triangles[i][None, None, :]).any((1, 2))]
        aa.extend([i] * len(ids))
        bb.extend(ids.tolist())
        if len(aa) > 50000:
            flush()
    flush()
    return hits


def family(name):
    for side in ("left", "right"):
        if name.startswith(side + "_hand") or name in (side + "_shoulder", side + "_arm", side + "_elbow"):
            return side + "_arm"
        if name in (side + "_leg", side + "_knee", side + "_foot", side + "_toe_base"):
            return side + "_leg"
    if name in ("neck", "head", "left_eye", "right_eye"):
        return "head_neck"
    return "torso"


def face_categories(asset, triangles):
    families = np.array([family(name) for name in asset["manifest"]["jointNames"]])
    dom = asset["skin_index"][np.arange(len(asset["positions"])), np.argmax(asset["skin_weight"], axis=1)]
    labels = families[dom]
    categories = []
    for face in triangles:
        label, count = Counter(labels[face]).most_common(1)[0]
        categories.append(label if count >= 2 else "mixed")
    return categories


