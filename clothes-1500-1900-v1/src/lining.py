"""Quad mesh of a close-fitting underlayer with continuous shoulder and fork.
Use a surface net of four joined sections so the lining is closed even when
looking along a wide sleeve into the shoulder or up the hem.
"""

from builders import *
from functools import lru_cache


@lru_cache(None)
def cut_inner(drop, rolled):
    pitch = 0.012
    axes = [
        np.arange(lo, hi, pitch)
        for lo, hi in ((-0.364, 0.37), (-drop - 0.117, 0.189), (0.575, 1.492))
    ]
    x, y, z = np.ix_(*axes)

    def section(x, y, profile):
        p, r, s = np.array(profile).T
        a = np.interp(z, p, r)
        b = np.interp(z, p, s)
        return (x / a) ** 2 + (y / b) ** 2 - 1

    centre = section(
        x,
        y,
        [
            (0.742, 0.008, 0.008),
            (0.77, 0.119, 0.077),
            (0.809, 0.156, 0.102),
            (0.881, 0.169, 0.116),
            (1.08, 0.143, 0.103),
            (1.25, 0.169, 0.124),
            (1.363, 0.19, 0.107),
            (1.419, 0.154, 0.092),
            (1.446, 0.097, 0.076),
            (1.46, 0.066, 0.067),
        ],
    )
    legs = section(
        abs(x) - 0.104,
        y,
        [
            (0.594, 0.074, 0.079),
            (0.701, 0.082, 0.088),
            (0.839, 0.086, 0.097),
            (0.886, 0.066, 0.065),
            (0.928, 0.007, 0.007),
        ],
    )
    armx = np.interp(
        z,
        [0.80, 0.887, 1.109, 1.236, 1.369, 1.446],
        [0.273, 0.279, 0.276, 0.26, 0.211, 0.172],
    )
    army = np.interp(z, [0.80, 0.887, 1.109, 1.375], [-drop - 0.032, -drop, 0.009, 0.0])
    arms = section(
        abs(x) - armx,
        y - army,
        [
            (0.85, 0.041, 0.052),
            (0.914, 0.045, 0.054),
            (0.98, 0.049, 0.055),
            (1.085, 0.055, 0.059),
            (1.155, 0.056, 0.057),
            (1.289, 0.065, 0.067),
            (1.367, 0.062, 0.066),
            (1.412, 0.052, 0.053),
            (1.444, 0.003, 0.003),
        ],
    )
    body = np.minimum(centre, legs)
    # Sleeve and trouser openings have no horizontal cap.
    field = np.where(z >= (1.071 if rolled else 0.843), np.minimum(body, arms), body)
    v = np.zeros((*field.shape, 4))
    faces = []
    for axis in range(3):
        e = np.eye(3, dtype=int)
        a, b, c = e[axis], e[(axis + 1) % 3], e[(axis + 2) % 3]
        ids = np.column_stack(np.nonzero(np.diff((field < 0).astype("i"), axis=axis)))
        r = field[tuple(ids.T)]
        t = r / (r - field[tuple((ids + a).T)])
        points = ids + t[:, None] * a
        cells = ids[:, None] - V([[0, 0, 0], b, b + c, c])
        idx = np.ravel_multi_index(
            tuple(cells.transpose(2, 0, 1)), field.shape, mode="clip"
        )
        keep = (cells > 0).all((1, 2)) & (cells < np.array(field.shape) - 1).all((1, 2))
        keep &= ~(
            (abs(axes[0][ids[:, 0]]) > 0.209)
            & (axes[2][ids[:, 2]] < (1.09 if rolled else 0.859))
        )
        if axis == 2:
            keep &= ~(
                (abs(axes[0][ids[:, 0]]) > 0.213)
                & (axes[2][ids[:, 2]] < 1.1 if rolled else axes[2][ids[:, 2]] < 0.86)
            )
        idx = idx[keep]
        r = r[keep]
        points = points[keep]
        idx[r > 0] = idx[r > 0, ::-1]
        faces.append(idx)
        np.add.at(
            v.reshape(-1, 4),
            idx,
            np.column_stack((points, np.ones(len(points))))[:, None, :],
        )
    used, q = np.unique(np.vstack(faces), return_inverse=True)
    q = q.reshape(-1, 4)
    c = v.reshape(-1, 4)[used]
    p = c[:, :3] / c[:, 3:] * pitch + V([a[0] for a in axes])
    f = q[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3)
    a, b, c = p[f].transpose((1, 0, 2))
    normals = np.zeros_like(p)
    for j in range(3):
        np.add.at(normals, f[:, j], np.cross(b - a, c - a))
    n = unit(normals)
    n[np.linalg.norm(n, axis=1) < 0.99] = Z
    return np.column_stack((p, n, p[:, [0, 2]] / 0.57)), f


def line(suit):
    rolled = any(name == "rolled" for name, _ in suit.parts)
    data, f = cut_inner(suit.drop, rolled)
    c = V([0.036, 0.037, 0.04])
    v = np.column_stack((data, np.tile(c, (len(data), 1))))
    suit.add("lining", FLAX, (v.astype("f"), f))
