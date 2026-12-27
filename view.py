"""Headless Embree 4 studio renderer. Coordinates in millimetres."""

import ctypes as C
from pathlib import Path

import numpy as np
from PIL import Image

from anatomy import normalize

P = C.c_void_p
I = C.c_int
lib = C.CDLL(str(Path(__file__).with_name("liblight.so").resolve()))
lib.render.argtypes = [P, I, P, I, P, I, I, I, P]
lib.normals.argtypes = [I, P, I, P, P]
lib.normals.restype = None


def normals(p, f):
    p = np.ascontiguousarray(p, "f")
    f = np.ascontiguousarray(f, "i")
    n = np.empty_like(p)
    lib.normals(len(p), p.ctypes.data, len(f), f.ctypes.data, n.ctypes.data)
    return n


class Scene:
    def __init__(self):
        self.parts = []
        self.faces = []
        self.count = 0

    def add(self, p, f, color, mat, tex=None, age=0, work=0, fold=0, n=None):
        if n is None:
            n = normals(p, f)
        a = np.empty((len(p), 16), "f")
        a[:, :3] = p
        a[:, 3:6] = n
        a[:, 6:9] = np.array(color) / 255
        a[:, 9:12] = p if tex is None else tex
        a[:, 12] = mat
        a[:, 13] = age
        a[:, 14] = work
        a[:, 15] = fold
        self.parts.append(a)
        self.faces.append(f + self.count)
        self.count += len(p)

    def draw(
        self,
        center,
        eye,
        up,
        span,
        size=(640, 480),
        taps=10,
        key=(-0.67, 0.85, -0.68),
        emitter=(0, 0, 1e6),
    ):
        w, h = size
        eye = normalize(eye)
        right = normalize(np.cross(up, eye))
        up = np.cross(eye, right)
        cam = np.ascontiguousarray(
            [center, right * span / h, up * span / h, eye, normalize(key), emitter], "f"
        )
        p = np.ascontiguousarray(np.concatenate(self.parts), "f")
        f = np.ascontiguousarray(np.concatenate(self.faces), "i")
        assert (
            p.shape[1] == 16 and f.shape[1] == 3 and f.min() >= 0 and f.max() < len(p)
        )
        assert np.isfinite(p).all()
        image = np.empty((h, w, 3), "uint8")
        if lib.render(
            p.ctypes.data,
            len(p),
            f.ctypes.data,
            len(f),
            cam.ctypes.data,
            w,
            h,
            taps,
            image.ctypes.data,
        ):
            raise RuntimeError("Embree could not render the frame")
        return Image.fromarray(image)
