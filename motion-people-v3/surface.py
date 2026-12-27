"""Float32 input, double-precision surface intersection predicates."""

from pathlib import Path
import ctypes as ct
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


class Between(Contact):
    """All inter-actor triangle crossings, separately from self-contact."""

    def __init__(self, a, b):
        assert len(a.skin) == len(b.skin)
        super().__init__(np.r_[a.v - 4.0, b.v + 4.0], np.r_[a.skin, b.skin + len(a.v)])
        self.lib.between.argtypes = [P, P, P, I]
        self.cut = len(a.skin)

    def pair(self, a, b):
        v = np.ascontiguousarray(np.r_[a, b], np.float32)
        n = self.lib.between(
            self.tree, v.ctypes.data, self.hits.ctypes.data, len(self.hits)
        )
        if n > len(self.hits):
            raise RuntimeError("Excess crossings")
        return self.hits[:n].copy() - [0, self.cut]
