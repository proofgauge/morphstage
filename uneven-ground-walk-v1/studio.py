"""Neutral clay with simple contact props, built entirely in metres."""

import ctypes as ct
from math import sin, cos, pi
from pathlib import Path

import numpy as np
from PIL import Image
from rig import mix, V, X, UP, Z, rx, ry, rz, align

I, P = ct.c_int, ct.c_void_p
native = ct.CDLL(str(Path(__file__).with_name("libdraw.so").resolve()))
native.render.argtypes = [I, I, ct.c_float, P, P, I, P, P, I, P, P, I]
native.render.restype = None

CLAY = (214, 212, 207)
OAK = (180, 124, 74)
PAPER = (244, 211, 151)
IRON = (118, 126, 133)
BRASS = (219, 149, 60)


class Scene:
    def __init__(self):
        self.parts = []
        self.n = 0

    def add(self, v, f, col):
        self.parts.append((v, f + self.n, np.broadcast_to(col, v.shape)))
        self.n += len(v)

    def box(self, center, span, rot=np.eye(3), color=OAK):
        v = []
        for i in range(3):
            a = np.eye(3)[i]
            b, c = np.roll(a, 1), np.roll(a, 2)
            for d in [-1, 1]:
                v.extend(
                    [
                        a * d + b * k + c * j * d
                        for k, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))
                    ]
                )
        f = (np.arange(6)[:, None, None] * 4 + V([[0, 1, 2], [0, 2, 3]])).reshape(-1, 3)
        self.add(center + (V(v) * span * 0.5) @ rot.T, f, color)

    def revolve(self, center, axis, profile, color=OAK, n=32, stretch=(1.0, 1.0, 1.0)):
        theta = np.arange(n) * 2 * pi / n
        ring = np.column_stack([np.cos(theta), np.zeros(n), np.sin(theta)])
        v = np.concatenate([ring * r + UP * h for h, r in profile])
        i = np.arange(n * (len(profile) - 1))
        j = i + 1 - (i % n == n - 1) * n
        f = np.stack([i, i + n, j, j, i + n, j + n], axis=1).reshape(-1, 3)
        self.add(center + v * stretch @ align(UP, axis).T, f, color)

    def rod(self, a, b, r, color=OAK):
        h = np.linalg.norm(b - a)
        self.revolve(
            a,
            b - a,
            [(0.0, 0.0), (0.0, r), (0.001, r), (h - 0.001, r), (h, r), (h, 0.0)],
            color,
            20,
        )

    def draw(
        self,
        pivot,
        span,
        angle=0.58,
        pitch=0.148,
        size=(640, 640),
        ground=True,
        scale=1,
    ):
        width, height = size
        axes = (ry(angle) @ rx(-pitch)).T
        data = [
            np.ascontiguousarray(arr, dtype)
            for arr, dtype in zip(
                [axes, pivot, *[np.concatenate(t) for t in zip(*self.parts)]],
                ("f", "f", "f", "i", "f"),
            )
        ]
        a, b, v, f, c = [t.ctypes.data for t in data]
        image = np.empty((height * scale, width * scale, 3), np.uint8)
        native.render(
            width * scale,
            height * scale,
            height * scale / span,
            a,
            b,
            self.n,
            v,
            c,
            len(data[3]),
            f,
            image.ctypes.data,
            int(ground),
        )
        pic = Image.fromarray(image)
        if scale > 1:
            pic = pic.resize((width, height), Image.Resampling.BOX)
        return pic
