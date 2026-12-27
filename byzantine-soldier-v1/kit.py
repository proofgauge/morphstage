"""Dressed figures. Right handed, -Y forward. All lengths are metres."""

from math import cos, sin, pi, sqrt
from functools import lru_cache
import numpy as np
from mesh import V, X, Y, Z, rx, ry, rz, frame, unit, faces, Piece, mix, smooth
from stone import Site, SURF, METAL

DYES = {
    "skin": "bd7853",
    "shade": "8e4d37",
    "lip": "86382b",
    "hair": "382620",
    "beard": "4b3930",
    "wool": "e9d3aa",
    "sleeve": "c5a171",
    "madder": "913323",
    "plum": "642748",
    "saffron": "d79f4b",
    "sea": "146b65",
    "azure": "235278",
    "sole": "362622",
    "boot": "623b26",
    "seam": "cca374",
    "leather": "824226",
    "steel": "939896",
    "polished": "d5d4c8",
    "link": "606367",
    "oxblood": "541f1a",
    "brow": "2a211e",
    "ink": "202427",
    "bronze": "be833c",
    "brass": "e8ae4b",
    "smoke": "594941",
    "pearl": "f2dec0",
    "weld": "b29871",
}
for k, c in DYES.items():
    metal = k in ("steel", "polished", "link", "brass", "bronze", "weld")
    if metal:
        METAL[k] = 0.83
    SURF[k] = (c, 0.29 if metal else 0.76, 0.88 if metal else 1.15)

LEVELS = ("line", "palace", "command")
FACING = V([0.0, -1.0, 0.0])
HANDLE = 0.016
RANK = {
    "line": ("leather", "sleeve", "madder", "bronze"),
    "palace": ("mail", "wool", "azure", "brass"),
    "command": ("lamellar", "madder", "plum", "brass"),
    "civil": (None, "wool", "teal", "seam"),
}


def make(name):
    s = Site(name, 440, 0.24, 1, 0)
    s.lights = []
    return s


def attach(s, other, c=0, R=None):
    for v in other.parts:
        piece = Piece(
            v.node,
            v.mat,
            (v.p if R is None else v.p @ R.T) + c,
            v.n if R is None else v.n @ R.T,
            v.f,
        )
        piece.tint = v.tint
        s.parts.append(piece)


def loft(s, prof, m, c=0, n=40, rip=0, start=0, end=2 * pi):
    t = np.linspace(start, end, n + 1)
    q = []
    for j, (h, a, b, y) in enumerate(prof):
        fold = rip * (
            np.sin(t * 11 + h * 5)
            + 0.53 * np.sin(18 * t - h * 16)
            + 0.3 * np.sin(33 * t + j * 0.27)
        )
        q.append(
            np.column_stack(
                ((a + fold) * np.cos(t), y + (b + fold) * np.sin(t), np.full_like(t, h))
            )
        )
    s.panel(V(q) + c, m, end - start >= 6.28)


def batch(s, grid, m):
    # Multiple disconnected parametric sheets in a single indexed buffer.
    g, h, w, _ = grid.shape
    idx = faces(h, w)[None] + np.arange(g)[:, None, None] * h * w
    s.add(grid, idx, m)


def mail(s, P, T, N, r=0.007, wire=0.00165):
    # Tilt alternating rows toward one another. Explicit ring holes.
    T = unit(T)
    N = unit(N)
    tilt = unit(T + 0.68 * N)
    b = np.cross(N, T)
    a = np.linspace(0, 2 * pi, 11)[None, :, None]
    d = np.linspace(0, 2 * pi, 5)[None, :, None, None]
    e = np.cos(a) * tilt[:, None] + np.sin(a) * b[:, None]
    p = (
        P[:, None, None]
        + (r + wire * np.cos(d)) * e[:, None]
        + wire * np.sin(d) * np.cross(tilt, b)[:, None, None]
    )
    batch(s, p, "steel")


def ellipse(t, z, a=0.19, b=0.161, y=-0.034):
    t, z = np.broadcast_arrays(t, z)
    return np.stack([np.sin(t) * a, y - np.cos(t) * b, z], axis=-1)


def collar(s):
    for side in [-1, 1]:
        a = V([side * 0.131, -0.126, 1.336])
        b = V([side * 0.117, -0.005, 1.458])
        c = V([side * 0.114, 0.16, 1.329])
        u = np.linspace(0, 1, 15)[:, None]
        p = (1 - u) ** 2 * a + 2 * (1 - u) * u * (b + 0.108 * Z) + u**2 * c
        s.panel(np.stack([p - 0.032 * X, p + 0.032 * X], 1), "boot")
        for k in [-1, 1]:
            s.line(p + 0.028 * k * X, 0.002, "bronze")


@lru_cache(None)
def armour(rank):
    kind, cloth, cape, trim = RANK[rank]
    s = make("cuirass")
    # Open at the axilla. The lower girdle is continuous.
    bands = [
        (-pi, pi, 1.012, 1.176),
        (-0.84, 0.84, 1.176, 1.346),
        (pi - 0.82, pi + 0.82, 1.176, 1.346),
    ]
    for j, (a, b, lo, hi) in enumerate(bands):

        def band(l, h, mat, offset=0):
            loft(
                s,
                [
                    (d, 0.187 + offset, 0.158 + offset, -0.034)
                    for d in (
                        np.linspace(l, h, 22)
                        if kind == "lamellar" and h - l > 0.04
                        else [l, h]
                    )
                ],
                mat,
                n=80,
                start=a - pi / 2,
                end=b - pi / 2,
            )

        band(lo, hi, "leather" if kind == "leather" else "ink")
        if kind == "mail":
            q = []
            tangents = []
            norm = []
            for i, z in enumerate(np.arange(lo + 0.006, hi, 0.0116)):
                t = (
                    np.linspace(a, b, round((b - a) * 13), endpoint=False)
                    + (i % 2) * 0.035
                )
                q.extend(ellipse(t, z, 0.193, 0.164))
                for ang in t:
                    tangents.append((cos(ang), sin(ang), 0))
                    norm.append(np.array([sin(ang), -cos(ang), 0]) * (-1) ** i)
            mail(s, V(q), V(tangents), V(norm), 0.0076, 0.0018)
        if kind == "lamellar":
            # Slight taper, rolled lower edge and contrasting cords in pairs.
            count = round((b - a) * 6.2)
            step = (b - a) / count
            for i in range(4):
                z = lo + (hi - lo) * i / 4
                for t in np.linspace(a + step / 2, b - step / 2, count):
                    k = t + step * V([-0.49, -0.37, 0.37, 0.49])
                    L = (hi - lo) / 4
                    p = []
                    for dz, o, w in [
                        (0, 0.006, 0.64),
                        (0.003, 0.008, 0.95),
                        (0.008, 0.007, 1),
                        (L, 0.003, 1),
                        (L + 0.002, 0, 0.84),
                    ]:
                        p.append(ellipse(t + (k - t) * w, z + dz, 0.19 + o, 0.161 + o))
                    s.panel(p, "steel" if s.rng.random() > 0.19 else "link")
                    for d in [-0.23, 0.23]:
                        v = ellipse(t + d * step, z + 0.026, 0.197, 0.168)
                        s.rod(
                            v - 0.004 * Z, v + 0.004 * Z, 0.00185, "seam", 5, caps=False
                        )
        if kind == "leather":
            for z in [lo + 0.005, hi - 0.005]:
                t = np.linspace(a, b, 42)
                s.line(ellipse(t, z, 0.188, 0.159), 0.0023, "seam")
            if j:
                for ang in [a, b]:
                    s.line(ellipse(ang, [lo, hi], 0.188, 0.16), 0.004, "oxblood")
        if j:
            band(hi - 0.012, hi + 0.003, trim, 0.012)
        else:
            band(lo - 0.009, lo + 0.01, "oxblood", 0.015)
    if kind == "leather":
        for d in [-1, 1]:
            p = ellipse(
                d * np.linspace(0.04, 0.72, 12),
                1.212 + 0.095 * np.linspace(0, 1, 12) ** 1.65,
                0.188,
                0.159,
            )
            s.line(p, 0.003, "bronze")
            for v in p[::3]:
                s.oval(v, [0.006] * 3, trim, n=8, b=4)
    for x in [-1, 1]:
        s.oval([x * 0.101, -0.181, 1.32], [0.023, 0.012, 0.023], trim, n=18)
        s.oval(
            [x * 0.101, -0.192, 1.32],
            [0.011, 0.006, 0.011],
            "sea" if rank != "line" else "leather",
        )
    # Follow the wider scapulae and open the armholes. Curve the bib around
    # the neck and pinch the waist, moving rivets and loops with the plates.
    for panel in s.parts:
        x, y, z = panel.p.T
        back = smooth(0.0, 0.08, y)
        top = smooth(1.156, 1.305, z)
        y += back * (
            0.010 + 0.037 * smooth(0.0, 0.137, abs(x)) * smooth(1.158, 1.238, z)
        )
        y -= (
            smooth(0.083, 0.127, -y)
            * (0.009 + 0.015 * smooth(0.022, 0.128, abs(x)))
            * smooth(1.104, 1.184, z)
            * smooth(1.359, 1.264, z)
        )
        x *= 1 - 0.041 * (1 - top)
        z += 0.036 * top * (0.34 + np.minimum(1, abs(x / 0.14)) ** 2) - 0.022 * (
            1 - top
        ) * smooth(0.115, 0.183, abs(x))
    return s


@lru_cache(None)
def body(rank):
    s = make("tunic")
    kind, cloth, cape, trim = RANK[rank]
    loft(
        s,
        [
            (0.93, 0.182, 0.137, -0.019),
            (1.01, 0.165, 0.137, -0.027),
            (1.12, 0.17, 0.142, -0.034),
            (1.24, 0.18, 0.145, -0.034),
            (1.348, 0.179, 0.123, -0.018),
            (1.393, 0.181, 0.105, 0),
            (1.444, 0.084, 0.08, -0.013),
            (1.435, 0.059, 0.07, -0.018),
        ],
        cloth,
        rip=0.0026,
        n=72,
    )
    loft(s, [(1.405, 0.105, 0.086, -0.013), (1.435, 0.075, 0.078, -0.015)], cape)
    s.node = "neck"
    loft(s, [(1.385, 0.073, 0.071, -0.024), (1.535, 0.058, 0.061, -0.029)], "skin")
    if kind:
        attach(s, armour(rank))
        s.node = "straps"
        collar(s)
    s.node = "belt"
    loft(
        s,
        [
            (0.943, 0.191, 0.162, -0.025),
            (0.946, 0.194, 0.164, -0.025),
            (0.996, 0.19, 0.16, -0.025),
            (1, 0.185, 0.155, -0.025),
        ],
        "boot",
    )
    for z in [0.95, 0.993]:
        s.line(
            ellipse(np.linspace(-pi, pi, 86), z, 0.194, 0.164, -0.025), 0.002, "seam"
        )
    for t in np.arange(-pi, pi, 0.26):
        s.oval(ellipse(t, 0.971, 0.195, 0.164, -0.025), [0.005] * 3, trim, n=7, b=4)
    s.box([0.016, -0.193, 0.97], [0.069, 0.011, 0.049], trim)
    s.box([0.016, -0.199, 0.97], [0.048, 0.011, 0.029], "leather")
    s.rod([0.041, -0.21, 0.97], [0.008, -0.21, 0.97], 0.003, trim)
    if kind:
        s.node = "scabbard"
        sheath(s)
    return s


def mantle(rank, t, speed):
    s = make("mantle")
    kind, cloth, cape, trim = RANK[rank]
    length = {"line": 0.56, "palace": 0.651, "command": 0.715, "civil": 0.41}[rank]
    u, x = np.meshgrid(np.linspace(0, 1, 31), np.linspace(-1, 1, 64), indexing="ij")
    z = (
        1.447
        - 0.014 * x * x
        - u * (length - 0.071 * x * x)
        + 0.012 * u * np.sin(x * 8 + t * 2)
    )
    p = x * (0.126 + 0.102 * u) + u * u * 0.036 * np.sin(t * 2.7 + u * 3) * (
        0.45 + speed
    )
    y = (
        0.103
        + 0.129 * (1 - np.exp(-24 * u))
        + 0.092 * u * speed
        - 0.007 * x * x
        + 0.017 * np.sin(12 * x + u * 3)
        + 0.009 * np.sin(24 * x - 3 * u + t)
        + 0.006 * u * np.sin(x * 40 + t * 2)
    )
    q = np.stack([p, y, z], -1)
    s.panel(q, cape)
    for path in [q[-1], q[:, 0], q[:, -1]]:
        s.line(path, 0.0045, trim if rank != "line" else "oxblood")
    if rank in ["palace", "command"]:
        s.panel(q[-3:-1] + Y * 0.002, "saffron")
    return s


def sheath(s):
    base = V([0.196, -0.064, 0.939])
    d = unit([0.117, 0.47, -0.87])
    s.rod(base + 0.036 * Z, base - 0.07 * Z, 0.014, "boot")
    scabbard(s, base, d)
    s.rod(base, base + 0.714 * d, 0.029, "oxblood", 14, 0.02)
    for k in [0, 0.056, 0.65, 0.711]:
        s.rod(
            base + d * (k - 0.008),
            base + d * (k + 0.008),
            0.031 - k * 0.013,
            "bronze",
            14,
        )
    s.oval(base + 0.714 * d, [0.019] * 3, "bronze")


def scabbard(s, base, d):
    s.rod(base - X * 0.071, base + X * 0.071, 0.011, "bronze")
    s.rod(base, base - 0.122 * d, 0.016, "boot")
    for k in np.arange(0.02, 0.12, 0.014):
        s.ring(base - k * d, d, 0.016, 0.0015, "weld", 12, 5)
    s.oval(base - 0.132 * d, [0.029, 0.021, 0.017], "brass")


def edge(s, p, d, width, L, mat="polished"):
    d = unit(d)
    r = frame(d)
    q = np.array([[0, -0.005], [width, 0], [0, 0.005], [-width, 0], [0, -0.005]])
    s.panel(
        [
            p + z * L * d + (q * w) @ r[:, :2].T
            for z, w in [(0, 0.6), (0.15, 1), (0.76, 0.83), (1, 0.008)]
        ],
        mat,
        True,
    )


@lru_cache(None)
def arms_rack():
    s = make("spatha")
    p = np.array([-0.16, 0, 0.83])
    scabbard(s, p, -Z)
    edge(s, p, -Z, 0.027, 0.732)
    s.node = "bow"
    p = 0.32 * X + 0.68 * Z
    q = [
        p + V([x, 0, z])
        for x, z in [
            (-0.14, -0.622),
            (-0.18, -0.57),
            (-0.118, -0.42),
            (-0.031, -0.25),
            (0, -0.085),
            (0, 0.085),
            (-0.031, 0.25),
            (-0.118, 0.42),
            (-0.18, 0.57),
            (-0.14, 0.622),
        ]
    ]
    s.line(q, 0.014, "oak", 14)
    s.line([q[0], q[1], q[-2], q[-1]], 0.0015, "seam")
    s.rod(q[4], q[5], 0.019, "oxblood")
    for z in [-0.57, -0.25, 0.25, 0.57]:
        s.ring(
            p + Z * z + (-0.18 if abs(z) > 0.3 else -0.031) * X,
            Z,
            0.014,
            0.003,
            "brass",
        )
    s.node = "quiver"
    base = 0.487 * X + 0.01 * Z
    s.rod(base, base + 0.509 * Z, 0.052, "leather", 24, end=0.069)
    for i in [0, 0.075, 0.495]:
        s.rod(base + i * Z, base + (i + 0.018) * Z, 0.055 + 0.035 * i, "bronze", 24)
    for i in range(12):
        a = i * pi / 6
        d = V([cos(a), sin(a), 0])
        v = base + 0.048 * d + toss(i) * Z
        s.rod(base + 0.022 * d, v, 0.004, "reed")
        for j in range(3):
            f = rz(2 * pi * j / 3) @ X
            s.quad(
                v - 0.105 * Z,
                v - 0.092 * Z + 0.011 * f,
                v - 0.017 * Z + 0.014 * f,
                v - 0.011 * Z,
                "wool" if j else "madder",
            )
    return s


def toss(i):
    return 0.74 + 0.046 * sin(7 * i)


@lru_cache(None)
def helm(rank):
    s = make("helmet")
    trim = RANK[rank][3]
    # Lower brow at 1.621, finial 1.839.
    prof = [
        (1.621, 0.097, 0.118, -0.022),
        (1.641, 0.097, 0.118, -0.022),
        (1.69, 0.084, 0.104, -0.022),
        (1.736, 0.057, 0.069, -0.022),
        (1.764, 0.02, 0.026, -0.022),
        (1.772, 0.001, 0.001, -0.022),
    ]
    loft(s, prof, "steel", n=64)
    for angle in np.arange(6) * pi / 3:
        p = []
        for z, a, b, y in prof[:-1]:
            t = angle + np.linspace(-1, 1, 5) * 0.009 / a
            p.append(ellipse(t, z, a + 0.002, b + 0.002, y))
        s.panel(p, trim)
        for q in p[1:4]:
            s.oval(q[2], [0.0035] * 3, "polished", n=7, b=4)
    loft(s, [(z, 0.0995, 0.121, -0.022) for z in (1.621, 1.647)], trim, n=64)
    for ang in np.arange(38) * 2 * pi / 38:
        s.oval(
            ellipse(ang, 1.635, 0.0995, 0.121, -0.022),
            [0.0037] * 3,
            "polished",
            n=7,
            b=4,
        )
    s.spin(
        [0, -0.022, 1.761],
        Z,
        [
            (0, 0.034),
            (0.008, 0.026),
            (0.012, 0.012),
            (0.029, 0.006),
            (0.038, 0.013),
            (0.047, 0.007),
            (0.061, 0.005),
            (0.071, 0.011),
            (0.078, 0.006),
            (0.078, 0),
        ],
        trim,
    )
    for d in [-1, 1]:
        p = []
        for z, r, y, k in [
            (1.497, 0.069, -0.065, 0.076),
            (1.502, 0.077, -0.061, 0.23),
            (1.579, 0.093, -0.048, 0.34),
            (1.625, 0.096, -0.042, 0.335),
        ]:
            p.append(ellipse(pi * d / 2 + np.linspace(-k, k, 10), z, r, 0.104, y))
        s.panel(p, "steel")
        s.line(
            [v[0] for v in p]
            + list(p[-1])
            + [v[-1] for v in p[::-1]]
            + list(p[0][::-1]),
            0.002,
            trim,
        )
    s.node = "aventail"
    loft(
        s,
        [
            (1.437, 0.137, 0.134, -0.004),
            (1.495, 0.105, 0.123, -0.018),
            (1.62, 0.095, 0.115, -0.022),
        ],
        "link",
        start=-0.32,
        end=pi + 0.32,
    )
    q = []
    tang = []
    norm = []
    for j, z in enumerate(np.arange(1.443, 1.622, 0.012)):
        frac = (z - 1.443) / 0.179
        for t in np.linspace(-0.29, pi + 0.29, 29, endpoint=False) + 0.062 * (j % 2):
            a = np.interp(z, [1.437, 1.495, 1.62], [0.137, 0.105, 0.095])
            q.append(
                [
                    (a + 0.003) * cos(t),
                    (0.14 - 0.021 * frac) * sin(t) - 0.006 - 0.016 * frac,
                    z,
                ]
            )
            tang.append([-sin(t), cos(t), 0])
            norm.append(np.array([cos(t), sin(t), 0]) * (-1) ** j)
    mail(s, V(q), V(tang), V(norm))
    return s


@lru_cache(None)
def head(rank):
    s = make("face")
    hair = "beard" if rank == "command" else "hair"
    loft(
        s,
        [
            (1.472, 0.018, 0.028, -0.067),
            (1.48, 0.039, 0.051, -0.054),
            (1.497, 0.057, 0.067, -0.042),
            (1.533, 0.068, 0.081, -0.034),
            (1.564, 0.076, 0.094, -0.025),
            (1.594, 0.076, 0.09, -0.023),
            (1.625, 0.078, 0.096, -0.023),
            (1.673, 0.068, 0.087, -0.02),
            (1.703, 0.044, 0.055, -0.018),
            (1.709, 0.002, 0.002, -0.02),
        ],
        "skin",
        n=52,
    )
    loft(
        s,
        [
            (1.533, 0.011, 0.009, -0.117),
            (1.541, 0.015, 0.016, -0.121),
            (1.553, 0.012, 0.016, -0.118),
            (1.604, 0.008, 0.008, -0.11),
        ],
        "skin",
    )
    for d in [-1, 1]:
        s.oval([d * 0.071, -0.003, 1.553], [0.013, 0.02, 0.034], "skin")
        s.oval([d * 0.012, -0.122, 1.539], [0.008, 0.008, 0.006], "skin")
        s.oval([d * 0.01, -0.128, 1.535], [0.004, 0.003, 0.0017], "shade")
        s.oval([d * 0.031, -0.105, 1.58], [0.014, 0.004, 0.004], "pearl", rz(d * 0.46))
        s.oval([d * 0.03, -0.109, 1.58], [0.004, 0.002, 0.004], "brow")
        for h, w, k, m in [
            (1.582, 0.004, 0.002, "shade"),
            (1.595, 0.004, 0.0030, hair),
            (1.578, -0.003, 0.0013, "shade"),
        ]:
            s.line(
                [
                    [
                        x * d,
                        -0.117 + 0.021 * (x / 0.05) ** 2,
                        h + w * sin(pi * (x - 0.012) / 0.04),
                    ]
                    for x in np.linspace(0.012, 0.052, 10)
                ],
                k,
                m,
            )
        s.line(
            [
                [d * 0.003, -0.116, 1.527],
                [d * 0.017, -0.113, 1.525],
                [d * 0.027, -0.111, 1.508],
            ],
            0.0055,
            hair,
        )
    for h in [1.515, 1.509]:
        s.oval([0, -0.113, h], [0.022, 0.004, 0.0035], "lip")
    if rank != "palace":
        loft(
            s,
            [
                (1.455, 0.012, 0.027, -0.074),
                (1.466, 0.037, 0.04, -0.07),
                (1.498, 0.062, 0.075, -0.039),
                (1.513, 0.066, 0.082, -0.03),
            ],
            hair,
            rip=0.0021,
            n=60,
        )
        for t in np.linspace(-1.54, 1.54, 26):
            s.line(
                [
                    [sin(t) * 0.067, -0.03 - cos(t) * 0.082, 1.505],
                    [sin(t) * 0.057, -0.044 - cos(t) * 0.073, 1.488],
                    [sin(t) * 0.035, -0.067 - cos(t) * 0.043, 1.458 + 0.012 * abs(t)],
                ],
                0.0024,
                hair,
            )
    if rank != "civil":
        attach(s, helm(rank))
    else:
        s.oval([0, -0.012, 1.644], [0.084, 0.104, 0.078], hair)
    return s


@lru_cache(None)
def shield():
    # The origin is the grip. Hammered central boss, oval, inset XP and studs.
    s = make("shield")
    W, H = 0.331, 0.444

    def face(x, z, off=0):
        return V([W * x, -0.123 + 0.049 * (x * x + z * z) - off, H * z])

    def arc(t, r, off=0):
        return face(sin(t) * r, cos(t) * r, off)

    def strip(q, m):
        s.panel(
            [[arc(t, r, b) for t in np.linspace(0, 2 * pi, 97)] for r, b in q], m, True
        )

    strip(
        [(1, -0.021), (0.88, -0.021), (0.61, -0.021), (0.32, -0.021), (0, -0.021)],
        "cedar",
    )
    strip([(0, 0), (0.2, 0), (0.4, 0), (0.6, 0), (0.8, 0), (0.94, 0), (1, 0)], "sea")
    strip(
        [
            (0.923, 0.001),
            (0.945, 0.004),
            (0.984, 0.004),
            (1, 0.001),
            (1, -0.021),
            (0.98, -0.023),
            (0.92, -0.022),
        ],
        "brass",
    )
    for r in [0.925, 0.985]:
        s.line([arc(t, r, 0.004) for t in np.linspace(0, 2 * pi, 97)], 0.003, "oxblood")
    for t in np.linspace(0, 2 * pi, 51, endpoint=False):
        s.oval(arc(t, 0.955, 0.005), [0.006, 0.003, 0.006], "azure", n=7, b=4)
    for p in [
        [(-0.70, -0.50), (0.70, 0.50)],
        [(-0.70, 0.50), (0.70, -0.50)],
        [(0, -0.8), (0, 0.806)],
        [
            (0, 0.79),
            (0.147, 0.79),
            (0.27, 0.736),
            (0.295, 0.643),
            (0.249, 0.56),
            (0.108, 0.523),
            (0, 0.532),
        ],
    ]:
        for u, v in zip(p, p[1:]):
            points = [face(*mix(V(u), V(v), k), 0.0025) for k in np.linspace(0, 1, 19)]
            s.line(points, 0.021, "brass", 9)
            for vtx in points[3:-1:4]:
                s.oval(vtx - 0.021 * Y, [0.006, 0.003, 0.006], "oxblood", n=6, b=3)
    for t in [-0.8, 0.8]:
        s.box(face(0, t, 0.007), [0.101, 0.026, 0.02], "brass")
    s.spin(
        -0.115 * Y,
        -Y,
        [
            (0, 0.119),
            (0.037, 0.112),
            (0.041, 0.09),
            (0.041, 0.081),
            (0.076, 0.067),
            (0.101, 0.04),
            (0.11, 0.003),
        ],
        "azure",
        n=56,
    )
    s.ring(-0.156 * Y, Y, 0.086, 0.007, "brass", 40)
    s.rod(-0.221 * Y, -0.23 * Y, 0.02, "brass", 20)
    for t in np.linspace(0, 2 * pi, 14, endpoint=False):
        s.oval([0.098 * cos(t), -0.156, 0.098 * sin(t)], [0.005] * 3, "seam", n=8, b=4)
    s.node = "handle"
    s.rod(-Z * 0.094, Z * 0.094, HANDLE, "boot", 24)
    for d in [-1, 1]:
        s.rod(Z * 0.084 * d, Z * 0.084 * d - 0.107 * Y, 0.015, "bronze")
    return s


@lru_cache(None)
def spear():
    s = make("shaft")
    s.rod(0.048 * Z, 2.095 * Z, HANDLE, "pine", 24)
    s.spin(
        0 * Z,
        Z,
        [(0, 0), (0, 0.01), (0.05, 0.018), (0.108, 0.018), (0.11, 0.014)],
        "steel",
    )
    s.rod(2.055 * Z, 2.183 * Z, 0.02, "steel", 20, 0.012)
    edge(s, Z * 2.148, Z, 0.027, 0.229)
    for z in [2.009, 2.045, 2.062, 0.12]:
        s.rod(z * Z, (z + 0.011) * Z, 0.017, "bronze")
    return s


@lru_cache(None)
def fist(d):
    s = make("hand")
    s.oval([d * 0.033, 0.018, 0.001], [0.022, 0.032, 0.048], "skin", ry(-0.037 * d))
    for i in range(4):
        z = (1.5 - i) * 0.0202
        r = 0.00995 - i * 0.0003
        t = np.linspace(0.65, -3.49 + 0.075 * i, 20)
        R = HANDLE + r + 0.00022
        p = np.column_stack([d * R * np.cos(t), R * np.sin(t), t * 0 + z])
        s.line(p, r, "skin", 12)
        s.oval(p[-1], [r] * 3, "skin", n=12, b=6)
        s.oval(p[-2] + V([-d * 0.009, 0, 0]), [0.002, 0.006, 0.005], "seam", n=10, b=5)
    s.line(
        [
            [d * 0.041, 0.032, 0.02],
            [d * 0.016, 0.032, 0.041],
            [-d * 0.014, 0.023, 0.039],
            [-d * 0.031, 0.007, 0.025],
            [-d * 0.036, -0.015, 0.013],
        ],
        0.011,
        "skin",
        12,
    )
    s.oval([-d * 0.036, -0.015, 0.013], [0.011] * 3, "skin")
    return s
