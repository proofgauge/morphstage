"""Sample a height field in metres. X,Z are horizontal. No image rescaling."""

from dataclasses import dataclass
from math import ceil, atan2
import numpy as np
from scipy.interpolate import CubicSpline
from PIL import Image

from rig import V, UP, ry, align

SINK = {"stone": 0.0, "sand": 0.016, "mud": 0.009}
STRIDE = 1.115  # m per two footfalls, trial 020, unperturbed medians (approx.)
WIDTH = 0.176  # m between heel tracks
RATE = 1.075  # cycles per second


def blocked(reason):
    raise ValueError("登れない — " + reason)


@dataclass
class Map:
    data: np.ndarray
    cell: tuple
    origin: tuple
    material: str = "stone"

    def __post_init__(self):
        self.data = np.asarray(self.data, dtype=float)
        if (
            self.data.ndim != 2
            or min(self.data.shape) < 2
            or not np.isfinite(self.data).all()
        ):
            raise ValueError("need finite height[z,x] in metres")
        if (
            min(self.cell) <= 0
            or not np.isfinite([*self.cell, *self.origin]).all()
            or self.material not in SINK
        ):
            raise ValueError("invalid map parameters")

    @classmethod
    def png(cls, path, cell, origin, metres_per_code, material="stone", offset=0):
        with Image.open(path) as im:
            if im.mode not in ("L", "I", "I;16", "I;16B"):
                raise ValueError("greyscale PNG required")
            h = np.array(im, dtype=float) * metres_per_code + offset
        return cls(h, cell, origin, material)

    def __call__(self, x, z):
        a, b = (x - self.origin[0]) / self.cell[0], (z - self.origin[1]) / self.cell[1]
        d = self.data
        if np.any((a < 0) | (b < 0) | (a > d.shape[1] - 1) | (b > d.shape[0] - 1)):
            blocked("地図の外")
        i, j = np.minimum(np.int64(a), d.shape[1] - 2), np.minimum(
            np.int64(b), d.shape[0] - 2
        )
        return (1 - b + j) * ((1 - a + i) * d[j, i] + (a - i) * d[j, i + 1]) + (
            b - j
        ) * ((1 - a + i) * d[j + 1, i] + (a - i) * d[j + 1, i + 1])


class Course:
    """Procedural tread surfaces. Input and viewer use the same height function."""

    pitch = 0.408

    def __init__(self, name="up", rise=None):
        self.name = name
        self.material = name if name in SINK else "stone"
        self.rise = (
            rise
            if rise is not None
            else dict(up=0.092, down=-0.089, rock=-0.082).get(name, 0)
        )
        if name not in ("up", "down", "rock", "stone", "sand", "mud", "level", "slope"):
            raise ValueError(name)

    def __call__(self, x, z):
        k = np.floor(z / self.pitch + 0.5)
        if self.name == "rock":
            return (
                self.rise * k
                + 0.009 * np.sin(k * 1.9)
                + 0.027 * np.cos(k * 2.2) * x
                - 0.054 * np.sin(k * 1.6) * (z - k * self.pitch)
            )
        if self.name == "stone":
            return 0.053 * z + 0.029 * np.sin(z * 2.9) + 0.046 * x * np.sin(2 * z + 0.3)
        if self.name == "sand":
            return 0.036 * np.sin(z * 2.4) + 0.026 * x - 0.029 * z
        if self.name == "mud":
            return 0.012 * np.sin(z * 4.2) + 0.037 * x + 0.019 * z
        if self.name == "slope":
            return 0.14 * z + 0.067 * x
        return self.rise * k + 0.0 * x


class Line:
    def __init__(self, xz):
        pts = np.asarray(xz, dtype=float)
        if (
            pts.ndim != 2
            or pts.shape[1] != 2
            or not np.isfinite(pts).all()
            or len(pts) < 2
        ):
            raise ValueError("need at least two finite (x,z) points")
        seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        if min(seg) < 1e-5:
            raise ValueError("duplicate waypoint")
        knots = np.r_[0.0, seg.cumsum()]
        self.f = CubicSpline(knots, pts, bc_type="natural")
        t = np.unique(
            np.r_[np.linspace(0, knots[-1], max(81, ceil(knots[-1] * 120))), knots]
        )
        self.s = np.r_[0.0, np.linalg.norm(np.diff(self.f(t), axis=0), axis=1).cumsum()]
        self.t = t
        self.length = self.s[-1]

    def at(self, d):
        t = np.interp(d, self.s, self.t)
        x, z = self.f(t)
        return V([x, 0.0, z]), atan2(*self.f(t, 1))

    def stations(self, ground, spacing):
        # Probe the centre line every 2 mm. Group adjacent samples on
        # risers, even when bilinear sampling spreads an edge over pixels.
        d = np.linspace(0, self.length, ceil(self.length / 0.002) + 1)
        x, z = self.f(np.interp(d, self.s, self.t)).T
        h = ground(x, z)
        edges = np.flatnonzero(abs(np.diff(h)) > 0.55 * d[1])
        if not len(edges):
            return list(
                np.linspace(0, self.length, max(2, ceil(self.length / spacing) + 1))
            )
        cuts = [
            float((d[e[0]] + d[e[-1] + 1]) * 0.5)
            for e in np.split(edges, np.where(np.diff(edges) > 3)[0] + 1)
        ]
        if min(np.diff([-0.15, *cuts, self.length + 0.15])) < 0.255:
            blocked("足を置く面が狭い")
        # Start/end marks are explicit. Fill long landings, not the risers.
        marks = [0.0]
        for a, b in zip([0.0, *cuts], cuts + [self.length]):
            left = a + 0.163 if a else 0.0
            right = b - 0.163 if b != self.length else b
            if right < left:
                blocked("踏み面が狭い")
            if a and b != self.length:
                n = max(1, ceil((right - left - 0.12) / spacing) + 1)
                marks.extend([0.5 * (a + b)] if n == 1 else np.linspace(left, right, n))
            elif right - left > 0.2:
                n = ceil((right - left) / spacing)
                if a:
                    marks.extend(np.linspace(left, right, n + 1)[:-1])
                else:
                    marks.extend(np.linspace(left, right, n + 1)[1:])
        return marks + [self.length]


@dataclass
class Plant:
    ankle: np.ndarray
    rotation: np.ndarray
    aim: np.ndarray
    station: float
    yaw: float


class Sole:
    def __init__(self, w, side, j):
        self.side = side
        self.ids = ids = w.soles[side]
        points = w.v[ids]
        self.offset = (points - w.b[j + 2]) * w.scale
        self.low = points[:, 1] < 1.0e-8
        self.center = (points.min(0) + points.max(0)) * 0.5 - w.b[j + 2]
        self.center[1] = 0.0
        self.center *= w.scale

    def fit(self, ground, line, d, spread, sideways):
        mark, heading = line.at(d)
        yaw = heading - 1.5707963267948966 * sideways
        base = ry(yaw)
        center = mark + base[:, 0] * (self.side * spread * 0.5)
        low = self.offset[self.low] - self.center
        q = center + low @ base.T
        h = ground(q[:, 0], q[:, 2])
        a, b, _ = np.linalg.lstsq(
            np.c_[q[:, 0], q[:, 2], np.ones(len(h))], h, rcond=None
        )[0]
        if np.hypot(a, b) > 0.39:
            blocked("足裏の傾き")
        rot = align(UP, V([-a, 1.0, -b])) @ base
        ankle = center - rot @ self.center
        floor = self.lift(ground, ankle, rot)
        ankle[1] = floor + 0.00022
        q = ankle + self.offset[self.low] @ rot.T
        gap = q[:, 1] - ground(q[:, 0], q[:, 2]) + SINK[ground.material]
        if gap.max() > 0.005:
            blocked("足裏に合わない面")
        center[1] = ground(*center[::2]) - SINK[ground.material]
        return Plant(ankle, rot, center, d, yaw)

    def lift(self, ground, ankle, rot):
        q = self.offset @ rot.T
        return (ground(q[:, 0] + ankle[0], q[:, 2] + ankle[2]) - q[:, 1]).max() - SINK[
            ground.material
        ]
