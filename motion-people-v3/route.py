"""Alternating fixed footprints along a smooth horizontal route, metres."""

from math import sin, cos, pi, sqrt
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from rig import SIDES, V, UP, ry, rz, rx, ramp, mix
from stride import Travel


class Route(Travel):
    def __init__(self, w, seconds, path, slope=0, stair=0):
        points = np.array(path, float)
        if (
            points.ndim != 2
            or points.shape[1] != 2
            or len(points) < 2
            or not np.isfinite(points).all()
        ):
            raise ValueError("Expected an ordered list of x,z pairs")
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
        if np.min(np.diff(d)) < 0.001:
            raise ValueError("Drop repeated points")
        if (
            slope
            and stair
            or abs(slope) > 10
            or stair
            and not 0.15 <= abs(stair) <= 0.18
        ):
            raise ValueError(
                "Use either a slope up to 10 degrees or signed risers of 15..18 cm"
            )
        if (stair or slope) and (
            np.ptp(points[:, 0]) > 0.00001 or np.min(np.diff(points[:, 1])) <= 0
        ):
            raise ValueError("Orient inclines along +Z")
        self.actor = w
        self.run = False
        self.grade = np.tan(np.deg2rad(slope))
        self.riser = stair
        self.z0 = points[0, 1]
        curve = CubicSpline(d, points, bc_type="natural")
        t = np.linspace(0, d[-1], 500)
        arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(curve(t), axis=0), axis=1))]
        self.count = n = max(1, round(arc[-1] / (0.34 if stair else 0.436 * w.scale)))
        self.pitch = arc[-1] / n
        self.step = self.pitch / w.scale
        self.speed = arc[-1] / seconds
        self.steps = n + 1
        self.dt = (seconds - 0.24) / self.steps
        self.lift_end = 1.0
        if self.dt < 0.275 or (stair and not 0.302 <= self.pitch <= 0.39):
            raise ValueError("Allow more time or use 30.2..39 cm per tread")
        self.nodes = curve(np.interp(np.linspace(0, arc[-1], n + 1), arc, t))
        x, z = self.nodes.T
        self.head = np.unwrap(np.arctan2(np.gradient(x), np.gradient(z)))
        if np.max(abs(np.diff(self.head))) > 1.0:
            raise ValueError("Use a wider turn")
        self.station = PchipInterpolator(
            np.arange(n + 1), np.c_[x, z, self.head], axis=0
        )
        self.width = 0.109
        self.roll = -np.deg2rad(slope)
        self.offset = 0.071 * w.scale

    def terrain(self, points):
        z = points[..., 2] - self.z0
        if self.riser:
            return np.clip(np.floor(z / self.pitch + 0.5), 0, self.count) * self.riser
        return self.grade * z

    def spot(self, side, i):
        k = int(np.clip(i, 0, self.count))
        x, z = self.nodes[k]
        a = self.head[k]
        p = V([x, 0, z]) + ry(a) @ V(
            [self.width * side * self.actor.scale, 0, -self.offset]
        )
        p[1] = self.terrain(p)
        return p / self.actor.scale, a

    def height(self, w, side, j, rot):
        q = (w.v[w.soles[side]] - w.b[j + 2]) @ rot.T
        return 0.00025 - (q[:, 1] - self.grade * q[:, 2]).min()

    def sample(self, t):
        w = self.actor
        phase = np.clip((t - 0.12) / self.dt, 0, self.count + 1)
        k = min(int(phase), self.count)
        a = phase - k
        s = 1 if k % 2 == 0 else -1
        q = ramp(0.052, 0.948, a)
        at0, y0 = self.spot(s, k - 1)
        at1, y1 = self.spot(s, k + 1)
        pos = mix(at0, at1, q)
        if self.riser:
            # First clear the nosing, then transfer the foot, then settle.
            q = ramp(0.097, 0.903, a)
            pos = mix(at0, at1, q)
            mid = k * self.riser / w.scale
            early, late = max(mid, at0[1]), max(mid, at1[1])
            h = mix(
                early,
                late,
                (
                    ramp(0.03, 0.265, a)
                    if k == 0
                    else (
                        ramp(0.662, 0.998, a)
                        if k == self.count
                        else (
                            ramp(0.22, 0.625, a)
                            if self.riser > 0
                            else ramp(0.375, 0.78, a)
                        )
                    )
                ),
            )
            pos[1] = (
                mix(
                    mix(at0[1], h, ramp(0, 0.225, a)),
                    at1[1],
                    ramp(0.775, 1, a) if k != self.count or self.riser > 0 else 0,
                )
                + 0.055 * sin(pi * a) ** 1.15
            )
            lift = 0.0
        else:
            lift = 0.069 * sin(pi * a) ** 1.78
        foot = {
            s: (pos, mix(y0, y1, q), self.roll, lift),
            -s: (*self.spot(-s, k), self.roll, 0.0),
        }
        # Begin and end at rest. At mid-swing stay above the planted shoe.
        station = k - 0.5 + a
        if k == 0:
            station = 0.5 * a * a
        if k == self.count:
            station = self.count - 0.5 * (1 - a) ** 2
        x, z, yaw = self.station(station)
        base = V([x, 0, z]) / w.scale
        weight = -s * sin(pi * a)
        gain = ramp(0, 0.86, phase) * ramp(self.count + 1, self.count + 0.14, phase)
        twist = s * 0.083 * cos(pi * a) * gain
        self.lateral = weight * 0.043
        self.angles_now = ry(yaw + twist) @ rz(-weight * 0.013)
        y = []
        for side, j, _ in SIDES:
            v, heading, angle, h = foot[side]
            goal = v + UP * (h + self.height(w, side, j, ry(heading) @ rx(angle)))
            d = self.angles_now @ (w.b[j] - w.b[0])
            dx, _, dz = goal - base - ry(yaw) @ V([self.lateral, 0, 0]) - d
            length = (
                np.linalg.norm(np.diff(w.b[j : j + 3], axis=0), axis=1).sum()
                - 0.003
                - 0.005 * gain
            )
            y.append(goal[1] - d[1] + sqrt(max(0.001, length**2 - dx**2 - dz**2)))
        self.level = 0.5 * (sum(y) - np.hypot(y[0] - y[1], 0.011))
        if not self.riser:
            limit = (
                self.grade * base[2]
                - self.grade * self.z0 / w.scale
                + 0.901
                - 0.101 * w.young
                - 0.041 * gain
            )
            self.level = 0.5 * (
                limit + self.level - np.hypot(limit - self.level, 0.023)
            )
        if self.riser:
            bottom = min(mid, at0[1])
            end = min(mid, at1[1])
            limit = (
                mix(
                    bottom,
                    end,
                    ramp(0, 0.655, a) if end > bottom else ramp(0.345, 1, a),
                )
                + 0.872
                - 0.099 * w.young
                - 0.048 * gain
            )
            self.level = 0.5 * (
                limit + self.level - np.hypot(limit - self.level, 0.023)
            )
        return base, yaw, foot, 1.0, weight, twist * 4.35, twist
