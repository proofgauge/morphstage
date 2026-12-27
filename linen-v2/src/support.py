"""Only the contact region of the sleeves and hands is visible."""

from linen import *
from digits import hinge

skin = "a9694e"
tip = "ce9479"
linen = "bb9767"
cuff = "395758"
shade = "243d43"
band = "967348"


class Parts:
    def __init__(self, sc, origin=(0, 0, 0), R=np.eye(3)):
        self.sc = sc
        self.o = V(origin)
        self.R = R

    def surface(self, p, c=skin):
        rgb = (np.frombuffer(bytes.fromhex(c), "B") / 255.0) ** 2.2
        self.sc.hand.append((p @ self.R + self.o, rgb))

    def oval(self, o, w, c=skin, n=16):
        a, b = np.meshgrid(lin(0, pi * 2, n), lin(-1.57, 1.57, n // 2))
        self.surface(xyz(cos(a) * cos(b), sin(a) * cos(b), sin(b)) * w + o, c)

    def tube(self, path, r, c=skin, f=1.0, n=16, guide=X):
        p = V(path)
        t = unit(np.gradient(p, axis=0))
        u = unit(np.cross(t, guide))
        v = unit(np.cross(t, u))
        r = np.broadcast_to(r, (len(p),))
        q = lin(0, pi * 2, n)[None, :]
        w = np.r_[0.0001, r, 0.0001][:, None]
        b = [0, *range(len(p)), -1]
        self.surface(
            p[b, None]
            + (w * cos(q))[..., None] * u[b, None, :]
            + (w * sin(q) * f)[..., None] * v[b, None, :],
            c,
        )


def finger(g, start, end, rad, bend_angle, c=skin):
    a = lin(0, 1, 9)[:, None]
    p = (1 - a) * start + a * end
    p = hinge(p - [0, p[0, 1], 0], (p[-1, 1] - p[0, 1]) * 0.45, bend_angle, 0.013) + [0, p[0, 1], 0]
    g.tube(p, rad * (1 - 0.226 * a[:, 0] + 0.08 * sin(3 * pi * a[:, 0]) ** 2), c, 1.03, 12)
    g.oval(p[-1], rad * V([0.799, 0.833, 0.772]), c, 12)
    return p[-1]


def pinch(sc, pos, side, angle=0, passive=False):
    R = np.diag([side, side, 1]) @ axes(angle)
    g = Parts(sc, pos, R)
    # Local y points out over the selvedge; the fingertip pads meet above/below.
    t = sc.t
    gap = 0.00135 if sc.key == "touch" else 0.00029
    reach = 0.002 if sc.key == "touch" else -0.00065
    if sc.key == "fold":
        g.o = g.o + [0, side * 0.192 * sweep(2.68, 3.35, t), 0.073 * sweep(3.05, 3.63, t)]
    if sc.key == "spread":
        lift = 0.073 * sweep(2.78, 3.61, t)
        g.o = g.o + [0.12 * sweep(2.78, 3.57, t), side * lift * 2.0, lift]
    if sc.key in ("fold", "spread"):
        approach = 1 - sweep(0, TIMING[sc.key][0], t)
        g.o = g.o + [0, side * 0.058 * approach, 0.038 * approach]
        grip(sc, side, g.o, -R[1], R[2])
    g.tube(
        [
            [0.017, 0.063, 0.019],
            [0.016, 0.071, 0.019],
            [0.014, 0.096, 0.019],
            [0.012, 0.137, 0.024],
            [0.013, 0.164, 0.031],
            [0.017, 0.194, 0.041],
        ],
        [0.014, 0.019, 0.023, 0.024, 0.023, 0.026],
        skin,
        n=26,
        f=1.68,
    )
    g.oval([0.012, 0.105, 0.023], [0.036, 0.06, 0.018])
    g.oval([0.013, 0.158, 0.032], [0.036, 0.044, 0.025])
    g.tube(
        [
            [0.014, 0.149, 0.026],
            [0.017, 0.167, 0.031],
            [0.021, 0.19, 0.041],
            [0.025, 0.211, 0.055],
            [0.034, 0.296, 0.106],
            [0.058, 0.51, 0.22] if sc.key == "touch" else [0.037, 0.328, 0.123],
        ],
        [0.021, 0.025, 0.026, 0.028, 0.042, 0.05]
        if sc.key == "touch"
        else [0.021, 0.025, 0.026, 0.028, 0.033, 0.034],
        f=1.23,
        n=24,
    )
    g.tube(
        [[0.025, 0.26, 0.085], [0.034, 0.293, 0.106], [0.058, 0.51, 0.22]]
        if sc.key == "touch"
        else [
            [0.025, 0.26, 0.085],
            [0.034, 0.293, 0.106],
            [0.052, 0.505, 0.218],
            [0.095, 0.86, 0.57],
            [0.116, 1.19, 1.42],
        ],
        [0.047, 0.049, 0.069] if sc.key == "touch" else [0.047, 0.049, 0.069, 0.085, 0.104],
        cuff,
        n=21,
    )
    g.tube([[0.023, 0.257, 0.083], [0.028, 0.272, 0.093]], [0.048, 0.051], linen, n=22)
    # Upper first digit and nail. Lower pad gives way before the cloth settles.
    g.tube(
        [
            [-0.015, 0.114, 0.029],
            [-0.016, 0.061, 0.031],
            [-0.007, 0.025, 0.021],
            [0, reach, 0.011 + gap],
        ],
        [0.014, 0.012, 0.010, 0.0098],
        f=1.12,
    )
    g.oval([0, reach, 0.011 + gap], [0.0108, 0.014, 0.0103])
    g.oval([0, reach - 0.001, 0.0202 + gap], [0.0064, 0.0088, 0.0014], tip)
    if passive:
        loc = 0.033
    elif sc.key == "spread":
        loc = 0.012 + 0.044 * sweep(2.28, 2.83, t)
    else:
        loc = 0.0004 if sc.key != "fold" else 0.008
    g.tube(
        [
            [-0.021, 0.087, 0.017],
            [-0.027, 0.055, -0.004],
            [-0.017, 0.031 + loc * 0.5, -0.016],
            [0, 0.003 + loc, -0.0115],
        ],
        [0.018, 0.014, 0.011, 0.00956],
        f=1.17,
    )
    g.oval([0, 0.003 + loc, -0.0115], [0.0104, 0.013, 0.00941])
    for i in range(3):
        x = 0.009 + 0.017 * i
        y = 0.011 + 0.003 * i * i
        g.tube(
            [
                [x - 0.004, 0.103, 0.023],
                [x - 0.002, 0.076, 0.022],
                [x - 0.004, 0.042 + 0.006 * i, 0.019],
                [x - 0.006, y + 0.012, 0.009],
                [x - 0.006, y, 0.005],
            ],
            [0.012, 0.011, 0.010, 0.009, 0.0082],
            skin,
            n=16,
        )
        g.oval([x - 0.006, y, 0.005], [0.0085, 0.009, 0.0081])
        g.oval([x - 0.006, y + 0.003, 0.0127], [0.0047, 0.007, 0.00143], tip, 14)


def palm(g):
    g.oval([0, 0.018, 0.0], [0.043, 0.068, 0.021])
    g.oval([-0.024, 0.019, 0.003], [0.026, 0.043, 0.022])
    for i in range(4):
        x = -0.028 + 0.019 * i
        end = finger(
            g,
            V([x, 0.058, 0]),
            V([x * 1.31, 0.129 + 0.007 * sin(i * 2) - i * 0.004, 0.016]),
            0.0104 - i * 0.00061,
            0.347 + 0.07 * i,
        )
        g.oval(end + [0, 0, -0.0066], [0.0053, 0.0071, 0.0014], tip, 12)
    finger(g, V([-0.031, 0.008, 0.0]), V([-0.056, 0.082, 0.002]), 0.014, 0.32)


def grip(sc, side, xyz, aim, normal):
    sc.reference.setdefault("grips", {})[side] = (xyz, aim, normal)


def supports(sc):
    p = sc.sheet[0][0]
    k = sc.key
    if k == "touch":
        x0 = sc.reference["stroke"][0]
        point = V([np.interp(x0, U[:, 0], col) for col in p[:, 0, :].T])
        pinch(sc, point, -1)
    if k == "roll":
        x, _, z = sc.reference["roll"]
        for side in (-1, 1):
            # Guide from above, leaving both ends of the roll visible.
            r = sc.reference["radius"]
            lift = 1 - sc.reference["close"]
            g = Parts(
                sc,
                [
                    x,
                    side * (0.389 + 0.041 * lift),
                    z + 0.921 * r + (0.00098 if side > 0 else -0.00043) + 0.06 * lift,
                ],
                np.diag([side, side, 1]),
            )
            g.oval([0, 0.098, 0.045], [0.046, 0.065, 0.022])
            g.oval([-0.017, 0.081, 0.033], [0.028, 0.042, 0.022])
            g.tube(
                [
                    [0.006, 0.128, 0.049],
                    [0.016, 0.181, 0.06],
                    [0.045, 0.255, 0.102],
                    [0.05, 0.321, 0.152],
                ],
                [0.028, 0.027, 0.033, 0.034],
                f=1.25,
            )
            g.tube(
                [
                    [0.04, 0.226, 0.085],
                    [0.05, 0.302, 0.14],
                    [0.054, 0.476, 0.25],
                    [0.105, 0.815, 0.694],
                ],
                [0.047, 0.054, 0.068, 0.093],
                cuff,
            )
            g.tube([[0.04, 0.225, 0.085], [0.041, 0.238, 0.094]], [0.048, 0.05], linen)
            for j in range(4):
                a = 0.019 * j - 0.028
                h = -0.014 + 0.003 * j * j
                dip = -0.921 * r * (1 - sqrt(max(0.15, 1 - (a / (r * 1.1)) ** 2)))
                end = V([a * 1.12, h, 0.009 + dip * 0.62 + 0.014 * lift])
                g.tube(
                    [
                        [a, 0.085, 0.043],
                        [a, 0.051, 0.031],
                        [1.08 * a, 0.018, 0.023 + 0.33 * dip],
                        end,
                    ],
                    [0.012, 0.011, 0.010, 0.009 - j * 0.00045],
                    guide=X,
                )
                g.oval(end, [0.009, 0.011, 0.009])
                g.oval(end + [0, 0.001, 0.0084], [0.005, 0.007, 0.0015], tip)
            a = V([-0.056, 0.006, 0.003 + 0.021 * lift])
            g.tube(
                [[-0.019, 0.097, 0.043], [-0.042, 0.062, 0.038], [-0.053, 0.028, 0.023], a],
                [0.018, 0.015, 0.013, 0.012],
            )
            g.oval(a, [0.012, 0.011, 0.011])
            grip(sc, side, g.o, V([0, -side, 0]), Z)
    if k in ("spread", "fold"):
        idx = 435 if k == "fold" else 436
        for side, j in [(-1, 0), (1, -1)]:
            d = p[idx + 1, j] - p[idx - 1, j]
            a = np.arctan2(d[2], d[0])
            if k == "fold":
                a = sc.reference["tilt"]
            pinch(sc, p[idx, j], side, a)
    if k == "arms":
        x, y, z = sc.reference["crest"]
        for side in [-1, 1]:
            g = Parts(sc, [(x - 0.009) * side, y, z - 0.062], np.diag([side, -1.0, 1.0]))
            g.tube(
                [
                    [-0.063, -0.119, -0.279],
                    [-0.047, -0.11, -0.118],
                    [-0.021, -0.073, -0.042],
                    [0, -0.034, -0.019],
                ],
                [0.069, 0.061, 0.053, 0.047],
                cuff,
                1.0,
                24,
            )
            g.tube(
                [
                    [0, -0.047, -0.014],
                    [0, 0.031, 0],
                    [0, 0.126, 0.002],
                    [0, 0.35, 0.0],
                    [0, 0.461, -0.015],
                ],
                [0.045, 0.047, 0.042, 0.032, 0.029],
                skin,
                1.0,
                22,
            )
            g.tube(
                [[0, -0.055, -0.022], [0, -0.013, 0], [0, 0.07, 0], [0, 0.086, 0.0]],
                [0.052, 0.054, 0.051, 0.05],
                cuff,
                1.0,
                27,
            )
            g.tube([[0, 0.076, 0], [0, 0.089, 0]], 0.051, linen, 1.0, 26)
            g.o = g.o + [0, -0.461, -0.015]
            palm(g)
    if k == "shoulder":
        x, y, z = sc.reference["crest"]
        g = Parts(sc, [0, y, z - 0.114])
        g.oval([0, 0, 0], [0.083, 0.249, 0.105], cuff, 41)
        g.tube(
            [[0, -0.03, 0.0], [0, -0.176, -0.038], [0, -0.232, -0.147], [0, -0.316, -0.327]],
            [0.074, 0.083, 0.078, 0.067],
            cuff,
            1.0,
            25,
        )
        g.tube([[0, -0.306, -0.311], [0, -0.32, -0.34]], [0.071, 0.073], linen, 1.0, 25)
    return sc
