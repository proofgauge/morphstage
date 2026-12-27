"""Cloth, belts, hair, sandals. Material zones share their seam vertices."""

from functools import lru_cache

import numpy as np
from numpy import array as V
from numpy import cos, pi, sin
from scipy.spatial import ConvexHull

from cut import BAND, CIRC, SKIRT, SLEEVE, UP, N, pattern, tunic
from forge import (
    BRASS,
    DARK,
    DYES,
    SKIN,
    WOOL,
    X,
    Y,
    Z,
    circle,
    rgb,
    soft,
    vec,
)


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
    beard = (
        soft(0.018, -0.024, y - 1.23 * x) * soft(0.119, 0.092, y) * soft(0.052, 0.078, z + 1.2 * x)
    )
    beard *= soft(0.01, -0.006, y - 0.54 * x) * (1.0 - lips) * soft(0.004, 0.04, z)
    scalp = soft(0.052, 0.028, z - 0.94 * (y - 0.113)) * soft(-0.008, 0.056, y)
    sideburn = soft(0.042, 0.074, x) * soft(0.08, 0.052, z) * soft(0.015, 0.092, y)
    hair = rgb("433127") * (1.0 - w.old) + rgb("776b5d") * w.old
    shadow = [0.22, 0.88, 0.42, 0.94, 0.3, 0.24, 0.6, 0.77, 0.29, 0.1, 0.18, 0.55, 0.8][w.idx]
    amount = head * np.maximum.reduce([brow * 0.93, beard * shadow, scalp, sideburn])
    col += lips[:, None] * (rgb("88473c") - col)
    col += amount[:, None] * (hair * (0.35 + grain[:, None] ** 3 * 0.68) - col)
    col[w.a["masks"]["eye"]] = rgb("c5ad93")
    col[w.a["masks"]["iris"]] = rgb("463324")
    col[w.a["masks"]["pupil"]] = rgb("1c1411")
    return col


def zone(g, title, v, q, color, mat, uv):
    used, indices = np.unique(q.reshape(-1), return_inverse=True)
    g.add(title, v[used], indices.reshape(-1, 4), color[used], mat, uv)


def clothes(g, m):
    w = m.w
    i = w.idx
    g.frame(kind="skin")
    g.add("Body", m.body, w.geom, skin(w), 0, w.a["uvs"][w.geom])
    (v, q, uv), outer = tunic(m)
    keep = pattern()[1]
    torso = N * (BAND + SKIRT + 1)
    raw = keep[q]
    rows = raw // N
    sleeve = (raw >= torso).any(1)
    arm = np.maximum(0, raw - torso) % (SLEEVE * CIRC) // CIRC
    active = ~sleeve | (arm.max(1) < (16 if w.guard else 12))
    neck = keep < N * 5
    u = keep[neck] / N
    v[neck] += m.r[1, :, 1] * (0.012 + 0.007 * cos(3 * np.floor(u) + 0.71 * sin(12 * u)))[:, None]
    h = rows.mean(1)
    skirt = (h - BAND) / SKIRT
    linen = rgb(DYES[i])
    dye = np.broadcast_to(linen, v.shape).copy()
    # Dark woven edge, faded by dust at the bottom.
    row = keep // N
    armrow = np.maximum(0, keep - torso) % (SLEEVE * CIRC) // CIRC
    band = (row == BAND + SKIRT - 3) | (row == BAND + SKIRT - 5)
    band &= keep < torso
    band |= (keep >= torso) & (armrow == (13 if w.guard else 10))
    dye[band] *= V([0.44, 0.41, 0.37])
    dust = soft(BAND + SKIRT - 10, BAND + SKIRT, row) * (keep < torso)
    dye += dust[:, None] * 0.28 * (rgb("bb9977") - dye)
    # Belt and reinforced borders are built into the fit. Separate pieces
    # share only the edge, with no hidden second skin under the mail.
    belt = (h >= 30) & (h < 35) & ~sleeve
    mail = (
        ((~sleeve & ((h < 30) | (skirt < 0.33))) | (sleeve & (arm.max(1) < 7)))
        & ~belt
        & ~np.full(len(h), w.guard)
    )
    seam = (h < 5) & ~sleeve
    mail &= ~seam
    woven = active & ~mail & ~belt & ~seam
    uv = uv.copy()
    uv[~sleeve, :, 0] *= 1.13
    uv[~sleeve, :, 1] *= 1.05
    uv[sleeve] *= [0.55, 0.58]
    g.frame(kind="cloth")
    zone(g, "Wool tunic", v, q[woven], dye, 1, uv[woven])
    zone(
        g,
        "Bound collar",
        v,
        q[seam],
        (1.0 + 0.20 * cos(row[:, None] * 3)) * rgb("c1a477" if not w.guard else "a98b64"),
        2,
        uv[seam],
    )
    g.frame()
    if not w.guard:
        iron = np.tile(rgb(["777368", "777269", "817d73", "6b6960"][i % 4]), (len(v), 1))
        zone(g, "Hamata", v, q[mail], iron, 5, uv[mail])
    zone(
        g,
        "Belt",
        v,
        q[belt],
        np.tile(rgb(DARK if not w.guard else "7e5734"), (len(v), 1)),
        3,
        uv[belt],
    )
    return v, outer


def sandals(g, m):
    w = m.w
    g.frame()
    for j, side in [(58, -1), (62, 1)]:
        R = m.r[j]
        feet = (m.body[np.isin(w.labels, [j, j + 1])] - m.p[j]) @ R
        # Rounded hobnailed sole. Fit around the plantar outline.
        base = feet[:, 1].min()
        p = feet[feet[:, 1] < base + 0.067]
        angles = circle(56)
        z = (p[:, 2].max() + p[:, 2].min()) * 0.5
        o = V([p[:, 0].mean(), base, z])
        t = np.c_[sin(angles), cos(angles)]
        normals = (p - o)[:, [0, 2]] @ t.T
        support = normals.max(0) + 0.007
        width = np.min(support / (t @ t.T).clip(0.001), axis=1)
        rad = vec(t[:, 0] * width, 0, t[:, 1] * width)

        g.frame(m.p[j], R)
        sole = (
            o
            + rad[None] * V([0.001, 0.96, 1, 1, 0.97, 0.001])[:, None, None]
            + V([-0.016, -0.016, -0.014, -0.003, -0.0014, -0.0014])[:, None, None] * Y
        )
        g.sheet("Sole", sole, "493122", 3)
        g.tube("Welt", o + np.r_[rad, rad[:1]] - 0.006 * Y, 0.0018, "906344", 3, 6, Y, False)
        for k in range(0, len(rad), 4):
            g.bead(
                "Hobnail", o + 0.81 * rad[k] - 0.016 * Y, [0.0045, 0.0027, 0.0045], "61594a", 4, 6
            )
        for t0 in np.linspace(-0.082, 0.072, 5):
            g.bead("Hobnail", o + t0 * Z - 0.016 * Y, [0.0045, 0.0027, 0.0045], "716957", 4, 6)
        # Each cross-strap is a geodesic approximation over the convex
        # envelope of the foot. A ray in the local section sets clearance.
        leg = (m.body[w.labels == j - 1] - m.p[j]) @ R
        shell = np.r_[feet, leg[leg[:, 1] < 0.056]]
        hull = ConvexHull(shell).equations
        for pos, slope in [(0.077, 0.017), (0.057, -0.017), (0.034, 0.016), (0.016, -0.009)]:
            angle = np.linspace(-pi / 2, pi / 2, 24)[None]
            ray = vec(sin(angle), cos(angle), 0.0)
            line = (
                o
                + V([-0.0065, 0, 0.0065])[:, None, None] * Z
                + Z * (pos + 0.068 * m.kneel * (0.94 - 8 * pos) + slope * sin(angle))[..., None]
            )
            den = ray @ hull[:, :3].T
            reach = np.min(
                np.where(
                    den > 0.001, (0.006 - line @ hull[:, :3].T - hull[:, 3]) / den.clip(0.001), 1
                ),
                -1,
            )
            straps = line + reach[..., None] * ray
            g.sheet("Caliga straps", straps, "74452c", 3, False)
        # Heel counter, reinforced with narrow straps.
        theta = np.linspace(-1.54, 1.54, 26)[None, :]
        t = np.linspace(0, 1, 5)[:, None]
        # The heel cup narrows near the ankle.
        back = vec(
            (0.049 + 0.006 * t) * sin(theta),
            base * (1 - t) + 0.022 * t,
            -0.065 * cos(theta) - 0.005,
        )
        g.sheet("Heel counter", back, "553523", 3, False)
        # Back stay and ankle tie.
        a = circle(32)
        g.frame(m.p[j], m.r[j - 1])
        # Fit the ankle to a section of the posed tibia, independently of
        # flexion in the foot. Offset from the actual support lines.
        lower = (m.body - m.p[j]) @ m.r[j - 1]
        at = 0.060 + 0.098 * m.kneel
        pts = lower[(abs(lower[:, 1] - at) < 0.027) & (w.labels == j - 1)]
        axes = vec(sin(a), 0.0, cos(a))
        support = np.max(pts @ axes.T, axis=0) + 0.0038
        rr = np.min(support / (axes @ axes.T).clip(0.001), axis=1)
        cuff = rr[:, None] * axes
        g.sheet(
            "Ankle tie",
            cuff + np.linspace(at - 0.012, at + 0.012, 4)[:, None, None] * Y,
            "66412b",
            3,
        )
        g.bead("Ankle stud", cuff[8 * side] + Y * at, [0.004, 0.007, 0.007], BRASS, 4, 8)
        for h in [-1, 1]:
            top = cuff[h * 8] + Y * at
            end = m.r[j - 1].T @ R @ V([h * 0.056, base + 0.012, -0.007])
            path = np.linspace(end, top, 14)
            path[:, 0] += h * 0.019 * sin(np.linspace(0, pi, 14))
            g.sheet(
                "Ankle stays",
                path[:, None] + np.linspace(-0.006, 0.006, 3)[:, None] * Z,
                "65402c",
                3,
                False,
            )


def drape(g, m, v):
    w = m.w
    i = w.idx
    local = (v - m.p[1]) @ m.r[1] + UP * 0.097
    g.frame(m.p[1] - 0.097 * m.r[1, :, 1], m.r[1], "cloth")
    # Circled neck cloth, gathered at the right. Position is relative to
    # the spine so the shoulder clasp follows the torso through its pitch.
    col = WOOL[i]
    # The folded cloak first covers the back of both shoulders then drops
    # vertically, lagging at its free end. Gravity stays in world space.
    t = np.linspace(0, 1, 44)[:, None]
    s = np.linspace(-1, 1, 64)[None, :]
    fold = 0.017 * cos(6.15 * pi * s + 0.89 * t + 0.4 * m.seed) + 0.013 * sin(3 * pi * s + 1.8 * t)
    x = (0.219 + 0.081 * t) * s - 0.04 * (1 - t) + 0.014 * m.walk * sin(m.a - 2.3 * t) * t
    y = (
        0.553
        - 0.038 * s * s
        - (0.823 if not w.guard else 0.94) * t
        + 0.035 * t * s
        + 0.047 * t * s * s
        + 0.38 * t * fold
    )
    z = -0.192 - 0.083 * soft(0, 0.435, t) + fold + 0.019 * m.walk * t * sin(m.a - 2.1 * t)
    # Round the upper cloth into a yoke, match gravity below the blades.
    z += 0.012 * sin(4 * s + 0.6 * t) + 0.014 * t * cos(7 * s + m.seed)
    y += 0.011 * sin(9 * s + t * 3)
    z -= 0.024 * m.sit * t
    z += 0.03 * m.kneel * t
    # Drop behind seat when sitting. The lower edge gathers on the heels
    # in the kneeling pose.
    cape = vec(x, y, z)
    cape[:, :, 1] += 0.079 * t**3 * m.sit
    cape[:, :, 2] += m.lean * t * 0.655
    cape[:, :, 2] += soft(0.31, 0.0, t) * (0.041 + 0.036 * s * s)
    cape[:, :, 1] += 0.061 * soft(0.22, 0.0, t)
    cape[:, :, 0] -= 0.020 * sin(6 * s + 2 * t) * t
    # Lower hem settles over the raised soles when kneeling.
    cape[:, :, 2] -= 0.210 * m.kneel * soft(0.48, 0.86, t)
    cape[:, :, 1] += 0.122 * m.kneel * soft(0.68, 1.0, t)
    # Keep the yoke on the outer side of the shoulder blades.
    # Query the actual shirt along a smooth support envelope.
    cape[:, :, 1] -= 0.125 * m.sit * soft(0.54, 1.0, t)
    back = local[(local[:, 2] < -0.04) & (local[:, 1] > -0.48)]
    y0 = np.linspace(-0.55, 0.7, 145)
    wall = np.min(back[:, 2, None] + 1.03 * abs(back[:, 1, None] - y0), axis=0)
    zlim = np.interp(cape[:, :, 1], y0, wall) - 0.036
    cape[:, :, 2] = -np.logaddexp(-145 * cape[:, :, 2], -145 * zlim) / 145
    cape[:, :, 2] += 0.006 * sin(7 * pi * s + 0.61 * t) * soft(0.12, 0.49, t)
    dye = rgb(col) * np.ones_like(cape)
    dye[-4] *= 0.53
    dye[-2] *= 0.68
    g.sheet("Sagum" if not w.guard else "Shawl", cape, dye, 1, False)
    # Folded oblique shoulder band with a round pinned boss.
    t = np.linspace(0, 1, 27)[:, None]
    s = np.linspace(-1, 1, 12)[None, :]
    x = -0.157 + 0.048 * s - 0.018 * sin(pi * t)
    # Fit an oblique loop to the actual deltoid, with an outside margin
    # for the turned edge. Work in shoulder coordinates, not world Z.
    a = -1.03 + 2.355 * t
    ray = vec(0, cos(a), sin(a))
    start = vec(x, 0.419, 0.007)
    support = local[
        (local[:, 0] < -0.058) & (local[:, 1] > 0.32) & (local[:, 1] < 0.60) & (local[:, 2] < 0.21)
    ]
    distance = ((support - [0.0, 0.419, 0.007]) @ ray[:, 0].T).T
    margin = (distance[:, None, :] - abs(support[:, 0] - x[:, :, None]) * 0.64).max(2)
    radius = margin + 0.012 + 0.0047 * sin(11 * s + 4 * t) + 0.006 * soft(0.6, 1.0, t)
    strap = start + radius[..., None] * ray
    strap[0, :, 2] = -0.205 - 0.008 * cos(6 * s)
    strap[0, :, 1] = 0.557 + 0.012 * s
    strap[1] = 0.5 * (strap[0] + strap[2])
    # Sew the lower end into a leather backing under the disk.
    boss = V([-0.157, 0.451, max(0.181, strap[-4:, :, 2].max() + 0.004)])
    strap[-3:, :, 2] += np.linspace(0.2, 1.0, 3)[:, None] * (boss[2] - strap[-3:, :, 2])
    strap[-1, :, 1] = boss[1]
    g.sheet("Fold at shoulder", strap, col, 1, False)
    if not w.guard:
        g.k = "armor"
        g.tube("Clasp", [boss + 0.001 * Z, boss + 0.010 * Z], 0.031, BRASS, 4, 24)
        g.bead("Clasp centre", boss + 0.011 * Z, [0.02, 0.02, 0.007], "714f2d", 4, 16)
        g.ellipse("Pin rim", boss + 0.010 * Z, 0.027 * X, 0.027 * Y, 0.002, "dbb975", 4)
