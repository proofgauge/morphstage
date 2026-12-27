"""Eyelid folds, recessed nostrils, split lip and cupped ears in head space."""

from coat import *
from equid import grey


def pinna(g, side):
    # Transverse section through a curled rim and a deep central channel.
    section = V(
        [
            [-0.036, 0],
            [-0.033, -0.022],
            [-0.024, -0.036],
            [-0.007, -0.046],
            [0.011, -0.048],
            [0.026, -0.043],
            [0.030, -0.038],
            [0.027, -0.032],
            [0.010, -0.031],
            [-0.009, -0.028],
            [-0.019, -0.018],
            [-0.022, -0.009],
            [-0.014, 0.005],
            [-0.019, 0.018],
            [-0.009, 0.027],
            [0.010, 0.032],
            [0.027, 0.032],
            [0.030, 0.038],
            [0.026, 0.043],
            [0.011, 0.048],
            [-0.007, 0.046],
            [-0.024, 0.036],
            [-0.033, 0.022],
            [-0.036, 0],
        ]
    )
    t = np.linspace(0, 1, 32)[:, None]
    b = 0.61 * (1 - t) ** 2 + 0.78 * np.sin(pi * t) ** 0.76 + 0.036
    x = section[:, 0] * b - 0.029 * t - 0.009 * t**2
    y = side * (0.003 + 0.239 * t + np.zeros_like(x))
    z = section[:, 1] * b + 0.009 * t
    p = np.stack([x, y, z], 2)
    j = np.arange(len(section))
    col = np.tile(V([0.111, 0.077, 0.052]), (len(section), 1))
    col[5:19] = V([0.46, 0.357, 0.252])
    col[8:16] = V([0.235, 0.124, 0.089])
    col[10:14] = V([0.098, 0.047, 0.031])
    c = (
        col[None]
        * ((0.35 + 0.73 * np.sin(pi * t) ** 0.39) * g.r(0.86, 1.134, x.shape))[
            :, :, None
        ]
    )
    _, n = g.patch(p, c)
    n *= np.sign(n[15, 12, 0])
    g.hair(
        p[:, 7:17],
        n[:, 7:17],
        c[:, 7:17] * 1.36,
        1170,
        0.016,
        0.00084,
        [0.69, side, 0.18],
        0,
        0.44,
    )
    g.hair(p, n, c, 460, 0.011, 0.00066, [0.4, side, -0.17])
    for edge in (7, 16):
        g.path(p[2:-2, edge], 0.0028 * b[2:-2, 0], bone * 0.408, 10)


def lid(g, side):
    out = unit(V([0.355, side, 0.219]))
    across = unit(np.cross(out, [0.657, 0, -0.725]) * side) * -1
    vertical = unit(np.cross(across, out) * side)
    q = np.stack([across, vertical, out], 1)
    o = V([0.067, side * 0.080, 0.039])

    def pos(x, y, z):
        return o + q @ V([x, y, z])

    g.oval(o, [0.0233, 0.0158, 0.010], black * 0.69, q, k=31, shine=0.104)
    g.oval(
        pos(0.001, 0, 0.004),
        [0.0161, 0.0137, 0.0075],
        [0.104, 0.042, 0.014],
        q,
        k=36,
        shine=0.086,
    )
    g.oval(
        pos(0.001, -0.001, 0.009),
        [0.0144, 0.0042, 0.0038],
        black * 0.19,
        q,
        k=31,
        shine=0.141,
    )
    g.oval(
        pos(-0.006, 0.002, 0.013),
        [0.00172, 0.00124, 0.0004],
        [1.71, 1.66, 1.52],
        q,
        k=13,
    )
    # Cover the upper third of the iris with a continuous arch.
    a, u = np.meshgrid(np.linspace(-pi, pi, 51), np.linspace(0, 1, 12))
    c = np.cos(a)
    b = np.sin(a)
    x = (0.023 + 0.016 * u) * c
    y = 0.003 * c + b * (0.0091 - 0.0024 * np.tanh(7 * b) + 0.022 * u)
    z = (
        0.0144
        - 0.010 * c * c
        - 0.024 * u**1.32
        + 0.0018 * np.sin(3 * pi * u)
        + 0.0016 * b
    )
    p = np.stack([x, y, z], -1) @ q.T + o
    v = np.exp(-(((u - 0.41) / 0.104) ** 2))
    pigment = (
        muzzle * 0.68
        + (bone * 0.43 - muzzle * 0.68) * (1 - np.exp(-3.4 * u))[:, :, None]
    )
    pigment *= ((1 - 0.333 * v) * g.r(0.85, 1.11, u.shape))[:, :, None]
    _, n = g.patch(p, pigment, shine=-1)
    g.path(p[0], 0.00152, black, 9, 0.049)
    g.hair(p, n, pigment, 253, 0.005, 0.00038, [-0.69, 0, 0.31])
    for j in range(28, 48, 2):
        pt = p[0, j]
        g.path(
            [pt, pt + 0.0024 * out, pt + 0.004 * out + 0.0017 * vertical],
            [0.00054, 0.00032, 0.00008],
            black,
            5,
        )


def features(g, profile, colors):
    def groove(p, a):
        x, y, z = p.transpose(2, 0, 1)
        seam = z + 0.034 - 0.015 * np.tanh((x - 0.320) * 25)
        f = np.clip((x - 0.212) * 12, 0, 1)
        bite = np.exp(-((seam / 0.0057) ** 2)) * f
        nose = np.exp(-(((x - 0.326) / 0.023) ** 2) - ((z - 0.035) / 0.017) ** 2)
        scale = 0.004 - 0.010 * bite - 0.018 * nose
        orbit = np.exp(-(((x - 0.067) / 0.037) ** 2) - ((z - 0.039) / 0.032) ** 2)
        p[:, :, 1] += (scale * f + 0.006 * orbit) * np.cos(a)
        p[:, :, 0] -= 0.012 * bite * f + 0.011 * nose
        groove.c = colors(p, a) * (1 - 0.92 * bite - 0.93 * nose)[:, :, None]
        return p

    p, n, c = g.loft(profile, lambda p, a: groove.c, 145, 138, groove)
    g.hair(p, n, c, 2630, 0.009, 0.000476, (-0.839, 0, -0.379), 0, 0.24)
    for side in [-1, 1]:
        lid(g, side)
        # A folded pear-shaped wing, curled over a dark well.
        axis = unit(V([0.638, 0.884 * side, 0.61]))
        across = unit(np.cross(axis, [0.572, 0, -0.97]) * -side)
        up = unit(np.cross(across, axis) * side)
        q = np.stack([across, up, axis], 1)
        o = V([0.328, 0.050 * side, 0.035])
        a, v = np.meshgrid(np.linspace(0, 2 * pi, 28), np.arange(8))
        radius = V([0.0, 0.35, 0.64, 0.77, 0.83, 0.96, 1.22, 1.63])[v]
        x = 0.032 * radius * np.cos(a)
        y = 0.0171 * radius * (np.sin(a) * (1 + 0.34 * np.cos(a)) + 0.37 * np.cos(a))
        z = (
            V([0.006, 0.006, 0.007, 0.010, 0.012, 0.013, 0.008, -0.024])[v]
            + 0.003 * np.sin(a) * radius
        )
        col = V(
            [
                [0.003, 0.002, 0.001],
                [0.006, 0.004, 0.002],
                [0.009, 0.006, 0.005],
                [0.025, 0.019, 0.015],
                [0.102, 0.075, 0.058],
                [0.222, 0.181, 0.15],
                [0.348, 0.307, 0.276],
                [0.453, 0.41, 0.34],
            ]
        )[v]
        g.patch(np.stack([x, y, z], 2) @ q.T + o, col, 0.029)
        # Lower lip rolls under the upper pad, narrowing at the commissure.
        u, v = np.meshgrid(np.linspace(0, 1, 32), np.linspace(0, 1, 9))
        # Curved U in plan. The last transverse row enters the jaw.
        phi = u * 1.92
        x = 0.273 + 0.091 * np.cos(phi)
        y = 0.055 * np.sin(phi)
        z = -0.023 - 0.018 * np.sin(phi * 0.91)
        for k in (-1, 1):
            zz = z + k * (0.017 * v) * (0.96 - 0.37 * u)
            edge = -0.002 + 0.0059 * np.sin(pi * v) - 0.012 * v**3 - 0.018 * u**4
            xx = x + edge * np.cos(phi)
            yy = side * (y + edge * np.sin(phi))
            col = (
                muzzle * 0.31
                + (grey * (0.84 if k > 0 else 0.55) - muzzle * 0.31)
                * (1 - np.exp(-v * 6))[:, :, None]
            )
            g.patch(np.stack([xx, yy, zz], 2), col, 0.014)
        for _ in range(19):
            j = g.r(0.242, 0.58)
            a = V(
                [
                    0.355 - 0.088 * j,
                    0.061 * side * sin(2.66 * j**0.628),
                    g.r(-0.021, 0.002),
                ]
            )
            d = V([0.018, side * g.r(0.007, 0.014), -0.002])
            g.path(
                [a, a + 0.61 * d, a + d - [0, 0, g.r(0.001, 0.014)]],
                [0.00046, 0.00025, 0.00008],
                grey,
                5,
            )
