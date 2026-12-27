"""Ground walk for two birds. Lengths relative to head height. No wing flight."""

from shapes import *
from motion import ramp
from types import SimpleNamespace

birds = {"chicken": (0.471, 0.46), "dove": (0.229, 0.284)}
red = V([0.448, 0.024, 0.013])
gold = V([0.681, 0.321, 0.054])
rust = V([0.328, 0.062, 0.014])
ink = V([0.013, 0.023, 0.028])
jade = V([0.025, 0.089, 0.066])
pearl = V([0.416, 0.438, 0.481])
char = V([0.056, 0.061, 0.081])


def feather(g, root, tip, width, color, arch, across):
    # A gently cambered vane with shaft and darker barbs.
    t, v = np.meshgrid(np.linspace(0.001, 0.999, 11), np.linspace(-1, 1, 8), indexing="ij")
    mid = V(root) + (V(tip) - root) * t[:, :, None] + np.sin(pi * t)[:, :, None] * V(arch)
    curve = (1 - abs(v)) * 0.014 * np.sin(pi * t)
    p = mid + (v * width * np.sin(pi * t) ** 0.55)[:, :, None] * V(across)
    p[:, :, 2] += curve
    shade = 0.63 + 0.25 * np.sin(193 * t - 8 * abs(v)) + 0.22 * (1 - abs(v)) + 0.15 * np.sin(t * pi)
    shade[:, 3] += 0.24
    g.patch(p, color * shade[:, :, None], 0.039)


def plumage(g, rooster):
    body = [
        (-0.487, 0.638, 0.011, 0.039, 0.043),
        (-0.321, 0.594, 0.178, 0.151, 0.19),
        (-0.14, 0.526, 0.221, 0.213, 0.204),
        (0.081, 0.519, 0.237, 0.201, 0.239),
        (0.238, 0.569, 0.182, 0.191, 0.211),
        (0.334, 0.59, 0.093, 0.124, 0.131),
        (0.365, 0.6, 0.016, 0.041, 0.053),
    ]
    if not rooster:
        body = [(x * 1.171, z - 0.058, w * 0.92, h * 0.924, b) for x, z, w, h, b in body]

    def color(p, a):
        x, y, z = p.transpose(2, 0, 1)
        dark = np.clip((x - 0.082) * 3.2, 0, 1)
        base = (
            (rust + (ink - rust) * dark[:, :, None])
            if rooster
            else pearl * (1 - 0.51 * dark[:, :, None])
        )
        return base * g.r(0.65, 1.06, a.shape)[:, :, None]

    p, n, c = g.loft(body, color, 87, 83)
    g.hair(p, n, c, 2328, 0.039, 0.002, (-0.94, 0, -0.641))
    for side in (-1, 1):
        # Lie the coverts on a common convex surface. Distal vanes
        # converge at the tail, with less arch where they overlap.
        for layer in range(3):
            for j in range(12):
                u = j / 11
                z = 0.406 + 0.233 * u - 0.048 * (not rooster)
                x = 0.196 - 0.104 * layer - 0.144 * (u - 0.39) ** 2
                y = 0.188 + 0.029 * sin(pi * u) + layer * 0.011
                tx = x - 0.341 - 0.105 * sin(pi * u) - layer * 0.048
                endz = z + (1 - u) * (0.021 + 0.044 * layer) + 0.088 * layer * (0.51 - u)
                base = (
                    [rust, jade * 0.87, ink * 1.41][layer]
                    if rooster
                    else [pearl * 0.87, pearl * 0.65, char * 1.28][layer]
                )
                feather(
                    g,
                    [x, side * (y - 0.009), z],
                    [tx, side * (y - 0.049 - 0.027 * layer), endz],
                    0.036 + g.r(-0.003, 0.003),
                    base * g.r(0.821, 1.124),
                    [0, side * (0.077 - 0.003 * layer), 0.004],
                    [0.18, 0.093 * side, 1],
                )
        for j in range(10):
            t = j / 9
            if rooster:
                end = [-0.562 - 0.435 * t, side * (0.014 + 0.121 * t), 0.966 - 0.539 * t**1.4]
                up = 0.048 + 0.127 * t + 0.021 * sin(j * 1.77)
            else:
                end = [-0.861 + 0.056 * t, side * 0.156 * t, 0.666 + 0.029 * t]
                up = 0.018
            feather(
                g,
                [-0.239, 0.096 * side, 0.595],
                end,
                0.048,
                (jade if j % 2 else ink) if rooster else char,
                [0, 0, up],
                [0, 0.74, 0.77] if rooster else [0, 1, 0.19],
            )


def face(g, rooster):
    col = rust if rooster else char
    g.oval(
        [0, 0, 0],
        [0.126, 0.113, 0.124],
        lambda u: col * g.r(0.79, 1.28, u.shape[:2])[:, :, None],
        k=81,
        shine=-1,
    )
    p, n, c = g.loft(
        [
            (-0.142, -0.017, 0.012, 0.021, 0.014),
            (-0.089, 0.007, 0.092, 0.094, 0.102),
            (-0.018, 0.014, 0.111, 0.112, 0.104),
            (0.065, 0.025, 0.078, 0.075, 0.069),
            (0.114, 0.02, 0.032, 0.026, 0.063),
        ],
        col,
        53,
        62,
        coat=-1,
    )
    g.hair(p, n, c, 3073, 0.018, 0.00076, (-0.841, 0.012, -0.561))
    for side in (-1, 1):
        if rooster:
            g.oval(
                [0.045, side * 0.061, -0.022],
                [0.081, 0.048, 0.068],
                lambda u: red * g.r(0.576, 1.083, u.shape[:2])[:, :, None],
                k=57,
                shine=-1,
            )
            g.oval(
                [0.095, side * 0.037, -0.124],
                [0.043, 0.019, 0.093],
                lambda u: red * g.r(0.68, 1.129, u.shape[:2])[:, :, None],
                ry(-0.277),
                k=45,
                shine=-1,
            )
            g.oval([-0.017, side * 0.094, -0.076], [0.026, 0.013, 0.039], (0.67, 0.507, 0.324), k=28)
        o = V([0.042, side * 0.101, 0.022])
        for delta, r, c in [(0, 0.023, ink), (0.005, 0.018, gold * 0.691), (0.009, 0.012, ink * 0.174)]:
            g.oval(o + [0, side * delta, 0], [r, r * 0.48, r], c, k=37, shine=0.18)
        g.oval(o + [0.004, side * 0.015, 0.004], [0.003, 0.0015, 0.003], (1.8, 2, 2), k=13)
        g.path(
            [o + [0.024 * cos(a), side * 0.006, 0.021 * sin(a)] for a in np.linspace(0, pi, 14)],
            0.004,
            (red if rooster else char) * 0.7,
        )
    bill = gold * 0.714 if rooster else ink
    g.loft(
        [
            (0.078, -0.017, 0.069, 0.058, 0.036),
            (0.136, -0.021, 0.06, 0.051, 0.031),
            (0.189, -0.036, 0.032, 0.041, 0.021),
            (0.23, -0.061, 0.002, 0.008, 0.004),
        ],
        bill,
        45,
        43,
        coat=0.058,
    )
    g.loft(
        [
            (0.077, -0.062, 0.054, 0.028, 0.031),
            (0.135, -0.057, 0.048, 0.018, 0.024),
            (0.22, -0.062, 0.004, 0.005, 0.005),
        ],
        bill * 0.733,
        44,
        39,
        coat=0.053,
    )
    if rooster:
        # Continuous double-sided comb, irregular peaks and a broad rooted base.
        a, x = np.meshgrid(np.linspace(0, 2 * pi, 18), np.linspace(-0.174, 0.108, 86))
        zbase = 0.047 - 0.033 * x
        peaks = (
            0.084
            + 0.079 * np.abs(np.cos(x * 49 + 0.3 * np.sin(29 * x))) ** 1.384
            + 0.014 * np.sin(85 * x)
        )
        weight = np.clip((x + 0.174) * 14, 0.01, 1) * np.clip((0.109 - x) * 29, 0.01, 1)
        h = 0.5 * peaks * weight
        z = zbase + 0.042 + h * np.sin(a) + 0.71 * h
        y = 0.029 * weight * np.cos(a) * (0.92 - 0.36 * np.sin(a)) + 0.011 * np.sin(26 * x)
        pts = np.stack([x - 0.351 * (z - 0.107), y, z], 2)
        g.patch(pts, red * g.r(0.61, 1.168, x.shape)[:, :, None], shine=-1)
    else:
        g.oval([0.131, 0, 0.009], [0.044, 0.049, 0.024], pearl, k=38)


def bib(g, rooster):
    def shade(p, a):
        x, y, z = p.transpose(2, 0, 1)
        if rooster:
            return (gold + (rust - gold) * np.clip(1.16 - 2.26 * x, 0, 1)[:, :, None]) * (
                0.8 + 0.293 * np.sin(23 * a + x * 11)
            )[:, :, None]
        return (
            jade + (V([0.141, 0.048, 0.111]) - jade) * (0.47 + 0.46 * np.cos(x * 22 + a * 2))[:, :, None]
        )

    p, n, c = g.loft(
        [
            (-0.084, 0, 0.081, 0.078, 0.12),
            (0.011, 0, 0.197, 0.201, 0.191),
            (0.113, 0.002, 0.161, 0.161, 0.156),
            (0.219, 0.013, 0.111, 0.137, 0.129),
            (0.314, 0, 0.086, 0.094, 0.081),
            (0.357, 0, 0.041, 0.051, 0.062),
        ],
        shade,
        73,
        83,
    )
    g.hair(p, n, c, 3300, 0.071 if rooster else 0.024, 0.0026, (-0.91, 0, -0.292))


class Bird:
    def __init__(self, k, seed=12):
        self.s = SimpleNamespace(name=k, height=birds[k][0], ram=False)
        self.cock = k == "chicken"
        self.parts = []
        for i, fun in enumerate((plumage, bib, face)):
            g = Skin(seed + i, 0.57)
            fun(g, self.cock)
            self.parts.append(g.finish())

    def evaluate(self, t, gait="walk", speed=0.38, seconds=4, offset=0):
        s = self.s
        x = t * speed / s.height if gait == "walk" else 0
        stride = 0.643 if self.cock else 0.579
        phase = x / stride + offset
        bob = 0.019 * sin(phase * pi * 4) if gait == "walk" else 0
        center = V([x, 0.021 * sin(phase * 2 * pi), bob])
        base = center + [0.216 if self.cock else 0.232, 0, 0.592 if self.cock else 0.539]
        head = base + [0.127 - 0.045 * sin(phase * 4 * pi), 0, 0.316 - 0.013 * sin(t * 5)]
        yaw = 1.23 * sin(pi * ramp(t / seconds)) if gait == "turn" else 0.083 * sin(5 * t)
        rot = rz(yaw) @ ry(0.043 * sin(9 * t))
        neck = ry(-np.arctan2(head[2] - base[2], head[0] - base[0]))
        out = [
            transform(self.parts[0], center),
            transform(self.parts[1], base, neck),
            transform(self.parts[2], head, rot),
        ]
        foot = {}
        for side, key in [(-1, "R"), (1, "L")]:
            u = (phase - 0.5 * (side < 0)) % 1
            q = np.clip((u - 0.626) / 0.374, 0, 1)
            height = 0.062 * sin(q * pi) ** 2
            off = (
                stride * (0.313 - u + q - sin(q * 2 * pi) / (2 * pi)) if gait == "walk" else 0.055 * side
            )
            origin = V([x + off, side * 0.102, height])
            ankle = origin + [0, 0, 0.022]
            hip = center + [-0.011, 0.102 * side, 0.443 if self.cock else 0.378]
            knee = hip + [0.139, 0, -0.081]
            length = 0.262 if self.cock else 0.241
            delta = knee - ankle
            bend = np.sqrt(length**2 - (delta @ delta) * 0.25)
            hock = (ankle + knee) * 0.5 - unit(np.cross([0, 1, 0], delta)) * bend
            g = Skin(83, 0.48)
            color = gold if self.cock else V([0.497, 0.109, 0.084])
            g.path([hip, knee, hock], [0.085, 0.059, 0.025], ink if self.cock else pearl * 0.61, 29)
            g.path([hock, ankle], [0.021, 0.013], color, 25)
            g.oval(
                (knee + hock) * 0.5, [0.053, 0.048, 0.12], ink if self.cock else pearl, ry(0.72), k=44
            )
            g.oval(hock, [0.028, 0.029, 0.03], color * 0.73, k=22)
            for a in [-0.67, 0, 0.67, pi]:
                v = V([cos(a), sin(a), 0]) * (0.171 if a == 0 else 0.131 if a != pi else 0.091)
                g.path(
                    [
                        ankle,
                        origin + v * 0.41 + [0, 0, 0.014],
                        origin + v + [0, 0, 0.009],
                        origin + v * 1.08 + [0, 0, 0.003],
                    ],
                    [0.017, 0.013, 0.009, 0.002],
                    color,
                    17,
                )
            g.oval(origin + [0, 0, 0.016], [0.044, 0.03, 0.016], color, k=22)
            foot[key] = (origin, hip, knee, hock, ankle, height == 0)
            out.append(g.finish())
        self.chunks = [(len(v), len(f)) for v, f in out]
        v, f = join(out)
        v[:, :3] *= s.height
        return v, f, dict(travel=x, center=center, legs=foot, head=rot, poll=head)
