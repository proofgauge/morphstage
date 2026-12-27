"""Tileable surfaces. All heights are in millimetres."""

from pathlib import Path
from PIL import Image
import numpy as np
from scipy.ndimage import map_coordinates
from math import cos, sin

ROOT = Path(__file__).resolve().parents[1]


def make(kind, side, span):
    r = np.random.default_rng(3397 + kind)
    v, u = np.mgrid[:side, :side].astype("f") / side

    def n(nx, ny=None, warp=0):
        ny = ny or nx
        nn = r.standard_normal((ny, nx), dtype=np.float32)
        if nx == ny == side:
            return nn
        return map_coordinates(
            nn, [(v + warp) * ny, (u + warp * 0.4) * nx], order=1, mode="grid-wrap"
        )

    def clamp(x):
        return x.clip(0, 1)

    def save(key, data):
        im = Image.fromarray(np.uint8(data.clip(0, 255)))
        im.save(ROOT / "textures" / f"{name}_{key}.jpg", quality=94, subsampling=0)

    name = ["cut", "plank", "tarred", "flax"][kind]
    if kind in (1, 2):
        warp = 0.005 * n(3, 7) + 0.0018 * n(5, 15) + 0.0007 * n(18, 52)
        s = v + warp
        eyes = np.zeros_like(s)
        for x, y, rx, ry in (
            (0.15, 0.22, 0.082, 0.027),
            (0.642, 0.754, 0.12, 0.048),
            (0.83, 0.41, 0.052, 0.015),
        ):
            a = (u - x) / rx
            b = (s - y) / ry
            d = np.sqrt(a * a + b * b)
            s -= 0.55 * ry * b * np.exp(-0.63 * d * d)
            eyes += np.exp(-d * d * 1.45) * (0.71 + 0.27 * np.cos(d * 21))
        wood = n(4, 83, s - v) + 0.61 * n(11, 177, s - v) + 0.46 * n(27, 335, s - v)
        grain = 0.4 * np.sin(2 * np.pi * (s * 74 + 0.59 * n(3, 9))) + 0.12 * np.sin(
            2 * np.pi * 336 * s
        )
        cut = clamp((n(5, 264, s - v) - 1.42) * 1.46)
        fleck = n(side)
        salt = n(6, 16) + 0.43 * n(41, 74)
        h = 0.21 * wood + 0.18 * grain + 0.084 * fleck - 0.81 * cut - 0.67 * eyes
        tone = (
            0.931
            + 0.072 * wood
            + 0.079 * grain
            + 0.024 * fleck
            - 0.23 * cut
            - 0.38 * eyes
            + 0.04 * salt
        )
        if kind == 2:
            tone *= 0.84 + 0.09 * n(6, 11)
        rgb = tone[..., None] * [228, 213, 196] + clamp(0.43 * salt)[..., None] * [
            -12,
            2,
            17,
        ]
    elif kind == 3:
        # Alternating over-under weave and individual differences in yarn thickness.
        a = (u + n(4, 12) * 0.0011 + n(170, 12) * 0.0006) * 73 * 2 * np.pi
        b = (v + n(9, 6) * 0.001 + n(8, 150) * 0.0008) * 82 * 2 * np.pi
        over = np.sin(0.5 * a) * np.sin(0.5 * b) > 0
        weave = np.where(over, np.cos(a), np.cos(b))
        h = -0.11 * weave + 0.025 * n(side)
        tone = (
            1
            - 0.078 * weave
            + 0.022 * n(side)
            + 0.028 * n(4)
            + 0.03 * n(156, 3)
            + 0.02 * n(3, 156)
        )
        rgb = tone[..., None] * [230, 218, 191]
    else:
        rough = kind == 1
        warp = (
            0.012 * n(5)
            + 0.005 * n(10)
            + 0.002 * n(32)
            + 0.001 * n(75)
            + 0.0009 * n(256)
            + 0.00028 * n(side)
        )
        layer = n(5, 24, warp) + 0.67 * n(10, 50, warp) + 0.36 * n(18, 102, warp)
        cloud = (
            n(5)
            + 0.7 * n(13)
            + 0.6 * n(29)
            + 0.53 * n(71)
            + 0.42 * n(184)
            + 0.31 * n(471)
            + 0.24 * n(side)
        )
        speck = n(218) + 0.7 * n(431) + 0.65 * n(side)
        stain = clamp(
            0.60 * cloud + 0.51 * n(6, 3) + 0.18 * layer + 0.42 * n(65, 7) - 0.46
        )
        pores = clamp((speck + 0.37 * cloud - 1.80) * 1.4)
        flint = clamp((n(66, 116, warp) + 0.56 * speck + 0.58 * cloud - 1.65) * 1.6)
        dust = n(side)
        h = (
            cloud * 0.86
            + 0.4 * layer
            + 0.13 * speck
            + 0.085 * dust
            - 1.35 * pores
            - 0.57 * stain
        )
        tone = (
            1
            + 0.045 * cloud
            + 0.043 * layer
            + 0.029 * speck
            + 0.025 * dust
            - 0.23 * pores
            - 0.092 * stain
        )
        rgb = (
            tone[..., None] * [202, 184, 155]
            - stain[..., None] * [8, 20, 29]
            + flint[..., None] * [19, 22, 25]
        )
        if kind == 2:
            rgb = (
                tone[..., None] * [159, 124, 87]
                - stain[..., None] * [16, 13, 10]
                + flint[..., None] * [38, 42, 41]
            )
            h += flint * 1.8

        # Broken, branching bedding joints. Generate on a torus.
        def mark(x, y, angle, length, width, depth, tool=False):
            d = length + width * 2
            i, j = np.mgrid[int(y - d) : int(y + d + 2), int(x - d) : int(x + d + 2)]
            a = (j - x) * cos(angle) + (i - y) * sin(angle)
            b = (i - y) * cos(angle) - (j - x) * sin(angle)
            t, s = i % side, j % side
            w = width * (0.90 + 0.17 * speck[t, s])
            e = np.maximum(
                abs(a) / length, abs(b + 0.26 * speck[t, s]) / np.maximum(0.55, w)
            )
            if tool:
                q = clamp((1.0 - e) * 3.0) * (0.59 + 0.45 * a / length)
                burr = clamp((1.24 - e) * 4) * clamp((e - 0.8) * 4)
            else:
                q = clamp((1 - e) * 1.7)
                burr = q * 0.0
            h[t, s] += depth * (0.26 * burr - q)
            rgb[t, s] *= (1.0 + 0.062 * burr - (0.148 if tool else 0.61) * q)[..., None]

        if kind != 2:
            if not rough:
                # Courses of overlapping narrow strokes with variable rake and force.
                for _ in range(84):
                    x, y = r.uniform(0, side, 2)
                    ang = r.choice([1.13, 1.96, 2.36]) + r.uniform(-0.35, 0.35)
                    rows = int(r.integers(2, 6))
                    for m in range(rows):
                        for k in range(int(r.integers(6, 21))):
                            if r.random() < 0.16:
                                continue
                            a = m * 32 + r.normal(0, 6)
                            b = k * 10 + r.normal(0, 1.4) + 2 * m
                            mark(
                                x + a * cos(ang) - b * sin(ang),
                                y + a * sin(ang) + b * cos(ang),
                                ang + r.normal(0, 0.094),
                                r.uniform(9, 23),
                                r.uniform(1.9, 4.3),
                                r.uniform(0.55, 2.5),
                                True,
                            )
            else:
                h += layer * 1.1 - 3 * clamp(flint * 0.8 + pores * 0.26)
                rgb += layer[..., None] * [6.0, 7.0, 7.0]

            def vein(x, y, a, size, w):
                base = a
                for k in range(size):
                    a = 0.68 * a + 0.32 * base + r.normal(0, 0.39)
                    l = r.uniform(4, 18)
                    mark(
                        x + l * 0.5 * cos(a),
                        y + l * 0.5 * sin(a),
                        a,
                        l * 0.53,
                        w * (1 - 0.8 * k / size),
                        2.4,
                    )
                    if w > 2 and r.random() < 0.065:
                        vein(
                            x,
                            y,
                            a + r.choice([-1.0, 1.0]),
                            int(r.integers(7, 22)),
                            w * 0.51,
                        )
                    x += l * cos(a)
                    y += l * sin(a)

            for _ in range(24 if rough else 13):
                vein(
                    *r.uniform(0, side, 2),
                    r.choice([0.0, 1.4, 3.1, 4.4]) + r.normal(0, 0.4),
                    int(r.integers(14, 80)),
                    r.uniform(1.0, 3.4),
                )
        else:
            for _ in range(4100):
                x, y = r.uniform(0, side, 2)
                d = r.uniform(1, 9)
                i, j = np.mgrid[
                    int(y - d - 1) : int(y + d + 3), int(x - d - 1) : int(x + d + 3)
                ]
                t, s = i % side, j % side
                q = clamp(
                    (
                        d
                        - np.hypot((i - y) * r.uniform(0.94, 1.9), j - x)
                        - speck[t, s] * 0.46
                    )
                    * 1.4
                )
                h[t, s] += q * d * 0.5
                rgb[t, s] += q[..., None] * r.uniform(-39, 61)
    if kind == 0:
        rgb = rgb * 0.63 + np.array([218.0, 208.0, 189.0]) * 0.37
        h *= 0.42
    a, b = [
        (np.roll(h, 1, axis) - np.roll(h, -1, axis)) * (0.5 * side / span)
        for axis in (1, 0)
    ]
    normal = np.stack((a, b, np.ones_like(a)), axis=-1)
    save("base", rgb)
    save(
        "normal",
        127.5 + 127.5 * normal / np.linalg.norm(normal, axis=-1, keepdims=True),
    )
    print(name, flush=True)


if __name__ == "__main__":
    make(2, 512, 1600)
    make(3, 512, 570)
