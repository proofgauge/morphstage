"""Triangular skin patches, curved tufts and swept bones. +X forward, +Z up."""

from functools import lru_cache
from math import cos, sin, pi
import numpy as np
from scipy.interpolate import PchipInterpolator

V = np.asarray
I = np.eye(3)


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-10)


def rz(a):
    return V([[cos(a), -sin(a), 0], [sin(a), cos(a), 0], [0, 0, 1]])


def ry(a):
    return V([[cos(a), 0, sin(a)], [0, 1, 0], [-sin(a), 0, cos(a)]])


def rx(a):
    return V([[1, 0, 0], [0, cos(a), -sin(a)], [0, sin(a), cos(a)]])


def frame(d):
    z = unit(V(d))
    u = unit(np.cross([0, 0, 1] if abs(z[2]) < 0.92 else [1, 0, 0], z))
    return V([u, np.cross(z, u), z]).T


@lru_cache(None)
def grid(rows, cols):
    a = np.arange(cols * (rows - 1)).reshape(-1, cols)[:, :-1].ravel()
    return np.int32(
        np.stack([a, a + 1, a + cols + 1, a, a + cols + 1, a + cols], 1).reshape(-1, 3)
    )


def join(items):
    points, faces = zip(*items)
    offsets = np.cumsum([0] + [len(p) for p in points])
    return np.ascontiguousarray(np.vstack(points), np.float32), np.ascontiguousarray(
        np.vstack([a + b for a, b in zip(faces, offsets)]), np.int32
    )


def transform(chunk, point, m=I):
    a, f = chunk
    out = a.copy()
    m = np.float32(m)
    out[:, :3] = a[:, :3] @ m.T + np.float32(point)
    out[:, 3:6] = a[:, 3:6] @ m.T
    return out, f


class Skin:
    def __init__(self, seed=5, lod=1):
        self.parts = []
        self.lod = lod
        self.rng = np.random.default_rng(seed)
        self.r = self.rng.uniform

    def mesh(self, p, n, c, f, shine=0.01):
        p = np.float32(p).reshape(-1, 3)
        n = unit(V(n).reshape(-1, 3))
        color = (
            np.broadcast_to(c, p.shape)
            if V(c).ndim <= 1
            else np.broadcast_to(V(c).reshape(-1, 3), p.shape)
        )
        self.parts.append(
            (np.float32(np.c_[p, n, color, np.full(len(p), shine), p]), f)
        )

    def patch(self, p, c, shine=0.01, n=None):
        if n is None:
            n = unit(np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0)))
        self.mesh(p, n, c, grid(*p.shape[:2]), shine)
        return p, n

    def oval(self, center, radii, col, rot=I, k=20, shine=0.011):
        k = max(8, int(k * self.lod))
        t, z = np.meshgrid(
            np.linspace(0, 2 * pi, k + 1), np.linspace(-pi / 2, pi / 2, 1 + k // 2)
        )
        u = np.stack([np.cos(t) * np.cos(z), np.sin(t) * np.cos(z), np.sin(z)], 2)
        p = (u * radii) @ rot.T + center
        n = unit((u / radii) @ rot.T)
        if callable(col):
            col = col(u)
        self.patch(p, np.broadcast_to(col, p.shape), shine, n)

    def path(self, pts, radius, col, k=8, shine=0.012):
        a = V(pts)
        if np.isscalar(radius):
            radius = np.full(len(a), radius)
        t = unit(np.gradient(a, axis=0))
        v = frame(t[0])[:, 0]
        x = []
        for w in t:
            v = unit(v - w * np.dot(v, w))
            x.append(v)
        r = np.linspace(0, 2 * pi, max(5, int(self.lod * k)) + 1)[None, :, None]
        n = V(x)[:, None, :] * np.cos(r) + np.cross(t, x)[:, None, :] * np.sin(r)
        p = a[:, None, :] + n * V(radius)[:, None, None]
        self.patch(p, np.broadcast_to(col, p.shape), shine, n)

    def loft(self, profile, col, rows=62, cols=62, deform=None, coat=-1):
        # Profile: longitudinal station, centre height, half width,
        # dorsal radius and ventral radius.
        q = V(profile)
        size = max(14, int(rows * self.lod))
        x = np.linspace(q[0, 0], q[-1, 0], size)
        c, w, h, b = PchipInterpolator(q[:, 0], q[:, 1:])(x).T
        a, x = np.meshgrid(np.linspace(-pi, pi, max(17, int(cols * self.lod)) + 1), x)
        y = np.cos(a) * w[:, None]
        z = c[:, None] + np.sin(a) * np.where(np.sin(a) > 0, h[:, None], b[:, None])
        p = np.stack([x, y, z], 2)
        if deform is not None:
            p = deform(p, a)
        colors = col(p, a) if callable(col) else col
        tangent = np.roll(p, -1, axis=1) - np.roll(p, 1, axis=1)
        tangent[:, 0] = tangent[:, -1] = p[:, 1] - p[:, -2]
        n = unit(np.cross(tangent, np.gradient(p, axis=0)))
        self.patch(p, colors, n=n, shine=coat)
        return p, n, np.broadcast_to(colors, p.shape)

    def hair(self, p, n, c, count, length, width, flow=(0, 0, -1), curl=0, spread=0.22):
        # Uniform barycentric sampling of the underlying strip. Each lock costs
        # one triangle for short hair, three for a bent and tapering lock.
        count = int(count * (self.lod / 0.39) ** 2)
        if count < 1:
            return
        holder = getattr(self, "lock_cache", None)
        if holder is not None and "ids" in holder:
            ids, weights = holder["ids"], holder["weights"]
            pigment, noise, sizes, widths = holder["style"]
        else:
            cells = grid(*p.shape[:2])
            triangles = p.reshape(-1, 3)[cells]
            areas = np.linalg.norm(
                np.cross(
                    triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]
                ),
                axis=1,
            )
            ids = cells[self.rng.choice(len(cells), count, p=areas / areas.sum())]
            weights = self.rng.dirichlet([1, 1, 1], count)
            pigment = self.r(0.72, 1.23, (count, 1))
            noise = self.r(-1, 1, (count, 3))
            sizes = self.r(0.59, 1.31, (count, 1)) * length
            widths = self.r(0.61, 1.36, (count, 1))
            if holder is not None:
                holder.update(
                    ids=ids, weights=weights, style=(pigment, noise, sizes, widths)
                )

        def interp(a):
            return (a.reshape(-1, 3)[ids] * weights[:, :, None]).sum(1)

        v = unit(interp(n))
        pigment = interp(c) * pigment
        b = noise
        d = V(flow)
        if d.ndim != 1:
            d = interp(d)
        d = unit(d + v * (0.94 if curl else 0.52) + spread * b)
        d = unit(d + v * np.maximum(0.23 - (v * d).sum(1, keepdims=True), 0))
        right = unit(np.cross(d, b))
        origin = interp(p) - v * 0.00078
        w = right * width * widths
        tip = origin + sizes * d
        pts = [origin + w, origin - w]
        f = [[0, 1, 2]]
        tones = [0.81, 0.81]
        if curl:
            mid = (origin + tip) * 0.5 + sizes * (v * 0.14 + right * curl)
            pts.extend([mid + w * 0.68, mid - w * 0.68])
            f.extend([[2, 1, 3], [2, 3, 4]])
            tones.extend([1.0, 1.0])
        pts = np.stack([*pts, tip], 1)
        normals = unit(v + 0.17 * b)
        colors = pigment[:, None, :] * V([*tones, 1.23])[None, :, None]
        faces = (V(f)[None] + np.arange(count)[:, None, None] * pts.shape[1]).reshape(
            -1, 3
        )
        self.mesh(
            pts, np.broadcast_to(normals[:, None, :], pts.shape), colors, faces, -3
        )
        if holder is not None:
            data = self.parts[-1][0]
            if "rest" not in holder:
                holder["rest"] = data[:, 10:].copy()
            data[:, 10:] = holder["rest"]

    def finish(self):
        return join(self.parts)
