"""Analytic contact surfaces in the prop frame, dimensions in bind metres."""

import numpy as np
from rig import V, Z, align

ROUND = ("scroll", "lamp", "cane")
BOX = {"book": V([0.086, 0.054, 0.100]), "load": V([0.123, 0.087, 0.088])}
SIZE = {"bread": V([0.077, 0.071, 0.072]), "cloth": V([0.061, 0.073, 0.058])}
RADIUS = {"cane": 0.0188, "lamp": 0.0194, "scroll": 0.0201, "jar": 0.096}

# Half span, hand pitch, inward yaw, supination, two origin offsets,
# knuckle flexion and opposition. Fitted against all five pad distances.
GRIP = {
    "jar": (0.1613, 1.79, 0.40, -0.026, -0.011, 0.1133, 0.13, 0.08),
    "book": (0.149, 1.48, -0.018, 0.19, -0.014, 0.069, 0.158, 0.153),
    "bread": (0.1353, 1.493, 0.163, 0.417, -0.017, 0.055, 0.13, 0.08),
    "cloth": (0.1277, 1.775, 0.163, 0.494, 0.0027, 0.055, 0.133, 0.139),
    "load": (0.1723, 1.79, 0.14, 0.097, -0.0315, 0.0547, 0.141, 0.154),
}


def surface(q, prop):
    if prop in BOX:
        b = abs(q) - BOX[prop]
        k = np.argmax(b, 1)
        normal = np.eye(3)[k] * np.sign(q)
        return b.max(1), normal
    if prop in SIZE:
        scale = SIZE[prop]
        a = q / scale
        n = np.linalg.norm(a, axis=1)
        normal = a / scale
        length = np.linalg.norm(normal, axis=1)
        return (n - 1) * n / np.maximum(length, 1.0e-8), normal / np.maximum(
            length[:, None], 1.0e-8
        )
    normal = q.copy()
    normal[:, 1 if prop == "jar" else 2] = 0.0
    length = np.linalg.norm(normal, axis=1)
    return length - RADIUS[prop], normal / np.maximum(length[:, None], 1.0e-8)


def fit(w, skin, p, r, prop, base, amount):
    hand = r[11] @ w.hands[-1].axes
    center = p[11] + hand @ V([0.035, -0.085, 0.0])
    rotation = hand @ align(Z, V([-0.09, -0.405, 1.0]))
    if prop in (*SIZE, *BOX, "jar"):
        center = 0.5 * (p[11] + p[35]) + base @ V([0.0, *GRIP[prop][4:6]])
        rotation = base
    elif prop not in ROUND:
        return center, rotation
    if not amount:
        return center, rotation
    for side, h in [(-1, 11), (1, 35)]:
        if side > 0 and prop in ROUND:
            continue
        ix, weights = w.pads[side]
        q = (skin[ix] - center) @ rotation
        d, n = surface(q, prop)
        # Project the five independently articulated pads to one shared
        # contact manifold, easing the change to zero at the metacarpals.
        for _ in range(3):
            delta = np.array([d[mask].min() for mask in w.tips[side]])
            influence = weights @ np.clip(delta - 0.00056, -0.022, 0.023)
            q -= n * influence[:, None]
            d, n = surface(q, prop)
        q += n * (np.logaddexp(0.0, (0.00042 - d) * 2650) / 2650)[:, None]
        skin[ix] += amount * (q @ rotation.T + center - skin[ix])
    return center, rotation


def prepare(w):
    w.pads, w.tips = {}, {}
    for side, h in [(-1, 11), (1, 35)]:
        ix = np.flatnonzero((w.labels >= h) & (w.labels < h + 21))
        m = np.zeros((len(ix), 5))
        groups = []
        for j in range(5):
            first = h + 1 + 4 * j
            group = (w.labels[ix] >= first) & (w.labels[ix] < first + 4)
            m[group, j] = 1.0
            groups.append(group)
        a = w.neighbors[ix][:, ix]
        for _ in range(6):
            m = 0.25 * m + 0.75 * (a @ m)
        w.pads[side] = ix, m
        w.tips[side] = groups
