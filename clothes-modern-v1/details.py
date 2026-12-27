"""Hair, shoes and winter accessories, in the same moving frame as the clothes."""

import numpy as np
from numpy import array as V, sin, cos, pi
from functools import lru_cache
from actors import SIDES, soft, unit
from cut import power, vec, N
from forge import rgb, SKIN, norm
from forge import grid
from base import settle, KNIT, WOOL, HIDE, COTTON, smooth_n, smooth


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
    lips = soft(0.009, 0.003, abs(y + 0.010)) * soft(0.032, 0.017, x) * soft(0.099, 0.106, z)
    beard = soft(0.018, -0.024, y - 1.23 * x) * soft(0.119, 0.092, y) * soft(0.052, 0.078, z + 1.2 * x)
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


def shoes(g, m, surface, l):
    g.frame(kind="shoes")
    dress = l.kind in ("suit", "tab", "jacket", "formal", "coat", "dress")
    casual = l.kind in ("scrubs", "tee", "rain", "visitor", "cardigan")
    base = rgb("2e2621" if dress else "d3cfbe" if casual else "4f4339")
    trim = rgb("1c1f21" if dress else "c9bba6" if casual else "25262a")
    for side, j, _ in SIDES:
        p = m.p[j + 2]
        rot = m.r[j + 2]
        u = np.arange(48) * 2 * pi / 48
        x = power(sin(u), 0.83)
        z = power(cos(u), 0.67)

        def section(y, h, w, offset):
            return vec(
                x * (w + 0.005 * z) + side * (0.005 + 0.072 * (h * z + offset)),
                y + soft(0.57, 1, z) * 0.007,
                z * h + offset,
            )

        def placed(v):
            return p + v @ rot.T

        sole = np.stack(
            [
                section(*r)
                for r in [
                    (-0.112, 0.001, 0.0005, 0.07),
                    (-0.112, 0.145, 0.064, 0.073),
                    (-0.109, 0.155, 0.068, 0.073),
                    (-0.097, 0.156, 0.070, 0.073),
                    (-0.087, 0.155, 0.069, 0.073),
                    (-0.085, 0.149, 0.065, 0.073),
                ]
            ]
        )
        g.sheet("Rubber sole", placed(sole), trim, HIDE)
        upper = np.stack(
            [
                section(*r)
                for r in [
                    (-0.091, 0.152, 0.067, 0.073),
                    (-0.065, 0.154, 0.068, 0.073),
                    (-0.039, 0.149, 0.067, 0.071),
                    (-0.021, 0.133, 0.063, 0.059),
                    (0.005, 0.102, 0.058, 0.041),
                    (0.022, 0.082, 0.057, 0.021),
                    (0.045, 0.072, 0.057, 0.006),
                    (0.053, 0.068, 0.058, 0.005),
                    (0.048, 0.064, 0.052, 0.005),
                ]
            ]
        )
        q = grid(*upper.shape[:2])
        upper = settle(surface, placed(upper).reshape(-1, 3), q).reshape(upper.shape)
        g.sheet("Shoe upper", upper, base, HIDE)
        g.tube("Welt", np.vstack([upper[0], upper[0, 0]]), 0.0027, base * 0.63, HIDE, n=7)
        for i in range(3, 7):
            front = upper[i, np.arange(-3, 4) % len(x)]
            g.tube(
                "Laces", front + 0.001 * rot[:, 1], 0.00245, trim if casual else base * 0.65, COTTON, n=6
            )
        g.tube("Shoe collar", np.vstack([upper[7], upper[7, 0]]), 0.0031, base * 0.54, HIDE, n=8)


def hair(g, m, body, covered=False):
    g.frame(kind="hair")
    w = m.w
    pigment = rgb(dict(man="39291f", woman="34221d", child="523527", elder="aea49a")[w.profile])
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
    layer = 0.0024 * cos(32 * wisp) + 0.004 * cos(14 * wisp + 0.5) + 0.0008 * sin(56 * wisp)
    volume = (0.028 * (1 - w.old) + 0.007) * soft(0.09, 0.37, t) * soft(1.2, 0.52, t) * mass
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
        * (1 + 0.196 * cos(32 * wisp) + 0.33 * sin(83 * wisp + 0.7) + 0.09 * sin(13 * a + t))[..., None]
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


def winter(g, m, body, l, shirt):
    g.frame(kind="winter")
    p = m.p[5]
    r = m.r[5]
    a = 2 * pi * np.arange(72) / 72
    paint = rgb("443737")
    t = np.linspace(0.01, 1, 20)[:, None]
    crown = vec(
        sin(a) * 0.122 * power(sin(t * pi * 0.5), 0.58),
        0.251 - 0.182 * t + 0.012 * cos(a) * t,
        0.144 * cos(a) * power(sin(t * pi * 0.5), 0.58) - 0.013,
    )
    g.sheet("Cap", p + crown @ r.T, paint, WOOL)
    brim = vec(
        (0.196 + 0.021 * cos(a)) * sin(a), 0.056 + 0.023 * cos(a) + 0.01 * cos(3 * a), 0.212 * cos(a)
    )
    inner = vec(0.115 * sin(a), 0.081 + 0.011 * cos(a), 0.124 * cos(a))
    band = inner + t[..., None] * (brim - inner)
    g.sheet("Brim", p + band @ r.T, paint * 0.865, WOOL)
    g.tube("Brim edge", p + np.vstack([brim, brim[0]]) @ r.T, 0.0032, paint * 0.49, WOOL)
    col = rgb(l.accent)
    for j in range(4):
        path = shirt.at(1.2 + j * 0.87, np.arange(N + 1), 0.027) + [0, 0.002 - 0.004 * j, 0.01]
        g.tube("Scarf wrap", path, 0.018, col * (0.77 + 0.08 * j), KNIT, n=18)
    u = np.linspace(0, 1, 42)[:, None]
    v = np.linspace(-3, 3, 12)
    scarf = shirt.at(1 + 18.5 * u, v + 4 + 2.41 * u, 0.038 + 0.007 * sin(2.4 * v + 5 * u))
    g.sheet("Scarf end", scarf, col, KNIT, False)
    for j, x in enumerate(scarf[-1]):
        g.tube("Fringe", [x, x + [0.003, -0.029 - 0.009 * sin(4 * j), 0.006]], 0.0021, col, KNIT, n=6)
    for side, _, arm in SIDES:
        k = arm + 3
        wrist = m.p[k]
        pts = m.body[np.isin(m.w.labels, np.arange(k, k + 21))]
        direction = unit(m.p[k + 9] - wrist)
        xp = norm(np.cross(direction, m.p[k + 17] - m.p[k + 5]))
        yp = norm(np.cross(direction, xp))
        # Support functions form a closed mitten tip with a full thumb bulge.
        # Each longitudinal slice has the same vertex count for every pose.
        offset = pts - wrist
        h = offset @ direction
        basis = xp * cos(a)[:, None] + yp * sin(a)[:, None]
        extent = offset @ basis.T
        t = np.linspace(-0.053, h.max() + 0.017, 25)
        radius = []
        for d in t:
            mask = np.abs(h - d) < 0.027
            if mask.any():
                r = extent[mask].max(0) + 0.013
            else:
                r = np.zeros_like(a)
            radius.append(np.maximum(0.036 * (1 - soft(0.04, 0.19, d)), r))
        radius = np.array(radius)
        radius[:3] = 0.056
        radius[-1] = 0.0006
        mesh = wrist + direction * t[:, None, None] + radius[..., None] * basis
        q = grid(*mesh.shape[:2])
        mesh = smooth_n(mesh.reshape(-1, 3), smooth(q, mesh.size // 3), 2)
        mesh = settle(body, mesh, q).reshape(-1, len(a), 3)
        g.sheet("Glove", mesh, paint, KNIT)
        for row in mesh[[0, 1, 2]]:
            g.tube("Glove rib", np.vstack([row, row[0]]), 0.0039, paint * 0.74, KNIT, n=8)
