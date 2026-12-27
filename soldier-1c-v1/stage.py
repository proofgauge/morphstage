"""Procedural ridge, courtyard, wooden dice table, and cast layout."""

from functools import lru_cache
from pathlib import Path

import numpy as np
from numpy import pi, sin

from audit import Checks, scene
from forge import HIDE, Kit, V, X, rgb, rx, ry, rz, soft, vec
from parade import model, pose
from view import draw


def move(parts, scale=1.0, yaw=0, offset=(0.0, 0.0, 0.0)):
    rot = ry(np.deg2rad(yaw))
    for it in parts:
        it.p = it.p @ rot.T * scale + offset
    return parts


def place(i, action="watch", f=0, x=0, z=0, angle=0, test=False):
    w = model(i)
    m = pose(w, action, f)
    parts = move(scene(m), m.scale, angle, [x, 0, z])
    if test:
        hits = Checks().step(parts)
        print("still", i, action, f, hits, flush=True)
        if hits:
            raise ValueError(hits)
    return parts, m


@lru_cache(None)
def ridge(flat=False):
    g = Kit()
    g.k = "set"
    rng = np.random.default_rng(1447)
    x, z = np.meshgrid(np.linspace(-6, 6, 118), np.linspace(-5.9 if flat else -3.0, 6, 98))
    rough = rng.normal(0, 0.006, x.shape)
    h = soft(1.96, 4.0, abs(x)) * 0.12 + soft(0.62, 2.65, -z) * 0.092
    if flat:
        h *= 0.0
    floor = vec(x, (1.16 + sin(x * 3 + z * 0.81)) * h + rough - 0.011, z)
    colors = rgb("bb9972") * (
        1 + 0.19 * rng.standard_normal(x.shape)[:, :, None] + 0.083 * sin(x * 8 + z)[:, :, None]
    )
    g.sheet("Chalk and dust", floor, colors, 9, False, metres=(12, 9))
    for _ in range(252):
        x, z = rng.uniform(-4, 4), rng.uniform(-2.85, 3.7)
        h = (soft(1.96, 4.0, abs(x)) * 0.12 + soft(0.62, 2.65, -z) * 0.092) * (not flat)
        y = (1.16 + sin(x * 3 + z * 0.81)) * h - 0.007
        r = rng.uniform(0.009, 0.046) * (1 + 3 * h)
        g.bead(
            "Limestone",
            [x, y, z],
            r * V([1, 0.43, 0.76]),
            rng.choice(["9e8267", "af9074", "ddbd9c", "886d53"]),
            9,
            6,
            ry(x * 4),
        )
        if z < -0.66 and rng.random() < 0.53:
            for j in range(11):
                start = V([x, y, z]) + rng.uniform(-0.025, 0.025) * X
                end = start + V(
                    [rng.normal() * 0.042, rng.uniform(0.048, 0.16), rng.normal() * 0.045]
                )
                g.sheet(
                    "Dry grass",
                    np.stack(
                        [start + np.outer([-0.004, 0.004], X), end + np.outer([-0.0004, 0.0004], X)]
                    ),
                    rng.choice(["90804d", "907342", "786a36"]),
                    1,
                    False,
                )
    return g.merge()


@lru_cache(None)
def court():
    g = Kit()
    g.k = "set"
    rng = np.random.default_rng(77)
    # Low wall and recessed doorway, staggered courses of dressed stone.
    g.box("Mortar", [-0.9, 1.55, -2.33], [13, 3.4, 0.24], "584836", 10)
    for k in range(12):
        y = 0.139 + k * 0.28
        x = -7.28 + rng.uniform(-0.6, 0.28)
        while x < 6.5:
            width = rng.uniform(0.38, 0.91)
            center = x + width * 0.5
            d = rng.uniform(0.17, 0.28)
            g.box(
                "Masonry",
                [center, y, -2.16],
                [width - 0.006, 0.275, d],
                rng.choice(["ad906d", "997c61", "c5a786", "937355", "b39a80"]),
                10,
                rx(rng.normal() * 0.009),
            )
            x += width
    for x in [-3.3, 1.96]:
        for j in range(9):
            g.box("Jamb", [x, 0.19 + 0.38 * j, -1.78], [0.425, 0.376, 0.59], "a79071", 10)
    for x in np.arange(-6, 6, 0.63):
        for z in np.arange(-1.87, 8.4, 0.61):
            g.box(
                "Paving",
                [x, -0.055, z],
                [0.623, 0.108, 0.605],
                rng.choice(["957f66", "826f57", "a08b75"]),
                10,
            )
    return g.merge()


def dice_table(m):
    g = Kit()
    g.k = "set"
    # Bench with a wooden top and table in front of the knees.
    for s in (-1, 1):
        g.box("Seat support", [s * 0.192, 0.208, -0.336], [0.066, 0.416, 0.197], HIDE, 7)
        for d in (-1, 1):
            g.box(
                "Table leg", [s * 0.255, 0.234, 0.402 + d * 0.182], [0.055, 0.467, 0.055], HIDE, 7
            )
    g.box("Bench", [0, 0.418, -0.348], [0.52, 0.024, 0.193], "805332", 7)
    for j in range(3):
        g.box("Board", [0, 0.485, 0.228 + 0.177 * j], [0.666, 0.04, 0.174], "99673d", 7)
    for i in range(2):
        u = soft(0.248, 0.497 + i * 0.047, m.t)
        t = soft(0.54, 1.0, m.t)
        # Hand opens, two irregular ivory dice bounce and come to rest.
        orig = m.grips[0] + V([-0.038 + i * 0.034, -0.016, 0.056 - 0.014 * i])
        y = (1 - u) * orig[1] + u * 0.518 + 0.026 * sin(pi * u)
        y += 0.018 * abs(sin(4 * pi * t)) * (1 - t) ** 3
        point = V(
            [
                (1 - u) * orig[0] + u * (0.133 - 0.152 * i),
                y,
                (1 - u) * orig[2] + u * (0.496 - 0.062 * i) + 0.027 * t,
            ]
        )
        R = ry(7.22 * u + 0.77 * i + 0.63 * t) @ rx(2 * pi * u)
        g.box("Die", point, [0.026] * 3, "e0c491", 1, R)
        for j, n in enumerate([3 + i, 2 + i, 1 + i]):
            for k in range(n):
                s = V([(-0.007 if k % 2 else 0.007), 0.013, (0.007 if k // 2 else -0.007)])
                if n % 2 and k == n - 1:
                    s = V([0.0, 0.013, 0.0])
                v = R @ ([np.eye(3), rx(pi / 2), rz(-pi / 2)][j] @ s)
                g.bead("Pips", point + v, 0.0022, "392516", 0, 7)
    return move(g.merge(), m.scale)


def still(directory, kind, quality=1):
    day = kind == "ridge"
    people = (
        [
            (1, "watch", 0, -1.23, -0.4, 21),
            (2, "watch", 0, 0.01, 0.22, -14),
            (0, "march", 5, 1.37, -0.22, -27),
        ]
        if day
        else [
            (0, "torch", 41, -2.07, -0.9, 34),
            (4, "torch", 33, -1.02, -0.29, 28),
            (3, "torch", 46, 0.23, -0.039, 26),
            (1, "torch", 56, 1.35, 0.39, 27),
            (6, "torch", 49, 2.56, 0.76, 30),
        ]
    )
    items = []
    for args in people:
        items.extend(place(*args, test=True)[0])
    items += ridge() if day else court()
    q = quality + 1
    img = draw(
        items,
        -4 if day else 4,
        at=(0 if day else 0.32, 1.12, 0),
        span=2.81 if day else 3.85,
        width=960 * q,
        height=540 * q,
        tilt=0.108 if day else 0.137,
        quality=quality,
        mode=1 if day else 2,
    )
    img.save(directory / (kind + ".jpg"), quality=96, subsampling=0)


if __name__ == "__main__":
    import sys

    p = Path(sys.argv[1])
    p.mkdir(parents=True, exist_ok=True)
    for k in ["ridge", "night"]:
        still(p, k, int(sys.argv[2]))
