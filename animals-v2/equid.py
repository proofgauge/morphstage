"""Dorsal cross, short mane, long ears, muzzle and optional tack."""

from coat import *
from motion import SEAT
from figures import person

dun = V([0.206, 0.153, 0.119])
dark = V([0.037, 0.024, 0.017])
grey = V([0.462, 0.403, 0.334])
leather = V([0.096, 0.043, 0.019])


def donkey_body(g, s, dirty, wool):
    sections = [
        (-0.526, 0.769, 0.003, 0.016, 0.021),
        (-0.497, 0.757, 0.087, 0.133, 0.133),
        (-0.421, 0.775, 0.141, 0.214, 0.201),
        (-0.327, 0.798, 0.159, 0.226, 0.202),
        (-0.199, 0.769, 0.147, 0.213, 0.185),
        (-0.067, 0.737, 0.173, 0.214, 0.228),
        (0.103, 0.741, 0.178, 0.219, 0.249),
        (0.242, 0.76, 0.163, 0.236, 0.244),
        (0.326, 0.774, 0.142, 0.227, 0.208),
        (0.402, 0.762, 0.106, 0.175, 0.143),
        (0.467, 0.772, 0.007, 0.053, 0.037),
    ]

    def colors(p, a):
        x, y, z = p.transpose(2, 0, 1)
        line = np.exp(-(((y + 0.002 * np.sin(44 * x)) / 0.018) ** 4)) * (z > 0.89)
        cross = np.exp(-(((x - 0.282 - 0.044 * np.cos(a) ** 2) / 0.018) ** 2)) * np.clip(
            (z - 0.691) * 5, 0, 1
        )
        darken = 1 - 0.897 * np.maximum(cross, line)
        pale = np.clip((0.717 - z) * 6.81, 0, 0.971)
        mottled = (
            1
            + 0.054 * np.sin(41 * x - 3 * a)
            + 0.039 * np.sin(58 * x + 21 * a)
            + g.r(-0.13, 0.13, a.shape)
        )
        field = 1 - dirty * (0.136 + 0.317 * pale * (1 + 0.56 * np.cos(37 * x)))
        return (dun + (1.46 * grey - dun) * pale[:, :, None]) * (mottled * darken * field)[:, :, None]

    p, n, c = g.loft(sections, colors, 136, 126)
    g.hair(p, n, c, 9800, 0.018, 0.00104, (-0.739, 0, -0.72), 0, 0.265)


def donkey_neck(g, s, dirty, wool):
    length = np.linalg.norm(V(s.poll) - s.neck)
    profile = [
        (-0.092, 0, 0.039, 0.129, 0.043),
        (0.041, 0, 0.118, 0.168, 0.142),
        (0.185, 0.016, 0.109, 0.145, 0.157),
        (0.328, 0.017, 0.086, 0.119, 0.117),
        (length, 0, 0.073, 0.101, 0.094),
        (length + 0.061, 0, 0.015, 0.032, 0.021),
    ]

    def colors(p, a):
        stripe = np.exp(-((p[:, :, 1] / 0.022) ** 4)) * (p[:, :, 2] > 0.07)
        return (
            dun
            * ((1 - 0.896 * stripe) * (0.967 + 0.076 * np.cos(10 * a) + g.r(-0.122, 0.124, a.shape)))[
                :, :, None
            ]
        )

    p, n, c = g.loft(profile, colors, 92, 97)
    g.hair(p, n, c, 2910, 0.015, 0.00068, (-1, 0, -0.49))
    # Stiff brush, with tufts of unequal heights along the crest.
    x = np.linspace(0.006, length + 0.012, 128)
    z = PchipInterpolator(V(profile)[:, 0], V(profile)[:, 1] + V(profile)[:, 3])(x)
    h = 0.039 + 0.002 * np.sin(x * 27) + g.r(-0.001, 0.001, len(x))
    u = np.linspace(-pi, pi, 17)
    p = np.stack(
        [
            x[:, None] - 0.013 * np.sin(u),
            np.zeros_like(x[:, None]) + 0.017 * np.cos(u),
            z[:, None] + h[:, None] * (np.sin(u) + 0.529),
        ],
        2,
    )
    c = dark * g.r(0.52, 1.18, p.shape[:2])[:, :, None]
    _, n = g.patch(p, c)
    g.hair(p, n, c, 3325, 0.026, 0.00094, (-0.126, 0, 1), 0, 0.166)


def donkey_face(g, s, dirty, wool):
    profile = [
        (-0.109, 0.019, 0.008, 0.029, 0.011),
        (-0.077, 0.002, 0.074, 0.103, 0.097),
        (-0.022, -0.021, 0.091, 0.128, 0.127),
        (0.049, -0.014, 0.094, 0.111, 0.127),
        (0.124, 0.005, 0.068, 0.081, 0.091),
        (0.213, 0.007, 0.052, 0.064, 0.069),
        (0.275, 0.007, 0.061, 0.064, 0.064),
        (0.324, 0.008, 0.064, 0.062, 0.069),
        (0.361, 0.007, 0.024, 0.034, 0.036),
        (0.369, 0.009, 0.002, 0.004, 0.003),
    ]

    def colors(p, a):
        x, y, z = p.transpose(2, 0, 1)
        white = np.clip((x - 0.186 + 0.009 * np.sin(11 * a)) * 13.47, 0, 1)
        ring = np.exp(-(((x - 0.062) / 0.056) ** 2) - ((z - 0.038) / 0.045) ** 2)
        stripe = np.exp(-((y / 0.016) ** 2)) * np.clip((z - 0.01) * 16, 0, 1)
        pale = np.maximum(np.maximum(white, ring * 0.975), stripe * 0.397)
        return (dun + (bone - dun) * pale[:, :, None] * 0.774) * g.r(0.773, 1.054, a.shape)[:, :, None]

    p, n, c = g.loft(profile, colors, 114, 104)
    g.hair(p, n, c, 2570, 0.009, 0.000453, (-0.839, 0, -0.379), 0, 0.24)
    for side in (-1, 1):
        eye(g, [0.069, side * 0.081, 0.038], [0.353, side, 0.241], 0.0179)
        g.oval(
            [0.308, 0.032 * side, 0.012],
            [0.052, 0.036, 0.052],
            lambda v: grey * (0.87 - 0.198 * v[:, :, 0] + g.r(-0.112, 0.112, v.shape[:2]))[:, :, None],
            k=46,
            shine=0.035,
        )
        q = frame([0.537, 0.786 * side, 0.58]) @ rz(side * -0.76)
        o = V([0.331, 0.053 * side, 0.036])
        g.oval(o, [0.029, 0.018, 0.008], muzzle, q, k=31, shine=0.051)
        g.oval(o + q[:, 2] * 0.004, [0.026, 0.014, 0.008], black * 0.596, q, k=23)
        g.path(
            [o + q @ [0.029 * cos(t), 0.017 * sin(t), 0.005] for t in np.linspace(0.036, pi * 1.34, 29)],
            0.0034,
            grey * 0.732,
            10,
            0.064,
        )
        g.path(
            [
                [0.367, 0, -0.007],
                [0.355, side * 0.036, -0.016],
                [0.323, side * 0.063, -0.029],
                [0.294, 0.062 * side, -0.037],
                [0.25, 0.055 * side, -0.043],
                [0.226, 0.052 * side, -0.038],
            ],
            [0.006, 0.004, 0.0036, 0.0025, 0.002, 0.0011],
            black,
            7,
        )
    g.oval([0.314, 0, -0.039], [0.041, 0.054, 0.029], grey * 0.716, k=33, shine=0.029)
    g.oval([0.317, 0, 0.033], [0.046, 0.044, 0.041], grey * 0.853, k=34, shine=0.048)
    for i in range(44):
        p = V([0.323, g.r(-0.038, 0.039), g.r(-0.04, 0.011)])
        g.path(
            [p, p + [0.026, p[1] * 0.328, -0.001], p + [0.041, p[1] * 0.61, -0.009]],
            [0.00059, 0.00031, 0.00002],
            grey,
            4,
        )


def donkey_tail(g, pts):
    u = np.linspace(0, 1, len(pts))
    g.path(pts, 0.034 - 0.026 * u, dun * 0.653, 14)
    for i in range(max(9, int(89 * g.lod))):
        start = g.r(0.002, 0.019) * V([cos(i * 5.28), sin(i * 5.28), 0])
        q = np.linspace(0, 1, 8)[:, None]
        path = pts[-8:] + start * (2.18 + 0.56 * np.sin(q * 4)) * q**0.6
        g.path(path, (0.009 - 0.007 * q[:, 0]), dark * g.r(0.449, 1.27), 5)


def equipment(g, mode):
    # Shaped saddle blanket follows a transverse arc.
    x, a = np.meshgrid(np.linspace(-0.203, 0.239, 41), np.linspace(-1.533, 1.533, 54))
    p = np.stack(
        [x, 0.189 * np.sin(a), 0.747 + 0.241 * np.cos(a) + 0.029 * x + 0.022 * np.sin(8 * x)], 2
    )
    col = np.where(
        (np.cos(31 * np.pi * x) > 0.539)[:, :, None], V([0.566, 0.38, 0.193]), V([0.248, 0.047, 0.024])
    )
    col *= (0.871 + 0.089 * np.cos(253 * a) + 0.03 * np.sin(353 * x))[:, :, None]
    g.patch(p, col)
    for j in [1, -2]:
        g.path(p[j], 0.007, leather)
    g.oval([0.033, 0, 0.985], [0.174, 0.162, 0.061], leather, k=32)
    for end in [-0.131, 0.186]:
        g.oval([end, 0, 1.004], [0.049, 0.174, 0.076], leather * 0.762, k=21)
    a = np.linspace(-2.76, 2.76, 69)
    g.path(
        np.stack([0.119 + np.cos(a) * 0.01, 0.189 * np.sin(a), 0.744 - 0.251 * np.cos(a)], 1),
        0.016,
        leather,
    )
    for side in (-1, 1):
        for x in [-0.132, 0.133]:
            g.path([[x, 0, 1.034], [x, 0.161 * side, 0.961], [x, 0.191 * side, 0.726]], 0.012, leather)
        if mode == "pack":
            for k in range(2):
                g.oval(
                    [0.012, side * 0.239, 0.722 + 0.12 * k],
                    [0.211, 0.102, 0.13],
                    V([0.411, 0.285, 0.16]) * (1 - 0.19 * k),
                    ry(-0.119),
                    k=37,
                )
            for x in (-0.105, 0.111):
                g.path(
                    [
                        [x, side * 0.042, 1.042],
                        [x, side * 0.227, 0.987],
                        [x, side * 0.329, 0.909],
                        [x, 0.34 * side, 0.739],
                        [x, 0.299 * side, 0.632],
                        [x, 0.241 * side, 0.609],
                        [x, 0.183 * side, 0.661],
                    ],
                    0.012,
                    leather,
                )
    if mode == "pack":
        for i in range(3):
            g.oval(
                [-0.02, 0, 1.033 + i * 0.06],
                [0.196, 0.193, 0.055],
                V([0.19, 0.11, 0.064]) * (1 + 0.22 * i),
                k=26,
            )
        for x in (-0.119, 0.085):
            g.path(
                [
                    [x, -0.21, 0.974],
                    [x, -0.19, 1.149],
                    [x, -0.101, 1.204],
                    [x, 0, 1.21],
                    [x, 0.103, 1.197],
                    [x, 0.188, 1.144],
                    [x, 0.211, 0.96],
                ],
                0.011,
                leather,
            )


def reins(g, r):
    def body(q):
        return r["center"] + r["tilt"] @ V(q)

    def head(q):
        return r["poll"] + r["head"] @ V(q)

    a = np.linspace(0, 2 * pi, 43)
    g.path([head([0.226, 0.061 * cos(t), 0.003 + 0.071 * sin(t)]) for t in a], 0.008, leather, 9)
    for side in (-1, 1):
        g.path(
            [
                head(q)
                for q in [
                    [-0.045, 0, 0.118],
                    [-0.052, 0.094 * side, 0.081],
                    [0.007, 0.097 * side, -0.002],
                    [0.11, 0.079 * side, -0.015],
                    [0.226, 0.064 * side, -0.01],
                ]
            ],
            0.007,
            leather,
        )
        g.path(
            [
                head([0.24, 0.063 * side, -0.029]),
                body([0.494, 0.156 * side, 0.864]),
                body([0.319, 0.132 * side, 1.223]),
            ],
            0.005,
            leather,
        )
