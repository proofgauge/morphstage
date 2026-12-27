"""Presenter, perch and cameras used only in the examples. Z up."""

from functools import lru_cache
from math import cos, pi, sin

import numpy as np

from birds import bird
from flight import BIRDS, rot
from mesh import Shape
from render import draw


def combine(items):
    v, f = [], []
    start = 0
    for a, b in items:
        v.append(a)
        f.append(start + b)
        start += len(a)
    return np.concatenate(v), np.concatenate(f)


@lru_cache(None)
def viewer():
    """1.70 m clothed back view created from lofts, no external character meshes."""
    g = Shape()
    rng = np.random.default_rng(654)
    skin = (0.194, 0.094, 0.056)
    g.ell("head", [0.0, 0.0, 1.581], [0.083, 0.098, 0.111], skin, -1, 20)
    for j in (-1, 1):
        g.ell(
            "ear" + str(j), [0.082 * j, 0.005, 1.58], [0.012, 0.021, 0.03], skin, -1, 11
        )
    g.ell(
        "hair",
        [0.0, -0.018, 1.598],
        [0.09, 0.108, 0.099],
        (0.038, 0.019, 0.011),
        -2,
        34,
    )
    g.ell("nose", [0, 0.097, 1.584], [0.019, 0.023, 0.031], skin, -1, 9)
    g.tubes(
        "neck",
        [[[0, 0, 1.316], [0, -0.014, 1.46], [0, 0, 1.572]]],
        [[0.089, 0.069, 0.067]],
        skin,
        -1,
        28,
    )
    for k in range(75):
        angle = rng.uniform(-2.25, 2.25)
        scale = rng.uniform(0.009, 0.021)
        start = rng.uniform(1.586, 1.681)
        end = rng.uniform(1.425, 1.52)
        path = []
        for z in np.linspace(start, end, 12):
            r = 0.091 * np.sqrt(1 - (max(0, z - 1.6) / 0.11) ** 2) + rng.uniform(
                -0.003, 0.003
            )
            t = angle + 0.084 * cos(84 * z + angle)
            path.append([r * sin(t), -r * 1.11 * cos(t) - 0.01, z])
        g.tubes(
            f"lock{k}",
            [path],
            [np.linspace(scale, scale * 0.25, 12)],
            np.array([0.046, 0.023, 0.012]) * rng.uniform(0.39, 1.2),
            -2,
            8,
        )

    def garment(name, levels, color, offset):
        levels = np.asarray(levels)
        z, a = np.meshgrid(
            np.linspace(levels[0, 0], levels[-1, 0], 35),
            np.arange(96) * 2 * pi / 96,
            indexing="ij",
        )
        w, d = (np.interp(z, levels[:, 0], levels[:, i]) for i in (1, 2))
        u = a + 0.26 * z + 0.05 * np.cos(a * 3 + z * 6)
        fold = (
            0.048 * np.sin(u * 11.3) + 0.065 * np.sin(u * 14) + 0.016 * np.sin(u * 25)
        )
        rr = 1 + fold
        p = np.stack((w * np.cos(a) * rr, d * np.sin(a) * rr + offset, z), axis=2)
        g.add(name, p, (1 + fold * 2)[:, :, None] * color, -1, True)

    garment(
        "robe",
        [
            [0.03, 0.242, 0.192],
            [0.9, 0.179, 0.131],
            [1.28, 0.218, 0.135],
            [1.39, 0.229, 0.094],
            [1.432, 0.099, 0.088],
            [1.444, 0.063, 0.061],
        ],
        [0.23, 0.139, 0.08],
        0,
    )
    garment(
        "shawl",
        [
            [0.754, 0.227, 0.18],
            [1.19, 0.263, 0.164],
            [1.35, 0.269, 0.149],
            [1.42, 0.174, 0.119],
            [1.477, 0.105, 0.094],
            [1.482, 0.066, 0.069],
        ],
        [0.14, 0.181, 0.172],
        -0.024,
    )
    for j in [-1, 1]:
        g.ell(
            "foot" + str(j),
            [0.101 * j, 0.039, 0.041],
            [0.057, 0.134, 0.041],
            (0.087, 0.034, 0.015),
            -1,
            15,
        )
    v, f, _ = g.flush()
    v[:, 2] *= 1.70 / v[:, 2].max()
    return v, f


@lru_cache(None)
def post():
    g = Shape()
    a = np.arange(60)[None, :] * pi / 30
    z = np.linspace(-0.95, 0, 28)[:, None]
    rough = (
        0.031 * np.sin(13 * a)
        + 0.017 * np.sin(28 * a + z * 1.3)
        + 0.016 * np.sin(17 * a)
    )
    d = 0.0385 * (1 + rough)
    p = np.stack((d * np.cos(a), d * np.sin(a), np.broadcast_to(z, d.shape)), -1)
    g.add("bark", p, (1 + rough * 6)[:, :, None] * [0.128, 0.076, 0.04], -1, True)
    r = np.linspace(0.00001, 1, 24)[:, None]
    p = np.stack(
        (r * d[-1] * np.cos(a), r * d[-1] * np.sin(a), np.zeros((len(r), a.size))), -1
    )
    g.add(
        "cut",
        p,
        (1 + 0.069 * np.sin(r * 46 + a * 0.1))[:, :, None] * [0.316, 0.184, 0.108],
        -1,
        True,
    )
    return g.flush()[:2]


def track(points, random, t):
    x, y, z = (points - 0.5).T
    _q, _r, s, ell, _drift, _tone = random.T
    phase = t * (1.13 + ell * 0.87) + 2 * pi * s
    return np.stack(
        [
            x * 9.6 + 0.62 * np.sin(phase),
            y * 7.8 + 0.41 * np.sin(phase - 0.51),
            z * 2.3 + np.cos(phase + 0.3) * 0.418 + 0.42 * np.sin(x * 6 + 1.75 * t),
        ],
        axis=-1,
    )


@lru_cache(16)
def plans(seed, count):
    """Separate candidate trajectories in 3D. The same state can be sought in any order."""
    rng = np.random.default_rng(seed)
    times = np.linspace(0, 6, 73)[:, None]
    probe = rng.random((max(512, count * 12), 9))
    paths = track(probe[:, :3], probe[:, 3:], times)
    chosen = []
    for i in range(len(probe)):
        if chosen:
            d = paths[:, chosen, :] - paths[:, i : i + 1, :]
            if np.min(np.sum(d * d, axis=2)) < 0.66**2:
                continue
        chosen.append(i)
        if len(chosen) == count:
            break
    if len(chosen) < count:
        raise ValueError("formation too crowded")
    return probe[chosen, :3], probe[chosen, 3:]


def flock(kind="swallow", seconds=0.0, count=50, seed=863, distant=False):
    """Steady time-continuous formation. Horizontal track in metres at 8 m/s."""
    species = BIRDS[kind]
    spacing = species.span * 1.97
    t = seconds
    seeds, rand = plans(seed, count)
    path = track(seeds, rand, t)
    poses = []
    items = []
    rolls = []
    for j, random in enumerate(rand):
        q, r, s, ell, drift, tone = random
        x, _y, _z = seeds[j] - 0.5
        noise = t * (1.13 + ell * 0.87) + 2 * pi * s
        scale = 0.896 + 0.184 * tone
        pos = np.array([t * 8, 0.0, 5.0]) + spacing * path[j]
        yaw = 0.17 * sin(noise) + 0.13 * cos(t * 1.3 + 2.3 * x)
        bank = 0.39 * sin(noise * 1.17 + 0.4) + 0.16 * cos(t * 2.38 + 4.0 * drift)
        R = rot(2, yaw) @ rot(0, bank) @ rot(1, -0.18 * cos(noise * 0.9))
        rate = 0.90 + 0.185 * r
        if distant:
            beat = sin(2 * pi * (t * species.hz * rate + q))
            v = np.zeros((5, 13), "f")
            v[:, :3] = (
                np.array(
                    [
                        [0.15, 0, 0],
                        [-0.21, 0, 0],
                        [-0.1, 0.46, 0.23 * beat],
                        [-0.1, -0.46, 0.23 * beat],
                        [-0.29, 0, 0],
                    ]
                )
                * species.span
            )
            v[:, 5] = 1
            v[:, 6:9] = 0.044
            f = np.array([[0, 1, 2], [1, 0, 3], [2, 3, 4]], "i")
        else:
            v, f, _, state = bird(kind, t, "cruise", low=True, phase=q, rate=rate)
            v[:, 6:9] *= 0.85 + tone * 0.29
            rolls.append(state["bones"] @ R.T * scale + pos)
        v[:, :3] = v[:, :3] @ R.T * scale + pos
        v[:, 3:6] = v[:, 3:6] @ R.T
        poses.append(np.r_[pos, q, rate, bank])
        items.append((v, f))
    v, f = combine(items)
    return v, f, np.array(poses), np.array(rolls)


SCENES = ["below", "side", "circle", "perch", "swallow", "sparrow"]


def scene(label, t):
    if label in ("below", "side"):
        v, f, _, s = bird("dove", t, "hover")
        person, index = viewer()
        person = person.copy()
        person[:, 1] += 0.082
        if label == "below":
            camera = ([0.016, 0.0, 1.901], [0.906, -0.687, -1.31], 1.38)
        else:
            camera = ([0.014, 0, 1.925], [0.273, -1.832, -0.513], 1.785)
        return *combine([(v, f), (person, index)]), *camera
    if label == "circle":
        v, f, _, s = bird("dove", t, "spiral")
        direction = 4.68 / 3.35 * t
        offset = np.array([2.35, -1.38, -0.922]) @ rot(2, direction * 0.17).T
        return v, f, s["root"], offset, 1.46
    if label == "perch":
        u = t * 1.28 + 0.7
        v, f, _, s = bird(
            "dove",
            min(u, 6.4 - u) if u <= 3.2 else u - 2.4,
            "land" if u <= 3.2 else "launch",
        )
        center = s["root"].copy()
        center[2] += 0.007
        return *combine([(v, f), post()]), center, [0.61, -1.43, 0.072], 1.28
    if label in ("swallow", "sparrow", "distant"):
        kind = "swallow" if label == "distant" else label
        v, f, _, _ = flock(kind, t, distant=label == "distant")
        size = BIRDS[kind].span * 2
        return (
            v,
            f,
            [8 * t, 0, 5],
            [size * 2, -size * 15, -size * 5.2],
            size * (34 if label == "distant" else 15.3),
        )
    raise KeyError(label)


def frame(label, t, **opts):
    return draw(*scene(label, t), **opts)
