"""Object-local constraints and anatomical preshapes."""

import numpy as np
from scipy.optimize import least_squares

from anatomy import V, Z, basis, normalize, ramp

# Each row specifies a separately articulated digit; thumb first.
POSES = {
    "write": [
        [36, 89, 16, 23],
        [1, 34, 66, 30],
        [-3, 40, 66, 33],
        [-7, 48, 72, 34],
        [-10, 54, 76, 39],
    ],
    "page": [
        [41, 97, 35, 24],
        [3, 21, 41, 26],
        [-6, 17, 37, 19],
        [-10, 22, 44, 22],
        [-15, 29, 46, 26],
    ],
    "scroll": [
        [7, 52, 31, 12],
        [3, 11, 40, 14],
        [-4, 12, 40, 17],
        [-8, 15, 42, 22],
        [-12, 9, 25, 15],
    ],
    "cane": [
        [45, 118, 31, 36],
        [1, 20, 66, 44],
        [-2, 19, 67, 49],
        [-5, 17, 72, 45],
        [-10, 14, 61, 47],
    ],
    "lamp": [
        [5, 70, 30, 13],
        [10, 18, 54, 29],
        [0, 12, 56, 32],
        [-12, 18, 52, 29],
        [-22, 20, 48, 30],
    ],
    "cloth": [
        [35, 101, 24, 19],
        [2, 39, 58, 30],
        [-4, 44, 65, 29],
        [-9, 49, 71, 35],
        [-12, 56, 75, 38],
    ],
    "bread": [
        [28, 73, 20, 18],
        [3, 16, 54, 45],
        [-3, 14, 59, 42],
        [-10, 16, 62, 43],
        [-18, 19, 58, 36],
    ],
    "warm": [
        [5, 31, 37, 14],
        [9, 6, 16, 9],
        [-2, 6, 13, 9],
        [-12, 9, 17, 10],
        [-22, 17, 22, 14],
    ],
    "pray": [
        [2, 32, 22, 8],
        [3, 12, 18, 9],
        [-1, 11, 16, 8],
        [-6, 14, 18, 9],
        [-12, 18, 22, 10],
    ],
    "relax": [
        [12, 59, 27, 12],
        [1, 12, 24, 12],
        [-4, 14, 30, 16],
        [-8, 20, 36, 18],
        [-14, 24, 39, 21],
    ],
    "study": [
        [2, 32, 34, 8],
        [1, 6, 7, 3],
        [-6, 5, 10, 4],
        [-10, 8, 11, 5],
        [-13, 10, 16, 10],
    ],
}

# Dimensions are in mm for a medium hand. Cylinders run along local Y.
PROPS = {
    "write": ([14, 111, 61], [-0.31, 1, -0.052], 4.35, (0, 1, 2)),
    "page": ([89, 170, 56], [0, 1, 0], [82, 77, 0.45], (0, 1)),
    "scroll": ([0, 137, 53], [1, 0.32, 0], 20, (1, 2, 3, 4)),
    "cane": ([0, 93, 36], [1, 0.13, 0], 15.5, (0, 1, 2, 3, 4)),
    "lamp": ([0, 73, 65], [0, 1, 0], [45, 56, 28], (0, 1, 2, 3)),
    "cloth": ([12, 106, 68], [0, 1, 0], [14, 13, 14], (0, 1, 2)),
    "bread": ([23, 90, 74], [0, 1, 0], [53, 49, 30], (0, 1, 2, 3)),
}


class Prop:
    def __init__(self, h, name):
        self.name = name
        p, y, r, self.contacts = PROPS.get(name, ([0, 0, 0], [0, 1, 0], 0, ()))
        s = h.scale / 1.06
        self.center = V(p) * s
        self.R = basis(V(y), Z)
        self.r = V(r) * s
        self.scale = s

    def dist(self, p):
        if not self.contacts:
            return np.full(len(p), 1e4)
        q = (p - self.center) @ self.R
        if self.name == "page":
            d = abs(q) - self.r
            return np.minimum(d.max(1), 0.0) + np.linalg.norm(np.maximum(d, 0), axis=1)
        if not self.r.ndim:
            return np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2) - self.r
        # First-order normal distance. Exact sign for all three ellipsoids.
        k = q / self.r
        x = np.linalg.norm(k, axis=1)
        return (x - 1) * x / np.maximum(1e-10, np.linalg.norm(k / self.r, axis=1))

    def gradient(self, p):
        q = (p - self.center) @ self.R
        if self.name == "page":
            d = abs(q) - self.r
            v = np.maximum(d, 0)
            inside = d.max(1) <= 0
            v[inside] = np.eye(3)[d[inside].argmax(1)]
            v *= np.sign(q)
        elif self.r.ndim:
            v = q / (self.r * self.r)
        else:
            q[:, 1] = 0
            v = q
        return normalize(v) @ self.R.T

    def fit(self, h):
        # Minimise the distance of each distal pad from the grip surface.
        a = V(POSES[self.name], float)
        if self.name == "pray":
            # Align all four fingertips with the plane tangent to the thumb.
            from scipy.optimize import brentq

            p, _ = h.pose(a)
            target = max(p[:, 2].max(), h.scale * 48)
            for i in range(5):
                ix, v, w = h.groups[i]
                k = np.isin(ix, h.members[i])
                pad = v[: len(ix)][k]

                def residual(theta, i=i, pad=pad):
                    a[i, 2 if i == 0 else 1] = theta
                    q, _ = h.digit(i, a, pad)
                    return q[:, 2].max() - target

                lo, hi = (8.0, 48.0) if i == 0 else (-1.0, 55.0)
                a[i, 2 if i == 0 else 1] = brentq(residual, lo, hi)
            return a
        if not self.contacts:
            return a
        for i, (ix, p, w) in enumerate(h.groups):
            sign = 1 if i == 0 else -1
            s = p[: len(ix), 1]
            use = (s > 0.085 * h.length[i]) & (w[:, 0] > 0.62)
            k = np.flatnonzero(use)[::6]
            pts = p[k]
            is_pad = pts[:, 1] > 0.57 * h.length[i]
            base = a[i].copy()
            scale = V([21, 25, 22, 17] if i == 0 else [6, 14, 15, 16])
            bounds = (
                ([0, 22, 0, 1], [61, 163, 67, 75])
                if i == 0
                else ([-30, -7, 4, 3], [26, 87, 101, 72])
            )

            def fun(
                params, i=i, pts=pts, sign=sign, is_pad=is_pad, base=base, scale=scale
            ):
                a[i] = params
                v, _ = h.digit(i, a, pts)
                d = self.dist(v)
                extra = []
                if self.name == "page" and i in self.contacts:
                    m = v - self.center
                    side = sign * m[:, 2] - self.r[2]
                    d = np.maximum(
                        side,
                        np.maximum(
                            abs(m[:, 0]) - self.r[0] - 1.75,
                            abs(m[:, 1]) - self.r[1] - 1.75,
                        ),
                    )
                    mid = v[pts[:, 1] > 0.91 * h.length[i]].mean(0)
                    extra = [
                        min(0, sign * (mid[2] - self.center[2]) - 4),
                        min(0, mid[1] - self.center[1] + self.r[1] - 4),
                    ]
                desired = (d[is_pad].min() + 0.52) if i in self.contacts else 0
                return np.r_[
                    (params - base) / scale,
                    desired * 1.6,
                    min(d.min() + 0.75, 0) * 2.8,
                    extra,
                ]

            if i in self.contacts or fun(base)[5] < 0:
                res = least_squares(fun, base, bounds=bounds, ftol=1e-5, max_nfev=26)
                a[i] = res.x
        return a

    def press(self, h, raw):
        # A soft barrier in the pad normal. The broad phase is a full
        # signed-distance pass, including the nails and wrist.
        if not self.contacts:
            return raw, 0.0
        p = raw.copy()
        dist = self.dist(p)
        if self.name == "page":
            v = p - self.center
            sign = np.where(h.dominant == 1, 1.0, -1.0)
            side = sign * v[: h.skin_count, 2] - self.r[2]
            inside = np.minimum(
                self.r[0] - abs(v[: h.skin_count, 0]),
                self.r[1] - abs(v[: h.skin_count, 1]),
            )
            press = (
                0.12 * np.logaddexp(0, (0.29 - side) / 0.12) * ramp(-1.8, -0.48, inside)
            )
            p[: h.skin_count, 2] += sign * press
        else:
            ids = np.flatnonzero((dist < 1.5) & (h.mat == 1))
            q = p[ids]
            offset = 0.155 * np.logaddexp(0, (0.31 - dist[ids]) / 0.155)
            p[ids] = q + offset[:, None] * self.gradient(q)
        return p, float(np.linalg.norm(p - raw, axis=1).max())
