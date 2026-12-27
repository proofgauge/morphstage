"""Tapered limb sections, fleece and facial detail. All colour is linear."""

from shapes import *
from scipy.ndimage import map_coordinates

black = V([0.011, 0.008, 0.006])
muzzle = V([0.051, 0.031, 0.024])
bone = V([0.847, 0.752, 0.574])
brown = V([0.259, 0.128, 0.061])


def fleece(skin, profile, dirt, wool, small=False):
    # Closed bands of clumped locks. Sample wraparound in angular space.
    def displace(p, a):
        shape = a.shape
        u = np.linspace(0, 1, shape[0])[:, None] + np.zeros_like(a)
        v = (a + pi) / (2 * pi)

        def band(n, k):
            return map_coordinates(
                skin.rng.standard_normal((n, k)),
                [u * n, v * k],
                order=3,
                mode="grid-wrap",
            )

        clump = band(17, 29)
        middle = band(35, 54)
        fibre = band(77, 104)
        change = band(7, 9)
        dirtfield = band(8, 14)
        r = np.clip(1.1 * clump + 0.51 * middle + 0.31 * fibre, -2.8, 2.81)
        radius = 0.019 + 0.073 * wool + (0.007 + 0.008 * wool) * r * 0.337
        end = np.minimum(np.clip(11 * u, 0, 1), np.clip((1 - u) * 11, 0, 1))
        radius *= end
        p[:, :, 1] += np.cos(a) * radius
        p[:, :, 2] += np.sin(a) * radius
        shade = np.clip(
            1
            - 0.34 * dirt
            - 0.177 * dirt * np.maximum(0, dirtfield)
            + 0.067 * r
            + 0.042 * middle
            + 0.052 * fibre
            + 0.103 * change,
            0.269,
            1.15,
        )
        shade *= (
            0.983
            + 0.086 * np.sin(a)
            - dirt
            * 0.57
            * np.maximum(0, -np.sin(a) - 0.24)
            * np.clip(1 + dirtfield * 0.52, 0, 1.49)
        )
        displace.c = shade[:, :, None] * V([0.837, 0.753, 0.569])
        return p

    scale = 0.59 if small else 1
    p, n, c = skin.loft(
        profile,
        lambda p, a: displace.c,
        int(152 * scale),
        int(186 * scale),
        displace,
        coat=-2,
    )
    if small:
        from hide import fleece_neck

        fleece_neck(skin, p, n, c, wool)
        return
    skin.hair(
        p,
        n,
        c,
        int(4290 * scale),
        0.013 + 0.018 * wool,
        0.0019,
        (-0.18, 0.03, -0.474),
        0.277,
        0.57,
    )
    skin.hair(
        p,
        n,
        c,
        int(5200 * scale),
        0.022 + 0.021 * wool,
        0.00088,
        (-0.35, 0, -0.71),
        0,
        0.54,
    )


def sheep_body(s, dirty, wool):
    a = s.young
    dy = 0.86 if a else s.condition
    height = 0.86 if a else 1.0
    return [
        (
            x,
            0.741 + z - 0.037 * s.old * np.cos(x * 4),
            dy * w,
            height * u,
            height * v * (0.57 + 0.43 * s.condition),
        )
        for x, z, w, u, v in [
            (-0.591, 0.011, 0.032, 0.021, 0.028),
            (-0.563, -0.021, 0.109, 0.134, 0.151),
            (-0.47, -0.013, 0.184, 0.227, 0.216),
            (-0.337, 0.0, 0.211, 0.246, 0.221),
            (-0.213, 0.004, 0.202, 0.222, 0.193),
            (0.039, -0.013, 0.224, 0.228, 0.228),
            (0.274, -0.009, 0.219, 0.25, 0.244),
            (0.389, 0.003, 0.185, 0.228, 0.214),
            (0.484, 0.017, 0.123, 0.153, 0.178),
            (0.527, 0.028, 0.021, 0.036, 0.057),
        ]
    ]


def sheepskin(g, s, dirty, wool):
    fleece(g, sheep_body(s, dirty, wool), dirty, wool)


def neck_skin(g, s, dirty, wool):
    length = np.linalg.norm(V(s.poll) - s.neck)
    r = 0.86 if s.young else 1.0
    profile = [
        (-0.09, 0, 0.049, 0.06, 0.047),
        (0, 0, 0.184 * r, 0.153, 0.192),
        (0.123, 0, 0.175 * r, 0.148, 0.164),
        (0.316, 0, 0.109 * r, 0.114, 0.131),
        (length, 0, 0.091 * r, 0.087, 0.094),
        (length + 0.042, 0, 0.019, 0.021, 0.018),
    ]
    fleece(g, profile, dirty * 0.61, wool * 0.64, True)


def eye(g, c, d, r, feline=False):
    q = frame(d)
    if not feline:
        q = q @ rz(-0.626 * np.sign(d[1]))
    else:
        q = q @ rz(0.169 * np.sign(d[1]))
    o = V(c)

    # Corneal sheen, dark moist lid, iris rays and the species' pupil.
    def loc(x, y, z):
        return o + q @ V([x, y, z]) * r

    g.oval(o, [1.301 * r, 0.877 * r, 0.445 * r], black, q, k=30, shine=0.181)

    def iris(u):
        angle = np.arctan2(u[:, :, 1], u[:, :, 0])
        col = V([0.246, 0.137, 0.037]) if feline else V([0.168, 0.065, 0.021])
        return (
            col
            * (
                0.878
                + 0.164 * np.sin(39 * angle)
                + 0.1 * np.sin(71 * angle)
                + 0.116 * u[:, :, 1]
            )[:, :, None]
        )

    g.oval(loc(0, 0, 0.319), V([0.898, 0.831, 0.323]) * r, iris, q, k=36, shine=0.172)
    g.oval(
        loc(0, 0, 0.538),
        V([0.485, 0.557, 0.167] if feline else [0.874, 0.186, 0.179]) * r,
        black * 0.153,
        q,
        k=32,
        shine=0.242,
    )
    g.oval(
        loc(-0.269, 0.286, 0.701),
        V([0.106, 0.083, 0.037]) * r,
        (1.8, 1.95, 2.1),
        q,
        k=12,
        shine=0.3,
    )
    for sign in (-1, 1):
        points = [
            loc(
                1.283 * cos(t),
                sign * 0.728 * sin(t) + 0.074 * cos(t),
                0.291 + 0.047 * sin(t),
            )
            for t in np.linspace(0, pi, 26)
        ]
        g.path(points, r * 0.129, black, 8, 0.08)
    if feline:
        g.path(
            [
                loc(1.23 * cos(t), 0.582 * sin(t) + 0.022, 0.346)
                for t in np.linspace(0, pi, 21)
            ],
            0.151 * r,
            black,
            8,
            0.046,
        )
        g.path(
            [
                loc(1.154 * cos(t), 0.83 * sin(t) + 0.22, 0.291)
                for t in np.linspace(0.041, pi - 0.02, 21)
            ],
            r * (0.109 + 0.324 * np.sin(np.linspace(0, pi, 21))),
            (0.315, 0.145, 0.048),
            11,
        )
        g.path(
            [
                loc(1.19 * cos(t), -0.761 * sin(t) - 0.163, 0.162)
                for t in np.linspace(0.04, pi - 0.071, 21)
            ],
            r * (0.072 + 0.121 * np.sin(np.linspace(0, pi, 21))),
            (0.618, 0.444, 0.249),
            9,
        )
        a, u = np.meshgrid(np.linspace(-1, 1, 23), np.linspace(0, 1, 8))
        h = np.sqrt(np.clip(1 - a * a, 0, 1))
        p = (
            np.stack(
                [
                    1.43 * a,
                    0.515 * h + 0.96 * u + 0.179 * a * float(np.sign(d[1])),
                    0.73 * h - 0.92 * u**2 - 0.69 * a * a,
                ],
                2,
            )
            * r
            @ q.T
            + o
        )
        color = muzzle + (0.93 * brown - muzzle) * u[:, :, None] ** 0.48
        g.patch(p, color, shine=-1)
        g.path(p[0], r * 0.093, black)
        return
    g.path(
        [
            loc(1.39 * cos(t), 0.928 * sin(t) + 0.091, 0.083)
            for t in np.linspace(0.068, pi - 0.22, 19)
        ],
        0.314 * r,
        (0.153, 0.091, 0.057),
    )


def sheep_face(g, s, dirty, wool):
    shade = V([0.237, 0.16, 0.101]) if not s.young else V([0.473, 0.318, 0.191])
    profile = [
        (-0.117, 0.014, 0.014, 0.024, 0.015),
        (-0.081, 0.005, 0.078, 0.098, 0.083),
        (0.005, 0, 0.105, 0.107, 0.111),
        (0.061, -0.004, 0.091, 0.102, 0.101),
        (0.113, 0.002, 0.078, 0.082, 0.091),
        (0.189, -0.002, 0.061, 0.063, 0.073),
        (0.246, -0.006, 0.062, 0.052, 0.059),
        (0.269, -0.012, 0.041, 0.036, 0.041),
        (0.28, -0.017, 0.004, 0.009, 0.005),
    ]

    def color(p, a):
        x, y, z = p.transpose(2, 0, 1)
        blaze = np.exp(-((y / 0.032) ** 2)) * np.clip((z - 0.01) * 22, 0, 1)
        return (shade + (bone - shade) * blaze[:, :, None] * 0.599) * (
            0.88 + 0.15 * np.sin(a) + g.r(-0.104, 0.119, a.shape)
        )[:, :, None]

    if s.young:
        profile = [(x * 0.88, z, w * 1.02, h, b) for x, z, w, h, b in profile]
    p, n, c = g.loft(profile, color, 68, 58)
    g.hair(p, n, c, 2400, 0.009, 0.00065, (-1.0, 0, -0.306), 0, 0.274)
    # Curled forelock, separated from the smooth bridge.
    mane = 0.471 if s.young else 0.809
    p, n, c = g.loft(
        [
            (-0.126, 0.049, 0.021, 0.019, 0.024),
            (-0.067, 0.082, 0.092, 0.076 * mane, 0.066),
            (-0.012, 0.093, 0.092, 0.067 * mane, 0.061),
            (0.039, 0.101, 0.074, 0.049 * mane, 0.027),
            (0.064, 0.089, 0.004, 0.009, 0.008),
        ],
        lambda p, a: bone * g.r(0.54, 0.93, a.shape)[:, :, None],
        39,
        53,
        lambda p, a: p + g.r(-0.002, 0.002, p.shape),
    )
    g.hair(p, n, c, 729, 0.014, 0.00102, (0.731, 0, -0.421), 0.245)
    for side in [-1, 1]:
        eye(g, [0.071, 0.091 * side, 0.029], [0.337, side, 0.14], 0.0186)
        if s.young and side == -1:
            start = len(g.parts)
        g.oval(
            [0.239, 0.027 * side, -0.029], [0.047, 0.037, 0.044], shade * 0.871, k=25
        )
        g.oval(
            [0.267, 0.021 * side, 0.008],
            [0.026, 0.029, 0.023],
            muzzle,
            k=26,
            shine=0.093,
        )
        g.oval(
            [0.284, 0.032 * side, 0.011],
            [0.011, 0.012, 0.0053],
            black * 0.371,
            ry(-0.72) @ rz(side * 0.327),
            k=21,
        )
        g.path(
            [
                [0.282, 0.002 * side, -0.04],
                [0.265, 0.043 * side, -0.046],
                [0.225, 0.061 * side, -0.051],
                [0.176, 0.052 * side, -0.053],
            ],
            [0.003, 0.0035, 0.002, 0.0004],
            black,
            6,
        )
    g.path([[0.291, 0, 0.007], [0.283, 0, -0.023], [0.275, 0, -0.042]], 0.0021, black)
    g.oval([0.203, 0, -0.06], [0.066, 0.049, 0.024], shade * 0.59)
    if s.young:
        for a, f in g.parts[start:]:
            # Keep both eyes in place when shortening the muzzle.
            a[a[:, 0] > 0.126, 0] *= 0.88


def ear(g, kind, side):
    if kind == "donkey":
        from visage import pinna

        pinna(g, side)
        return
    # Root at the poll, longitudinal parameter along local Y.
    if kind == "sheep":
        length, width, depth = 0.188, 0.052, 0.034
    elif kind == "donkey":
        length, width, depth = 0.229, 0.052, 0.043
    else:
        length, width, depth = 0.127, 0.067, 0.027
    a, u = np.meshgrid(np.linspace(-pi, pi, 29), np.linspace(0.002, 0.996, 31))
    bulge = np.sin(np.pi * u) ** (0.437 if kind == "lion" else 0.665)
    z = np.cos(a) * width * bulge + (0.021 if kind != "sheep" else -0.042) * u**2
    x = depth * np.sin(a) * bulge - 0.044 * u
    mask = np.sin(a) > 0.484
    x -= 0.041 * np.maximum(0, np.sin(a) - 0.44) * bulge * (1 - np.cos(a) ** 2)
    if kind == "donkey":
        z = 0.048 * np.cos(a) * bulge + 0.018 * u
        x = (
            0.038 * np.sin(a) - 0.059 * np.maximum(0, np.sin(a)) ** 3.4
        ) * bulge - 0.019 * u
        x += 0.014 * bulge * np.maximum(0, np.sin(a)) ** 37
    q = np.stack([x, side * (u * length + 0.04), z], 2)
    color = (
        np.where(mask[:, :, None], V([0.359, 0.157, 0.099]), V([0.203, 0.114, 0.049]))
        * g.r(0.754, 1.214, a.shape)[:, :, None]
    )
    if kind == "donkey":
        color = (
            np.where(
                (np.sin(a) > 0.32)[:, :, None],
                V([0.276, 0.121, 0.075]),
                V([0.118, 0.084, 0.056]),
            )
            * (0.221 + np.sin(u * pi) ** 0.65 * 0.858)[:, :, None]
        )
        color += np.exp(-(((np.sin(a) - 0.39) / 0.15) ** 2))[:, :, None] * bone * 0.29
        color *= g.r(0.836, 1.113, a.shape)[:, :, None]
    p, n = g.patch(q, color)
    if kind == "donkey":
        g.hair(p, n, color, 725, 0.009, 0.00059, (0, side, 0.128))
        return
    g.hair(p, n, color, 372, 0.014, 0.001, (0, side, 0.258))


def leg_strip(points, radii, c, lod, shade=1, feline=False, cache=None):
    # Cross-sections follow the bending joint chain, muscles taper toward the toes.
    pts = V(points)
    if lod > 0.26:

        def round_corners(a):
            b = 0.69 * a[:-1] + 0.31 * a[1:]
            e = 0.31 * a[:-1] + 0.69 * a[1:]
            return np.vstack(
                [a[0:1], np.stack([b, e], 1).reshape(-1, a.shape[-1]), a[-1:]]
            )

        pts = round_corners(pts)
        radii = round_corners(V(radii))
        c = round_corners(c[:, 0, :])[:, None, :]
    axes = unit(np.gradient(pts, axis=0))
    lateral = unit(np.cross(axes, [0, 1, 0]))
    a = np.linspace(0, 2 * pi, 8 if lod < 0.6 else 16)[None, :, None]
    scale = V(radii)[:, None, :]
    v = (
        np.cos(a) * lateral[:, None, :] * scale[:, :, :1]
        + np.sin(a) * V([0, 1, 0]) * scale[:, :, 1:]
    )
    p = pts[:, None, :] + v
    n = unit(v)
    g = Skin(lod=lod)
    g.lock_cache = cache
    color = np.broadcast_to(V(c) * shade, p.shape) * (
        0.913 + 0.089 * np.cos(3 * a) + 0.037 * np.sin(6 * a)
    )
    if feline and lod > 0.32:
        color *= g.r(0.89, 1.045, color.shape[:2])[:, :, None]
    g.patch(p, color, n=n, shine=-1)
    # Fixed rest coordinates on the leg even as it flexes.
    u, b = np.meshgrid(np.linspace(0, 1, len(pts)), a.ravel(), indexing="ij")
    g.parts[-1][0][:, 10:] = np.stack(
        [0.066 * np.cos(b), 0.066 * np.sin(b), 0.96 * u], 2
    ).reshape(-1, 3)
    if lod > 0.15:
        g.hair(
            p,
            n,
            color,
            312 if feline else 565,
            0.015 if feline else 0.011,
            0.000882 if feline else 0.00088,
            (0, 0, -1),
            0,
            0.143,
        )
    return g.finish()


def limb(s, gait, fo, side, leg, lod, coat, cache=None):
    toe, blade, root, elbow, bend, ankle, contact = leg
    k = 0.774 if s.young else 1.0
    points = [
        blade,
        blade * 0.57 + root * 0.43,
        root,
        0.64 * root + 0.36 * elbow,
        elbow,
        0.67 * elbow + 0.33 * bend,
        0.236 * elbow + 0.764 * bend,
        bend,
        0.802 * bend + 0.198 * ankle,
        0.42 * bend + 0.58 * ankle,
        0.192 * bend + 0.808 * ankle,
        ankle,
        0.61 * ankle + 0.39 * toe + [0, 0, 0.012],
    ]
    r = (
        V(
            [
                0.046,
                0.092,
                0.107,
                0.086,
                0.068,
                0.054,
                0.033,
                0.039,
                0.029,
                0.021,
                0.019,
                0.031,
                0.024,
            ]
            if fo
            else [
                0.057,
                0.124,
                0.149,
                0.137,
                0.093,
                0.074,
                0.041,
                0.051,
                0.032,
                0.023,
                0.019,
                0.03,
                0.023,
            ]
        )
        * k
    )
    if s.name == "lion":
        if not fo:
            points[0] = gait["center"] + gait["tilt"] @ [-0.503, 0.074 * side, 0.948]
            points[1] = 0.505 * points[0] + 0.495 * root
        r *= V(
            [
                0.81,
                1.139,
                1.221,
                1.31,
                1.34,
                1.571,
                1.58,
                1.48,
                1.61,
                1.94,
                1.99,
                1.53,
                1.884,
            ]
        )
        for j in range(5):
            points[j] = points[j] * 1.0 + [0, -0.027 * side * (1 - j / 6), 0]
    if s.name in ("horse", "donkey"):
        r *= V(
            [
                0.47,
                0.85,
                0.918,
                0.89,
                0.904,
                0.875,
                0.754,
                0.872,
                0.816,
                0.819,
                0.943,
                0.971,
                0.986,
            ]
        )
        if not fo:
            points[0] = 0.48 * points[0] + 0.52 * (
                gait["center"] + gait["tilt"] @ [-0.345, 0.021 * side, 0.975]
            )
            points[1] = points[0] * 0.544 + root * 0.456
        for j in range(5):
            points[j] = points[j] * 1.0 + [0, -0.019 * side * (1 - j / 6), 0]
    colors = (
        V([1, 1, 0.98, 0.95, 0.89, 0.74, 0.621, 0.56, 0.49, 0.584, 0.48, 0.443, 0.336])[
            :, None
        ]
        * coat
    )
    if s.name == "lion":
        colors = (
            coat
            * V(
                [
                    0.829,
                    0.858,
                    0.87,
                    0.873,
                    0.862,
                    0.853,
                    0.839,
                    0.86,
                    0.87,
                    0.91,
                    0.921,
                    0.947,
                    0.973,
                ]
            )[:, None]
        )
    if s.name in ("horse", "donkey"):
        colors[:7] *= 0.816
        colors[7:] *= 0.514
    if s.name in ("goat", "cow", "horse", "camel"):
        points[0] = (
            points[0] * 0.48
            + (
                gait["center"]
                + gait["tilt"] @ [(s.front - 0.05 if fo else s.rear), side * 0.02, 0.86]
            )
            * 0.52
        )
        points[1] = points[0] * 0.5 + root * 0.5
    if s.name == "cow":
        r *= 1.14
    if s.name == "camel":
        r *= 0.899
    return leg_strip(
        points,
        np.c_[r, r * 0.784],
        colors[:, None, :],
        lod,
        feline=s.name == "lion",
        cache=cache,
    )


def hoof(g, s):
    for sign in [-1, 1]:
        x = (
            sign * (0.0168 if s.name == "sheep" else 0.014)
            if s.name in ("sheep", "goat", "cow")
            else 0
        )
        if not x and sign > 0:
            break
        m = np.linspace(0, 2 * pi, 19)
        u, z = np.meshgrid(m, [0, 0.003, 0.026, s.toe * 0.795, s.toe])
        a = z / s.toe
        p = np.stack(
            [
                0.0365 * np.cos(u) * (1 - 0.201 * a) + 0.005 - 0.035 * a**0.671,
                x + (0.0142 if x else 0.032) * np.sin(u) * (1 - 0.119 * a),
                z,
            ],
            2,
        )
        if s.name == "donkey":
            p[:, :, 0] -= 0.006 * np.sin(u) ** 2 + 0.010 * (1 - a) * np.maximum(
                -np.cos(u), 0
            )
            p[:, :, 1] *= 1.07 - 0.16 * a
        if s.name == "sheep":
            # Two divergent claws. The pin at the toe remains the roll pivot.
            # Narrow the toe but keep a rounded heel.
            p[:, :, 1] = sign * (0.0203 + 0.0037 * np.cos(u) - 0.0024 * a) + (
                0.0151 - 0.0062 * np.cos(u)
            ) * (1 - 0.218 * a) * np.sin(u)
            p[:, :, 0] = (
                0.0415
                - 0.0405 * (1 - np.cos(u)) * (1 - 0.218 * a)
                - 0.035 * a**1.29
                - 0.0085 * a * (1 - a) * np.cos(2 * u)
            )
            p[:, :, 1] += sign * 0.004 * (1 - a) * np.sin(u) ** 2
        g.patch(
            p,
            V([0.135, 0.083, 0.054])
            * (0.62 + 0.451 * a + 0.11 * np.cos(18 * u))[:, :, None],
        )
        for row, h in [(0, 0.0), (-1, s.toe)]:
            v = np.vstack([p[row], p[row].mean(0)])
            g.mesh(
                v,
                np.tile([0, 0, -1.0 if row == 0 else 1.0], (len(v), 1)),
                (0.108, 0.079, 0.043),
                V([[len(v) - 1, j, j + 1] for j in range(len(v) - 2)]),
            )


def horns(g):
    for side in [-1, 1]:
        t = np.linspace(0, 1, 88)
        a = t * 5.34
        arc = 0.153 - 0.047 * t - 0.085 * np.exp(-t * 16)
        p = np.stack(
            [
                -0.016 - arc * np.sin(a),
                side * (0.053 + 0.19 * t**0.65),
                0.02 + arc * np.cos(a),
            ],
            1,
        )
        radius = (0.061 - 0.058 * t**1.61) * (1 + 0.051 * np.cos(t * 167))
        g.path(
            p,
            radius,
            V([0.286, 0.176, 0.091]) * (0.82 + 0.17 * np.cos(t * 167))[:, None, None],
            26,
        )
