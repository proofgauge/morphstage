"""Code-only objects for the hand studies. No photographs or image textures."""

from math import cos, pi, sin

import numpy as np

from anatomy import V, X, Y, Z, basis, normalize, ramp, rz
from sequence import ACROSS, ALONG, CYCLE, DRAW, KNOB, PAPER

PARCHMENT = V([221.0, 190.0, 136.0])
WALNUT = V([102.0, 67.0, 47.0])
INK = V([56.0, 40.0, 30.0])
CLAY = V([158.0, 79.0, 43.0])
BRASS = V([184.0, 123.0, 50.0])
BLUE = V([58.0, 114.0, 121.0])


def sheet(p):
    m, n = p.shape[:2]
    i = np.arange(m * n).reshape(m, n)[:-1, :-1].ravel()
    f = np.stack([i, i + 1, i + n, i + n, i + 1, i + n + 1], 1).reshape(-1, 3)
    return p.reshape(-1, 3), f


def block(sc, c, r, half, col, kind=3):
    for k in range(3):
        i = (k + 1) % 3
        j = (k + 2) % 3
        for sign in [-1, 1]:
            a = np.empty((4, 3))
            a[:, k] = sign
            a[:, i] = [-1, 1, 1, -1]
            a[:, j] = [-1, -1, 1, 1]
            a *= half
            sc.add(c + a @ r.T, V([[0, 1, 2], [2, 3, 0]]), col, kind, a)


def lathe(sc, c, axis, profile, col, kind=3, n=60, width=None):
    R = basis(axis, Z if abs(normalize(axis) @ Z) < 0.8 else X)
    a = np.linspace(0, pi * 2, n + 1)[None, :]
    t, r = V(profile).T
    v = np.stack(
        [
            np.cos(a) * r[:, None],
            np.broadcast_to(t[:, None], (len(t), n + 1)),
            np.sin(a) * r[:, None],
        ],
        2,
    )
    v, f = sheet(v)
    if width is not None:
        v *= width
    sc.add(c + v @ R.T, f, col, kind, v[:, [1, 0, 2]])


def rod(sc, a, b, rad, col, kind=3, n=30):
    l = np.linalg.norm(a - b)
    lathe(sc, a, b - a, [(0, 0), (0, rad), (l, rad), (l, 0)], col, kind, n)


def oval(sc, c, R, size, col, kind=5, grain=0):
    t, a = np.meshgrid(np.linspace(-pi / 2, pi / 2, 64), np.linspace(0, 2 * pi, 101))
    q = np.stack([np.cos(a) * np.cos(t), np.sin(a) * np.cos(t), np.sin(t)], 2)
    q, f = sheet(q)
    q = q * size
    if grain:
        q += grain * (np.sin(q * 0.85) + 0.65 * np.sin(q * 1.73))
    sc.add(c + q @ R.T, f, col, kind, q)


def desk(sc, origin, R):
    for i in range(-4, 5):
        block(
            sc,
            origin + R @ V([0, i * 102, 4]),
            R,
            [660, 50.7, 4],
            WALNUT * (1 + 0.045 * sin(7 * i)),
        )


def stylus(sc, seq, frame, c, R):
    s = seq.s
    axis = R[:, 1]
    radius = seq.prop.r
    lathe(
        sc,
        c,
        axis,
        [
            (z * s, r * radius)
            for z, r in [
                (-105, 0),
                (-105, 0.82),
                (-101, 0.98),
                (-63, 1),
                (-61, 1.08),
                (-60, 1),
                (39, 1),
                (48, 0.96),
                (57, 0.5),
                (63, 0.16),
                (64, 0),
            ]
        ],
        V([198.0, 143.0, 74.0]),
        3,
    )
    rod(sc, c + axis * 57 * s, c + axis * 64 * s, 1.05 * s, INK)
    for off in (-63, -60, -55, 42):
        rod(sc, c + axis * s * off, c + axis * s * (off + 1.3), radius * 1.1, INK)
    tip = seq.prop.center + seq.prop.R[:, 1] * 64 * s
    B = np.column_stack([ACROSS, ALONG, PAPER])
    desk(sc, tip + PAPER * 3.7 * s, B)
    block(sc, tip + B @ V([20, 27, 1.9]) * s, B, V([154, 112, 1.9]) * s, PARCHMENT, 4)
    # The ink geometry follows exactly the same trajectory as the nib.
    for i in range(int(frame.t * 24)):
        if (i / 24) % CYCLE >= DRAW:
            continue
        a = tip + seq.stroke(i / 24)
        b = tip + seq.stroke((i + 1) / 24)
        rod(sc, a, b, 0.65 * s, INK, 4, 8)
    for i in [-1, 0, 1]:
        for j in range(12):
            pos = tip + ACROSS * (-82 + 4 * j) + ALONG * (i * 12 + 1.1 * sin(j * 3.2))
            rod(
                sc,
                pos,
                pos + ACROSS * 3.25 + ALONG * (2.7 * cos(2.2 * j)),
                0.65,
                INK,
                4,
                8,
            )


def lamp(sc, c, R, r):
    h = r[2] / 28
    oval(sc, c, R, r, CLAY)
    t = R[:, 2]

    def loc(x, y, z):
        return c + R @ V([x, y, z]) * h

    lathe(
        sc,
        c,
        t,
        [
            (z * h, d * h)
            for z, d in [
                (20, 27),
                (24, 27),
                (28, 25),
                (31, 23),
                (31.8, 21),
                (30, 19),
                (26, 17),
            ]
        ],
        CLAY * 1.16,
        5,
    )
    rod(sc, loc(0, 0, 27), loc(0, 0, 29), 19 * h, V([46.0, 30.0, 15.0]), 5)
    for z in [26, 27.7]:
        lathe(sc, c, t, [(z * h, 25 * h), ((z + 0.8) * h, 25 * h)], CLAY * 0.63, 5)
    oval(sc, loc(0, -44, 12), R, V([14, 24, 10]) * h, CLAY * 1.08)
    knob = c + R @ KNOB * h
    oval(sc, knob, R, V([14, 13, 14]) * h, CLAY * 1.08)
    for side in [-1, 1]:
        start = loc(10 * side, 41, 11)
        mid = loc(11 * side, 68, 11)
        end = loc(7 * side, 75, 26)
        rod(sc, start, mid, 4.6 * h, CLAY, 5)
        rod(sc, mid, end, 4.6 * h, CLAY, 5)
        oval(sc, mid, R, V([4.6] * 3) * h, CLAY, 5)
    base = loc(0, -57, 21)
    rod(sc, base, base + Z * 6 * h, 2.4 * h, INK)
    lathe(
        sc,
        base + Z * 3 * h,
        Z,
        [(0, 0.3), (3, 4), (6, 4.2), (9, 3.8), (16, 1.9), (25, 0.05)],
        [255, 155, 53],
        9,
    )
    lathe(
        sc,
        base + Z * 4 * h - X * 1.7,
        Z,
        [(0, 0.3), (4, 3.4), (7, 3.5), (14, 0.06)],
        [255, 243, 160],
        9,
    )


def object_mesh(sc, seq, f):
    name = seq.name
    o = seq.prop
    s = seq.s
    r = o.r
    c, R = f.props[0]
    x, y, z = R.T
    if name == "write":
        stylus(sc, seq, f, c, R)
    if name == "lamp":
        lamp(sc, c, R, r)
    if name == "cane":
        rod(sc, c - y * 343 * s, c + y * 79 * s, r, WALNUT * 1.26, 3, 88)
        for i, w in [(65, 6), (57, 2), (-68, 6), (-78, 3)]:
            rod(sc, c + y * i * s, c + y * (i + w) * s, r * 1.045, BRASS)
        oval(sc, c + y * 82 * s, R, V([18, 11, 18]) * s, WALNUT * 1.45, 3)
    if name == "scroll":
        rod(sc, c - y * 137 * s, c + y * 137 * s, r, PARCHMENT, 4, 96)
        for sign in [-1, 1]:
            end = c + y * sign * 137 * s
            for k in range(1, 7):
                rod(
                    sc,
                    end + y * sign * 0.12 * k,
                    end + y * sign * 0.12 * (k + 1),
                    r * (1 - k / 9),
                    PARCHMENT * (0.86 + 0.11 * (k % 2)),
                    4,
                    50,
                )
            rod(sc, end, end + y * sign * 17 * s, r * 0.31, WALNUT)
        block(
            sc, c - x * 86 * s + z * (r - 0.7), R, V([86, 137, 0.68]) * s, PARCHMENT, 4
        )
        for i in range(8):
            for j in range(10):
                a = c - x * s * (39 + 12 * i) + y * s * (-60 + 6 * j) + z * (r - 1.52)
                rod(sc, a, a + y * 3.5 + x * cos(j * 5 + i), 0.59, INK, 4, 8)
        desk(sc, c + z * (r + 1), R)
    if name == "page":
        block(sc, c, R, r, PARCHMENT * 1.1, 4)
        for j in range(10):
            a = c + x * (j * 6 - 35) * s - z * (r[2] + 0.17)
            rod(sc, a - y * 46 * s, a + y * 47 * s, 0.41, V([130.0, 86.0, 53.0]), 4, 8)
        mount = o.center + X * o.r[0]
        B = np.eye(3)
        block(sc, mount + Z * 58 * s, B, V([185, 88, 11]) * s, WALNUT)
        for side in [-1, 1]:
            for j in range(6):
                block(
                    sc,
                    mount + X * (side * 87 * s) + Z * (44 - 2.72 * j) * s,
                    B,
                    V([85 - j * 0.24, 81, 1.3]) * s,
                    PARCHMENT * (0.88 + j * 0.02),
                    4,
                )
    if name == "cloth":
        oval(sc, c, R, r, BLUE, 6)
        a, b = np.meshgrid(np.linspace(-1, 1, 135), np.linspace(0, 1, 72))
        length = 125 * s
        desk(sc, Z * 124 * s, np.eye(3))
        floor = 124 * s - c[2] - 6 * s
        wave = (
            1.1 * np.sin(a * 4 + 1.12)
            + np.sin(a * 9.4 + f.u)
            + 1.6 * np.cos(a * 16 + 0.4)
        )
        height = length * b + 7 * s * np.sin(3.8 * a) * b**4
        excess = 4 * np.logaddexp(0.0, (height - floor) / 4)
        width = s * (9 + 79 * b**1.19) + 0.3 * excess
        drop = height - excess
        lift = (
            ramp(0, 37, excess)
            * s
            * (2 + 0.97 * wave + 1.6 * np.sin(excess * 0.16 + a * 3.2)) ** 2
            * 0.64
        )
        v = np.stack(
            [
                a * width + 12 * b * np.sin(f.u * 5),
                wave * (1 + 5 * b) + b * 7 + excess * 0.95,
                drop + 5 * s - lift,
            ],
            2,
        )
        verts, faces = sheet(v)
        shade = np.where(
            ((abs(a) > 0.875) & (abs(a) < 0.916))
            | ((abs(a) > 0.939) & (abs(a) < 0.966)),
            1.0,
            0.0,
        ).reshape(-1, 1)
        col = BLUE + (V([190.0, 154.0, 95.0]) - BLUE) * shade
        sc.add(
            c + verts,
            faces,
            col,
            6,
            V([a.ravel() * 57, b.ravel() * 110, a.ravel() * 0]).T,
        )
    if name == "bread":
        # Two crusts meet at a pale torn seam. Draw the crumb outward until
        # the strands part, keeping the original support surface below.
        delta = ramp(0.22, 0.85, f.u)
        for j, (middle, axes) in enumerate(f.props):
            oval(sc, middle, axes, r, V([195.0, 119.0, 52.0]), 8)
            for k in range(2):
                b = middle + axes @ V([17 * k - 7, 0, 28]) * s
                oval(
                    sc,
                    b,
                    axes @ rz(-0.34),
                    V([3.7, 22, 2.6]) * s,
                    V([226.0, 154.0, 81.0]),
                    8,
                    0.46,
                )
            oval(
                sc,
                middle + axes[:, 0] * s * 46,
                axes,
                V([6, 26, 15]) * s,
                V([231.0, 186.0, 122.0]),
                8,
                0.95,
            )
        a, b = f.props
        P = a[0] + a[1][:, 0] * s * 40
        Q = b[0] + b[1][:, 0] * s * 40
        if delta < 0.07:
            lathe(
                sc,
                P,
                Q - P,
                [(0, 20), (np.linalg.norm(Q - P), 20)],
                [189, 107, 45],
                8,
                width=[1, 1, 1.6],
            )
        rng = np.random.default_rng(12)
        for i in range(57):
            offset = a[1] @ V([0, rng.uniform(-17, 17), rng.uniform(-9, 9)]) * s
            stop = rng.uniform(0.01, 0.18)
            reach = min(stop, delta) * 25 - rng.uniform(0.6, 5.8)
            for side, p in [(1, P), (-1, Q)]:
                v = p + offset
                tip = (
                    v
                    + X * side * s * (14 + reach)
                    + s * V([0, rng.uniform(-2, 2), rng.uniform(-3, 3)])
                )
                lathe(
                    sc,
                    v,
                    tip - v,
                    [
                        (0, 2.7 * s),
                        (np.linalg.norm(v - tip) * 0.7, 1.8 * s),
                        (np.linalg.norm(v - tip), 0.3 * s),
                    ],
                    V([226.0, 176.0, 115.0]) * rng.uniform(0.78, 1.09),
                    8,
                    6,
                )
    if name == "warm":
        rng = np.random.default_rng(7)
        for i in range(65):
            a = i * 2.4
            d = 12 * np.sqrt(i)
            p = V([d * cos(a), 92 + d * sin(a), 120 + rng.uniform(-6, 6)])
            oval(
                sc,
                p,
                rz(a),
                V([14, 10, 9]),
                [236.0, 92.0, 32.0] if i % 4 == 0 else [66.0, 49.0, 38.0],
                7 if i % 4 == 0 else 10,
                1.25,
            )
        lathe(
            sc,
            V([0, 92, 130]),
            Z,
            [(-19, 105), (-16, 110), (14, 108), (24, 80), (24, 0)],
            CLAY * 0.7,
            5,
        )


def compose(seq, f):
    from view import Scene

    sc = Scene()
    h = seq.h
    for p in f.hands:
        sc.add(p, h.tri, h.color, h.mat, h.tex, h.years, h.work, h.fold)
    object_mesh(sc, seq, f)
    return sc


# centre, line of sight (toward camera), screen vertical, height of the frame
SHOTS = {
    "write": ([9, 100, 40], [1, -0.19, -0.33], -PAPER, 228),
    "page": ([42, 108, 27], [-0.6, 0.47, -0.98], [0, 1, 0], 243),
    "scroll": ([0, 100, 16], [0.22, 0.47, -1], [1, 0.29, 0], 220),
    "cane": ([0, 79, 25], [0.14, 0.86, -0.48], [1, 0.13, 0], 226),
    "lamp": ([0, 157, 83], [-1, 0.11, 0.45], [0, 0, 1], 224),
    "cloth": ([6, 96, 53], [0.94, 0.76, -0.35], [0, 0, -1], 258),
    "bread": ([76, 85, 49], [0, 0.75, 0.95], [0, 0, 1], 248),
    "warm": ([0, 93, 53], [0.29, 0.23, -1], [0.76, 0.6, 0], 275),
    "pray": ([0, 77, 42], [1, 0.3, -0.55], [0, 1, 0], 249),
    "relax": ([7, 76, 6], [0.64, 0.19, -1], [0, -1, 0], 247),
    "study": ([0, 75, 8], [0.09, 0.18, -1], [0, 1, 0], 251),
}


def picture(seq, f, size=(900, 660), taps=12, camera=None):
    center, eye, up, span = camera or SHOTS[seq.name]
    center = V(center) * seq.s
    if seq.name == "lamp":
        center += Y * (ramp(0.035, 0.64, f.u) - 0.5) * 74 * seq.s
    if seq.name == "cloth":
        center -= Z * 52 * ramp(0.19, 0.88, f.u) * seq.s
    eye = normalize(eye)
    right = normalize(np.cross(up, eye))
    up = np.cross(eye, right)
    key = normalize(up * 0.87 + eye * 0.68 - right * 0.78)
    if seq.name == "study" and eye[2] < 0:
        key = normalize([0.99, 0.02, -1.09])
    emitter = Z * 1e6
    if seq.name == "lamp":
        c, R = f.props[0]
        emitter = c + R @ V([0.0, -57.0, 21.0]) * seq.s + 14 * Z
    if seq.name == "warm":
        emitter = V([0.0, 92.0, 94.0])
    return compose(seq, f).draw(center, eye, up, span * seq.s, size, taps, key, emitter)
