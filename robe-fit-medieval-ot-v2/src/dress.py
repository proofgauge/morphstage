"""Composite patterns following the warp and the knee stations of the tunic."""

import numpy as np
from numpy import array as V
from numpy import cos, pi, sin

import mesh
from ancient import (
    ash,
    bark,
    copper,
    flax,
    gold,
    indigo,
    ink,
    lapis,
    madder,
    oat,
    purple,
    teal,
    umber,
    yellow,
)
from cut import UP, A, N, X, mix, sample_surface, soft, vec
from mesh import pole, tube, unit
from pattern import orb, strip
from pose import rx, spine


def cloth(m, r, c, lift=0.011):
    r, c = np.broadcast_arrays(r, c)
    p = sample_surface(m.outer, r, c)
    a = c * (2 * pi / N)
    # As the cloth turns onto the lap the outer face turns upward.
    lap = soft(36, 48, r) * soft(72, 59, r) * m.sit * soft(0.011, 0.843, cos(a))
    return p + np.asarray(lift)[..., None] * vec(
        sin(a), 0.928 * lap + 0.051, cos(a) * (1 - 0.41 * lap)
    )


def ribbon(m, key, row0, row1, tint, mat="Flax", lift=0.014, wave=0, center=0):
    r = np.linspace(row0, row1, max(3, round(abs(row1 - row0) + 1)))[:, None]
    c = np.arange(N)
    p = cloth(m, r + wave * cos(A - center), c, lift)
    strip(key, mat, p, tint, (1.56, 0.112), True)
    return p


def sash(m, color, material="Flax", thick=0.017):
    ribbon(m, "Sash", 30, 36, color, material, thick, 0.394)
    for r in [30.4, 35.3]:
        ribbon(
            m,
            "Piping",
            r,
            r + 0.378,
            gold if m.rich or material == "Trim" else oat,
            "Cord",
            thick + 0.002,
            0.394,
        )
    u, v = np.meshgrid(np.linspace(-1.0, 1.0, 9), np.linspace(0, 1, 27))
    x = 5 + v * (0.872 * sin(m.a - 2.43 * v) * m.walk + 1.071) + u * 2.673
    p = cloth(m, 33 + 22 * v, x, thick + 0.01 + 0.003 * cos(u * 6))
    strip("SashEnds", material, p, color, (0.06, 0.375))
    tube("SashEnds", "Cord", p[-1], 0.0024, oat, 5)


def circles(n, p, r, color, mat="Gold", orientation=None, thick=0.002):
    if orientation is None:
        orientation = np.eye(3)
    a = np.linspace(0, 2 * pi, 28)
    tube(n, mat, vec(r * cos(a), r * sin(a), 0) @ orientation.T + p, thick, color, 7)


def hemcord(name, line, tint, r=0.0023):
    tube(name, "Cord", np.vstack([line, line[0]]), r, tint, 6)


def stripe(m):
    # Bands alternate with nested chevrons, in the warp direction.
    i, j = np.meshgrid(np.linspace(0, N, 281), np.linspace(0, 1, 116))
    phase = i * 2 * pi / N
    start = (
        4 + 23 * (0.5 + 0.5 * sin(phase))
        if m.name == "caravan"
        else 32 + 2.15 * cos(phase)
    )
    # The carrier is a diagonal half mantle over a complete sleeved base.
    start = np.maximum(start, 23 * soft(0.559, 0.808, np.abs(sin(phase))))
    row = start + (84.3 - start) * j
    u = i + 0.97 * j
    p = cloth(m, row, u, 0.012 + 0.0027 * cos(phase * 13))
    pitch = 16 if m.name == "caravan" else 14
    x = u * pitch / N
    xx = abs(x % 1 - 0.5)
    y = j * (13 if m.name == "caravan" else 8) + xx * 1.844
    c = np.zeros_like(p) + oat
    c[(xx > 0.399) & (xx < 0.459)] = bark
    c[(xx > 0.459)] = flax
    active = xx <= 0.4
    c[active & (y % 1 < 0.414)] = madder
    c[active & (y % 1 > 0.57) & (y % 1 < 0.93)] = teal
    c[active & (np.floor(x) % 4 == 1) & (y % 1 < 0.414)] = indigo
    c[active & (np.floor(x) % 3 == 2) & (y % 1 > 0.57) & (y % 1 < 0.93)] = yellow
    c[(j < 0.02) | (j > 0.976)] = umber
    strip("Chevron", "Wool", p, c, (1.538, 1.336))
    for r in [0, -1]:
        tube("Selvedge", "Flax", p[r], 0.0033, flax)
    if m.name == "caravan":
        for j in [0, 1]:
            c = np.linspace(-17, 17, 32) + 56 * j
            r = 3 + 6 * soft(7, 16, abs(c - 56 * j))
            tube("Cord", "Cord", cloth(m, r, c, 0.021), 0.004, flax)
        orb("Toggle", cloth(m, 8, -9, 0.031), [0.026, 0.044, 0.021], umber, "Wood")


def kilt(m):
    u, v = np.meshgrid(np.linspace(-1, 1, 193), np.linspace(0, 1, 63))
    r = 32 + v * (50 - 6 * cos(u * pi))
    c = u * N / 2
    offset = 0.013 + 0.002 * cos(11 * pi * u)
    if m.name != "linen":
        offset += v * 0.007 * (1 + cos(2 * pi * u * 35))
    p = cloth(m, r, c, offset)
    strip("Kilt", "Flax", p, flax, (1.71, 0.72))
    tube("Kilt", "Flax", p[-1], 0.0041, oat, 6)
    width = 13 if m.name != "regalia" else 10
    u, v = np.meshgrid(np.linspace(-1, 1, 57), np.linspace(0, 1, 37))
    fold = u * (4 + width * v)
    if m.name == "linen":
        fold += 8 - 13 * v
    r = 33 + v * (47 - 5 * abs(u))
    fabric = cloth(m, r, fold, 0.035 + 0.0048 * cos(15 * pi * u))
    c = np.broadcast_to(flax, fabric.shape).copy()
    c[abs(u) > 0.926] = m.trim
    strip("Pleats", "Flax", fabric, c, (0.384, 0.534))
    for j in [0, -1]:
        tube("Turn", "Cord", fabric[:, j], 0.0027, umber if m.name == "linen" else gold)
    if m.name == "regalia":
        panel = cloth(m, r, u * (3 + 2 * v), 0.048)
        strip("Tab", "Gold", panel, gold, (0.104, 0.619))
        for j in range(3, 34, 3):
            strip(
                "Enamel",
                "Gold",
                panel[j : j + 2, 5:-5] + [0, 0, 0.0021],
                lapis if j % 2 else teal,
            )
        orb("Seal", cloth(m, 31, 0.263, 0.061), [0.04, 0.039, 0.012], gold, "Gold")
    if m.name != "linen":
        for ori in [0, 56]:
            t, v = np.meshgrid(np.linspace(-1, 1, 62), np.linspace(0, 1, 22))
            cols = ori + t * (13 + 3.6 * v)
            r = 2.8 + v * (11.751 - 8.63 * t * t)
            p = cloth(m, r, cols, 0.019 + 0.005 * v)
            c = V(
                [
                    gold,
                    teal,
                    teal,
                    gold,
                    lapis,
                    lapis,
                    lapis,
                    gold,
                    gold,
                    madder,
                    madder,
                    gold,
                    teal,
                    teal,
                    gold,
                    lapis,
                    lapis,
                    lapis,
                    gold,
                    teal,
                    gold,
                    gold,
                ]
            )
            strip("Collar", "Gold", p, c[:, None, :], (0.419, 0.164))
            for q in p[-1, 2::4]:
                orb("Bead", q, 0.0056, gold, "Gold", 8)
        ribbon(m, "Band", 28, 32, gold, "Gold", 0.021)
        ribbon(m, "Band", 29, 30, m.trim, "Flax", 0.025)
    else:
        ribbon(m, "Binding", 30, 35, umber, "Flax", 0.021)
        tube(
            "Join",
            "Cord",
            cloth(m, np.linspace(33, 74, 21), np.linspace(7, -5, 21), 0.045),
            0.004,
            ash,
        )


def tassel(m, c, blue=True):
    x = cloth(m, 82, c, 0.024)
    for j in range(4):
        end = x + [0.007 * (j - 1.5), -0.076 + 0.005 * cos(j + c), 0.0013 * j]
        tube(
            "Tassels",
            "Cord",
            [x, x + [0, -0.018, 0], end],
            0.0023,
            indigo if j == 0 and blue else oat,
        )
    orb("Knot", x - [0, 0.023, 0], 0.0077, flax, "Cord", 9)


def blanket(m):
    u, v = np.meshgrid(np.linspace(-1, 1, 88), np.linspace(0, 1, 48))
    for j in [0, 56]:
        edge = (16 + 0.32 * sin(v * pi)) if m.name != "crook" else 13
        c = j + u * edge
        r0 = 5 + 7 * abs(u)
        r1 = (68 if j else 57) + 11 * u
        r = r0 + v * (r1 - r0)
        if m.name == "crook":
            r1 = 32 + 7 * u
            r = r0 + v * (r1 - r0)
        p = cloth(m, r, c, 0.014 + 0.004 * sin(23 * u + 3 * v))
        color = np.zeros_like(p) + (oat * 0.592 if m.name != "crook" else umber)
        color[(abs(u) > 0.844) & (abs(u) < 0.961)] = (
            indigo if m.name == "wool" else ash * 0.8
        )
        color[(v > 0.83) & (v < 0.886)] = m.trim
        strip("FoldedWool", "Felt", p, color, (0.514, 0.873))
        for x in p[-1, 1::3]:
            tube(
                "Tufts",
                "Cord",
                [x, x + [0.002, -0.023, 0.005], x + [0.003, -0.047, 0.004]],
                0.002,
                oat,
                4,
            )
    for c in [12, 43, 68, 100]:
        tassel(m, c)
    if m.name == "crook":
        u, v = np.meshgrid(np.linspace(-1, 1, 11), np.linspace(0, 1, 55))
        p = cloth(m, 3 + 39 * v, -11 + v * (26 - 9 * m.sit) + u * 1.403, 0.031)
        strip("Strap", "Leather", p, bark, (0.04, 0.681))
        x = cloth(m, 44, 14 - m.sit * 9, 0.057)
        orb("Scrip", x, [0.071, 0.092, 0.054], umber, "Leather", 21)
        orb("Flap", x + [0, 0.027, 0.019], [0.069, 0.052, 0.042], bark, "Leather", 21)
        orb("Knot", x + [0, 0.006, 0.062], 0.009, oat, "Wood")


stones = V(
    [
        [0.722, 0.064, 0.04],
        [0.938, 0.558, 0.033],
        [0.036, 0.479, 0.215],
        [0.072, 0.616, 0.618],
        [0.036, 0.135, 0.775],
        [0.932, 0.89, 0.729],
        [0.95, 0.325, 0.103],
        [0.474, 0.154, 0.126],
        [0.404, 0.081, 0.477],
        [0.423, 0.715, 0.454],
        [0.064, 0.058, 0.046],
        [0.579, 0.126, 0.061],
    ]
)


def ephod(m):
    # A seamless blue robe underneath the front and back panels.
    ribbon(m, "BlueRobe", 22.5, 81, lapis, "Wool", 0.009)
    for s in [-1, 1]:
        for j in [0, 56]:
            v = np.linspace(0, 1, 40)[:, None]
            u = np.linspace(-1, 1, 19)
            notch = soft(0.379, 0.656, v)
            c = j + s * (8 - 1.227 * v) + u * (3.363 + 3 * notch)
            p = cloth(m, 2.1 + v * 42, c, 0.018)
            strip("Ephod", "Trim", p, oat, (0.147, 0.474))
            for i in [0, -1]:
                tube("Wire", "Gold", p[:, i], 0.0026, gold)
            if j == 0:
                q = p[4, 8] + [0, 0.009, 0.008]
                orb("ShoulderStone", q, [0.023, 0.014, 0.023], ink, "Gold", 18)
                circles("Mount", q, 0.025, gold, "Gold", rx(0.981))
        # bridge the shoulder
        t = np.linspace(0, pi, 24)[:, None]
        w = np.linspace(-0.031, 0.031, 11)
        p = spine(m, 0.545 + 0.026 * sin(t), s * 0.116 + w, 0.114 * cos(t))
        strip("Epaulette", "Trim", p, flax, (0.083, 0.352))
    for j in [0, 56]:
        ribbonpatch(m, j, 12, 45, 12, 0.022, teal, "Weft", "Flax")
        for s in [-1, 1]:
            ribbonpatch(m, j + s * 10.43, 12, 45, 1.36, 0.026, madder, "Stripe", "Gold")
            ribbonpatch(m, j + s * 8.89, 12, 45, 0.328, 0.026, gold, "Stripe", "Gold")
    ribbon(m, "Girdle", 29.1, 36, flax, "Trim", 0.032, 0.287)
    # The centre of the square follows the sternal panel and rotates as a single piece.
    q = cloth(m, 16.53, 0, 0.077)
    rot = rx(m.q[2] * 0.717)

    def place(x, y, z=0):
        return q + V([x, y, z]) @ rot.T

    u, v = np.meshgrid(np.linspace(-1, 1, 13), np.linspace(1, -1, 13))
    patch = q + vec(0.101 * u, 0.101 * v, 0) @ rot.T
    strip("Breastpiece", "Trim", patch, flax, (0.234, 0.232))
    for s in [-1, 1]:
        for j in [0.102, 0.095]:
            pole("Frame", "Gold", place(-j, j * s), place(j, j * s), 0.0036, gold)
            pole("Frame", "Gold", place(j * s, -j), place(j * s, j), 0.0036, gold)
        for h in [-1, 1]:
            corner = place(0.105 * s, 0.105 * h)
            circles("Ring", corner, 0.009, gold, orientation=rot)
            top = cloth(m, 4 if h == 1 else 30, s * (9.2 if h == 1 else 11), 0.036)
            line = mix(corner, top, np.linspace(0, 1, 9)[:, None])
            line[:, 1] -= 0.012 * sin(np.linspace(0, pi, 9))
            tube(
                "Chain",
                "Gold" if h == 1 else "Cord",
                line,
                0.0038,
                gold if h == 1 else lapis,
                8,
            )
            for j in range(0, 9, 2):
                orb("Link", line[j], 0.0047, gold if h > 0 else lapis, "Gold", 8)
    for j, col in enumerate(stones):
        x = (j % 3 - 1) * 0.062
        y = (1.5 - j // 3) * 0.047
        o = place(x, y, 0.003)
        orb("Setting", o, [0.024, 0.019, 0.008], gold, "Gold", 16, rot)
        orb(
            f"Gem{j + 1:02d}",
            place(x, y, 0.009),
            [0.018, 0.014, 0.011],
            col,
            "Jewel",
            14,
            rot,
        )
        orb("Glint", place(x - 0.007, y + 0.005, 0.0177), 0.0018, flax, "Jewel", 8)
    ribbon(m, "LowerBraid", 78.2, 81, flax, "Trim", 0.014)
    for j in range(40):
        a = j * 2 * pi / 40
        anchor = cloth(m, 81, j * N / 40, 0.021)
        tip = anchor + [m.walk * 0.011 * cos(m.a - 1.2 + a), -0.034, 0.004 * cos(a)]
        pole("Suspension", "Cord", anchor, tip, 0.0025, gold, 6)
        if j % 2:
            col = [purple, madder, lapis][(j // 2) % 3]
            orb("Fruit", tip, [0.016, 0.023, 0.016], col, "Wool", 12)
            orb("Bud", tip - 0.023 * UP, 0.0058, col, "Flax", 9)
        else:
            mesh.lathe(
                "Bell",
                "Gold",
                tip,
                [
                    (0.004, 0.014),
                    (0.017, 0.013),
                    (0.016, 0.01),
                    (0.014, -0.003),
                    (0.009, -0.013),
                    (0.002, -0.016),
                ],
                gold,
                12,
                rx(-pi / 2),
            )
            orb("Clapper", tip - 0.017 * UP, 0.0056, umber, "Gold", 10)


def ribbonpatch(m, c, lo, hi, width, d, col, n, mat):
    v = np.linspace(lo, hi, round(hi - lo) + 1)[:, None]
    u = np.linspace(-width, width, round(width * 2) + 4)
    strip(n, mat, cloth(m, v, c + u, d), col, (0.032 * width, 0.016 * (hi - lo)))


def armour(m):
    # Staggered rows of lames padded away from the torso.
    for j in [0, 56]:
        ribbonpatch(m, j, 5, 42, 13, 0.013, bark, "Backing", "Leather")
        for i in range(9):
            for k in range(10):
                r = 6.51 + i * 3.865
                c = j + (k - 4.5 + 0.399 * (i % 2)) * 2.342
                u, v = np.meshgrid(np.linspace(-1, 1, 5), np.linspace(0, 1, 5))
                p = cloth(
                    m,
                    r + v * (4.659 - 0.651 * u * u),
                    c + u * 1.164,
                    0.028 + 0.007 * v - 0.004 * u * u,
                )
                strip(
                    "Scales",
                    "Gold",
                    p,
                    copper * (0.791 + 0.172 * cos(i * 12 + k * 2.2)),
                    (0.027, 0.049),
                )
                if i in (1, 4, 7):
                    orb("Rivet", p[2, 2], 0.0029, gold, "Gold", 6)


def drape(m):
    warrior = m.role == "soldier"
    g = m.group
    if g == "assyria":
        # A broad triangular fold. Each group of cords begins on a distinct warp.
        u, v = np.meshgrid(np.linspace(-1, 1, 146), np.linspace(0, 1, 42))
        c = u * N / 2
        a = u * pi
        r0 = 24 + 7 * sin(a - 0.58)
        r0 = np.maximum(r0, 23 * soft(0.486, 0.833, abs(sin(a))))
        r = r0 + v * (38 + 11 * cos(a - 0.81)) * (0.52 if warrior else 1)
        p = cloth(m, r, c, 0.023 + 0.005 * sin(17 * a - v))
        color = np.broadcast_to((oat if not warrior else umber) * 0.82, p.shape).copy()
        color[(v < 0.15) | (v > 0.876)] = m.trim
        color[(v > 0.824) & (v < 0.874)] = m.base
        for j in [0.318, 0.472, 0.631]:
            color[(v >= j) & (v < j + 0.023)] = m.base
        strip("Shawl", "Wool", p, color, (1.618, 0.625))
        for pt in p[-1, ::2]:
            tube(
                "Fringe",
                "Cord",
                [pt, pt - 0.033 * UP, pt - 0.071 * UP + 0.004 * X],
                0.0034,
                oat,
                5,
            )
        for k in range(0, 146, 5):
            orb("Rosette", p[4, k], 0.008, gold, "Gold", 8)
    elif g == "babylon":
        # The palette and stepped selvedge are a design analogy to glazed brick.
        for j in [0, 56]:
            ribbonpatch(m, j, 4, 80, 9.187, 0.021, m.trim, "Stole", "Flax")
            ribbonpatch(m, j, 4, 80, 8.129, 0.025, m.base, "Stole", "Wool")
            for i in range(8):
                u, v = np.meshgrid(np.linspace(-1, 1, 31), np.linspace(-1, 1, 8))
                c = j + 7.811 * u
                row = 9.38 + 9.477 * i - 1.191 * np.floor(3 * abs(u)) + v * 0.862
                q = cloth(m, row, c, 0.034)
                strip(
                    "Steps",
                    "Gold" if not warrior else "Flax",
                    q,
                    m.trim,
                    (0.217, 0.047),
                )
                if i % 2 == 1:
                    orb(
                        "Boss",
                        cloth(m, 9.31 + 9.477 * i, j, 0.039),
                        [0.019, 0.022, 0.007],
                        gold,
                        "Gold",
                        10,
                    )
        for r, c1 in [(69, m.trim), (72, m.base * 0.439), (75, oat), (83, m.trim)]:
            ribbon(m, "Border", r, r + 1.368, c1, "Flax", 0.0043)
    elif g == "persia":
        for j in [0, 56]:
            u, v = np.meshgrid(np.linspace(-1, 1, 141), np.linspace(0, 1, 55))
            c = j + u * 24
            r = 32 + v * (49 - 8 * abs(u))
            p = cloth(m, r, c, 0.017 + 0.012 * v * (1 + cos(8 * u * pi + v * 2)))
            dye = np.zeros_like(p) + m.base * 1.073
            dye[(v > 0.913) | (abs(u) > 0.944)] = m.trim
            dye[(v > 0.951) & (v < 0.987)] = m.base
            strip("Fan", "Wool", p, dye, (0.792, 0.826))
            for ix in range(8, 140, 17):
                tube("Stitch", "Flax", p[:, ix], 0.0017, m.trim, 5)
        for s in [-1, 1]:
            q = m.sleeves[s][15:].copy()
            t = np.linspace(0, 1, len(q))[:, None]
            q[:, :, 1] -= (
                soft(0.021, 0.89, t)
                * 0.177
                * soft(0.071, -0.018, q[:, :, 1] - q[:, :, 1].mean(1)[:, None])
            )
            q += unit(q - q.mean(1)[:, None, :]) * 0.027
            strip("Wing", "Wool", q, m.base, (0.61, 0.461), True, False)
            strip(
                "WingEdge",
                "Trim",
                q[-4:] + unit(q[-4:] - q[-4:].mean(1)[:, None, :]) * 0.002,
                flax,
                (0.72, 0.046),
                True,
                False,
            )
    else:
        for j in [0, 56]:
            ribbonpatch(m, j, 2, 78, 5, 0.019, madder, "Tablet", "Wool")
            ribbonpatch(m, j, 2, 78, 2, 0.027, flax, "Tablet", "Trim")
        ribbon(m, "Lining", 72, 84, flax, "Trim", 0.028)
    if not warrior:
        sash(m, m.trim, "Flax", 0.039)


def dress(m):
    if m.group == "levant":
        stripe(m)
    elif m.group == "egypt":
        kilt(m)
    elif m.name == "ephod":
        ephod(m)
    elif m.name == "priest":
        sash(m, madder)
        for r, c in [(31, indigo), (32, flax), (34, purple)]:
            ribbon(m, "Embroidered", r, r + 0.564, c, "Flax", 0.023, 0.39)
    elif m.name in ["wool", "crook"]:
        blanket(m)
    elif m.name == "repair":
        for c in [12, 43, 68, 100]:
            tassel(m, c)
        ribbon(m, "Seam", 72, 74, indigo, lift=0.006)
    elif m.name == "guard":
        armour(m)
    else:
        drape(m)
