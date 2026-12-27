"""Small mesh builder. UV distances are metres, not normalized coordinates."""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from actors import rx, ry, rz, soft, unit
from numpy import array as V
from numpy import cos, pi, sin

from cut import vec

__all__ = [
    "BONE",
    "BRASS",
    "DARK",
    "DYES",
    "HIDE",
    "IRON",
    "SKIN",
    "WOOL",
    "Kit",
    "Piece",
    "X",
    "Y",
    "Z",
    "circle",
    "grid",
    "norm",
    "rgb",
    "rx",
    "ry",
    "rz",
    "soft",
    "tri",
    "vec",
]
X, Y, Z = np.eye(3)
DYES = [
    "aa653e",
    "9b8663",
    "874737",
    "e1cfac",
    "9b754f",
    "a4563e",
    "8a6040",
    "b08f62",
    "89674d",
    "97613b",
    "bf8a58",
    "8b795d",
    "bb714a",
]
WOOL = [
    "664436",
    "4d5352",
    "803e31",
    "836944",
    "80654b",
    "705340",
    "614435",
    "655148",
    "585340",
    "80563d",
    "604840",
    "563c35",
    "7a5649",
]
SKIN = [
    "ad7958",
    "a9744b",
    "a96e4b",
    "935b3d",
    "c69168",
    "975c42",
    "bf865a",
    "996046",
    "ba7757",
    "90573f",
    "a26c58",
    "b27652",
    "b67b58",
]
IRON = "77736a"
BRASS = "b28a51"
DARK = "33241a"
HIDE = "623b27"
BONE = "cdb085"


@lru_cache(None)
def rgb(s):
    return (np.frombuffer(bytes.fromhex(s), dtype="u1").astype("f") / 255) ** 2.2


@dataclass
class Piece:
    name: str
    group: str
    mat: int
    p: np.ndarray
    f: np.ndarray
    c: np.ndarray
    uv: np.ndarray


def norm(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1.0e-10)


@lru_cache(None)
def grid(h, w, loop=True):
    a = np.arange(h * w, dtype=np.int32).reshape(h, w)
    if loop:
        a = np.c_[a, a[:, 0]]
    return np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]], -1).reshape(-1, 4)


def tri(x):
    return x[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3, *x.shape[2:])


@lru_cache(None)
def circle(n):
    return np.arange(n) * 2 * pi / n


class Kit:
    def __init__(self):
        self.items = []
        self.origin = V([0.0, 0.0, 0.0])
        self.rot = np.eye(3)
        self.k = "armor"

    def frame(self, p=None, r=None, kind="armor"):
        self.k = kind
        self.origin = V(p) if p is not None else V([0.0, 0.0, 0.0])
        self.rot = np.eye(3) if r is None else r

    def add(self, name, p, f, col, mat=0, uv=None):
        p = np.asarray(p).reshape(-1, 3) @ self.rot.T + self.origin
        f = np.asarray(f, dtype="i")
        if f.shape[1] == 4:
            f = tri(f)
            if uv is not None:
                uv = tri(uv)
        c = np.broadcast_to(rgb(col) if isinstance(col, str) else col, p.shape)
        if uv is None:
            uv = (p[:, [0, 1]] + p[:, 2:] * [0.37, 0.82])[f]
        it = Piece(name, self.k, mat, p, f, c, np.asarray(uv, dtype="f"))
        self.items.append(it)
        return it

    def sheet(self, name, p, col, mat=0, loop=True, metres=None):
        h, w, _ = p.shape
        q = grid(h, w, loop)
        corners = q
        if loop:
            corners = grid(h, w + 1, False)
        if metres is None:
            a = np.concatenate([p, p[:, :1]], 1) if loop else p
            metres = (
                np.linalg.norm(np.diff(a, axis=1), axis=2).sum(1).mean(),
                np.linalg.norm(np.diff(p, axis=0), axis=2).sum(0).mean(),
            )
        u, v = np.meshgrid(np.linspace(0, metres[0], w + int(loop)), np.linspace(0, metres[1], h))
        uv = np.stack([u, v], -1).reshape(-1, 2)[corners]
        if isinstance(col, np.ndarray):
            col = np.broadcast_to(col, p.shape).reshape(-1, 3)
        return self.add(name, p, q, col, mat, uv)

    def tube(self, name, path, r, col, mat=0, n=10, guide=None, caps=True):
        path = np.asarray(path)
        axis = norm(np.diff(path, axis=0))
        d = norm(np.vstack([axis[0], axis[:-1] + axis[1:], axis[-1]]))
        if guide is None:
            guide = np.eye(3)[abs(d).max(0).argmin()]
        a = norm(np.cross(d, guide))
        b = np.cross(d, a)
        u = circle(n)
        off = cos(u)[:, None] * a[:, None] + sin(u)[:, None] * b[:, None]
        p = path[:, None] + off * np.broadcast_to(r, (len(path),))[:, None, None]
        if caps:
            p = np.concatenate([path[0] + off[:1] * 0.00009, p, path[-1] + off[-1:] * 0.00009])
        return self.sheet(name, p, col, mat)

    def bead(self, name, p, r, col, mat=0, n=12, axes=None):
        a = circle(n)
        t = np.linspace(-1.554, 1.554, max(6, n // 2))[:, None]
        vs = vec(cos(t) * sin(a), sin(t), cos(t) * cos(a)) * r
        if axes is not None:
            vs = vs @ axes.T
        return self.sheet(name, p + vs, col, mat)

    def box(self, name, p, size, col, mat=0, axes=None):
        # Bevel all twelve arrises. Keep the full face flat.
        a, b, d = V(size) * 0.5
        s = min(0.003, 0.23 * min(a, b, d))
        pts = V(
            [
                [a - s, d],
                [-a + s, d],
                [-a, d - s],
                [-a, -d + s],
                [-a + s, -d],
                [a - s, -d],
                [a, -d + s],
                [a, d - s],
            ]
        )
        rings = []
        for yy, k in [
            (-b, 0.0001),
            (-b, 1 - s / b * 0.4),
            (-b + s, 1),
            (b - s, 1),
            (b, 1 - s / b * 0.4),
            (b, 0.0001),
        ]:
            rings.append(vec(pts[:, 0] * k, yy, pts[:, 1] * k))
        vs = np.stack(rings)
        if axes is not None:
            vs = vs @ axes.T
        self.sheet(name, p + vs, col, mat)

    def ellipse(self, name, center, u, v, r, col, mat=0, n=32):
        t = np.linspace(0, 2 * pi, n + 1)
        p = center + cos(t)[:, None] * u + sin(t)[:, None] * v
        self.tube(name, p, r, col, mat, 8, unit(np.cross(u, v)), False)

    def merge(self):
        # Batch repeated fittings without changing their triangle positions.
        groups = {}
        for it in self.items:
            groups.setdefault((it.name, it.group, it.mat), []).append(it)
        out = []
        for k, ls in groups.items():
            if len(ls) == 1:
                out.append(ls[0])
                continue
            offsets = np.cumsum([0] + [len(item.p) for item in ls])
            f = np.concatenate([it.f + offsets[j] for j, it in enumerate(ls)])
            pts, c, uv = [
                np.concatenate([getattr(it, key) for it in ls]) for key in ["p", "c", "uv"]
            ]
            out.append(Piece(*k, pts, f, c, uv))
        return out
