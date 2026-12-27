"""Hair and face colour, in the same moving frame as the clothes."""

from functools import lru_cache

import numpy as np
from numpy import array as V
from numpy import cos, pi, sin

from actors import soft
from base import settle
from cut import vec
from forge import SKIN, grid, rgb


@lru_cache(18)
def skin(w):
    col = np.tile(rgb(SKIN[w.idx]), (len(w.rest), 1))
    x, y, z = (w.rest - w.b[5]).T
    x = abs(x)
    head = w.labels == 5
    rng = np.random.default_rng(w.idx + 928)
    grain = rng.uniform(0.73, 1.22, len(x))
    brow = (
        soft(0.010, 0.003, abs(y - 0.094 + 4 * (x - 0.034) ** 2))
        * soft(0.061, 0.044, x)
        * soft(0.006, 0.023, x)
        * (z > 0.066)
    )
    lips = (
        soft(0.009, 0.003, abs(y + 0.010))
        * soft(0.032, 0.017, x)
        * soft(0.099, 0.106, z)
    )
    beard = (
        soft(0.018, -0.024, y - 1.23 * x)
        * soft(0.119, 0.092, y)
        * soft(0.052, 0.078, z + 1.2 * x)
    )
    beard *= soft(0.01, -0.006, y - 0.54 * x) * (1.0 - lips) * soft(0.004, 0.04, z)
    scalp = soft(0.036, 0.012, z - 0.94 * (y - 0.113)) * soft(-0.008, 0.056, y)
    sideburn = soft(0.042, 0.074, x) * soft(0.08, 0.052, z) * soft(0.015, 0.092, y)
    hair = rgb("433127") * (1.0 - w.old) + rgb("776b5d") * w.old
    shadow = 0.0 if w.profile in ("child", "woman") else 0.21
    amount = head * np.maximum.reduce([brow * 0.93, beard * shadow, scalp, sideburn])
    col += lips[:, None] * (rgb("88473c") - col)
    col += amount[:, None] * (hair * (0.35 + grain[:, None] ** 3 * 0.68) - col)
    col[w.a["masks"]["eye"]] = rgb("c5ad93")
    col[w.a["masks"]["iris"]] = rgb("463324")
    col[w.a["masks"]["pupil"]] = rgb("1c1411")
    return col


def hair(g, m, body, covered=False):
    g.frame(kind="hair")
    w = m.w
    pigment = rgb(
        {"man": "39291f", "woman": "34221d", "child": "523527", "elder": "aea49a"}[
            w.profile
        ]
    )
    center = m.p[5]
    r = m.r[5]
    a = np.linspace(0, 2 * pi, 84, endpoint=False)
    t = np.linspace(0, 1, 24)[:, None]
    mass = 0.40 if covered else 0.61
    # Reshape a swept hairline with a temple cut and an asymmetric fringe.
    end = (
        1.78
        - 0.82 * soft(-0.054, 0.93, cos(a))
        + 0.09 * sin(4 * a + m.seed)
        + 0.467 * soft(0.4, -1.0, cos(a))
    )
    if w.old:
        end -= 0.235 * soft(0.04, 0.86, cos(a))
    phi = 0.037 + t * (end - 0.037)
    wisp = a + 0.54 * (1 - t) * cos(a - 0.91) + 0.13 * t
    layer = (
        0.0024 * cos(32 * wisp) + 0.004 * cos(14 * wisp + 0.5) + 0.0008 * sin(56 * wisp)
    )
    volume = (
        (0.028 * (1 - w.old) + 0.007) * soft(0.09, 0.37, t) * soft(1.2, 0.52, t) * mass
    )
    rad = sin(phi) * (0.092 + volume + layer)
    crop = vec(
        rad * sin(a) - 0.013 * cos(phi) * (1 - w.old),
        0.061 + (0.132 + (0.0 if covered else 0.022) * (1 - w.old) + layer) * cos(phi),
        -0.013 + rad * cos(a) * 1.17,
    )
    p = center + crop @ r.T
    q = grid(*p.shape[:2])
    p = settle(body, p.reshape(-1, 3), q).reshape(p.shape)
    tint = (
        pigment
        * (
            1
            + 0.196 * cos(32 * wisp)
            + 0.33 * sin(83 * wisp + 0.7)
            + 0.09 * sin(13 * a + t)
        )[..., None]
    )
    g.sheet("Hair", p, tint, 0)
    if w.profile == "woman" and not covered:
        for k in range(3):
            g.bead(
                "Twist",
                center + r @ V([0, 0.044 - 0.023 * k, -0.159]),
                V([0.059, 0.05, 0.047]) * (1 - 0.065 * k),
                pigment * (0.71 + 0.16 * k),
                n=30,
                axes=r,
            )
    if covered:
        return
    for i in range(62):
        points = p[3:, i * 83 // 62]
        g.tube("Locks", points, 0.0016, pigment * (0.6 + ((i * 7) % 12) * 0.058), n=5)
