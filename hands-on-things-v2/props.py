import numpy as np
from numpy import cos, pi, sin

"""Local geometry. Object coordinates follow measured grip pads."""

from digits import COIN, COIN_AXIS, axis
from kin import I, X, Y, Z, alignv, apply, mag, mix, ramp, unit, xyz
from move import SMALL, WRITING
from shapes import Shapes, brass, clay, color, dark, edge, green, ivory, wood


def strand(g, key, p, radius, c):
    d = unit(np.gradient(p, axis=1))
    a = unit(np.cross(d, Y + 0.423 * X + 0.14 * Z))
    b = unit(np.cross(d, a))
    t = np.linspace(0, 2 * pi, 6)
    v = p[:, :, None, :] + radius * (
        a[:, :, None, :] * cos(t)[:, None] + b[:, :, None, :] * sin(t)[:, None]
    )
    g.fabric(key, v, c, 1)


def furnished(a):
    g = Shapes(a)
    m = a.m
    k = m.key
    t = m.u
    b = g.box
    o = g.ball
    c = g.stick
    for s, (q, w) in a.centres.items():
        g.node("handle" + str(s), q, w)
    if "chair" in m.objects:
        for x in [-0.216, 0.216]:
            for z in [-0.182, 0.182]:
                b("chair", [x, -m.seat * 0.5, z], [0.045, m.seat, 0.045], edge)
            b(
                "chair",
                [x, 0.245, -0.199 if k != "drape" else -0.088],
                [0.036, 0.531, 0.044],
            )
        b("chair", [0, -0.022, 0], [0.482, 0.049, 0.428], "865130", 3)
        for j in range(3):
            b(
                "chair",
                [0, 0.472 - 0.107 * j, -0.193 if k != "drape" else -0.088],
                [0.448, 0.071, 0.045],
                "704027",
                3,
            )
    if k == "rise":
        center, W = a.centres[-1]
        c("handle-1", -0.086 * Y, 0.063 * Y, 0.016, wood, 3, 18)
        o("handle-1", 0.062 * Y, 0.021, brass, 4)
        g.link(
            "ash",
            m.objects["foot"][0],
            center - apply(W, 0.082 * Y),
            0.016,
            "754222",
            3,
        )
        o("foot", [0, 0.009, 0], [0.023, 0.012, 0.024], dark)
    if k == "read":
        b("book", [0, 0.027, 0.012], [0.313, 0.246, 0.015], edge, 3)
        for s in [-1, 1]:
            b("book", [s * 0.079, 0.027, -0.003], [0.154, 0.234, 0.024], ivory, 1)
            b("book", [s * 0.086, 0.027, 0.022], [0.136, 0.224, 0.008], "732e28", 1)
            b("book", [s * 0.086, 0.027, 0.027], [0.094, 0.164, 0.003], "a66b43")
            b("book", [s * 0.086, 0.027, 0.029], [0.088, 0.155, 0.003], "732e28")
            c("handle" + str(s), -0.092 * Y, 0.133 * Y, 0.011, edge, 3, 16)
            for j in range(12):
                b(
                    "book",
                    [s * 0.078, 0.123 - j * 0.017, -0.016],
                    [0.098 + 0.016 * sin(j), 0.003, 0.001],
                    dark,
                )
        c("book", [0, -0.096, 0.023], [0, 0.15, 0.023], 0.01, edge)
    if k == "drape":
        v = m.fabric["cloak"]
        dye = np.broadcast_to(color("883826"), v.shape[1:]).copy()
        dye[[2, 4, -3, -5]] = color("c88e53")
        dye[:, [1, -2]] = color("daac73")
        g.fabric("cloak", v, dye)
        for s, j in [(-1, 9), (1, 43)]:
            center, W = a.centres[s]
            y = v[:, j, 23]
            d = apply(W, 0.038 * Y)
            g.link("edge" + str(s), y - d, y + d, 0.003, "cc9151")
    if k in WRITING:
        for j in range(5):
            b(
                "desk",
                [0, -0.033, (j - 2) * 0.12],
                [1.143, 0.063, 0.118],
                ["8f5937", "935b39"][j % 2],
                3,
            )
        for x in [-0.51, 0.51]:
            for z in [-0.261, 0.261]:
                b("desk", [x, -0.5 * m.desk, z], [0.053, m.desk, 0.062], wood, 3)
        for s in [-1, 1]:
            b("desk", [s * 0.108, -0.002, -0.051], [0.211, 0.004, 0.294], ivory, 1)
            for j in range(9):
                for i in range(13):
                    b(
                        "desk",
                        [s * 0.108 - 0.082 + 0.013 * i, 0.0001, 0.059 - 0.026 * j],
                        [
                            0.006 + 0.003 * cos(i + j),
                            0.0002,
                            0.006 + 0.002 * sin(4 * i + j),
                        ],
                        "4b3325",
                    )
        c(
            "desk",
            [-0.295, 0, -0.025],
            [-0.295, 0.043, -0.025],
            0.028,
            "422724",
            3,
            n=24,
            r2=0.022,
        )
        c(
            "desk",
            [-0.295, 0.043, -0.025],
            [-0.295, 0.044, -0.025],
            0.017,
            "170c0a",
            0,
            n=20,
        )
        center, W = a.centres[-1]
        direction = axis(-1, "pen")
        c("handle-1", -0.052 * direction, 0.094 * direction, 0.003, "b77e3c", 3, 12)
        c("handle-1", -0.052 * direction, -0.043 * direction, 0.001, dark, 0, r2=0.0031)
        if k != "dip":
            for j in range(22):
                i = round((0.085 + 0.505 * j / 22) * (m.n - 1))
                u = ramp(t, i / (m.n - 1), (i + 2) / (m.n - 1))
                start = m.vec(a.pen_tip[i])
                end = m.vec(a.pen_tip[min(m.n - 1, i + 3)])
                start[:, 1] = end[:, 1] = m.desk + 0.00062
                r = (start + end) * 0.5
                g.node("ink" + str(j), r, alignv(Z, end - start), xyz(u, u, u))
                b(
                    "ink" + str(j),
                    [0, 0, 0],
                    [0.0017, 0.00013, mag(end[0] - start[0])],
                    dark,
                )
    if k == "mend":
        v = m.fabric["net"]
        for i in range(25):
            strand(g, "weft" + str(i), v[:, i], 0.0026, "b89158")
        for i in range(17):
            strand(g, "warp" + str(i), v[:, :, i], 0.0026, "745637")
        d = axis(-1, "needle")
        c("handle-1", -0.103 * d, 0.058 * d, 0.0025, brass, 4)
        c("handle1", -0.042 * Y, 0.042 * Y, 0.003, "bc8740")
        u = np.linspace(0, 1, 19)
        tail = a.centres[-1][0] + apply(a.centres[-1][1], 0.058 * d)
        tie = mix(v[:, 11, 8, None, :], tail[:, None, :], u)
        tie[:, :, 1] -= sin(u * pi)[None, :] * (
            0.108 - 0.086 * ramp(t, 0.61, 0.865)[:, None]
        )
        strand(g, "tie", tie, 0.0018, ivory)
    if k == "wake":
        b("bed", [0, -0.137, 0], [2.09, 0.125, 0.795], wood, 3)
        b("bed", [0, -0.051, 0], [2.05, 0.102, 0.79], "ac8b5a", 1)
        for x in [-0.93, 0.93]:
            for z in [-0.35, 0.35]:
                b("bed", [x, -m.seat * 0.5, z], [0.061, m.seat, 0.062], edge)
        g.node("pillow", a.pillow, I, xyz(1, a.pad_height, 1))
        o("pillow", [0, 0, 0], [0.185, 0.5, 0.23], ivory, 1, 28)
    if k == "welcome":
        for x in [-0.534, 0.391]:
            b("stage", [x, 1.019, 0.424], [0.099, 2.039, 0.135], edge)
        b("stage", [-0.071, 2.067, 0.424], [1.037, 0.089, 0.133], edge)
        for x in range(7):
            b("door", [(x + 0.5) * 0.112, 1.009, 0], [0.11, 2.018, 0.044], wood, 3)
        for y in [0.422, 1.622]:
            b("door", [0.392, y, -0.029], [0.782, 0.081, 0.047], edge, 3)
        c("latch", -0.06 * Y, 0.06 * Y, 0.009, brass, 4)
        for y in [-0.061, 0.061]:
            c(
                "door",
                [0.712, 1.212 + y, -0.084],
                [0.712, 1.212 + y, 0],
                0.009,
                brass,
                4,
            )
    if k in SMALL:
        center, W = a.centres[-1]
        g.node("featured", center, W)
        if k == "sort":
            c(
                "featured",
                COIN - 0.0025 * COIN_AXIS,
                COIN + 0.0025 * COIN_AXIS,
                0.022,
                "ffbe52",
                4,
                32,
            )
            c(
                "featured",
                COIN - 0.0027 * COIN_AXIS,
                COIN + 0.0027 * COIN_AXIS,
                0.017,
                brass,
                4,
                32,
            )
        elif k == "choose":
            c("featured", -0.027 * Y, 0.033 * Y, 0.003, green)
            c("featured", -0.027 * Y, [0, -0.061, 0.061], 0.003, green)
            o("featured", [0, -0.061, 0.069], [0.043, 0.046, 0.045], "bf5124", 0, 22)
        else:
            c("featured", -0.049 * Y, 0.041 * Y, 0.009, clay)
            c("featured", [0, -0.057, 0], [0, -0.057, 0.093], 0.009, clay)
            c("featured", [0, 0.031, 0], [0, 0.031, 0.093], 0.009, clay)
            c(
                "featured",
                [0, -0.061, 0.112],
                [0, 0.054, 0.112],
                0.042,
                clay,
                3,
                n=24,
                r2=0.063,
            )
            c(
                "featured",
                [0, 0.054, 0.112],
                [0, 0.055, 0.112],
                0.056,
                "432114",
                3,
                n=24,
            )
    return g
