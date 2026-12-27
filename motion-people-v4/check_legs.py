"""Check the drawn leg vertices against the actual triangulated tunic at their height."""

from multiprocessing import Pool

import numpy as np

from perform import Capture
from wardrobe import dressed


def outside(points, rings):
    # Each quad is cut from the upper vertex j to the lower vertex j+1.
    # A horizontal slice therefore crosses two edges per segment.
    y = rings[:, 0, 1]
    if not np.all(np.diff(y) > 0) or not np.allclose(rings[:, :, 1], y[:, None]):
        raise ValueError("Expected increasing level rings")
    if not len(points):
        return 0
    i = np.searchsorted(y, points[:, 1])
    if (i == 0).any() or (i >= len(y)).any():
        raise ValueError("Vertex outside tunic height")
    s = ((points[:, 1] - y[i - 1]) / (y[i] - y[i - 1]))[:, None, None]
    lo = rings[i - 1]
    hi = rings[i]
    edge = lo * (1 - s) + hi * s
    diag = np.roll(lo, -1, axis=1) * (1 - s) + hi * s
    path = np.stack((edge, diag), axis=2).reshape(len(points), -1, 3) - points[:, None, :]
    x, z = path[:, :, 0], path[:, :, 2]
    xx, zz = np.roll(x, -1, axis=1), np.roll(z, -1, axis=1)
    cross = ((z > 0) != (zz > 0)) & ((x * zz - z * xx > 0) == (z <= 0))
    return int(np.count_nonzero(cross.sum(1) % 2 == 0))


def check(case):
    take = Capture(*case)
    w = take.w
    total = 0
    violations = 0
    idx = None
    for k, (f,) in enumerate(take):
        scene = dressed(take.a, f, 0)
        if idx is None:
            ids = np.unique(scene.parts[0][1])
            idx = ids[w.labels[ids] >= 56]
        rings = scene.parts[3][0].reshape(-1, 52, 3)
        p = f.body[idx]
        p = p[p[:, 1] > rings[0, 0, 1]]
        total += len(p)
        bad = outside(p, rings)
        violations += bad
        if bad and violations == bad:
            print(case, k, bad, "first failure", flush=True)
    print(*case, take.frames, total, violations, flush=True)
    return total, violations


if __name__ == "__main__":
    with Pool(2) as pool:
        rows = pool.map(check, [(c, t) for t in (3, 6, 20) for c in ("run", "stairs", "slope")])
    if any(not n or m for n, m in rows):
        raise SystemExit("Check tunic coverage")
