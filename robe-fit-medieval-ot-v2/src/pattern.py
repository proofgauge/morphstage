"""Surface coordinates for tailored pieces. All decorations follow the warp."""

import numpy as np
from numpy import array as V
from numpy import cos, exp, pi, sin

from cut import BAND, A, C, N, S, X, Z, fall, girdle, mix, power, soft, vec
from mesh import add, grid, pole, tube, unit
from pose import rx, spine
from wardrobe import ash, bark, flax, gold, oat, slate, steel, umber

face = V([0.49, 0.303, 0.167])
hair = V([0.083, 0.043, 0.026])
dark = V([0.04, 0.021, 0.012])


def strip(part, mat, p, col, span=None, closed=False, flip=True):
    h, w = p.shape[:2]
    if closed:
        p = np.concatenate([p, p[:, :1]], 1)
        if np.ndim(col) == 3 and col.shape[1] == w:
            col = np.concatenate([col, col[:, :1]], 1)
        w += 1
    # Consistent parameter directions along open cuts and across the back seam.
    f = grid(h, w)
    if part == "Tunic":
        row, colidx = divmod(f[::2, 0], w)
        hole = (row >= 2) & (row < 22) & (abs((colidx + 0.5) % (N // 2) - N // 4) < 14)
        f = f[np.repeat(~hole, 2)]
    dx = np.gradient(p, axis=1)
    if closed:
        dx[:, 0] = dx[:, -1] = 0.5 * (p[:, 1] - p[:, -2])
    n = unit(np.cross(dx, np.gradient(p, axis=0)))
    if flip:
        f, n = f[:, ::-1], -n
    if span is None:
        span = (1.0, 1.0)
    uv = np.stack(
        np.meshgrid(np.linspace(0, span[0], w), np.linspace(0, span[1], h)), 2
    )
    color = np.broadcast_to(col, p.shape)
    add(part, mat, p, f, uv, color.reshape(-1, 3), n.reshape(-1, 3))
    return n[:, : p.shape[1] - int(closed)]


def orb(part, pos, size, col, mat="Wood", k=16, rot=None):
    if rot is None:
        rot = np.eye(3)
    a, h = np.meshgrid(
        np.arange(k) * 2 * pi / k, np.linspace(-1.566, 1.566, k // 2 + 1)
    )
    q = vec(sin(a) * cos(h), sin(h), cos(a) * cos(h))
    r = V(size)
    strip(
        part,
        mat,
        pos + (q * r) @ rot.T,
        col,
        (2 * pi * np.max(r), pi * np.max(r)),
        True,
        False,
    )


def sweep(part, mat, path, r, col, spike=0, k=24):
    tangent = unit(np.gradient(path, axis=0))
    # Rotation-minimising frame. Keep the initial reference parallel to the back.
    b = unit(
        np.cross(tangent[0], Z if "leg" not in str(part) and part != "Hose" else X)
    )
    axes = []
    for z in tangent:
        b = unit(b - z * (z @ b))
        axes.append(b)
    a = np.arange(k) * 2 * pi / k
    t = np.linspace(0, 1, len(path))[:, None]
    q = (
        sin(a)[None, :, None] * np.cross(tangent, axes)[:, None, :]
        + cos(a)[None, :, None] * V(axes)[:, None, :]
    )
    radius = np.broadcast_to(r, (len(path),))[:, None] + spike * (
        0.0027 * sin(7 * a + 3 * t)
        + 0.0038 * sin(4 * a - 2 * t)
        + 0.0041 * sin(42 * t + 2.5 * cos(a)) * exp(-(((t - 0.55) / 0.217) ** 2))
        + 0.006 * soft(0.1, -0.73, q[:, :, 1])
    )
    p = path[:, None, :] + q * radius[..., None]
    if part:
        strip(part, mat, p, col, (float(np.max(r)) * 6.28, 0.59), True, False)
    return p, q


def limb(m, side):
    a, b, c = m.hands[side]
    t = np.linspace(0, 1, 37)
    v = unit(c - b)

    def hinge(x):
        return 0.5 * (x + np.sqrt(x * x + 0.019))

    path = a + np.outer(2 * t, b - a) + np.outer(2 * hinge(t - 0.5), a - 2 * b + c)
    root = m.width**0.57
    narrow = m.year >= 1300 and m.role in (
        "merchant",
        "worker",
        "spinner",
        "child",
        "elder",
    )
    wide = m.wide or m.role in ("monk", "nun", "queen")
    ref = [0, 0.065, 0.145, 0.26, 0.46, 0.56, 0.81, 0.94, 0.982, 1.0]
    rad = (
        np.interp(
            t,
            ref,
            [0.063, 0.066, 0.07, 0.071, 0.064, 0.064, 0.060, 0.058, 0.058, 0.057],
        )
        * root
    )
    rad += soft(0.47, 0.96, t) * (-0.002 * narrow + 0.019 * wide)
    path -= np.outer(soft(0.71, 1, t), v * 0.032)
    p, q = sweep(None, m.mat, path, rad, m.base, 0.0, 96)
    # Sleeve creases follow the length. Bunching is confined to the flexor side.
    ang = 2 * pi * np.arange(96) / 96
    h = t[:, None]
    ridges = (
        0.005 * sin(5 * ang + 2 * h + m.seed)
        + 0.003 * cos(3 * ang - 2 * h)
        + 0.002 * sin(8 * ang + 3 * h)
    ) * (0.51 + h)
    flex = soft(0.12, 0.87, q[:, :, 2] - 0.28 * side * q[:, :, 0])
    creases = (
        flex
        * exp(-(((h - 0.546) / 0.083) ** 2))
        * 0.008
        * sin(87 * h + 3.2 * sin(ang) + side)
    )
    p += q * (ridges + creases)[..., None]
    mid = side * N // 4 % N
    ring = m.outer[:, mid + np.arange(14, -15, -1)]
    rootline = np.concatenate(
        [
            ring[2, 14:-1],
            ring[2:22, -1],
            ring[22, :0:-1],
            ring[22:2:-1, 0],
            ring[2, :14],
        ]
    )
    if side == 1:
        rootline = np.roll(rootline, 48, 0)
    u0 = np.arange(14)[:, None] / 13
    blend = u0 * (2.0 - u0)
    crest = -side * cos(ang)
    # Shoulder turns over the deltoid, without a padded cap.
    p[:14] = mix(rootline, p[13], blend[..., None])
    curve = sin(pi * u0) * (1.0 - u0 * 0.39)
    p[:14] += curve[..., None] * vec(
        (0.026 + 0.029 * crest) * side, 0.103 * crest + 0.032, -0.041 * sin(ang)
    )
    for j in range(5):
        p[1:15] += 0.185 * (p[:14] + p[2:16] - 2 * p[1:15])
    # Fit the cap to an ellipsoid round the shoulder. Leave the matching seam alone.
    d = p[:12] - a
    delta = V([0.077, 0.067, 0.077]) * root
    norm = np.linalg.norm(d / delta, axis=-1)
    p[:12] = a + d * np.maximum(1, (2 - norm) + np.maximum(0, 1 - norm) ** 2)[..., None]
    # Release the underarm dart vertically. The inward seam is shorter
    # than the outer sleeve. The outside runs straight to the elbow.
    valley = soft(-0.34, -0.955, crest)
    w = np.linspace(0, 1, 15)[:, None]
    p[:15, :, 1] += valley * soft(0, 0.32, w) * soft(1, 0.53, w) * 0.043
    if m.action == "stand":
        d = p[:, :, 1] - a[1]
        lower = soft(0.026, -0.074, d) * soft(-0.217, -0.131, d)
        p[:, :, 0] -= side * 0.024 * soft(0.03, 0.94, crest) * lower
    if m.old and not m.hood:
        p[..., 0] += (
            side
            * 0.007
            * soft(0.039, 0.108, side * (p[..., 0] - a[0]) + 0.039)
            * soft(0.151, 0.008, a[1] - p[..., 1])
        )
    m.flex[side] = creases
    m.sleeves[side] = p
    strip("Sleeves", m.mat, p, m.base, (0.501, 0.604), True, False)
    edge = p[-4:-1] + 0.0013 * q[-4:-1]
    if m.rich or m.group == "priesthood" or m.role in ("bishop", "priest", "merchant"):
        strip("Cuffs", "Trim", edge, flax, (0.378, 0.084), True, False)
    elif narrow:
        for j in range(22, 36, 3):
            at = 48 if side == 1 else 0
            orb("Fastening", p[j, at], 0.006, umber, "Leather", 10)
    # Separate body and cloth volumes, with a carved shoulder rounding at the socket.
    sweep(
        "Body.arm",
        "Wood",
        path,
        np.interp(t, [0, 0.19, 0.44, 0.58, 1], [0.048, 0.059, 0.044, 0.043, 0.029])
        * root,
        face,
        k=16,
    )
    orb("Body.arm", a, [0.062 * root, 0.054 * root, 0.056 * root], face)
    m.armpit.append(p[11])
    # Rounded palm with a fan of four fingers and opposed thumb.
    grip = False
    if grip:
        d = Z
    elif m.sit:
        d = unit(mix(v, V([-0.51 * side, -0.277, 1.0]), soft(0.0, 0.6, m.sit)))
    elif m.action == "kneel":
        d = unit(V([-0.671 * side, 0.612, 0.18]))
    else:
        d = v
    x = unit(np.cross(d, X))
    y = unit(np.cross(d, x))
    hand = V([x, y, d]).T
    orb("Body.hand", c + 0.041 * d, [0.039, 0.024, 0.059], face, k=18, rot=hand)
    for j in range(4):
        start = c + d * 0.069 + (j - 1.5) * 0.017 * x
        end = (
            start
            + d * (0.068 - abs(j - 1.3) * 0.012)
            + y * (0.027 if grip else 0.011) * side
        )
        tube(
            "Body.hand",
            "Wood",
            [start, mix(start, end, 0.54) - y * 0.006 * side, end],
            0.008,
            face,
            8,
        )
        orb("Body.hand", end, 0.008, face, k=8)
    pole(
        "Body.hand",
        "Wood",
        c + 0.02 * d + 0.026 * x,
        c + 0.077 * d + 0.037 * x + 0.015 * side * y,
        0.011,
        face,
    )
    return c + 0.077 * d


def head(m):
    o = m.head
    size = 1.15 if m.role == "child" else 1.0
    r = m.rot

    def at(v):
        return o + r @ (V(v) * size)

    h = slate * 0.91 if m.old else hair
    prof = [
        (-0.111, 0.018, 0.045, 0.036),
        (-0.106, 0.039, 0.063, 0.024),
        (-0.093, 0.052, 0.073, 0.019),
        (-0.071, 0.064, 0.081, 0.009),
        (-0.04, 0.069, 0.089, 0.005),
        (-0.021, 0.076, 0.093, 0.003),
        (0.002, 0.078, 0.092, 0.002),
        (0.015, 0.079, 0.097, 0.0),
        (0.046, 0.078, 0.097, -0.004),
        (0.077, 0.069, 0.091, -0.009),
        (0.099, 0.051, 0.066, -0.011),
        (0.114, 0.027, 0.032, -0.013),
        (0.119, 0.001, 0.002, -0.014),
    ]
    y, w, d, b = V(prof).T[:, :, None]
    a = A[::2]
    p = vec(power(sin(a), 0.88) * w, y, power(cos(a), 0.74) * d + b)
    strip("Body.head", "Wood", o + p * size @ r.T, face, None, True, False)
    for s in (-1, 1):
        orb(
            "Body.head",
            at([0.077 * s, -0.021, 0.001]),
            V([0.011, 0.024, 0.015]) * size,
            face,
            k=12,
            rot=r,
        )
        for key, height, dep, shade, rad in [
            ("brow", 0.011, 0.094, h, 0.0036),
            ("lid", -0.004, 0.091, dark, 0.0023),
        ]:
            path = [
                at([s * x, height + dh, dep + dz])
                for x, dh, dz in [
                    (0.013, 0.000, 0.001),
                    (0.028, 0.004, 0.0),
                    (0.041, 0.003, -0.006),
                    (0.053, -0.001, -0.015),
                ]
            ]
            tube("Body.head", "Wood", path, rad, shade, 8)
    orb(
        "Body.head",
        at([0, -0.028, 0.098]),
        V([0.012, 0.028, 0.012]) * size,
        face * 0.98,
        k=12,
        rot=r @ rx(-0.337),
    )
    tube(
        "Body.head",
        "Wood",
        [
            at([x, -0.065 + 0.001 * cos(x * 210), 0.092 - 8 * x * x])
            for x in np.linspace(-0.026, 0.026, 11)
        ],
        0.00186,
        umber,
        8,
    )
    if (
        m.group == "west" and (m.cap not in ("veil", "coif") or m.role == "nun")
    ) or m.cap in ("band", "circlet", "fillet"):
        # Scalloped hairline, a circular tonsure on the lighter crown.
        t = np.linspace(0, 1, 17)[:, None]
        start = 0.94 if m.cap == "tonsure" else 0.019
        ang = mix(start, 1.811 - 0.586 * cos(a) + 0.037 * sin(12 * a), t)
        shape = 1 + 0.02 * sin(23 * a + ang)
        p = vec(
            0.089 * sin(a) * sin(ang) * shape,
            0.129 * cos(ang) + 0.006,
            0.113 * cos(a) * sin(ang) * shape - 0.004,
        )
        if not m.cap or m.cap == "crown":
            p[:, :, 2] -= 0.012 * soft(0.25, -0.53, cos(a)) * sin(ang)
        strip(
            "Body.hair",
            "Wood",
            o + p * size @ r.T,
            h * (0.84 + 0.16 * cos(23 * a + ang))[:, :, None],
            None,
            True,
        )
    neck = spine(
        m,
        np.linspace(0.439, 0.645, 10)[:, None],
        0.055 * sin(a),
        0.057 * cos(a) + 0.018,
    )
    strip("Body.neck", "Wood", neck, face, None, True, False)
    if m.group == "west" and (m.old or m.role == "king"):
        t = np.linspace(0, 1, 16)[:, None]
        q = np.linspace(-1.33, 1.33, 34)
        p = vec(
            0.067 * sin(q) * (1 - 0.69 * t),
            -0.038 - 0.042 * cos(q) - t * (0.051 + 0.016 * cos(3 * q) ** 2),
            0.056 + 0.077 * cos(q) + 0.005 * cos(22 * q + 2 * t),
        )
        strip(
            "Body.hair",
            "Wood",
            o + p @ r.T,
            h * (1 + 0.21 * cos(q * 22 + t))[:, :, None],
            None,
        )


def body(m):
    # Grading landmarks from the seated long tunic. The back waist stays continuous.
    i = np.arange(BAND + 1)[:, None]

    def line(knots):
        return np.interp(i, [0, 1, 2, 4, 6, 10, 14, 19, 22, 26, 29, 31, 33, 34], knots)

    h = line(
        [
            0.568,
            0.567,
            0.561,
            0.547,
            0.521,
            0.47,
            0.413,
            0.346,
            0.293,
            0.234,
            0.194,
            0.163,
            0.14,
            0.128,
        ]
    )
    x = line(
        [
            0.086,
            0.098,
            0.148,
            0.185,
            0.195,
            0.197,
            0.191,
            0.159,
            0.142,
            0.146,
            0.156,
            0.161,
            0.159,
            0.156,
        ]
    )
    front = line(
        [
            0.087,
            0.098,
            0.11,
            0.121,
            0.131,
            0.144,
            0.151,
            0.152,
            0.153,
            0.151,
            0.153,
            0.15,
            0.132,
            0.128,
        ]
    )
    back = line(
        [
            0.078,
            0.086,
            0.097,
            0.106,
            0.114,
            0.127,
            0.129,
            0.132,
            0.132,
            0.133,
            0.137,
            0.135,
            0.125,
            0.123,
        ]
    )
    h = (
        h
        + 0.066 * m.sit * soft(16, 32, i)
        - 0.047 * soft(8, 0, i) * soft(-0.04, 1.0, C)
    )
    grade = 1 + (m.width - 1) * soft(0, 4, i)
    w = soft(1, 11, i) * soft(34, 31, i)
    late = m.year >= 1300 and m.role in (
        "worker",
        "merchant",
        "spinner",
        "child",
        "elder",
    )
    lift = soft(20, 30, i) * (0.014 * late + 0.006 * m.female)
    phase = A + 0.048 * cos(0.13 * i + m.seed)
    tuck = exp(-(((i - 30.1 - 0.79 * sin(4 * A + m.seed)) / 1.8) ** 2))
    wrinkle = w * (
        0.007 * cos(9 * phase + m.seed)
        + 0.005 * sin(12 * phase + 0.9 * m.seed)
        + 0.004 * sin(5 * A + 0.14 * i)
        + 0.013 * tuck
        + 0.006
    )
    wrinkle += 0.002 * m.breath * soft(30, 17, i) * soft(2, 12, i) * np.maximum(0, C)
    x = x + 0.026 * m.sit * exp(-(((i - 22) / 3.5) ** 2))
    width = (x - lift) * grade * power(S, 0.85) + wrinkle * S
    depth = (np.where(C > 0, front, back) - 0.52 * lift) * grade * power(
        C, 0.85
    ) + wrinkle * C
    top = spine(m, h - 0.019 * tuck, width, depth)
    skirt = fall(m, top[-1])
    outer = np.concatenate([top[:-1], skirt])
    # A separately dimensioned torso is retained as an actual mesh for the intersection test.
    t = np.linspace(0, 1, 24)[:, None]
    a = A[::3]
    width = (
        np.interp(
            t,
            [0, 0.19, 0.53, 0.80, 0.913, 1],
            [0.133, 0.119, 0.125, 0.166, 0.156, 0.055],
        )
        * m.width
    )
    thick = (
        np.interp(
            t,
            [0, 0.194, 0.5, 0.74, 0.93, 1],
            [0.099, 0.084, 0.087, 0.098, 0.083, 0.045],
        )
        * m.width
    )
    skin = spine(m, -0.042 + 0.551 * t, width * sin(a), thick * cos(a) + 0.016)
    strip("Body.torso", "Wood", skin, face, None, True, False)
    if m.poverty:
        skirt[-1, :, 1] += 0.011 * sin(31 * A) + 0.004 * cos(17 * A)
        outer[-1] = skirt[-1]
    bleed = soft(len(outer) - 8, len(outer) - 1, np.arange(len(outer))[:, None]) ** 1.63
    clay = (
        0.44 + 0.19 * sin(15 * A + m.seed) + 0.21 * cos(32 * A) + 0.14 * cos(5 * A)
    ) * (1 if m.poverty else 0.52)
    dye = mix(m.base, umber * 0.615, (bleed * clay)[:, :, None])
    strip("Tunic", m.mat, outer, dye, (1.412, 0.44 + 0.89 * m.length), True)
    m.collar = outer[0]
    m.outer = outer
    tube("Neckline", m.mat, np.vstack([outer[0], outer[0, 0]]), 0.006, m.base * 0.73)
    if m.rich:
        strip(
            "Border",
            "Trim",
            outer[-4:] + 0.002 * vec(S, 0, C),
            flax,
            (1.68, 0.084),
            True,
        )
    else:
        tube("Turn", "Flax", np.vstack([outer[-1], outer[-1, 0]]), 0.003, m.base * 0.68)
    if m.poverty:
        for i, j in [(60, 4), (72, -17), (49, 46)]:
            patch = outer[i : i + 7, j : j + 9] + 0.0025 * vec(
                S[j : j + 9], 0, C[j : j + 9]
            )
            strip(
                "Mend", "Flax", patch, ash * 0.492 if i == 60 else umber, (0.106, 0.118)
            )
            border = np.concatenate(
                [patch[0], patch[1:, -1], patch[-1, -2::-1], patch[-2::-1, 0]]
            )
            for k in range(len(border) - 1):
                pole(
                    "Stitch",
                    "Cord",
                    border[k],
                    mix(border[k], border[k + 1], 0.62),
                    0.00138,
                    oat * 0.663,
                    k=5,
                )
        for j in range(0, N, 3):
            tip = outer[-1, j]
            tube(
                "Fray",
                "Cord",
                [
                    tip,
                    tip + [0.002, -0.008, 0.002],
                    tip + [0.003 * sin(j), -0.015 - 0.006 * cos(j), 0],
                ],
                0.00122,
                ash,
                k=4,
            )
    if m.band:
        ring, tail = girdle(m, outer)
        if m.rope:
            for k in range(3):
                a = 2 * pi * k / 3
                p = ring[4] + 0.007 * vec(
                    S * cos(36 * A + a), sin(36 * A + a), C * cos(36 * A + a)
                )
                tube("Belt", "Cord", np.vstack([p, p[0]]), 0.0059, oat * 0.8, 7)
                tube("Belt", "Cord", tail[:, 2 * k + 1], 0.005, oat * 0.83, 7)
            for j in [9, 17, 26]:
                orb("Belt", tail[j, 3], 0.014, oat * 0.72, "Cord", 12)
        else:
            strip("Belt", "Leather", ring, bark, (1.22, 0.045), True)
            strip("Belt", "Leather", tail, bark, (0.022, 0.287))
            orb("Buckle", tail[0, 3] + 0.004 * Z, [0.031, 0.025, 0.01], gold, "Gold")
    if late or (m.group == "west" and m.year == 1350 and m.role == "beggar"):
        a = outer[3:34, 0] + Z * 0.004
        tube("Placket", m.mat, a, 0.006, m.base * 0.805, 7)
        for i in range(4, 32, 2):
            orb(
                "Buttons",
                outer[i, 0] + 0.011 * Z,
                0.0063,
                gold if m.rich else m.base * 0.63,
                "Gold" if m.rich else "Leather",
                10,
            )
    if m.pouch and m.role != "pilgrim":
        p = outer[38, 8] + [0.01, -0.029, 0.076]
        orb("Purse", p, [0.069, 0.073, 0.042], bark, "Leather", 24)
        orb(
            "Purse",
            p + [0.006, 0.038, 0.014],
            [0.068, 0.042, 0.047],
            umber,
            "Leather",
            24,
        )
        orb("Purse", p + [0.015, -0.009, 0.052], 0.009, gold, "Gold")
        tube(
            "Purse",
            "Cord",
            [
                p + [-0.051, 0.046, 0.014],
                outer[33, 8] + [0.014, 0, 0.029],
                p + [0.044, 0.05, 0.015],
            ],
            0.007,
            umber,
        )
    if m.apron or m.scap is not None or m.role == "knight":
        knight = m.role == "knight"
        a = 12 if m.apron else 13 if knight else 9
        for j in [0] if m.apron else [0, N // 2]:
            ix = np.arange(-a, a + 1) + j
            short = 35 if m.apron else 0
            base = outer[short:-6, ix]
            lift = (
                0.016
                + 0.007 * cos(13 * A[ix])
                + 0.011 * soft(0.34, 0.78, np.linspace(0, 1, len(base))[:, None])
            )
            if knight:
                lift += 0.009
            if m.scap is not None:
                lift *= 0.188 + 0.812 * soft(19, 25, np.arange(len(base))[:, None])
            flap = base + lift[:, :, None] * vec(S[ix], 0.34, C[ix])
            color = m.trim if knight or m.apron else m.scap
            strip("Panel", "Flax" if m.apron else "Wool", flap, color, (0.37, 1.1))
            if knight:
                for band in [flap[12:19], flap[3:-9, 11:16]]:
                    strip(
                        "Device",
                        "Flax",
                        band + 0.002 * Z * (1 if not j else -1),
                        oat,
                        (0.25, 0.52),
                    )


def legs(m):
    for side, i in [(-1, 57), (1, 61)]:
        a = m.p[0] + [side * 0.084, 0, 0]
        b, c = m.p[i : i + 2]
        t = np.linspace(0, 1, 25)
        h = 0.5 * (t - 0.5 + np.sqrt((t - 0.5) ** 2 + 0.0367))
        path = a + np.outer(2 * t, b - a) + np.outer(2 * h, a - 2 * b + c)
        rad = np.interp(
            t,
            [0, 0.17, 0.42, 0.5, 0.68, 0.96, 1],
            [0.071, 0.075, 0.056, 0.048, 0.055, 0.034, 0.032],
        )
        # Finish the leg at the heel, inside the foot. The ankle remains whole.
        path[-1] = c + [0, -0.025, -0.006]
        sweep("Body.leg", "Wood", path, rad, face, k=20)
        boot = m.group in ("west", "persia") and not m.rope
        if m.group == "west" and boot:
            sweep(
                "Hose",
                "Mail" if m.role == "knight" else "Wool",
                path[6:-2],
                rad[6:-2] + 0.012,
                steel if m.role == "knight" else ash * 0.52,
                k=18,
            )
        if m.group == "persia":
            # Fitted inner thigh, roomy outer leg, turned ankle.
            p, q = sweep(None, "Wool", path[6:-2], rad[6:-2], m.trim, k=32)
            r = t[6:-2, None]
            puff = 0.017 + 0.031 * soft(0.18, 0.6, r) * soft(0.98, 0.735, r)
            lift = puff + 0.006 * sin(np.arange(32) * pi * 10 / 32 + r * 3)
            lift *= 1 - 0.81 * soft(0.1, 0.8, -q[:, :, 0] * side)
            p += q * lift[..., None]
            strip("Trousers", "Wool", p, m.trim * 0.86, (0.6, 0.85), True, False)
            strip(
                "Ankle",
                "Trim",
                p[-3:] + 0.002 * q[-3:],
                flax,
                (0.39, 0.084),
                True,
                False,
            )
        o = c + [0, -0.035 - 0.061 * m.kneel, 0.049 - 0.046 * m.kneel]
        orb("Body.foot", o, [0.049, 0.030, 0.113], face, "Wood", 22)
        orb("Soles", o + [0, -0.0395, 0], [0.061, 0.0085, 0.132], bark, "Leather", 28)
        if boot:
            # A shoe with an open throat above the heel.
            if m.action in ("stand", "walk", "sit"):
                y, a = np.meshgrid(np.linspace(0.002, 0.117, 13), A[::3], indexing="ij")
                d = unit(path[-4] - c)
                h = soft(-0.006, 0.065, y)
                trim = c + vec(
                    (0.061 - h * 0.009) * sin(a), y, (0.065 - h * 0.012) * cos(a)
                )
                trim += (
                    np.maximum(y, 0.0)[..., None] * vec(d[0], 0, d[2]) / max(0.51, d[1])
                )
                strip("Heel", "Leather", trim, bark, (0.34, 0.19), True, False)
                strip(
                    "BootRim",
                    "Leather",
                    trim[-3:] + 0.002 * vec(sin(a[-3:]), 0, cos(a[-3:])),
                    umber,
                    (0.34, 0.036),
                    True,
                    False,
                )
            h = np.linspace(0, 1, 15)[:, None]
            u = A[::3]
            r = 1.0 - 0.18 * soft(0.57, 0.1, h) - 0.12 * soft(0.54, 1.0, h)
            v = vec(
                0.062 * r * sin(u),
                -0.04
                + h * (0.057 + 0.008 * sin(h * pi) + 0.028 * soft(0.6, -0.5, cos(u))),
                0.132 * cos(u) * r,
            )
            v[..., 2] -= 0.025 * soft(0.64, 1, h)
            v[..., 1] += 0.018 * soft(0.38, 0.8, h) * soft(0.76, 1.0, cos(u))
            strip("Shoes", "Leather", o + v, bark, (0.6, 0.105), True, False)
            tube("Welt", "Leather", o + V(list(v[-1]) + [v[-1, 0]]), 0.003, umber)
        else:
            for z in (0.017, 0.073):
                a = np.linspace(-2.2, 2.2, 24)
                h = np.linspace(-0.009, 0.009, 4)[:, None]
                p = vec(0.057 * sin(a), 0.038 * cos(a), z + h) + o
                strip("Straps", "Leather", p, bark, (0.16, 0.026))
