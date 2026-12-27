"""Contact by opposite depth fields. Translation fades into the forearm."""

from pathlib import Path
import ctypes as ct
import numpy as np
from rig import curve, unit, UP, Z

native = ct.CDLL(str(Path(__file__).with_name("libsurface.so").resolve()))
P = ct.c_void_p
I = ct.c_int
native.envelope.argtypes = [P, I, P, I, P]
native.envelope.restype = None


def prepare(w):
    if hasattr(w, "patch"):
        return
    w.patch = {}
    for side, h, j in [(-1, 11, 56), (1, 35, 60)]:
        lab = w.labels
        for part, mask in {
            "hand": (lab >= h) & (lab < h + 21),
            "arm": (lab >= h - 2) & (lab < h + 21),
            "top": ((lab >= h - 3) & (lab <= h - 1))
            | ((lab <= 3) & (w.v[:, 0] * side > 0.052)),
            "leg": lab == j,
            "flank": (lab <= 3),
            "back": (lab <= 3) | (lab == h - 3),
            "seat": (lab <= 1),
            "upper": (lab == h - 2) | (lab == h - 3),
            "foot": (lab >= j + 2) & (lab <= j + 3),
        }.items():
            f = w.skin[mask[w.skin].sum(1) >= 2]
            ix, ind = np.unique(f, return_inverse=True)
            w.patch[part, side] = ix, np.ascontiguousarray(ind.reshape(-1, 3), np.int32)
        ix = w.arms[side]
        q = w.v[ix] - w.b[h - 1]
        along = q @ unit(w.b[h] - w.b[h - 1])
        w.patch["move", side] = ix, curve(0.024, 0.208, along)[:, None]


def field(w, v, key, axis, at, n, unit_size, sign):
    prepare(w)
    idx, tri = w.patch[key]
    p = np.ascontiguousarray((v[idx] - at) @ axis, "f")
    p[:, :2] = p[:, :2] / unit_size + n * 0.5
    p[:, 2] *= sign
    depth = np.full((n, n), -50, "f")
    native.envelope(p.ctypes.data, len(tri), tri.ctypes.data, n, depth.ctypes.data)
    return depth


def gap(A, B, key, key2, normal, offset=None, step=0.00094):
    """Minimum signed separation along a common normal in two local patches."""
    w, v, p = A
    other, u, j = B
    h = 11 if key[1] < 0 else 35
    at = p[h] if offset is None else offset
    right = unit(np.cross(normal, UP if abs(normal[1]) < 0.9 else Z))
    axes = np.stack([right, np.cross(normal, right), normal], axis=1)
    n = round(0.434 / step)
    a = field(w, v, key, axes, at, n, step, -1)
    b = field(other, u, key2, axes, at, n, step, 1)
    return -float((a + b).max())


def move(A, s, delta):
    w, v, p = A
    h = 11 if s < 0 else 35
    prepare(w)
    ix, wt = w.patch["move", s]
    v[ix] += delta * wt
    p[h : h + 21] += delta


def press(A, B, s, key, normal, effort=1.0, both=False):
    d = gap(A, B, ("hand", s), key, normal)
    if d > 1:
        return np.nan
    delta = normal * (0.00204 - d) * (1.0 if d < 0.00204 else effort)
    if both:
        move(A, s, 0.5 * delta)
        move(B, key[1], -0.5 * delta)
    else:
        move(A, s, delta)
    return d
