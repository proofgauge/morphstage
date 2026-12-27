from collections import defaultdict
from functools import lru_cache

import numpy as np
from numpy import cos, pi, sin

from kin import (
    RADIUS,
    SIDES,
    I,
    T,
    V,
    Y,
    align,
    alignv,
    apply,
    palm,
    ramp,
    xyz,
)


def color(c):
    return (
        (np.frombuffer(bytes.fromhex(c), np.uint8) / 255.0) ** 2.2
        if isinstance(c, str)
        else V(c)
    )


dark = "372923"
skin = "c88559"
hair = "362721"
wood = "a05d32"
edge = "65361f"
ivory = "ebd69f"
blue = "2d6d84"
green = "5f754b"
red = "a44325"
brass = "dfae44"
clay = "c06537"
stone = "9f9586"
grey = "717073"


@lru_cache(None)
def facets(m, n):
    j = np.arange(m * n).reshape(m, n)[:-1, :-1].reshape(-1, 1)
    return np.vstack((j + [0, 1, n + 1], j + [0, n + 1, n])).astype("i")


def lin(a, b, n):
    return np.linspace(a, b, n + 1)


class Shapes:
    def __init__(self, motion):
        self.g = defaultdict(list)
        self.a = motion
        self.m = m = motion.m
        self.transform = {}
        self.stretch = {}
        self.dynamic = {}
        for n, (p, r) in m.objects.items():
            self.node(n, p, r)
        self.node("stage", [0, 0, 0])
        self.rng = np.random.default_rng(40)
        self.body(motion)
        if motion.partner:
            self.body(motion.partner, 64)

    def fabric(self, key, verts, c, k=1):
        self.grid(key, verts[0], c, k)
        self.dynamic[key] = verts.reshape(len(verts), -1, 3)

    def node(self, key, p, r=I, d=None):
        self.transform[key] = self.m.vec(p), self.m.mat(r)
        if d is not None:
            self.stretch[key] = self.m.vec(d)
        return key

    def add(self, key, p, f, c, k=0):
        v = V(p).reshape(-1, 3)
        color0 = np.broadcast_to(color(c), p.shape).reshape(-1, 3)
        self.g[key].append((v, f, color0, k))

    def grid(self, key, p, c, k=0):
        self.add(key, p, facets(*p.shape[:2]), c, k)

    def box(self, key, o, d, c=wood, k=0, M=I):
        u = np.roll(np.eye(3), 1, axis=0)
        v = []
        for j in range(3):
            for s in [-1, 1]:
                y = u[(j + 1) % 3]
                z = u[(j + 2) % 3] * s
                a = u[j] * s
                v.extend([a - y - z, a + y - z, a - y + z, a + y + z])
        f = (np.arange(6)[:, None, None] * 4 + facets(2, 2)).reshape(-1, 3)
        self.add(key, (V(v) * d * 0.5) @ M.T + o, f, c, k)

    def ball(self, key, o, r, c, k=0, n=12, M=I):
        u, v = np.meshgrid(lin(0, 2 * pi, n), lin(-1.5707, 1.5707, max(5, n // 2)))
        p = xyz(np.cos(u) * np.cos(v), np.sin(v), np.sin(u) * np.cos(v))
        self.grid(key, (p * r) @ M.T + o, c, k)

    def trunk(self, key, o, axis, profiles, c, k=0, n=14, fold=0):
        u, v = np.meshgrid(lin(0, 2 * pi, n), V(profiles)[:, 0])
        w = profiles[0]
        a = V(profiles)[:, 1, None]
        b = V(profiles)[:, 2, None] if len(w) > 2 else a
        d = 1 + fold * np.sin(13 * u + 1.7 * np.sin(v * 8 + u))
        p = xyz(np.cos(u) * a * d, v, np.sin(u) * b * d)
        self.grid(key, p @ align(Y, axis).T + o, c, k)

    def stick(self, key, a, b, r, c, k=0, n=10, r2=None, cap=True):
        d = V(b) - a
        h = np.linalg.norm(d)
        r2 = r if r2 is None else r2
        pr = (
            [(0, 0.00001), (0, r), (h, r2), (h, 0.00001)]
            if cap
            else [(h * v, (1 - v) * r + v * r2) for v in lin(0, 1, 6)]
        )
        self.trunk(key, a, d, pr, c, k, n)

    def link(self, key, p, q, r, c, k=0, n=9):
        p = self.m.vec(p)
        q = self.m.vec(q)
        d = q - p
        self.node(key, p, alignv(Y, d), xyz(1, np.linalg.norm(d, axis=1), 1))
        self.stick(key, [0, 0, 0], Y, r, c, k, n)

    def body(self, b, offset=0):
        B = b.m.b
        hair = "817364" if b.m.actor.profile == "elder" else "332720"
        skin = "c7855c"
        for j in range(64):
            self.node(j + offset, b.p[:, j], b.r[:, j])
        tint = "3c5278" if offset else b.m.actor.coat
        low = (
            "403c40"
            if b.m.key in ("phone", "car", "point")
            else ("70443c" if not offset else "443b49")
        )
        self.ball(offset, [0, -0.01, 0], [0.185, 0.131, 0.139], low, 1, 22)
        self.trunk(
            offset + 1,
            [0, 0, 0],
            Y,
            [
                (-0.127, 0.169, 0.128),
                (-0.023, 0.158, 0.123),
                (0.082, 0.156, 0.12),
                (0.153, 0.165, 0.126),
            ],
            tint,
            2,
            32,
            0.022,
        )
        self.trunk(
            offset + 1,
            [0, 0, 0],
            Y,
            [(-0.055, 0.164, 0.13), (-0.011, 0.163, 0.133)],
            edge,
            1,
            28,
        )
        self.box(offset + 1, [0, -0.035, 0.134], [0.059, 0.033, 0.009], brass, 4)
        self.ball(offset + 2, [0, 0.039, 0.005], [0.171, 0.139, 0.132], tint, 2, 24)
        self.trunk(
            offset + 3,
            [0, 0, 0],
            Y,
            [
                (-0.081, 0.17, 0.126),
                (0.066, 0.196, 0.143),
                (0.114, 0.204, 0.132),
                (0.167, 0.197, 0.102),
                (0.205, 0.093, 0.082),
                (0.208, 0.032, 0.053),
            ],
            tint,
            2,
            36,
            0.018,
        )
        self.trunk(
            offset + 3,
            [0, 0, 0],
            Y,
            [(0.176, 0.127, 0.094), (0.21, 0.093, 0.085), (0.223, 0.071, 0.067)],
            ivory,
            2,
            26,
        )
        self.ball(offset + 4, [0, 0.038, 0.015], [0.062, 0.127, 0.063], skin)
        j = offset + 5
        # Continuous jawline, cheekbone and brow. Head is one surface up to the hairline.
        u = np.linspace(0, 2 * pi, 51)[None, :]
        h = np.linspace(-0.067, 0.175, 40)[:, None]
        levels = [
            -0.067,
            -0.059,
            -0.038,
            0.001,
            0.048,
            0.079,
            0.109,
            0.141,
            0.167,
            0.175,
        ]
        width = np.interp(
            h,
            levels,
            [0.002, 0.031, 0.053, 0.071, 0.082, 0.084, 0.085, 0.067, 0.029, 0.001],
        )
        front = np.interp(
            h,
            levels,
            [0.044, 0.07, 0.081, 0.086, 0.093, 0.091, 0.087, 0.056, 0.011, -0.028],
        )
        back = np.interp(
            h,
            levels,
            [
                0.043,
                0.009,
                -0.057,
                -0.088,
                -0.115,
                -0.123,
                -0.118,
                -0.088,
                -0.067,
                -0.029,
            ],
        )
        x = sin(u) * width
        z = (front + back) * 0.5 + cos(u) * (front - back) * 0.5
        face = ramp(cos(u), 0.44, 0.914)
        eyebrow = np.exp(-(((h - 0.071) / 0.016) ** 2))
        eye = np.exp(-(((h - 0.05) / 0.014) ** 2) - ((abs(x) - 0.032) / 0.019) ** 2)
        z += face * (0.0055 * eyebrow - 0.0055 * eye + 0.009 * sin(u * 2) ** 2)
        z += face * 0.021 * np.exp(-((x / 0.013) ** 2) - ((h - 0.028) / 0.039) ** 2)
        tint0 = (
            color(skin) * (1 - 0.18 * eye - 0.11 * ramp(h, -0.003, -0.046))[..., None]
        )
        self.grid(j, xyz(x, h, z), tint0)
        self.ball(j, [0, 0.013, 0.107], [0.012, 0.009, 0.008], skin, 0, 14)
        self.stick(j, [-0.018, -0.013, 0.084], [0.018, -0.013, 0.084], 0.0019, "783c2c")
        length = 0.025 if b.m.actor.profile == "woman" else 0
        endph = 1.74 - 0.789 * cos(u) - 0.117 * cos(2 * u) + 0.096 * sin(3 * u)
        if b.m.actor.profile == "elder":
            endph -= 0.18 * ramp(cos(u), 0.0, 1.0)
        ph = np.linspace(0.001, 1, 21)[:, None] * endph
        self.grid(
            j,
            xyz(
                0.094 * sin(ph) * sin(u),
                0.063 + 0.123 * cos(ph),
                -0.021 + 0.122 * sin(ph) * cos(u),
            ),
            color(hair) * (1 + 0.17 * sin(32 * u + 1.1 * ph))[..., None],
        )
        if length:
            self.ball(j, [0, 0.005, -0.111], [0.064, 0.064, 0.061], hair, 0, 22)
        for i in [-1, 1]:
            self.ball(j, [i * 0.08, 0.033, -0.018], [0.014, 0.027, 0.016], skin)
            self.ball(j, [i * 0.031, 0.051, 0.084], [0.011, 0.004, 0.0048], dark, 0, 12)
            self.stick(
                j, [i * 0.019, 0.067, 0.094], [i * 0.051, 0.071, 0.079], 0.0028, hair
            )
        # A continuous shoulder yoke follows both clavicles over the top of the shirt.
        q = b.p[:, 3]
        W = b.r[:, 3]
        v = np.linspace(0, 1, 14)[None, :, None]
        X0 = sin(u)[None]
        Z0 = cos(u)[None]
        shoulder = apply(T(W)[:, None], b.p[:, [9, 33]] - q[:, None])
        ab = np.where(
            X0 < 0, shoulder[:, 0, 1, None, None], shoulder[:, 1, 1, None, None]
        )
        extent = 0.093 + 0.125 * sin(pi * 0.5 * v)
        arch = (
            0.207
            + (ab + 0.041 - 0.207) * np.sin(pi * v) * ramp(abs(X0), 0.49, 0.93)
            - 0.072 * v**3
        )
        arch += 0.025 * np.sin(v * pi) * ramp(abs(X0), 0.46, 1) - 0.016 * Z0
        yoke = xyz(extent * X0, arch, (0.089 + 0.05 * v) * Z0)
        self.fabric("shoulders", q[:, None, None] + yoke @ T(W)[:, None], tint, 2)
        for s, k, j in SIDES:
            for l, prof in [
                (k, [(-0.013, 0.083), (0.16, 0.094), (0.361, 0.071), (0.414, 0.063)]),
                (
                    k + 1,
                    [(-0.046, 0.063), (0.148, 0.073), (0.321, 0.053), (0.389, 0.047)],
                ),
            ]:
                self.trunk(offset + l, [0, 0, 0], B[l + 1] - B[l], prof, low, 1, 19)
            self.ball(offset + k + 1, [0, 0, 0], [0.069, 0.072, 0.069], low, 1, 16)
            foot = offset + k + 2
            self.ball(foot, [0, -0.022, 0.031], [0.061, 0.056, 0.107], edge, 0, 18)
            self.ball(foot, [0, -0.041, 0.104], [0.064, 0.036, 0.082], edge, 0, 18)
            self.box(foot, [0, -0.0695, 0.05], [0.112, 0.017, 0.217], dark)
            a = offset + j
            self.ball(a + 1, [0, 0, 0], [0.078, 0.073, 0.077], tint, 2, 16)
            self.trunk(
                a + 1,
                [0, 0, 0],
                B[j + 2] - B[j + 1],
                [(-0.017, 0.076), (0.084, 0.081), (0.182, 0.067), (0.276, 0.058)],
                tint,
                2,
                23,
                0.043,
            )
            self.ball(a + 2, [0, 0, 0], [0.061, 0.062, 0.061], tint, 2, 14)
            self.trunk(
                a + 2,
                [0, 0, 0],
                B[j + 3] - B[j + 2],
                [
                    (-0.019, 0.057),
                    (0.06, 0.059),
                    (0.115, 0.048),
                    (0.239, 0.032),
                    (0.266, 0.026),
                ],
                skin,
                0,
                17,
            )
            self.trunk(
                a + 2,
                [0, 0, 0],
                B[j + 3] - B[j + 2],
                [
                    (-0.016, 0.061),
                    (0.066, 0.068),
                    (0.142, 0.055),
                    (0.165, 0.052),
                    (0.174, 0.055),
                    (0.204, 0.049),
                    (0.222, 0.043),
                ],
                tint,
                2,
                19,
                0.04,
            )
            self.trunk(
                a + 2,
                [0, 0, 0],
                B[j + 3] - B[j + 2],
                [(0.208, 0.048), (0.228, 0.045)],
                ivory,
                1,
                18,
            )
            h, frame, q = palm(s, B)
            self.ball(
                h + offset,
                frame @ V([0.0, -0.007, 0.046]),
                [0.018, 0.042, 0.059],
                skin,
                0,
                22,
                frame,
            )
            self.ball(h + offset, [0, 0, 0], [0.024, 0.026, 0.028], skin, 0, 14)
            for i in range(5):
                a = h + 1 + i * 4
                rad = RADIUS[i]
                for f in range(a, a + 4):
                    self.ball(offset + f, [0.0, 0.0, 0.0], rad, skin, 0, 10)
                    if f < a + 3:
                        self.stick(
                            offset + f,
                            [0, 0, 0],
                            B[f + 1] - B[f],
                            rad,
                            skin,
                            0,
                            12,
                            cap=False,
                        )
                if i != 0:
                    self.stick(
                        offset + h,
                        frame @ V([0.0, q[i * 4, 1] * 0.881, 0.048]),
                        B[a] - B[h],
                        rad * 1.17,
                        skin,
                        0,
                        10,
                        cap=False,
                    )

    def merged(self, key):
        v = []
        f = []
        rgb = []
        k = []
        off = 0
        for p, t, c, m in self.g[key]:
            v.append(p)
            f.append(t + off)
            rgb.append(c)
            k.extend([m] * len(t))
            off += len(p)
        return (
            np.vstack(v).astype("f"),
            np.vstack(f).astype("i"),
            np.vstack(rgb).astype("f"),
            np.array(k, "i"),
        )
