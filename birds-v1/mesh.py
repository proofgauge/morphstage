"""Parametric lofts and batches of asymmetric feather vanes."""

from functools import lru_cache
from math import pi

import numpy as np


def norm(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-10)


@lru_cache(None)
def faces(n, m, count, closed):
    grid = np.arange(n * m * count, dtype=np.int32).reshape(count, n, m)
    if closed:
        grid = np.concatenate((grid, grid[:, :, :1]), axis=2)
    a, b, c, d = grid[:, :-1, :-1], grid[:, 1:, :-1], grid[:, 1:, 1:], grid[:, :-1, 1:]
    return np.stack((a, b, c, a, c, d), axis=-1).reshape(-1, 3)


class Shape:
    def __init__(self, low=False):
        self.v = []
        self.f = []
        self.ranges = {}
        self.size = 0
        self.low = low

    def add(self, name, p, c, shine=0.0, closed=False, rest=None):
        if p.ndim == 3:
            p = p[None]
        count, n, m, _ = p.shape
        a = np.gradient(p, axis=1)
        b = (
            np.roll(p, -1, axis=2) - np.roll(p, 1, axis=2)
            if closed
            else np.gradient(p, axis=2)
        )
        normal = norm(np.cross(a, b))
        r = np.empty((*p.shape[:-1], 13), "f")
        r[:, :, :, :3] = p
        r[:, :, :, 3:6] = normal
        r[:, :, :, 6:9] = c
        r[:, :, :, 9] = shine
        r[:, :, :, 10:] = rest if rest is not None else p
        self.put(name, r.reshape(-1, 13), faces(n, m, count, closed))

    def put(self, name, v, f):
        self.ranges[name] = (self.size, len(v), sum(len(a) for a in self.f), len(f))
        self.f.append(f + self.size)
        self.v.append(v)
        self.size += len(v)

    def flush(self):
        return np.concatenate(self.v), np.concatenate(self.f), self.ranges

    def loft(self, name, profile, c, shine=-1, n=26, around=28):
        # x, z, half width, dorsal, ventral
        t = np.array(profile, float)
        x = np.linspace(t[0, 0], t[-1, 0], n)
        if self.low:
            z, w, up, down = [np.interp(x, t[:, 0], col)[:, None] for col in t[:, 1:].T]
        else:
            from scipy.interpolate import PchipInterpolator

            z, w, up, down = PchipInterpolator(t[:, 0], t[:, 1:])(x).T[:, :, None]
        theta = np.linspace(0, 2 * pi, around, endpoint=False)[None, :]
        y = np.cos(theta) * w
        h = z + np.sin(theta) * np.where(np.sin(theta) > 0, up, down)
        p = np.stack((np.broadcast_to(x[:, None], h.shape), y, h), axis=-1)
        self.add(name, p, c(p) if callable(c) else c, shine, True)

    def ell(self, name, center, radii, c, shine=-1, n=18, mat=None):
        u, v = np.meshgrid(
            np.linspace(-pi / 2 + 0.009, pi / 2 - 0.009, n),
            np.arange(n * 2) * pi / n,
            indexing="ij",
        )
        d = (
            np.stack((np.cos(u) * np.cos(v), np.cos(u) * np.sin(v), np.sin(u)), axis=-1)
            * radii
        )
        p = center + (d if mat is None else d @ mat.T)
        self.add(name, p, c(p) if callable(c) else c, shine, True)

    def tubes(self, name, paths, radii, c, shine=0.015, n=9):
        path = np.asarray(paths)
        d = norm(np.gradient(path, axis=1))
        a = norm(np.cross(d, [0, 1.0, 0]))
        b = np.cross(d, a)
        t = np.arange(n)[None, None, :, None] * 2 * pi / n
        p = (
            path[:, :, None, :]
            + (a[:, :, None] * np.cos(t) + b[:, :, None] * np.sin(t))
            * np.array(radii)[..., None, None]
        )
        self.add(name, p, c, shine, True)

    def feathers(
        self, name, base, tip, width, color, normal, *, cover=False, short=False
    ):
        base, tip = np.array(base, float), np.array(tip, float)
        length = norm(tip - base)
        across = norm(np.cross(length, normal))
        normal = norm(np.cross(across, length))
        count = len(base)
        m, n = (5, 3) if self.low else ((9, 7) if short else (16, 9))
        t, u = np.meshgrid(
            np.linspace(0.004, 0.998, m), np.linspace(-1, 1, n), indexing="ij"
        )
        t, u = t[None, :, :, None], u[None, :, :, None]
        profile = np.sin(pi * t) ** (0.31 if cover else 0.392) * (0.86 + 0.41 * t)
        w = np.broadcast_to(width, (count,))[:, None, None, None]
        a = base[:, None, None]
        p = a + (tip[:, None, None] - a) * t
        j = np.arange(count)[:, None, None, None]
        barbs = (0.013 + 0.026 * (u > 0)) * np.sin(j * 3.27 + 27 * t) * abs(u) ** 3
        transverse = w * profile * (u * (1 - 0.15 * u) + 0.094 * np.sin(pi * t) + barbs)
        arch = (
            w * (0.34 * (1 - u * u) - 0.14 * u) * profile
            - 0.009 * t**2
            + 0.004 * np.sin(pi * t)
        )
        p = p + transverse * across[:, None, None] + arch * normal[:, None, None]
        c = np.broadcast_to(color, (count, 3))[:, None, None]
        brightness = (
            0.78 + 0.20 * profile + 0.08 * (1 - abs(u)) + 0.055 * np.sin(j * 12.73)
        ) * (1 - 0.06 * abs(u))
        coords = np.broadcast_to(np.concatenate([t, u, t * 0], axis=-1), p.shape).copy()
        coords[:, :, :, 2] = np.arange(count)[:, None, None]
        self.add(name, p, c * brightness, -5, False, coords)
        if not self.low and not short:
            shaft = p[:, :, n // 2, :] + normal[:, None] * 0.00065
            self.tubes(
                name + "_rachis",
                shaft,
                np.broadcast_to(np.linspace(0.0026, 0.00025, m), (count, m)),
                np.array(c[0, 0, 0]) * 0.94 + 0.065,
                0.018,
                5,
            )
