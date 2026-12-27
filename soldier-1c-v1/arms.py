"""Suspended kit. Delayed angular responses evaluated in continuous time."""

import numpy as np
from numpy import array as V
from numpy import cos, pi, sin

from forge import (
    BONE,
    BRASS,
    DARK,
    HIDE,
    IRON,
    X,
    Y,
    Z,
    circle,
    rgb,
    rx,
    ry,
    rz,
    soft,
    unit,
    vec,
)


def sword(g, m, small=False):
    w = m.w
    s = 1 if small else -1
    if w.chief:
        s = -s
    sway = 0.078 * m.walk * sin(m.a - 0.9) + 0.008 * sin(6 * m.t)
    back = 0.24 + 0.10 * (not small) + sway
    base = m.p[0] + [s * 0.276, 0.013, 0.043]
    g.frame(base, rx(back) @ rz(-0.016 * s) @ ry(0.5 * pi * s))
    depth = (0.251 if small else 0.585) / w.scale
    width = 0.034 if small else 0.0435
    hilt = "Pugio" if small else "Gladius"
    scab = hilt + " scabbard"
    tang = vec(0.0, -depth * V([0.0, 0.49, 0.78, 0.94, 1]), 0.0)
    a = circle(16)
    r = V([1.0, 0.89, 0.94, 0.42, 0.05])[:, None]
    cover = tang[:, None] + vec(width * r * sin(a), 0.0, 0.015 * r * cos(a))
    g.sheet(scab, cover, "602f20" if small else "55321f", 3)
    # A separate tapered blade inside the scabbard. Translate along
    # local +Y when displaying the unsheathed piece.
    length = depth - 0.010 / w.scale
    t = V([0, 0.08, 0.52, 0.72, 0.87, 1.0])[:, None]
    blade = vec(
        (width - 0.009) * sin(a) * V([1, 1, 0.85, 0.83, 0.50, 0.004])[:, None],
        -t * length,
        0.0048 * cos(a) * (1.0 - t**5),
    )
    g.sheet(hilt + " blade", blade, "9f9a8f", 6)
    for side in (-1, 1):
        g.tube(scab + " edging", cover[:, 4 if side > 0 else 12], 0.0028, BRASS, 4, 7)
    for z, rad in [(0.0, 1), (-0.082, 0.985), (-0.18, 0.965), (-0.78, 0.94), (-0.935, 0.465)]:
        g.ellipse(
            scab + " mounts",
            Y * z * depth,
            X * (width + 0.002) * rad,
            Z * 0.017 * rad,
            0.0034,
            BRASS,
            4,
            22,
        )
    g.bead(scab + " tip", -depth * Y, 0.008, BRASS, 4, 9)
    g.bead(hilt + " crossguard", Y * 0.012, [width + 0.006, 0.022, 0.023], DARK, 3, 14)
    h = 0.127 if small else 0.159
    g.tube(
        hilt + " grip",
        [0.013 * Y, 0.045 * Y, (h - 0.038) * Y, (h - 0.011) * Y],
        [0.018, 0.014, 0.013, 0.016],
        BONE,
        7,
        14,
    )
    for dy in np.linspace(0.035, h - 0.028, 6):
        g.ellipse(hilt + " grip ribs", dy * Y, X * 0.014, Z * 0.014, 0.0029, "a1875f", 7, 14)
    g.bead(
        hilt + " pommel",
        Y * h,
        [0.026, 0.025, 0.023] if small else [0.036, 0.031, 0.030],
        HIDE,
        7,
        14,
    )
    g.bead(hilt + " finial", Y * (h + 0.029), 0.008, BRASS, 4, 9)
    g.frame(m.p[0])
    g.tube(
        scab + " hanger",
        [[s * 0.215, 0.131, 0.016], [s * 0.228, 0.081, 0.02], [s * 0.276, 0.007, 0.042]],
        0.012,
        DARK,
        3,
        9,
    )


def belt(g, m, v):
    w = m.w
    # Plates follow the fitted waist contour. Carry the same frame into
    # scabbard sway so the suspension never changes sides.
    g.frame(m.p[1] - 0.097 * m.r[1, :, 1], m.r[1])
    h = 0.149 + 0.073 * m.sit
    for j in range(-6, 7):
        phi = j * 0.23
        p = V([0.212 * sin(phi), h, 0.216 * cos(phi) + 0.019])
        if w.guard:
            continue
        g.box("Belt plates", p, [0.044, 0.048, 0.009], "987044", 4, ry(phi))
        g.bead(
            "Belt bosses",
            p + 0.006 * V([sin(phi), 0, cos(phi)]),
            [0.009, 0.011, 0.004],
            "c59a60",
            4,
            9,
            ry(phi),
        )
    if w.guard:
        g.ellipse("Knot", V([-0.075, h, 0.221]), 0.021 * X, 0.018 * Y, 0.009, DARK, 3)
        return
    g.box("Buckle", [0, h, 0.242], [0.072, 0.056, 0.009], "bd9258", 4)
    g.box("Buckle face", [0, h, 0.25], [0.054, 0.038, 0.006], DARK, 3)
    g.bead("Buckle stud", [0, h, 0.255], [0.011, 0.011, 0.005], BRASS, 4, 10)
    if m.sit:
        return
    g.frame()
    phi = m.a
    # Five tassets. The straight top of each follows the belt, the
    # lower end follows the passing thigh with a progressive delay.
    for j in range(5):
        y = np.linspace(0, 1, 22)
        u = (j - 2) * 0.037
        q = v - m.p[0]
        dy = 0.258 + 0.046 * cos((j - 2) * 0.82)
        x = u + 0.017 * y * m.walk * sin(phi - 1.63 * y) + 0.003 * j * y
        yy = 0.142 - dy * y
        z = 0.239 - 0.032 * y + 0.017 * m.walk * y * sin(phi - 0.91 - 0.3 * y)
        # Raise forward on a high knee.
        q = q[(abs(q[:, 0] - u) < 0.068) & (q[:, 2] > 0.06)]
        bound = np.max(q[:, 2, None] - 1.08 * abs(q[:, 1, None] - yy), axis=0)
        z = np.logaddexp(100 * z, 100 * (bound + 0.015 + 0.019 * y**6)) / 100
        line = m.p[0] + vec(x, yy, z)
        g.sheet(
            "Apron strips",
            line[:, None, :] + np.linspace(-0.014, 0.014, 5)[None, :, None] * X,
            "623c29",
            3,
            False,
        )
        for k in range(2, 22, 3):
            g.bead("Apron bosses", line[k] + 0.003 * Z, [0.009, 0.009, 0.004], BRASS, 4, 8)
        g.bead("Pendant", line[-1] - 0.012 * Y + 0.004 * Z, [0.014, 0.022, 0.004], "a9824a", 4, 10)


def shield(g, m):
    i = m.w.idx
    angle = 0.44 + 0.052 * sin(m.t * 6) + 0.115 * m.walk * sin(m.a - 1.31)
    R = ry(angle) @ rx(0.023 + 0.04 * m.walk * sin(m.a - 0.89))
    p = m.grips[1]
    g.frame(p, R)
    a = circle(88)[None, :]
    t = np.linspace(0.0004, 1, 21)[:, None]
    u = t * sin(a)
    v = t * cos(a)
    # Convex oval board, not a curved rectangular legionary shield.
    plate = vec(0.295 * u, 0.492 * v, 0.201 - 0.078 * u * u - 0.021 * v * v)
    paint = [
        "663827",
        "46524b",
        "74493b",
        "5b4933",
        "49494a",
        "765a38",
        "39454a",
        "756043",
        "633d30",
        "574538",
        "804635",
        "596257",
        "414949",
    ][i]
    color = rgb(paint) * np.ones_like(plate)
    # Aged paired branches. Irregular pigment loss is locked to the board.
    if i % 3 == 1:
        color[:, ::11] *= 1.39
        color[-7] = rgb("af905b")
    if i % 3 == 2:
        color[-6:-4] *= 1.26
        color[8] *= 0.49
    color[-2] = rgb("9e7641")
    color[-4] *= 0.69
    g.sheet("Oval board", plate, color, 7)
    g.sheet("Board back", plate - 0.019 * Z, "795336", 7)
    g.sheet("Rim", np.stack([plate[-1], plate[-1] - 0.019 * Z]), "483321", 3)
    g.tube("Rawhide edging", np.r_[plate[-1], plate[-1, :1]], 0.009, "ad8052", 3, 8, Z, False)
    for z in [-0.084, 0.084]:
        g.tube("Shield yoke", [[0, z, 0], [0, z, 0.19]], 0.014, "593c27", 7)
    g.tube("Grip", [[0, -0.098, 0], [0, 0.098, 0]], 0.011, "62472e", 3)
    g.bead("Boss flange", [0, 0, 0.201], [0.108, 0.108, 0.012], "97754d", 4, 26)
    g.bead("Umbo", [0, 0, 0.20], [0.084, 0.084, 0.081], "65635b", 6, 32)
    for a0 in circle(8):
        g.bead("Boss nails", [0.095 * sin(a0), 0.095 * cos(a0), 0.21], 0.006, BRASS, 4, 8)

    def face(x, y):
        return vec(x, y, 0.205 - 0.078 * (x / 0.295) ** 2 - 0.021 * (y / 0.492) ** 2)

    for s in [-1, 1]:
        g.tube("Spine", face(0, s * np.linspace(0.09, 0.45, 12)), 0.008, "9f784d", 4)
        for h in [-1, 1]:
            t = np.linspace(0, 1, 19)
            y = h * (0.056 + 0.264 * t)
            x = s * (0.085 + 0.1 * sin(2.2 * t))
            g.tube("Arc", face(x, y), 0.004, "ba955b", 1, 7, Z)
            for k in range([6, 4, 5][i % 3]):
                x0 = x[k * 2 + 2]
                y0 = y[k * 2 + 2]
                a = np.linspace(0, 1, 9)[:, None]
                b = np.linspace(-1, 1, 4)
                u = x0 - s * (0.08 * a + 0.012 * sin(pi * a) * b)
                v = y0 + h * (0.09 * a - 0.014 * sin(pi * a) * b)
                g.sheet("Leaves", face(u, v), ["a48753", "977843", "c8ac71"][i % 3], 1, False)
    return p, R[:, 1], 0.011


def lamp(g, m):
    p = m.grips[1]
    g.frame(p)
    g.tube("Lamp grip", [[0, -0.063, 0], [0, 0.064, 0]], 0.01, DARK, 7)
    g.tube("Bracket", [[0, 0.063, 0], [0, 0.083, 0], [0, 0.096, 0.07]], 0.007, BRASS, 4)
    center = V([0, 0.109, 0.078])
    g.bead("Oil lamp", center, [0.042, 0.018, 0.048], "a06139", 1, 20)
    g.tube(
        "Spout",
        [center + 0.034 * Z, center + 0.072 * Z + 0.01 * Y],
        [0.019, 0.013],
        "b36939",
        1,
        14,
    )
    g.ellipse("Lamp mouth", center + 0.018 * Y, 0.012 * X, 0.012 * Z, 0.003, "8a462b", 1, 16)
    g.bead("Lamp wick", center + 0.072 * Z + 0.022 * Y, 0.006, DARK, 0)
    g.bead("Lamp flame", center + 0.072 * Z + 0.042 * Y, [0.008, 0.019, 0.007], "ffad35", 8)
    return p, Y, 0.01


def long_arm(g, m):
    p = m.grips[0]
    w = m.w
    walk = m.walk
    if w.guard or m.action == "torch":
        torch = m.action == "torch"
        R = rz(0.07 + 0.13 * m.hold) @ rx(0.12 + 0.032 * m.breath)
        g.frame(p, R)
        if torch:
            g.tube("Torch", [-Y * 0.303, Y * 0.356], [0.012, 0.017], "604328", 7)
            for k in range(8):
                g.tube(
                    "Tow",
                    [Y * (0.25 + k * 0.014), Y * (0.27 + k * 0.014)],
                    [0.026 + 0.0012 * k, 0.031 + 0.0013 * k],
                    "482d1e",
                    3,
                )
            for k in range(10):
                a = circle(10)[k]
                d = 0.024 * V([sin(a), 0, cos(a)])
                b = 6 * m.t + 3 * a
                g.tube(
                    "Fire",
                    [
                        Y * 0.351 + d,
                        Y * 0.418 + d + 0.013 * X * sin(b),
                        Y * (0.505 + 0.052 * sin(b + 2)) + 0.027 * cos(b) * Z + 0.013 * X,
                    ],
                    [0.017, 0.018, 0.0003],
                    "ff9e28" if k % 2 else "ffe693",
                    8,
                    8,
                )
            return p, R[:, 1], 0.015
        g.tube("Wood staff", [-Y * 1.13, Y * 0.29], [0.012, 0.013], "67472b", 7)
        return p, R[:, 1], 0.013
    lean = m.action == "lean"
    if lean:
        bottom = V([-0.388, 0.006, 0.373])
        axis = unit(p - bottom)
        R = np.stack(
            [unit(np.cross(axis, Z)), axis, unit(np.cross(np.cross(axis, Z), axis))], axis=1
        )
    else:
        R = rz(0.042 + 0.066 * walk * cos(m.a - 1.37)) @ rx(0.035 + 0.073 * walk * sin(m.a - 0.91))
    g.frame(p, R)
    if w.chief:
        c = np.linspace(-1.14, 0.258, 46)
        g.tube(
            "Vitis",
            vec(
                0.013 * sin(c * 17) * soft(0.095, 0.22, abs(c)),
                c,
                0.009 * sin(c * 25) * soft(0.07, 0.23, abs(c)),
            ),
            0.013 + 0.003 * sin(11 * c),
            "66442e",
            7,
            11,
        )
        for k in [-0.85, -0.47, 0.171, 0.254]:
            g.bead("Vine knot", Y * k, [0.022, 0.021, 0.017], "79502f", 7)
        return p, R[:, 1], 0.014
    pilum = w.idx % 3 == 1 and not lean
    bottom = np.linalg.norm(p - bottom) if lean else 1.136
    end = 0.41 if pilum else 0.787
    g.tube("Shaft", [-bottom * Y, Y * end], 0.012, "865a33", 7, 12)
    g.tube("Butt spike", [-Y * bottom, -Y * (bottom - 0.075)], [0.004, 0.015], IRON, 6)
    for at in [end - 0.066, end - 0.054, end - 0.027]:
        g.ellipse("Lashing", Y * at, 0.013 * X, 0.013 * Z, 0.003, DARK, 3, 12)
    if pilum:
        g.tube("Pilum socket", [Y * (end - 0.02), Y * (end + 0.097)], [0.021, 0.019], DARK, 7)
        g.tube("Pilum iron", [Y * (end + 0.084), Y * (end + 0.59)], [0.007, 0.005], IRON, 6)
        g.tube("Pilum point", [Y * (end + 0.566), Y * (end + 0.633)], [0.014, 0.0004], IRON, 6, 4)
    else:
        g.tube("Spear socket", [Y * end, Y * (end + 0.115)], [0.015, 0.011], IRON, 6, 10)
        a = circle(8)
        r = V([0.008, 0.031, 0.028, 0.009, 0.0003])[:, None]
        blade = vec(
            r * sin(a), end + V([0.082, 0.128, 0.164, 0.23, 0.27])[:, None], r * 0.34 * cos(a)
        )
        g.sheet("Spearhead", blade, "969487", 6)
    return p, R[:, 1], 0.012


def weapons(g, m, v):
    belt(g, m, v)
    if not m.w.guard and m.action not in ("kneel", "dice"):
        sword(g, m)
        sword(g, m, True)
    if m.action in ("dice", "kneel"):
        return
    grips = [long_arm(g, m)]
    if m.action != "lean":
        grips.append(lamp(g, m) if m.w.guard else shield(g, m))
    # Constrain the grasp around the cylindrical handle in shaft coordinates.
    # Skin weights are retained upstream. Only the fingers at the handle move.
    for j, (base, axis, radius) in enumerate(grips):
        h = 11 + 24 * j
        hand = (m.w.labels >= h - 1) & (m.w.labels <= h + 20)
        rel = m.body[hand] - base
        radial = rel - np.outer(rel @ axis, axis)
        # Uncurl each joint until the thumb passes on the inside,
        # the four fingers outside or in front of the wood. Work in
        # the plane perpendicular to the near-vertical shaft.
        labels = m.w.labels[hand].astype(int) - h
        side = 1 if j else -1
        xx = unit(np.cross(axis, Z)) * side
        zz = unit(np.cross(xx, axis)) * side
        x, y = radial @ xx, radial @ zz
        thumb = (labels >= 1) & (labels <= 4)
        contact = soft(0.064, 0.025, abs(x)) * soft(0.060, 0.017, abs(y))
        dx = (np.where(thumb, np.minimum(x, -0.010), np.maximum(x, 0.009)) - x) * contact
        dy = (np.where(labels >= 5, np.maximum(y, 0.009), y) - y) * contact
        # The thenar eminence and the thumb join behind the staff.
        dy += np.where((labels <= 0) & (y < 0.002), -0.005 * contact, 0.0)
        adjust = dx[:, None] * xx + dy[:, None] * zz
        radial += adjust
        m.body[hand] += adjust
        dist = np.linalg.norm(radial, axis=1)
        move = np.logaddexp(0, 420 * (radius + 0.012 - dist)) / 420
        m.body[hand] += move[:, None] * radial / dist.clip(1.0e-5)[:, None]
    g.items[0].p = m.body.copy()
