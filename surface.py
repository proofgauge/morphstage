"""Float32 input, double-precision surface intersection predicates."""

import ctypes as ct
from pathlib import Path

import numpy as np

P = ct.c_void_p
I = ct.c_int


class Contact:
    def __init__(self, rest, faces):
        self.lib = lib = ct.CDLL(
            str(Path(__file__).with_name("libsurface.so").resolve())
        )
        lib.make_tree.argtypes = [I, I, P, P]
        lib.make_tree.restype = P
        lib.check.argtypes = [P, P, P, I]
        lib.against.argtypes = [P, P, I, P, I, P, P, I]
        lib.release.argtypes = [P]
        lib.release.restype = None
        self.faces = f = np.ascontiguousarray(faces, np.int32)
        self.shape = rest.shape
        v = np.ascontiguousarray(rest, np.float32)
        if (
            v.ndim != 2
            or v.shape[1] != 3
            or f.ndim != 2
            or f.shape[1] != 3
            or f.min() < 0
            or f.max() >= len(v)
        ):
            raise ValueError("Invalid topology")
        self.tree = lib.make_tree(len(v), len(f), f.ctypes.data, v.ctypes.data)
        self.hits = np.empty((4096, 2), np.int32)

    def __del__(self):
        if hasattr(self, "tree"):
            self.lib.release(self.tree)

    def __call__(self, points):
        v = np.ascontiguousarray(points, np.float32)
        if self.shape != v.shape or not np.isfinite(v).all():
            raise ValueError("Invalid frame")
        n = self.lib.check(
            self.tree, v.ctypes.data, self.hits.ctypes.data, len(self.hits)
        )
        if n > len(self.hits):
            raise RuntimeError(f"{n} intersections exceed buffer")
        return self.hits[:n].copy()

    def against(self, points, other, faces):
        p = np.ascontiguousarray(points, np.float32)
        q = np.ascontiguousarray(other, np.float32)
        f = np.ascontiguousarray(faces, np.int32)
        if (
            p.shape != self.shape
            or q.ndim != 2
            or q.shape[1] != 3
            or f.ndim != 2
            or f.shape[1] != 3
            or f.min() < 0
            or f.max() >= len(q)
            or not np.isfinite(p).all()
            or not np.isfinite(q).all()
        ):
            raise ValueError("Invalid contact geometry")
        n = self.lib.against(
            self.tree,
            p.ctypes.data,
            len(q),
            q.ctypes.data,
            len(f),
            f.ctypes.data,
            self.hits.ctypes.data,
            len(self.hits),
        )
        if n > len(self.hits):
            raise RuntimeError(f"{n} intersections exceed buffer")
        return self.hits[:n].copy()

    def gap(self, point, p, f):
        q = np.ascontiguousarray(point, np.float64)
        p = np.ascontiguousarray(p, np.float32)
        f = np.ascontiguousarray(f, np.int32)
        if (
            q.shape != (3,)
            or p.ndim != 2
            or p.shape[1] != 3
            or f.ndim != 2
            or f.shape[1] != 3
            or f.min() < 0
            or f.max() >= len(p)
            or not np.isfinite(q).all()
        ):
            raise ValueError("Invalid witness")
        self.lib.distance_to_mesh.argtypes = [P, I, P, P]
        self.lib.distance_to_mesh.restype = ct.c_double
        return self.lib.distance_to_mesh(
            q.ctypes.data, len(f), p.ctypes.data, f.ctypes.data
        )
