"""Surface coordinates for tailored pieces. All decorations follow the warp."""

import mesh
from pose import *
from wardrobe import *
from mesh import add, grid, unit, parts, tube, pole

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


def orb(part, pos, size, col, mat="Wood", k=16, rot=np.eye(3)):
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
    u, v = unit(b - a), unit(c - b)

    def hinge(x):
        return 0.5 * (x + np.sqrt(x * x + 0.019))

    path = a + np.outer(2 * t, b - a) + np.outer(2 * hinge(t - 0.5), a - 2 * b + c)
    root = m.width**0.57
    narrow = False
    wide = m.wide
    ref = [0, 0.065, 0.145, 0.26, 0.46, 0.56, 0.81, 0.94, 0.982, 1.0]
    rad = (
        np.interp(
            t,
            ref,
            [0.069, 0.077, 0.081, 0.075, 0.067, 0.064, 0.057, 0.053, 0.053, 0.052],
        )
        * root
    )
    rad += soft(0.47, 0.96, t) * (-0.017 * narrow + 0.024 * wide)
    path -= np.outer(soft(0.71, 1, t), v * 0.008)
    p, q = sweep(None, m.mat, path, rad, m.base, 1.0, 96)
    # A continuous cut around the armhole. The two selvages share a contour.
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
    h = np.arange(15)[:, None, None] / 14
    p[:15] = mix(rootline, p[14], h)
    crest = -side * cos(2 * pi * np.arange(96) / 96)
    p[:15] += sin(pi * h) * vec(
        (0.054 + 0.042 * crest - 0.023 * (1 - crest) * soft(0.56, 1.0, m.q[-1])) * side,
        0.048 * crest,
        -0.031 * sin(2 * pi * np.arange(96) / 96),
    )
    for j in range(13):
        p[1:17] += 0.21 * (p[:16] + p[2:18] - 2 * p[1:17])
    strip("Sleeves", m.mat, p, m.base, (0.501, 0.604), True, False)
    edge = p[-4:-1] + 0.0013 * q[-4:-1]
    if m.rich or m.group == "priesthood":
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
    m.sleeves[side] = p
    # Rounded palm with a fan of four fingers and opposed thumb.
    grip = False
    if grip:
        d = Z
    elif m.sit:
        d = unit(V([-0.51 * side, -0.277, 1.0]))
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
    size = 1.0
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
    if m.cap in ("band", "circlet", "fillet"):
        # Scalloped hairline follows a soft band.
        t = np.linspace(0, 1, 17)[:, None]
        start = 0.019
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
            0.205,
            0.223,
            0.227,
            0.213,
            0.19,
            0.182,
            0.183,
            0.184,
            0.18,
            0.172,
            0.172,
        ]
    )
    front = line(
        [
            0.087,
            0.098,
            0.11,
            0.122,
            0.131,
            0.15,
            0.164,
            0.17,
            0.17,
            0.171,
            0.17,
            0.166,
            0.159,
            0.159,
        ]
    )
    back = line(
        [
            0.078,
            0.086,
            0.097,
            0.106,
            0.114,
            0.124,
            0.126,
            0.121,
            0.115,
            0.116,
            0.124,
            0.125,
            0.119,
            0.119,
        ]
    )
    h = (
        h
        + 0.066 * m.sit * soft(16, 32, i)
        - 0.047 * soft(8, 0, i) * soft(-0.04, 1.0, C)
    )
    grade = 1 + (m.width - 1) * soft(0, 4, i)
    w = soft(1, 11, i) * soft(34, 31, i)
    late = False
    lift = soft(20, 30, i) * (0.021 * late + 0.0)
    phase = A + 0.08 * cos(0.19 * i + m.seed)
    tuck = exp(-(((i - 30.1 - 0.86 * sin(4 * A + m.seed)) / 1.32) ** 2))
    wrinkle = w * (
        0.008 * cos(9 * phase + m.seed)
        + 0.006 * sin(13 * phase + 0.9 * m.seed)
        + 0.004 * sin(5 * A + 0.22 * i)
        + 0.012 * tuck
        + 0.007 * cos(0.51 * i + 4 * A + m.seed) * soft(0.5, 0.92, C)
        + 0.008
    )
    wrinkle *= 1 - 0.84 * soft(-0.29, -0.83, C) * soft(18, 29, i)
    wrinkle += 0.002 * m.breath * soft(30, 17, i) * soft(2, 12, i) * np.maximum(0, C)
    width = (x - lift) * grade * power(S, 0.85) + wrinkle * S
    depth = (np.where(C > 0, front, back) - 0.52 * lift) * grade * power(
        C, 0.85
    ) + wrinkle * C
    top = spine(m, h - 0.004 * tuck, width, depth)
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
            for k in range(0, len(border) - 1):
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
        sweep("Body.leg", "Wood", path[:-2], rad[:-2], face, k=20)
        sweep(
            "Hose",
            "Flax" if m.group == "egypt" else "Wool",
            path[6:],
            rad[6:] + 0.012,
            flax * 0.73 if m.group == "egypt" else ash * 0.522,
            k=18,
        )
        shoe = face if m.sandals else bark
        o = c + [0, -0.035 - 0.061 * m.kneel, 0.049 - 0.097 * m.kneel]
        orb("Shoes", o, [0.057, 0.044, 0.128], shoe, "Leather", 18)
        orb("Shoes", o + [0, -0.032, 0], [0.058, 0.016, 0.13], dark, "Leather", 20)
        if m.sandals:
            for j in (0.012, 0.084):
                p = vec(0.057 * sin(A[::6]), 0.036 * cos(A[::6]), j) + o
                tube("Shoes", "Leather", p, 0.009, bark)
