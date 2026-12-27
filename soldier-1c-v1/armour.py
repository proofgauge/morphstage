from actors import ry, soft
from numpy import exp

from forge import BRASS, V, X, Y, Z, circle, cos, np, pi, sin, vec


def helmet(g, m):
    w = m.w
    k = w.helmet
    g.frame(m.p[5], m.r[5])
    if w.guard:
        g.k = "cloth"
        a = circle(58)[None, :]
        t = np.linspace(0, 1, 17)[:, None]
        r = (1 - t**2) ** 0.5 * 0.106 + 0.005 * sin(27 * t + 4 * a)
        h = 0.095 + 0.122 * t + 0.009 * cos(a) + 0.009 * sin(a)
        cap = vec(r * sin(a), h, 0.013 + 1.15 * r * cos(a))
        g.sheet("Linen cap", cap, "a88962", 2)
        for j in range(3):
            h = 0.092 + 0.012 * j + 0.011 * cos(a) + 0.013 * sin(a + j * 0.48)
            p = vec((0.103 + 0.001 * j) * sin(a), h, 0.014 + 0.121 * cos(a))[0]
            g.tube("Cap folds", np.r_[p, p[:1]], 0.008, "cab494", 2, 10, Y, False)
        return
    metal = ["847148", "74736a", "706851"][k]
    trim = ["b08950", "a58151", "be9455"][k]
    a = circle(72)[None, :]
    t = np.linspace(0, pi / 2 - 0.005, 23)[:, None]
    rim = 0.092 - 0.058 * soft(-0.15, -0.85, cos(a)) - 0.016 * sin(a) ** 2
    rim += 0.016 * soft(0.42, 1.0, cos(a))
    height = [0.202, 0.194, 0.204][k]
    r = cos(t) ** (0.87 if k != 0 else 1.0)
    r *= 1.0 + 0.016 * sin(4 * t)
    r = (
        r
        - 0.032 * exp(-((a - 1.31) ** 2 / 0.038 + (t - 0.79) ** 2 / 0.052))
        + 0.003 * sin(9 * a + 7 * t) * cos(11 * a - 8 * t)
    )
    h = rim + (height - rim) * sin(t) ** 1.04
    dome = vec(0.103 * r * sin(a), h, 0.013 + 0.116 * r * cos(a))
    g.sheet("Copper bowl" if k == 0 else "Iron bowl", dome, metal, 6)

    def piping(name, p, c, rad):
        g.tube(name, np.r_[p, p[:1]], rad, c, 4, 8, Y, False)

    piping("Bowl rolled edge", dome[0], trim, 0.004)
    if k != 0:
        # The projecting brow and paired embossed brows are independent.
        for side in (-1, 1):
            t = np.linspace(0, 1, 21)
            a = side * (0.026 + 1.14 * t)
            h = 0.119 + 0.018 * sin(pi * t) - 0.015 * t
            p = vec(0.102 * sin(a), h, 0.014 + 0.111 * cos(a))
            g.tube("Repousse brow", p, 0.0036, trim, 4, 9, Y)
            g.tube("Brow ridge", p + [0, 0.008, -0.002], 0.0019, metal, 6, 8, Y)
    a = np.linspace(-1.35, 1.35, 48)[None, :]
    d = np.linspace(0, 1, 6)[:, None]
    brim = vec(
        (0.104 + 0.015 * d) * sin(a),
        0.103 - 0.009 * a * a + 0.005 * d,
        0.012 + (0.116 + 0.021 * d) * cos(a),
    )
    g.sheet("Front reinforcing bar", brim, trim, 4, False)
    g.tube("Front roll", brim[-1], 0.003, trim, 4, 8, Y)
    a = np.linspace(-1.33, 1.33, 39)[None, :]
    width = (0.041 + 0.014 * k) * d
    neck = vec(
        (0.104 + width * 0.68) * sin(a),
        0.046 - 0.019 * d + 0.038 * (1.0 - cos(a)),
        0.011 - (0.116 + width) * cos(a),
    )
    g.sheet("Nape flange", neck, metal, 6, False)
    g.tube("Flange piping", neck[-1], 0.003, trim, 4, 9, Y)
    if k == 0:
        g.tube(
            "Crest socket",
            [[0, 0.196, 0.013], [0, 0.215, 0.013], [0, 0.219, 0.013]],
            [0.016, 0.012, 0.009],
            trim,
            4,
            18,
        )
    if k == 2:
        for angle in [0, pi / 2]:
            t = np.linspace(-1.27, 1.27, 44)
            vs = vec(0.104 * sin(t), 0.109 + 0.097 * cos(t), 0.0) @ ry(angle).T
            vs[:, 2] *= 1.12
            g.tube("Bowl rib", vs + 0.014 * Z, 0.004, trim, 4, 9, ry(angle) @ Z)
    for side in (-1, 1):
        t = np.linspace(0, 1, 20)[:, None]
        u = np.linspace(0, 1, 12)[None, :]
        z0 = 0.013 + 0.023 * sin(t * pi) + 0.036 * t * t
        z1 = 0.073 + 0.026 * soft(0.22, 0.45, t) - 0.018 * soft(0.69, 1.0, t)
        z = z0 * (1 - u) + u * z1 + 0.006 * sin(4.4 * pi * t) * u
        x = side * (0.105 - 0.016 * u * u - 0.016 * t**3)
        y = (
            0.087
            - 0.122 * t
            + 0.008 * (1.0 - u) * sin(2 * pi * t)
            + 0.012 * (2 * u - 1.0) ** 2 * t**4
        )
        cheek = vec(x, y, z)
        g.sheet("Cheek guard", cheek, metal, 6, False)
        pts = np.concatenate(
            [cheek[0], cheek[1:, -1], cheek[-1, -2::-1], cheek[-2::-1, 0], cheek[:1, 0]]
        )
        g.tube("Cheek binding", pts, 0.0024, trim, 4, 7, X, False)
        for ix in [3, 15]:
            g.bead("Rivets", cheek[ix, 5] + side * 0.001 * X, 0.0043, trim, 4, 10)
        g.tube(
            "Hinge", [[0.104 * side, 0.079, 0.02], [0.098 * side, 0.086, 0.066]], 0.006, trim, 4, 9
        )
    if w.chief:
        # Transverse crest. Clamped individually tapering bundles, muted madder.
        g.tube("Fork", [[0, 0.191, 0.012], [0, 0.239, 0.012]], [0.014, 0.01], BRASS, 4, 14)
        a = np.linspace(-1.12, 1.12, 58)
        arc = vec(0.195 * sin(a), 0.026 + 0.216 * cos(a), 0.012)
        g.tube("Crest comb", arc, 0.012, BRASS, 4, 12, Z)
        rng = np.random.default_rng(43)
        for j in range(116):
            t = -1.11 + 2.22 * j / 115
            start = V([0.195 * sin(t), 0.026 + 0.216 * cos(t), 0.012])
            end = start + (0.093 + rng.random() * 0.016) * V([sin(t), cos(t), -0.15])
            shift = V([0, 0, 0.009 * (2 * (j % 2) - 1)])
            g.tube(
                "Horsehair",
                [start, start + shift + (end - start) * 0.7, end + shift],
                [0.008, 0.008, 0.003],
                ["733929", "693424", "863e29", "562e24"][j % 4],
                1,
                6,
            )
