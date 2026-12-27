"""Sparse limestone, scrub and oat-like panicles at the margins of the track."""

from shapes import *


def verge():
    g = Skin(7812, 0.28)
    rng = g.rng
    for side in [-1, 1]:

        def place(n):
            x = g.r(-8, 8, n)
            radius = 1.98 + 0.19 * np.cos(0.93 * x) + 0.11 * np.sin(2.72 * x) + g.r(0.06, 5.48, n)
            y = 0.619 + side * radius
            return np.c_[x, y, np.zeros(n)]

        # Colour and spacing break up toward the trodden edge.
        groups = place(124)
        color = V(
            [
                [0.319, 0.279, 0.084],
                [0.425, 0.306, 0.136],
                [0.161, 0.171, 0.059],
                [0.527, 0.368, 0.137],
                [0.281, 0.232, 0.114],
            ]
        )
        tint = color[rng.integers(len(color), size=len(groups))]
        scale = g.r(0.045, 0.308, (len(groups), 1))
        for j in range(35):
            base = groups + rng.normal(size=groups.shape) * scale * [0.314, 0.311, 0]
            a = g.r(-pi, pi, len(groups))
            across = np.stack([np.cos(a), np.sin(a), np.zeros_like(a)], 1)
            d = scale * g.r(0.31, 1.19, scale.shape)
            fin = base + d * (across * g.r(0.121, 1.023, scale.shape) + V([0, 0, 1.0]))
            mid = 0.414 * base + 0.586 * fin + [0, 0, 0.023]
            wing = np.cross(across, [0, 0, 1])
            w = wing * (0.002 + 0.023 * d)
            p = np.stack([base + w, base - w, mid + w * 0.61, mid - w * 0.61, fin], 1)
            c = tint * g.r(0.831, 1.226, scale.shape)
            f = np.arange(len(groups))[:, None, None] * 5 + V([[0, 1, 2], [1, 3, 2], [2, 3, 4]])
            normal = unit(across + [0, 0, 0.67])
            g.mesh(
                p,
                np.broadcast_to(normal[:, None, :], p.shape),
                c[:, None, :] * V([0.37, 0.37, 0.94, 0.94, 1.21])[None, :, None],
                f.reshape(-1, 3),
            )
            if j < 4:
                p = np.stack(
                    [
                        fin,
                        fin + d * 0.087 * [0, 0, 1] + w,
                        fin + d * 0.24 * [0, 0, 1],
                        fin + d * 0.087 * [0, 0, 1] - w,
                    ],
                    1,
                )
                f = np.arange(len(groups))[:, None, None] * 4 + V([[0, 1, 2], [0, 2, 3]])
                g.mesh(
                    p,
                    np.broadcast_to(normal[:, None, :], p.shape),
                    (0.651, 0.427, 0.129),
                    f.reshape(-1, 3),
                )
        for pt in place(92):
            size = g.r(0.021, 0.19)
            loc = pt - [0, 0, 0.023 * size]
            k = len(g.parts)
            g.oval(
                loc,
                V([1, 0.76, 0.48]) * size,
                (V([0.502, 0.372, 0.236]) * g.r(0.461, 1.14)),
                rz(g.r(0, pi)),
                k=12,
            )
            p = g.parts[k][0]
            p[:, :3] += g.r(-0.121, 0.144, p[:, :3].shape) * size
    return g.finish()
