"""World Y up, forward +Z, right hand on the wearer's negative X side. SI."""

import itertools
import json
from pathlib import Path

import numpy as np
from numpy import array as V
from numpy import cos, sqrt
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parent
skeleton = json.loads((ROOT / "skeleton.json").read_text())
parents = np.array(skeleton["parents"])
B = V(skeleton["bind"])
names = skeleton["names"]
I = np.eye(3)
X, Y, Z = I
SIDES = [(-1, 56, 8), (1, 60, 32)]
RADIUS = V([0.0094, 0.0081, 0.0083, 0.0079, 0.00745])


def xyz(x=0, y=0, z=0):
    return np.stack(np.broadcast_arrays(x, y, z), axis=-1)


def apply(a, b):
    return np.einsum("...ij,...j->...i", a, b)


def T(a):
    return np.swapaxes(a, -1, -2)


def mag(v):
    return np.linalg.norm(v, axis=-1)


def unit(v):
    return np.asarray(v) / np.maximum(1e-15, mag(v)[..., None])


def rot(q):
    return Rotation.from_rotvec(q).as_matrix()


def pitch(t):
    return rot(np.asarray(t)[..., None] * X)


def yaw(t):
    return rot(np.asarray(t)[..., None] * Y)


def roll(t):
    return rot(np.asarray(t)[..., None] * Z)


def angle(u, v):
    return np.arccos(np.clip((unit(u) * unit(v)).sum(-1), -1, 1))


def alignv(a, b):
    a, b = np.broadcast_arrays(unit(a), unit(b))
    v = np.cross(a, b)
    q = np.arctan2(mag(v), (a * b).sum(-1))
    axis = unit(v)
    alt = unit(np.cross(a, I[np.argmin(abs(a), axis=-1)]))
    return rot(np.where((mag(v) < 1e-10)[..., None], alt, axis) * q[..., None])


align = alignv


def ramp(x, a=0, b=1):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, u):
    return np.array(a) + np.asarray(u)[..., None] * (np.array(b) - a)


def slerp(a, b, u):
    a, b = np.broadcast_arrays(a, b)
    return a @ rot(
        Rotation.from_matrix(T(a) @ b).as_rotvec() * np.asarray(u)[..., None]
    )


def frame(z, y):
    z = unit(z)
    x = unit(np.cross(y, z))
    return np.stack([x, np.cross(z, x), z], axis=-1)


def chain(t, *keys):
    v = np.zeros((len(t), 3)) + keys[0][1]
    for (a, p), (b, q) in itertools.pairwise(keys):
        v += ramp(t, a, b)[:, None] * (V(q) - p)
    return v


def palm(side, b=B):
    h = 11 if side < 0 else 35
    axes = frame(b[h + 9] - b[h], b[h + 5] - b[h + 17])
    return h, axes, (b[h + 1 : h + 21] - b[h]) @ axes


def armreach(u, v, deg):
    return sqrt(u * u + v * v + 2 * u * v * cos(np.deg2rad(deg)))


def solve(b, p, r, j, target, pole, ref=I, smooth=True):
    a, v = np.diff(b[j : j + 3], axis=0)
    d = target - p[:, j]
    n = unit(d)
    L = mag(d)
    c = np.clip(L, abs(mag(a) - mag(v)) + 0.00001, mag(a) + mag(v) - 0.00015)
    if smooth and j in (9, 33):
        limit = mag(a) + mag(v) - 0.00016
        deviation = L - limit
        c = np.where(
            deviation >= 0.032, limit, L - np.maximum(0, deviation + 0.032) ** 2 / 0.128
        )
    x = (a @ a - v @ v + c * c) / (2 * c)
    h = sqrt(np.maximum(0, a @ a - x * x))
    p[:, j + 1] = (
        p[:, j]
        + x[:, None] * n
        + h[:, None] * unit(pole - n * (pole * n).sum(-1)[:, None])
    )
    p[:, j + 2] = p[:, j] + c[:, None] * n
    for k, w in [(j, a), (j + 1, v)]:
        r[:, k] = alignv(apply(ref, w), p[:, k + 1] - p[:, k]) @ ref
    return abs(L - c)


def handle(b, s):
    return palm(s, b)
