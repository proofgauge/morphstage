"""Shared garment clearance and quad garment primitives."""

from functools import lru_cache
import numpy as np
from scipy.sparse import coo_matrix
from actors import soft
from check import Surface, distance, triangles
from forge import norm

COTTON = 2
WOOL = 1
DENIM = 5
KNIT = 6
HIDE = 3
HARD = 4


def smooth(f, n):
    edges = np.stack([f.ravel(), np.roll(f, -1, axis=1).ravel()])
    a, b = np.hstack([edges, edges[::-1]])
    return coo_matrix((1 / np.bincount(a, minlength=n)[a], (a, b)), shape=(n, n)).tocsr()


def normals(p, f):
    q = np.zeros_like(p, dtype=float)
    x = triangles(f)
    a, b, c = p[x].transpose(1, 0, 2)
    nn = np.cross(b - a, c - a)
    for ids in x.T:
        np.add.at(q, ids, nn)
    return norm(q)


def close(body, v, faces, margin=0.004, iterations=4):
    # Retain the grain direction while moving neighbouring seam vertices together.
    p = np.array(v, dtype=float).reshape(-1, 3)
    free = None
    active = np.arange(len(p))
    for rep in range(iterations):
        d, h = distance(body, p[active], 0.068 if rep == 0 else 0.025)
        keep = h < margin - 0.00001
        if not keep.any():
            break
        if free is None:
            free = smooth(faces, len(p))
        delta = np.zeros_like(p)
        selected = active[keep]
        delta[selected] = d[keep] * (margin - h[keep] + 0.00025)[:, None]
        reach = np.zeros(len(p))
        reach[selected] = 1
        bump = delta
        for _ in range(4 if rep == 0 else 2):
            reach = np.maximum(reach, free @ reach)
            bump = 0.4 * bump + 0.6 * (free @ bump)
        p += bump + delta * (0.15 if rep == 0 else 0.91)
        active = np.flatnonzero(reach)
    return p.reshape(v.shape)


def settle(body, v, q):
    p = close(body, v, q)
    surface = Surface(q)
    for rep in range(8):
        count, hits = surface.update(p).hits(body, 10000)
        if not count:
            break
        ids = np.unique(surface.faces[hits[:, 0]])
        d, h = distance(body, p[ids])
        p[ids] += d * np.maximum(0.0, 0.003 + rep * 0.0009 - h)[:, None]
    return p


def quad_split(f):
    # One quad at each corner of each GNM triangle. An edge centre is shared by both faces.
    edges = np.stack([f, np.roll(f, -1, axis=1)], -1).reshape(-1, 2)
    edges, mid = np.unique(np.sort(edges, axis=1), axis=0, return_inverse=True)
    n = f.max() + 1
    mid = mid.reshape(f.shape) + n
    center = (n + len(edges) + np.arange(len(f)))[:, None]
    q = (
        np.stack([f, mid, np.broadcast_to(center, f.shape), np.roll(mid, 1, axis=1)], -1)
        .reshape(-1, 4)
        .astype("i")
    )

    def split(p):
        return np.concatenate([p, p[edges].mean(1), p[f].mean(1)])

    return q, split


def smooth_n(p, M, n):
    for _ in range(n):
        p = 0.47 * p + 0.53 * (M @ p)
    return p


@lru_cache(None)
def sock_pattern(w):
    mask = (abs(w.rest[:, 0]) < 0.31) & (w.rest[:, 1] < 0.231)
    faces = w.a["parts"]["skin"].reshape(-1, 3)
    keep = faces[mask[faces].all(1)]
    ids, f = np.unique(keep, return_inverse=True)
    q, split = quad_split(f.reshape(-1, 3))
    rest = split(w.rest[ids])
    uv = rest[q][:, :, [0, 1]] + rest[q][:, :, 2:3] * [0.34, 0.7]
    return ids, q, split, rest, smooth(q, len(rest)), uv


def socks(g, m, body, color):
    from forge import rgb

    ids, q, split, rest, M, uv = sock_pattern(m.w)
    p = smooth_n(split(m.body[ids]), M, 2)
    n = norm(smooth_n(normals(p, q), M, 4))
    y = rest[:, 1]
    p += n * (0.0065 + 0.0012 * np.sin(86 * y) + 0.0028 * soft(0.206, 0.23, y))[:, None]
    p = settle(body, p, q)
    g.frame(kind="socks")
    g.add("Socks", p, q, rgb(color), KNIT, uv)
