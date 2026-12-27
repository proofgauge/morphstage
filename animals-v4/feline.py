"""Bone landmarks for the head, russet mantle, chin and interdigital creases."""

from coat import *

tan = V([0.498, 0.264, 0.103])
ochre = V([0.318, 0.137, 0.048])
cream = V([0.742, 0.571, 0.347])
tawny = V([0.213, 0.089, 0.031])
charcoal = V([0.031, 0.016, 0.01])
rose = V([0.226, 0.057, 0.052])
ivory = V([0.758, 0.643, 0.449])


def torso(g, s, dirty, wool):
    profile = [
        (-0.689, 0.742, 0.013, 0.029, 0.031),
        (-0.637, 0.757, 0.121, 0.139, 0.173),
        (-0.537, 0.766, 0.165, 0.223, 0.217),
        (-0.421, 0.757, 0.173, 0.232, 0.209),
        (-0.234, 0.749, 0.153, 0.209, 0.171),
        (-0.071, 0.738, 0.184, 0.209, 0.222),
        (0.156, 0.72, 0.211, 0.233, 0.262),
        (0.342, 0.723, 0.218, 0.284, 0.297),
        (0.442, 0.729, 0.193, 0.254, 0.262),
        (0.531, 0.726, 0.13, 0.196, 0.223),
        (0.594, 0.721, 0.01, 0.044, 0.093),
    ]

    def paint(p, a):
        x, y, z = p.transpose(2, 0, 1)
        belly = np.clip((0.663 - z) * 5, 0, 0.928)
        groundcoat = tan + (cream - tan) * belly[:, :, None]
        rosettes = 0.025 * np.cos(42 * x - 11 * a) * np.sin(53 * x + 21 * a)
        return (
            groundcoat
            * (
                0.971
                - 0.183 * dirty
                + rosettes
                - 0.209 * np.clip((z - 0.821) * 5, 0, 1)
                + g.r(-0.11, 0.108, a.shape)
            )[:, :, None]
        )

    def rib(p, a):
        x, y, z = p.transpose(2, 0, 1)
        q = x - 0.163 * (z - 0.75) - 0.55 * (z - 0.75) ** 2
        rib = np.exp(-(((q - 0.049) / 0.24) ** 4) - ((z - 0.721) / 0.177) ** 4)
        y *= 1 + 0.035 * rib * np.sin(83 * q + 0.33 * np.sin(q * 25))
        return p

    p, n, c = g.loft(profile, paint, 149, 138, rib)
    g.hair(p, n, c, 4240, 0.021, 0.00094, (-0.886, 0, -0.473), 0, 0.239)


def neck(g, s, dirty, wool):
    profile = [
        (-0.09, 0.002, 0.048, 0.12, 0.108),
        (0.018, 0.008, 0.193, 0.201, 0.266),
        (0.164, 0.013, 0.187, 0.198, 0.241),
        (0.28, 0.009, 0.161, 0.167, 0.187),
        (0.411, 0.004, 0.137, 0.143, 0.142),
        (0.524, 0, 0.034, 0.047, 0.067),
    ]

    def paint(p, a):
        return (
            tan + (cream - tan) * np.clip(-np.sin(a) * 1.6 - 0.411, 0, 1)[:, :, None]
        ) * g.r(0.72, 1.046, a.shape)[:, :, None]

    p, n, c = g.loft(profile, paint, 84, 105)
    g.hair(p, n, c, 1752, 0.023, 0.00082, (-1, 0, -0.39), 0, 0.189)


def ruff(g, s, dirty, wool):
    profile = [
        (-0.271, 0, 0.013, 0.012, 0.021),
        (-0.113, -0.009, 0.178, 0.18, 0.241),
        (0.043, -0.051, 0.237, 0.277, 0.326),
        (0.243, -0.036, 0.252, 0.295, 0.317),
        (0.424, 0.004, 0.231, 0.236, 0.254),
        (0.508, -0.024, 0.198, 0.202, 0.26),
        (0.581, -0.048, 0.093, 0.127, 0.141),
        (0.613, -0.063, 0.014, 0.022, 0.026),
    ]

    def grooves(p, a):
        x, y, z = p.transpose(2, 0, 1)
        ridge = 19 * a - 7 * x + np.sin(31 * x + 7 * a) * 0.439
        change = (
            0.008 * np.sin(ridge)
            + 0.005 * np.sin(31 * a + 9 * x)
            + g.r(-0.006, 0.006, a.shape)
        )
        p[:, :, 1] += change * np.cos(a)
        p[:, :, 2] += change * np.sin(a)
        return p

    def paint(p, a):
        x, y, z = p.transpose(2, 0, 1)
        rusty = 0.051 + 0.87 * np.clip(
            0.26 + z * 1.48 + 0.794 * x + 0.11 * np.cos(a * 8), 0, 1
        )
        band = (
            1.0
            + 0.138 * np.sin(19 * a - 7 * x)
            + 0.146 * np.sin(31 * a + 9 * x)
            + g.r(-0.192, 0.129, a.shape)
        )
        mix = np.clip((0.167 - x) * 2.94 + 0.071 * np.sin(17 * a), 0, 0.96)[:, :, None]
        return (
            (charcoal + (tawny - charcoal) * rusty[:, :, None]) * (1 - mix)
            + tan * 0.81 * mix
        ) * band[:, :, None]

    p, n, c = g.loft(profile, paint, 109, 146, grooves, coat=-4)
    x, y, z = p.transpose(2, 0, 1)
    flow = np.stack(
        [
            -1.01 - 0.41 * np.sin(21 * x - 5 * z),
            y * 0.44,
            -0.312 - 1.983 * np.clip(0.28 - z, 0, 1) + 0.135 * np.cos(41 * x - 3 * y),
        ],
        2,
    )
    g.hair(p, n, c, 3440, 0.112, 0.00276, flow, 0.065, 0.269)
    g.hair(p, n, c * 1.04, 3660, 0.13, 0.00103, flow, 0, 0.273)


def cat_face(g, s, dirty, wool):
    profile = [
        (-0.133, 0, 0.008, 0.015, 0.018),
        (-0.071, 0.004, 0.143, 0.166, 0.142),
        (0.018, 0.003, 0.162, 0.171, 0.151),
        (0.117, 0.001, 0.164, 0.154, 0.143),
        (0.182, -0.007, 0.132, 0.129, 0.12),
        (0.222, -0.021, 0.112, 0.113, 0.113),
        (0.271, -0.038, 0.107, 0.097, 0.083),
        (0.31, -0.049, 0.088, 0.075, 0.068),
        (0.328, -0.063, 0.064, 0.054, 0.042),
        (0.341, -0.053, 0.009, 0.022, 0.021),
    ]

    def paint(p, a):
        x, y, z = p.transpose(2, 0, 1)
        r = np.exp(-(((x - 0.169) / 0.061) ** 2) - ((z - 0.058) / 0.048) ** 2)
        cheeks = np.clip((0.058 - z) * 5.31, 0, 0.81) * np.clip(
            (abs(y) - 0.03) * 12, 0, 1
        )
        brow = np.exp(-((y / 0.051) ** 2)) * (z > 0.018)
        c = (tan + (cream - tan) * np.maximum(cheeks, r * 0.88)[:, :, None]) * (
            1 - 0.329 * brow[:, :, None]
        )
        tear = np.exp(-(((x - 0.235) / 0.041) ** 2) - ((z - 0.023) / 0.025) ** 2)
        mask = np.exp(-(((x - 0.187) / 0.052) ** 2) - ((z - 0.06) / 0.042) ** 2)
        pad = np.clip((x - 0.157) * 11, 0, 1) * np.clip((0.019 - z) * 14, 0, 1)
        fold = np.exp(-(((z + 0.107 + 0.015 * np.cos(y * 33)) / 0.009) ** 2)) * np.clip(
            (x - 0.141) * 11, 0, 1
        )
        pit = np.clip((x - 0.204) * 21, 0, 1) * np.clip((z + 0.074) * 13, 0, 1)
        c += pad[:, :, None] * (ivory * 0.926 - c)
        return (
            c
            * (g.r(0.761, 1.04, a.shape) - 0.574 * mask - 0.314 * tear)[:, :, None]
            * (1 - 0.796 * fold - 0.181 * pit)[:, :, None]
        )

    def contour(p, a):
        x, y, z = p.transpose(2, 0, 1)
        eyebrow = np.exp(-(((x - 0.174) / 0.059) ** 2) - ((z - 0.097) / 0.029) ** 2)
        jowl = np.exp(-(((x - 0.113) / 0.086) ** 2) - ((z + 0.017) / 0.072) ** 2)
        socket = np.exp(-(((x - 0.188) / 0.042) ** 2) - ((z - 0.059) / 0.022) ** 2)
        p[:, :, 1] *= 1 + 0.149 * eyebrow + 0.101 * jowl - 0.059 * socket
        p[:, :, 0] += 0.021 * eyebrow
        p[:, :, 1] *= 1 + 0.115 * np.exp(
            -(((z + 0.059) / 0.044) ** 2) - ((x - 0.263) / 0.072) ** 2
        )
        p[:, :, 0] -= 0.009 * np.exp(
            -((y / 0.011) ** 2)
            - ((x - 0.337) / 0.038) ** 2
            - ((z + 0.083) / 0.043) ** 2
        )
        return p

    p, n, c = g.loft(profile, paint, 144, 138, contour)
    g.hair(p, n, c, 1767, 0.012, 0.000619, (-0.879, 0, -0.494), 0, 0.211)
    # Fold above the eye socket, pale cheek tufts and a dark tear duct.
    for side in (-1, 1):
        eye(g, [0.194, 0.098 * side, 0.065], [0.95, side * 0.561, 0.07], 0.0188, True)
        g.path(
            [
                [0.21, 0.096 * side, 0.063],
                [0.223, 0.091 * side, 0.046],
                [0.237, 0.071 * side, 0.034],
                [0.245, 0.064 * side, 0.012],
            ],
            [0.004, 0.0049, 0.0031, 0.0004],
            charcoal * 0.95,
            8,
        )
        # Follicles sit on the continuous maxilla instead of a spherical pad.
        sidepoints = p[p[:, :, 1] * side > 0.009]
        for row in range(3):
            for j in range(6):
                x = 0.317 - 0.016 * j - 0.004 * row + g.r(-0.001, 0.001)
                z = -0.051 - 0.014 * row + 0.004 * cos(j * 0.85)
                dist = (sidepoints[:, 0] - x) ** 2 + (sidepoints[:, 2] - z) ** 2
                start = sidepoints[np.argmin(dist)].copy()
                g.oval(start, [0.0029, 0.0016, 0.0023], muzzle, k=10)
                length = g.r(0.072, 0.137)
                u = np.linspace(0, 1, 7)[:, None]
                pts = (
                    start
                    + length
                    * np.c_[
                        u * (0.412 + 0.031 * j) - 0.41 * u * u,
                        side * u,
                        g.r(-0.207, 0.234) * u - (0.224 + row * 0.084) * u * u,
                    ]
                )
                g.path(pts, 0.000388 * (1.033 - u[:, 0]), bone * 0.833, 4)
        g.path(
            [
                [0.34, 0.001 * side, -0.05],
                [0.334, 0.0005 * side, -0.079],
                [0.318, 0.009 * side, -0.109],
                [0.287, 0.068 * side, -0.115],
                [0.234, 0.092 * side, -0.105],
                [0.162, 0.123 * side, -0.083],
            ],
            [0.003, 0.002, 0.003, 0.004, 0.006, 0.001],
            charcoal * 0.42,
        )
    # Flattened triangular nose leather, twin curled nostril apertures.
    y, t = np.meshgrid(np.linspace(-1, 1, 29), np.linspace(0, 1, 10))
    width = 0.015 + 0.058 * t
    z = -0.057 + 0.065 * t + 0.023 * y * y * (1 - 1.53 * t)
    x = 0.335 - 0.027 * y * y + 0.018 * np.sin(t * pi) - 0.022 * t**7
    p = np.stack([x, y * width, z], 2)
    color = muzzle * (0.47 + 0.43 * t + 0.142 * np.sin(y * 21))[:, :, None]
    g.patch(p, color, 0.044)
    for side in (-1, 1):
        g.path(
            [
                [0.347, side * 0.018, -0.026],
                [0.344, side * 0.033, -0.018],
                [0.336, side * 0.044, -0.016],
                [0.323, side * 0.046, -0.014],
            ],
            [0.001, 0.0055, 0.003, 0.001],
            black * 0.21,
            14,
            0.031,
        )
    g.oval([0.195, 0, -0.104], [0.103, 0.091, 0.024], rose * 0.429, k=29)


def canines(g):
    for side in (-1, 1):
        g.path(
            [
                [0.289, 0.052 * side, -0.113],
                [0.298, 0.051 * side, -0.151],
                [0.293, 0.049 * side, -0.183],
            ],
            [0.015, 0.011, 0.0009],
            ivory,
            15,
        )


def mandible(g):
    g.oval([0.205, 0, -0.148], [0.124, 0.095, 0.047], cream * 0.68, ry(-0.035), k=44)
    g.oval([0.209, 0, -0.134], [0.111, 0.092, 0.027], charcoal, k=35)
    g.oval([0.216, 0, -0.121], [0.11, 0.084, 0.027], rose * 0.648, k=30)
    g.oval([0.236, 0, -0.11], [0.083, 0.053, 0.018], rose, k=31)
    for side in (-1, 1):
        g.path(
            [
                [0.276, 0.049 * side, -0.135],
                [0.284, 0.047 * side, -0.109],
                [0.281, 0.047 * side, -0.082],
            ],
            [0.015, 0.01, 0.001],
            ivory,
            13,
        )


def sqrt_pos(x):
    return max(0, x) ** 0.5


def paw(g, s):
    # Continuous palmar pad with four converging toe ridges.
    a, t = np.meshgrid(np.linspace(-pi, pi, 39), np.linspace(0, 1, 11))
    forward = np.maximum(0, np.cos(a))
    groove = np.exp(-((np.sin(5 * a) / 0.355) ** 2)) * forward**2
    dip = groove * (1 - t) ** 0.74
    u = np.clip(t * 1.92 - 0.15, 0, 1)
    rad = 1 - 0.434 * u**1.43 + 0.081 * np.sin(pi * t) ** 2
    x = -0.012 - 0.024 * u + rad * 0.089 * np.cos(a) - 0.014 * dip
    x[x > 0] *= s.tip / x[0].max()
    y = 0.072 * np.sin(a) * rad * (1 - 0.16 * dip)
    z = 0.118 * t**1.22 * (1 - 0.125 * groove) - 0.016 * t * forward
    p = np.stack([x, y, z], 2)
    hue = (
        tan
        * (
            0.91
            + 0.121 * forward
            - 0.68 * dip
            - 0.20 * (1 - t) ** 4
            + g.r(-0.067, 0.064, t.shape)
        )[:, :, None]
    )
    _, n = g.patch(p, hue, shine=-1)
    g.hair(p, n, hue, 114, 0.007, 0.0006, (1, 0, -0.24))
    for j in (0, -1):
        pts = np.vstack([p[j], p[j].mean(0)])
        g.mesh(
            pts,
            np.tile([0, 0, -1 if j == 0 else 1], (len(pts), 1)),
            tan * 0.45,
            V([[len(pts) - 1, k, k + 1] for k in range(len(pts) - 2)]),
        )


def rounded_ear(g, side):
    loc = V([-0.027, side * 0.041, 0.024])
    q = rz(side * 0.773) @ ry(-0.293)
    a, u = np.meshgrid(np.linspace(0, 2 * pi, 28), np.linspace(-1.526, 1.56, 26))
    width = 0.062 * np.cos(u) ** 0.81
    x = (
        0.031 * np.sin(a) * np.cos(u)
        - 0.041 * np.maximum(np.sin(a), 0) ** 3 * np.cos(u) ** 2
    )
    p = np.stack([x, width * np.cos(a), 0.081 * np.sin(u)], 2) @ q.T + loc
    rim = np.exp(-(((np.sin(a) - 0.491) / 0.22) ** 2)) * np.cos(u) ** 0.4
    mask = (np.sin(a) > 0.491)[:, :, None]
    c = (
        charcoal + (tawny - charcoal) * mask * 0.347 + cream * 0.706 * rim[:, :, None]
    ) * g.r(0.676, 1.181, a.shape)[:, :, None]
    p, n = g.patch(p, c)
    g.hair(p, n, c, 2941, 0.014, 0.00071, (0.647, -side * 0.56, 0.379), 0, 0.548)
