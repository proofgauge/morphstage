"""Metre-space articulation for the 64-channel Body 4.0 export."""

import ctypes as ct
import os
from math import cos, sin, pi
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix

from model import load_gnm_asset

SIDES = ((-1, 56, 8), (1, 60, 32))
UP = np.array([0.0, 1.0, 0.0])
Z = np.array([0.0, 0.0, 1.0])
X = np.array([1.0, 0.0, 0.0])
V = np.array


def unit(x):
    return x / max(1.0e-10, np.linalg.norm(x))


def smooth(x):
    t = min(1.0, max(0.0, x))
    return t * t * (3 - 2 * t)


def ramp(a, b, x):
    return smooth((x - a) / (b - a))


def curve(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, u):
    return a + (b - a) * u


def rx(a):
    c, s = cos(a), sin(a)
    return V([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]])


def ry(a):
    c, s = cos(a), sin(a)
    return V([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]])


def rz(a):
    c, s = cos(a), sin(a)
    return V([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def align(a, b):
    a, b = unit(a), unit(b)
    x, y, z = np.cross(a, b)
    k = V([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    if a @ b < -0.999999:
        n = unit(np.cross(a, np.eye(3)[np.argmin(abs(a))]))
        return 2 * np.outer(n, n) - np.eye(3)
    return np.eye(3) + k + k @ k / (1 + a @ b)


def basis(direction, edge):
    y = unit(-direction)
    x = unit(np.cross(y, edge))
    return np.column_stack([x, y, np.cross(x, y)])


def adjacency(f, n):
    i, j = f.ravel(), np.roll(f, 1, axis=1).ravel()
    a = csr_matrix((np.ones(len(i)), (i, j)), shape=(n, n))
    a = a + a.T
    return a.multiply(1 / np.maximum(1, a.sum(axis=1).A)).tocsr()


class Hand:
    """Carry the skin around arcs over the MCP, PIP and distal pads.

    Local x points into the grasp, s toward the tips, z toward the thumb.
    A continuous sheet through the webs avoids discontinuous finger weights.
    """

    def __init__(self, body, side, h):
        idx, wt = body.ids, body.w
        v = body.v

        def ring(j, k):
            mask = ((idx == j) & (wt > 0.14)).any(1) & ((idx == k) & (wt > 0.14)).any(1)
            return v[mask].mean(0)

        wrist = ring(h - 1, h)
        self.axes = basis(ring(h + 9, h) - wrist, ring(h + 5, h) - ring(h + 17, h))
        self.side = side
        self.dst = np.flatnonzero(((idx >= h - 1) & (idx < h + 21) & (wt > 0)).any(1))
        q = (v[self.dst] - wrist) @ self.axes
        self.x, self.s, self.z = q.T * V([[-side], [-1], [1]])
        self.fade = curve(-0.012, 0.020, self.s)[:, None]
        self.register = curve(1.098, 0.983, v[self.dst, 1])[:, None]
        self.offset = body.b[h] - wrist
        # Place the bend at each knuckle and vary closure toward the little finger.
        self.row = np.interp(
            self.z, [-0.045, -0.024, 0, 0.023], [0.068, 0.078, 0.081, 0.083]
        )
        self.thumb = curve(0.015, 0.041, self.x) * curve(0.006, 0.040, self.z)
        # Pin all finger skin to the hand frame. The arc deforms it before LBS.
        digit = (idx > h) & (idx < h + 21)
        idx[digit] = h
        self.h = h

    def curl(self, v, amount, oppose, point=0.0):
        x, s, z = self.x, self.s, self.z
        u = np.maximum(0.0, s - self.row)
        curvature = amount * np.interp(
            z, [-0.047, -0.026, -0.005, 0.024], [39.0, 35.0, 31.0, 29.0]
        )
        curvature *= 1.0 - point * curve(0.004, 0.016, z)
        a = u * curvature
        # Stable sinc form even with straight fingers. Integrate from the
        # moving knuckle so palm and fingertip velocity stay continuous.
        arc = u * np.sinc(0.5 * a / pi)
        xx = x * np.cos(a) + arc * np.sin(0.5 * a)
        ss = s - u - x * np.sin(a) + arc * np.cos(0.5 * a)
        xx = mix(xx, x + 0.005 * oppose, self.thumb)
        ss = mix(ss, s - 0.005 * oppose, self.thumb)
        zz = z - 0.032 * oppose * self.thumb * curve(0.035, 0.099, s)
        local = np.column_stack([-(xx - x) * self.side, s - ss, zz - z])
        v[self.dst] += self.register * self.offset + self.fade * (local @ self.axes.T)


class Body:
    def __init__(self, height=1.70, age=25, weight=68, seed=4, gnm=None, profile=None):
        if not (1.45 <= height <= 2.05 and 18 <= age <= 100 and 36 <= weight <= 130):
            raise ValueError(
                "Adult range: height 1.45–2.05 m, age 18–100, weight 36–130 kg"
            )
        self.height, self.age, self.weight, self.seed = height, age, weight, seed
        self.old = ramp(30, 75, age)
        self.bulk = np.clip((weight / (height * height) - 23) / 14, -0.65, 1.0)
        self.scale = height / 1.708
        self.phase = np.random.default_rng(seed).uniform(-pi, pi, 12)
        a = self.asset = load_gnm_asset(gnm or os.getenv("GNM_DIR", "assets/gnm"))
        self.ids = a["skin_index"].copy()
        self.w = a["skin_weight"].copy()
        self.b = a["joint_bind"].astype(float)
        self.skin = a["parts"]["skin"].reshape(-1, 3).astype(np.int32)
        self.labels = self.ids[np.arange(len(self.ids)), self.w.argmax(1)]
        self.v = v = a["positions"].astype(float)
        self.lib = ct.CDLL(str(Path(__file__).with_name("libsurface.so").resolve()))
        self.lib.skin.argtypes = [ct.c_int] + [ct.c_void_p] * 5
        self.lib.skin.restype = None
        # Opposing vermilion surfaces overlap in the neutral export.
        x, y, z = v.T
        lips = (
            curve(0.04, 0.024, abs(x))
            * curve(0.018, 0.007, abs(y - 1.533))
            * curve(0.115, 0.13, z)
        )
        v[:, 1] -= 0.00105 * a["normals"][:, 1] * lips
        trunk = curve(0.78, 0.94, y) * curve(1.38, 1.21, y) * curve(0.23, 0.15, abs(x))
        v[:, 0] *= 1 + 0.105 * trunk * self.bulk
        v[:, 2] += 0.042 * trunk * self.bulk * curve(-0.03, 0.11, z)
        self.young = 0.0
        self.profile = None
        if profile is not None:
            profile.reshape(self)
        self.arms, self.soles, self.hands = {}, {}, {}
        for side, j, arm in SIDES:
            h = arm + 3
            self.hands[side] = Hand(self, side, h)
            self.arms[side] = np.flatnonzero(
                (self.labels >= arm + 1) & (self.labels < arm + 24)
            )
            self.soles[side] = np.flatnonzero(
                (self.labels >= j + 2) & (self.labels <= j + 3)
            )
            # Flexible shoe with a flat 6 mm tread at rest.
            shoe = self.soles[side]
            v[shoe, 1] *= curve(.006, .019, v[shoe, 1])
            # Rigid plantar surface. Taper smoothly into the ankle cuff.
            mask = (
                (self.ids == j + 1) | (self.ids == j + 2) | (self.ids == j + 3)
            ).any(1) & (v[:, 1] < 0.052)
            self.ids[mask, :] = j + 2
        self.neighbors = adjacency(self.skin, len(v))

        # The inner fold of each joint yields under compression. Distances
        # and falloffs are measured before the pose, on the rest surface.
        self.lib.relax.argtypes = (
            [ct.c_void_p, ct.c_int] + [ct.c_void_p] * 5 + [ct.c_int]
        )
        self.lib.relax.restype = None
        self.zone = np.zeros((6, len(v)))
        for side, j, arm in SIDES:

            def patch(slot, center, width, gate):
                d = np.linalg.norm(v - center, axis=1)
                self.zone[slot] = np.maximum(
                    self.zone[slot], curve(width, 0.53 * width, d) * gate
                )

            patch(
                0,
                V([side * 0.193, 1.283, 0.008]),
                0.199,
                curve(1.44, 1.32, y) * (0.13 + 0.87 * curve(0.28, 0.208, abs(x))),
            )
            patch(1, self.b[arm + 2], 0.104, 0.36 + 0.64 * curve(-0.058, 0.012, z))
            patch(2, V([side * 0.481, 1.018, 0.035]), 0.096, curve(0.96, 1.014, y))
            patch(3, V([side * 0.092, 0.858, 0.112]), 0.239, curve(-0.10, 0.032, z))
            patch(4, self.b[j + 1] - 0.043 * Z, 0.155, curve(0.058, -0.028, z))
            patch(5, self.b[arm + 3], 0.095, 1.0)
        self.use = np.flatnonzero(self.zone.max(0) > 0.001).astype(np.int32)
        self.zone = self.zone[:, self.use].copy()
        self.local = self.neighbors[self.use]
        self.ankles = np.flatnonzero((v[:, 1] > 0.028) & (v[:, 1] < 0.203)).astype(
            np.int32
        )
        self.hind = self.neighbors[self.ankles]
        self.heel = curve(0.027, 0.058, y[self.ankles]) * curve(
            0.207, 0.118, y[self.ankles]
        )
        self.heel *= curve(0.022, -0.045, z[self.ankles])

    def relax(self, out, idx, local, amount):
        amount = np.ascontiguousarray(amount, dtype=float)
        self.lib.relax(
            out.ctypes.data,
            len(idx),
            idx.ctypes.data,
            local.indptr.ctypes.data,
            local.indices.ctypes.data,
            local.data.ctypes.data,
            amount.ctypes.data,
            int(np.ceil(amount.max())),
        )

    def deform(self, p, r, hands, flex, knee, name=""):
        v = self.v.copy()
        for side, _, _ in SIDES:
            self.hands[side].curl(v, *hands[side])
        m = np.empty((len(p), 3, 4))
        m[:, :, :3] = r
        m[:, :, 3] = p - (r @ self.b[:, :, None])[:, :, 0]
        out = np.empty_like(v)
        self.lib.skin(len(v), *[a.ctypes.data for a in (v, self.ids, self.w, m, out)])
        amount = (
            V(
                [
                    (
                        244.0
                        if name
                        in (
                            "knead",
                            "sit",
                            "rise",
                            "wait",
                            "water",
                            "assist",
                            "handshake",
                            "lift",
                            "hug",
                        )
                        else 66.0
                    ),
                    (
                        201.0
                        if name in ("lead", "assist", "jar", "lift", "wait")
                        else 42.0
                    ),
                    (
                        146.0
                        if name
                        in (
                            "lead",
                            "assist",
                            "jar",
                            "wait",
                            "knead",
                            "wrap",
                            "sit",
                            "rise",
                        )
                        else 93.0
                    ),
                    (156.0 if name == "steps" else 19.0 + 85.0 * flex),
                    (
                        103.0
                        if name in ("run", "gate", "lift", "steps")
                        else 94.0 * ramp(0, 0.45, max(flex, knee)) + 9.0
                    ),
                    (
                        49.0
                        if name == "lift" and self.young
                        else (
                            37.0
                            if name in ("lead", "water", "assist")
                            else (
                                66.0
                                if self.young > 0.65 and name in ("sit", "rise")
                                else (
                                    43 * max(0, (self.young - 0.31) * 2)
                                    if name
                                    in ("wait", "sit", "rise", "knead", "wrap", "jar")
                                    else 0.0
                                )
                            )
                        )
                    ),
                ]
            )
            @ self.zone
        )
        self.relax(out, self.use, self.local, amount)
        if knee:
            self.relax(
                out, self.ankles, self.hind, 74.0 * self.heel * ramp(0, 0.22, knee)
            )
        if name == "steps" or (name == "lift" and self.young):
            weight = curve(0.024, 0.066, y := self.v[self.ankles, 1]) * curve(
                0.199, 0.127, y
            )
            self.relax(out, self.ankles, self.hind, 92 * weight)
        return out
