"""Goat, dromedary, horse and cow, in the same shoulder-height frame as the flock."""

from motion import Spec
from coat import *

defaults = {
    "goat": (0.682, 47, 0.85),
    "camel": (1.83, 510, 1.31),
    "horse": (1.47, 435, 1.37),
    "cow": (1.27, 465, 1.04),
}
bay = V([0.249, 0.072, 0.026])
buff = V([0.498, 0.263, 0.109])
hazel = V([0.168, 0.054, 0.016])
soot = V([0.027, 0.017, 0.012])
palette = dict(goat=V([0.312, 0.184, 0.092]), camel=buff, horse=bay, cow=hazel)


def grazer(k, weight):
    h, w, speed = defaults[k]
    H = h * (weight / w) ** 0.26
    args = {
        "goat": (
            0.381,
            -0.413,
            0.118,
            0.775,
            0.746,
            (0.363, 0, 0.768),
            (0.668, 0, 1.125),
            0.63,
            0.065,
            (7, 13, 6, 4, 13),
        ),
        "camel": (
            0.423,
            -0.428,
            0.125,
            0.812,
            0.792,
            (0.409, 0, 0.839),
            (0.949, 0, 1.357),
            0.319,
            0.064,
            (7, 12, 7, 5, 17),
        ),
        "cow": (
            0.431,
            -0.505,
            0.142,
            0.742,
            0.721,
            (0.382, 0, 0.768),
            (0.811, 0, 1.035),
            0.794,
            0.069,
            (7, 13, 6, 5, 18),
        ),
        "horse": (
            0.383,
            -0.405,
            0.112,
            0.778,
            0.756,
            (0.325, 0, 0.802),
            (0.724, 0, 1.275),
            0.876,
            0.062,
            (7, 18, 6, 5, 17),
        ),
    }
    dc = 0.527 if k == "camel" else 0.615
    return Spec(
        k, H, 1.0, *args[k], duty=(dc, dc), rate=0.047 if k == "camel" else 0.227
    )


def body(g, s, dirty, wool):
    k = s.name
    back = [
        (-0.575, 0.756, 0.007, 0.043, 0.043),
        (-0.537, 0.759, 0.101, 0.15, 0.146),
        (-0.441, 0.764, 0.16, 0.232, 0.203),
        (-0.322, 0.751, 0.163, 0.223, 0.201),
        (-0.181, 0.733, 0.171, 0.206, 0.215),
        (-0.026, 0.732, 0.195, 0.217, 0.25),
        (0.194, 0.741, 0.213, 0.248, 0.274),
        (0.326, 0.745, 0.177, 0.266, 0.244),
        (0.449, 0.76, 0.119, 0.185, 0.189),
        (0.512, 0.774, 0.021, 0.061, 0.054),
    ]
    if k == "camel":
        back = [
            (
                x,
                z + 0.032,
                w * 0.91,
                h + 0.302 * np.exp(-(((x + 0.061) / 0.192) ** 2)),
                b * 0.847,
            )
            for x, z, w, h, b in back
        ]
    if k == "goat":
        back = [(x, z, w * 0.854, h, b * 0.951) for x, z, w, h, b in back]
    if k == "cow":
        back = [(x * 1.144, z, w * 1.126, h, b * 1.237) for x, z, w, h, b in back]
        g.oval([-0.336, 0, 0.477], [0.127, 0.113, 0.105], (0.57, 0.276, 0.183), k=45)
        for i in [-1, 1]:
            for j in [-1, 1]:
                g.oval(
                    [-0.336 + i * 0.041, j * 0.049, 0.378],
                    [0.014, 0.015, 0.049],
                    (0.427, 0.176, 0.094),
                    ry(i * 0.117),
                    k=19,
                )

    def paint(p, a):
        x, y, z = p.transpose(2, 0, 1)
        ground = palette[k]
        pale = np.clip((0.668 - z) * 3, 0, 1)
        if k == "cow":
            wave = (
                np.sin(x * 11 + 1.14 * np.cos(3 * a))
                + 0.309 * np.sin(a * 11 + x * 32)
                + 0.191 * np.sin(52 * x + 19 * a)
            )
            pale = np.maximum(pale, np.clip((wave - 0.42) * 17, 0, 1))
        if k == "goat":
            ground = (
                ground * (1 - 0.761 * np.exp(-(((z - 1) / 0.055) ** 2)))[:, :, None]
            )
        if k == "horse":
            pale *= 0.103
        if k == "camel":
            ground = ground * (1 - 0.41 * np.clip(5 * (z - 1.08), 0, 1))[:, :, None]
        return (ground + (bone - ground) * pale[:, :, None]) * (
            g.r(0.82, 1.099, a.shape) - dirty * 0.14
        )[:, :, None]

    p, n, c = g.loft(back, paint, 148, 122)
    g.hair(
        p,
        n,
        c,
        7464,
        0.034 if k in ("camel", "goat") else 0.012,
        0.0015,
        (-0.72, 0.05, -0.853),
    )


def collar(g, s, dirty, wool):
    length = np.linalg.norm(V(s.poll) - s.neck)
    k = s.name
    profile = [
        (-0.14, 0, 0.035, 0.108, 0.123),
        (-0.012, 0, 0.144, 0.218, 0.151),
        (0.144, 0.022, 0.129, 0.224, 0.181),
        (length * 0.617, 0.033, 0.103, 0.172, 0.153),
        (length - 0.03, 0.011, 0.087, 0.122, 0.106),
        (length + 0.051, 0, 0.027, 0.048, 0.063),
    ]
    if k == "camel":
        profile = [
            (-0.124, 0.003, 0.051, 0.087, 0.061),
            (0.047, -0.045, 0.143, 0.149, 0.142),
            (0.201, -0.164, 0.098, 0.131, 0.109),
            (0.33, -0.177, 0.077, 0.111, 0.092),
            (0.486, -0.111, 0.068, 0.102, 0.087),
            (0.641, -0.031, 0.073, 0.099, 0.083),
            (length, 0, 0.069, 0.095, 0.086),
            (length + 0.058, 0, 0.029, 0.021, 0.037),
        ]
    if k == "cow":
        profile = [(x, z, w, h * 0.85, b * 1.45) for x, z, w, h, b in profile]
    if k == "goat":
        profile = [(x, z, w * 0.8, h * 0.733, b * 0.737) for x, z, w, h, b in profile]

    def tint(p, a):
        line = np.exp(-((p[:, :, 1] / 0.033) ** 2)) * np.clip(10 * p[:, :, 2], 0, 1)
        return (
            palette[k]
            * (
                g.r(0.83, 1.08, a.shape)
                - (0.58 if k in ["horse", "goat"] else 0.16) * line
            )[:, :, None]
        )

    p, n, c = g.loft(profile, tint, 92, 84)
    g.hair(p, n, c, 3062, 0.026 if k == "camel" else 0.014, 0.001, (-0.68, 0, -0.81))
    if k == "horse":
        u, t = np.meshgrid(
            np.linspace(0.031, length + 0.018, 85), np.linspace(0, 1, 20)
        )
        profile = V(profile)

        def top(i):
            return PchipInterpolator(profile[:, 0], profile[:, i])(u)

        z = (
            top(1)
            + top(3)
            + 0.03
            - t * (0.22 + 0.042 * np.sin(19 * u) + 0.023 * np.sin(75 * u))
        )
        reach = np.clip(t * 2.927, 0, 1)
        pts = np.stack(
            [
                u - 0.085 * t,
                -(0.012 + (top(2) + 0.012) * np.sin(reach * 1.54))
                - 0.005 * np.sin(88 * u + np.cos(41 * u))
                - 0.004 * np.cos(144 * u + 3 * t),
                z,
            ],
            2,
        )
        c = soot * g.r(0.44, 1.43, t.shape)[:, :, None]
        _, n = g.patch(pts, c, shine=-4)
        g.hair(pts, n, c, 3229, 0.064, 0.00151, (-0.4, -0.25, -1))


def brow(g, s, dirty, wool):
    k = s.name
    base = palette[k]

    def tint(p, a):
        x, y, z = p.transpose(2, 0, 1)
        blaze = np.exp(-((y / (0.025 + 0.011 * np.sin(19 * x))) ** 4)) * np.clip(
            z * 21, 0, 1
        )
        if k == "cow":
            blaze = np.clip(blaze + 0.824, 0, 1)
        if k == "camel":
            blaze *= 0.08
        pale = base + (bone - base) * blaze[:, :, None] * 0.963
        mask = np.clip((x - 0.223) * 17, 0, 1)[:, :, None]
        nose = soot if k in ["goat", "horse"] else V([0.312, 0.148, 0.084])
        return (pale + (nose - pale) * mask) * g.r(0.835, 1.153, a.shape)[:, :, None]

    profile = [
        (-0.096, 0.004, 0.021, 0.042, 0.017),
        (-0.06, 0.006, 0.089, 0.105, 0.104),
        (0.03, -0.01, 0.113, 0.114, 0.134),
        (0.117, -0.009, 0.087, 0.092, 0.121),
        (0.191, -0.002, 0.061, 0.073, 0.077),
        (0.255, -0.007, 0.067, 0.059, 0.068),
        (0.297, -0.014, 0.045, 0.046, 0.054),
        (0.311, -0.02, 0.014, 0.012, 0.023),
    ]
    p, n, c = g.loft(profile, tint, 106, 96)
    g.hair(p, n, c, 1661, 0.012, 0.00067, (-0.78, 0, -0.42))
    for side in (-1, 1):
        eye(g, [0.073, 0.094 * side, 0.038], [0.396, side, 0.22], 0.0213)
        tip = soot if k in ("horse", "goat") else V([0.282, 0.122, 0.071])
        g.oval(
            [0.272, 0.033 * side, -0.012], [0.054, 0.046, 0.051], tip, k=34, shine=0.034
        )
        g.oval(
            [0.291, 0.059 * side, 0.013],
            [0.018, 0.011, 0.008],
            black * 0.31,
            rz(0.474 * side) @ ry(-0.719),
            k=26,
            shine=0.063,
        )
        g.path(
            [
                [0.319, 0, -0.042],
                [0.309, 0.041 * side, -0.047],
                [0.269, 0.063 * side, -0.044],
                [0.225, 0.058 * side, -0.049],
            ],
            [0.004, 0.004, 0.002, 0.00042],
            black,
        )
        t = np.linspace(0, 1, 59)
        if k in ("cow", "goat"):
            if k == "cow":
                curve = [
                    -0.011 + 0.069 * t * t,
                    side * (0.029 + 0.28 * t),
                    0.042 + 0.074 * t + 0.123 * t**4,
                ]
            else:
                curve = [
                    -0.034 - 0.236 * t * t,
                    side * (0.049 + 0.116 * t**1.4),
                    0.072 + 0.419 * t - 0.184 * t**3,
                ]
            radius = (0.042 - 0.0414 * t**1.33) * (1 + 0.065 * np.cos(111 * t))
            color = (V([0.52, 0.376, 0.19]) if k == "cow" else hazel) * (
                1.08 - 0.69 * t**3
            )[:, None, None]
            g.path(np.stack(curve, 1), radius, color, 24)
    g.oval([0.24, 0, -0.052], [0.066, 0.056, 0.028], base * 0.71, k=30)
    if k == "goat":
        t = np.linspace(0, 1, 12)
        g.path(
            np.stack([0.186 + 0.072 * t, 0 * t, -0.038 - 0.22 * t], 1),
            0.046 * (1 - t) + 0.001,
            soot,
            31,
        )
        for j in range(52):
            start = V([g.r(0.147, 0.218), g.r(-0.029, 0.029), -0.045])
            g.path(
                [
                    start,
                    start + [0.022, 0, -0.116],
                    start + [0.085, 0, g.r(-0.232, -0.184)],
                ],
                [0.008, 0.006, 0.00006],
                soot * g.r(0.6, 1.71),
            )
    factor = {
        "goat": [0.939, 0.974, 0.95],
        "horse": [1.2, 0.821, 0.972],
        "cow": [1.08, 1.124, 1.019],
        "camel": [0.969, 0.835, 0.742],
    }[k]
    for v, f in g.parts:
        v[:, :3] *= factor
        v[:, 3:6] = unit(v[:, 3:6] / factor)


def pad(g, s):
    if s.name != "camel":
        return hoof(g, s)
    for side in (-1, 1):
        a, z = np.meshgrid(
            np.linspace(0, 2 * pi, 19), [0, 0.002, 0.009, 0.024, 0.046, 0.063, 0.081]
        )
        w = np.array([1.0, 1.045, 1.121, 1.075, 0.975, 0.797, 0.497])[:, None]
        pts = np.stack(
            [
                -0.009 + 0.0505 * w * np.cos(a) - 0.28 * z,
                side * (0.016 - 0.082 * z) + 0.024 * w * np.sin(a),
                z,
            ],
            2,
        )
        g.patch(pts, buff * (0.55 + z * 6)[:, :, None])
        g.oval([0.036, side * 0.017, 0.02], [0.014, 0.015, 0.012], soot * 2, k=27)


def brush(g, pts, k):
    t = np.linspace(0, 1, len(pts))
    g.path(pts, (0.038 - 0.029 * t), palette[k] * 0.76, 19)
    start = {"goat": 2, "camel": 9, "horse": 1, "cow": 11}[k]
    j = np.arange(62)[:, None]
    u = np.linspace(0, 1, len(t) - start)[None, :]
    rng = g.rng.random((62, 3, 1))
    w = (0.089 if k == "horse" else 0.041) * (0.31 + 0.79 * rng[:, 0])
    offset = np.stack(
        [
            w * (np.sin(18 * j + u) * np.sin(pi * u * 0.895) - 0.23 * u),
            w * np.cos(18 * j + u) * np.sin(2.65 * u),
            u * (-0.099 + 0.125 * rng[:, 1]),
        ],
        2,
    )
    if k == "goat":
        offset[:, :, 2] = 0.042 * u
    strands = pts[None, start:] + offset
    radius = (0.008 if k != "horse" else 0.014) * (1 - u**3) + 0.0001
    tangents = unit(np.gradient(strands, axis=1))
    t0 = tangents[:, 0]
    up = np.where((np.abs(t0[:, 2]) < 0.92)[:, None], [0, 0, 1], [1, 0, 0])
    plane = unit(np.cross(up, t0))
    normals = []
    for tangent in tangents.transpose(1, 0, 2):
        plane = unit(plane - tangent * (plane * tangent).sum(1, keepdims=True))
        normals.append(plane)
    axes = np.stack(normals, axis=1)
    angle = np.linspace(0, 2 * pi, 6)[None, None, :, None]
    n = axes[:, :, None] * np.cos(angle) + np.cross(tangents, axes)[
        :, :, None
    ] * np.sin(angle)
    p = strands[:, :, None] + n * radius[:, :, None, None]
    f = grid(len(t) - start, 6)[None] + np.arange(62)[:, None, None] * (
        (len(t) - start) * 6
    )
    col = soot * (0.5 + 1.1 * rng[:, 2, None, None])
    g.mesh(p, n, np.broadcast_to(col, p.shape), f.reshape(-1, 3), 0.012)
