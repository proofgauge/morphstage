"""Examples for the motion wardrobe, sampled at 24 Hz in GNM 4 point order."""

import numpy as np

from actors import align, rx, rz, unit

V = np.array


def chain(root, end, a, b, pole):
    axis = end - root
    d = np.linalg.norm(axis)
    n = axis / d
    along = (a @ a - b @ b + d * d) / (2 * d)
    bend = np.sqrt(max(0.000001, a @ a - along * along))
    return root + along * n + bend * unit(pole - n * (pole @ n))


def limb(w, p, r, i, end, pole):
    a, b = np.diff(w.b[i : i + 3], axis=0)
    mid = chain(p[i], end, a, b, pole)
    p[i + 1 : i + 3] = [mid, end]
    r[i] = align(a, mid - p[i])
    r[i + 1] = align(b, end - mid)


def leg(w, p, r, j, ankle, pitch):
    limb(w, p, r, j, ankle, V([0.035 * np.sign(p[j, 0]), 0, 1.0]))
    r[j + 2] = rx(pitch) @ r[j + 2]
    p[j + 3] = p[j + 2] + r[j + 2] @ (w.b[j + 3] - w.b[j + 2])
    r[j + 3] = r[j + 2].copy()


def hand(w, p, r, arm, curl):
    h = arm + 3
    for start, c in [
        (h + 1, 0.0),
        (h + 5, 1.0),
        (h + 9, 1.1),
        (h + 13, 1.24),
        (h + 17, 1.37),
    ]:
        for k in range(4):
            i = start + k
            parent = w.parents[i]
            p[i] = p[parent] + r[parent] @ (w.b[i] - w.b[parent])
            side = 1 if arm == 32 else -1
            r[i] = r[h] @ (
                rz(-side * c * curl * (0.25, 0.67, 0.92, 0.92)[k])
                if c
                else rx((-0.49, -0.42, -0.29, -0.16)[k])
            )
