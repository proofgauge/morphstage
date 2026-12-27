"""Alternating heel contact, full sole support, forefoot roll, then clearance.
The phase advances by one per step. Work in unscaled bind metres.
"""

from math import sin, cos, pi, sqrt
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.optimize import brentq
import numpy as np
from rig import V, SIDES, ry, rz, ramp, mix


class Roll:
    """Integrate dz/d(angle) = -y at the lowest material point of the shoe."""

    def __init__(self, w, side, j):
        q = w.v[w.soles[side]] - w.b[j + 2]
        self.q = q
        a = np.linspace(-0.61, 1.01, 1621)
        y = np.cos(a[:, None]) * q[:, 1] - np.sin(a[:, None]) * q[:, 2]
        self.radius = -y.min(axis=1)
        self.track = np.r_[0, np.cumsum((self.radius[1:] + self.radius[:-1]) * 0.0005)]
        self.track -= self.track[610]
        self.angles = a

    def at(self, a):
        return (
            float(np.interp(a, self.angles, self.track)),
            float(np.interp(a, self.angles, self.radius)) + 0.00026,
        )


class Travel:
    def __init__(self, w, name, speed=None):
        self.actor = w
        self.name = name
        self.run = name in ("run", "gate")
        o = max(w.old, float(name == "cane") * 0.89)
        c = w.young
        self.o = o
        if self.run:
            step = 0.758 - 0.138 * o - 0.156 * c
            default = (1.91 - 0.48 * o) * w.scale**0.57
        else:
            step = (0.664 - 0.151 * o - 0.082 * c) * (
                0.93 if name in ("jar", "cane", "assist") else 1
            )
            default = (1.2 - 0.398 * o - 0.072 * c) * w.scale**0.58
        self.reverse = False
        self.speed = float(speed if speed is not None else default)
        if self.speed <= 0:
            raise ValueError("Expected positive speed")
        if not self.run and speed is not None:
            step = min(step * (speed / default) ** 0.54, 0.708 - 0.082 * c)
        if self.run and speed is None:
            self.speed = min(self.speed, step * w.scale / 0.365)
        self.step = step
        self.dt = step * w.scale / self.speed
        if not 0.225 <= self.dt <= 1.23:
            raise ValueError("Speed outside the supported cadence")
        self.width = 0.099 + 0.023 * o + 0.022 * c
        self.bones = {s: j for s, j, _ in SIDES}
        self.shoe = {s: Roll(w, s, j) for s, j, _ in SIDES}
        self.lengths = {
            s: np.linalg.norm(np.diff(w.b[j : j + 3], axis=0), axis=1)
            for s, j, _ in SIDES
        }
        self.plan()

    def plan(self):
        o = self.o
        c = self.actor.young
        run = self.run
        self.strike = (0.339 if run else 0.429) * self.step
        self.land = -0.244 + 0.087 * o if not run else -0.073
        self.ampl = (0.028 + 0.012 * o + 0.005 * c) if not run else 0.016
        self.rot = 0.076 - 0.027 * o if not run else 0.152
        # A shorter, less energetic push at older ages.
        self.lift_end = 1.077 if not run else 0.718
        self.flex = PchipInterpolator(
            [0, 0.198, 0.61, 0.86, 1.0], [8.7, 11.3, 6.8, 8.3, 11.3]
        )
        if run:
            self.flex = PchipInterpolator(
                [0, 0.31, 0.5, 0.68, 0.718, 0.88, 1], getattr(self,"push_curve", [28, 43, 31.7, 19.4, 19.3, 23, 28])
            )
        out = []
        for s in (-1, 1):
            y = self.cap(-s, 0, self.land)

            def err(a):
                return self.cap(s, 1, a) - y

            out.append(
                brentq(err, -0.032, 0.776) if err(-0.032) * err(0.776) < 0 else 0.21
            )
        self.push = {-1: out[0], 1: out[1]}
        self.angles = {}
        for s in (-1, 1):
            a = self.push[s]
            self.angles[s] = PchipInterpolator(
                [0, 0.211, 0.58, 0.82, 1.0, 1.16, 1.335, 1.68, 1.89, 2],
                [
                    self.land,
                    0,
                    0,
                    0.21 * a,
                    a,
                    a + 0.374 * (1 - 0.46 * o),
                    0.682 * (1 - 0.34 * o),
                    0.064,
                    -0.214 * (1 - 0.32 * o),
                    self.land,
                ],
            )
            if run:
                self.angles[s] = PchipInterpolator(
                    [0, 0.15, 0.39, 0.67, 0.86, 1.19, 1.59, 1.90, 2],
                    [self.land, 0, 0, 0.105, 0.37, 0.611, 0.302, -0.103, self.land],
                )
        if run:
            # Match both legs at the change of support. Use calibrated limb
            # lengths instead of an age-dependent absolute pelvis height.
            self.bound = {}
            for s in (-1, 1):
                x = [0, 0.15, 0.31, 0.51, 0.68, self.lift_end]
                y = [self.cap(s, u, self.angles[s](u)) for u in x]
                other = self.cap(-s, 0, self.land)
                self.bound[s] = CubicSpline(
                    [*x, 0.88, 1],
                    [*y, max(y[-1], other) + 0.007, other],
                    bc_type=((1, -0.17), (1, -0.17)),
                )
        # Normalised contact advance, clearance (m) and pitch (rad).
        # Cubic controls fit in joint space, with a bounded knee velocity.
        knots = np.linspace(0, 1, 11)
        self.walk_swing = CubicSpline(
            knots,
            [
                0,
                0.0101669,
                0.0726017,
                0.1857930,
                0.3274741,
                0.4686578,
                0.6072070,
                0.7426513,
                0.8885731,
                0.9801697,
                1,
            ],
            bc_type="clamped",
        )
        self.clearance = CubicSpline(
            knots,
            [
                0,
                0.0072543,
                0.0205139,
                0.0321753,
                0.0365004,
                0.0396417,
                0.0269744,
                0.0108683,
                0.0074789,
                0.0099951,
                0,
            ],
            bc_type="clamped",
        )
        self.release = {
            s: CubicSpline(
                knots,
                [
                    self.push[s],
                    *(
                        V(
                            [
                                0.5914220,
                                0.8200000,
                                0.7613310,
                                0.4885295,
                                0.1997282,
                                0.0292025,
                                -0.0228049,
                                -0.1904184,
                                -0.2435737,
                            ]
                        )
                        * (1 - 0.36 * o)
                    ),
                    self.land,
                ],
                bc_type="natural",
            )
            for s in (-1, 1)
        }

    def pelvis(self, s, t):
        sway = s * sin(pi * t)
        yaw = -s * self.rot * cos(pi * t)
        return V([self.ampl * sway, 0.0, 0.0]), ry(yaw) @ rz(-0.017 * sway), yaw, sway

    def cap(self, s, t, angle):
        state, rot, *_ = self.pelvis(s, t)
        w = self.actor
        j = self.bones[s]
        hip = rot @ (w.b[j] - w.b[0])
        track, y = self.shoe[s].at(angle)
        dx = s * self.width - state[0] - hip[0]
        dz = self.strike - self.step * t + track - hip[2]
        a, b = self.lengths[s]
        f = np.deg2rad(float(self.flex(t)) + (0 if self.run else self.o * 4.21))
        return (
            y
            - hip[1]
            + sqrt(max(0.001, a * a + b * b + 2 * a * b * cos(f) - dx * dx - dz * dz))
        )

    def single(self, s, t, center):
        a = float(self.angles[s](t))
        if t > 1 and not self.run:
            a = float(self.release[s](t - 1))
            if self.name == "lead" and self.step < 0.51:
                a = mix(self.push[s], a, 0.67 + 0.33 * ramp(1.35, 1.77, t))
        z, y = self.shoe[s].at(a)
        u = np.clip((t - self.lift_end) / (2 - self.lift_end), 0, 1)
        flight = np.clip(float(self.walk_swing(u)), 0, 1)
        if self.run:
            flight = float(ramp(0, 1, u))
        elif self.dt < 0.414 or (self.name == "lead" and self.step < 0.44):
            flight = mix(
                flight,
                ramp(0, 1, u),
                1.0 if self.name == "lead" else ramp(0.414, 0.338, self.dt),
            )
        lift = max(0, float(self.clearance(u))) * (1 - 0.33 * self.o)
        if not self.run:
            # At a short shared stride the toe must unload before the
            # horizontal swing. Otherwise the first few mm are dragged.
            unload = (
                1.0
                if self.name == "lead" and self.step < 0.44
                else ramp(0.414, 0.338, self.dt)
            )
            lift += 0.004 * unload * sin(pi * u) ** 0.42
            lift += 0.0056 * sin(pi * ramp(1.9, 2, t)) ** 2
        if self.run:
            lift = 0.116 * sin(pi * u) ** 1.29
        if self.name == "cane":
            lift *= 0.73
        z += self.strike - self.step * t + 2 * self.step * flight
        lateral = s * (self.width + 0.012 * sin(pi * flight))
        return center + V([lateral, 0, z]), 0.0, a, lift

    def sample(self, t):
        phase = t / self.dt
        k = int(phase)
        u = phase - k
        s = 1 if k % 2 == self.reverse else -1
        c = V([0.0, 0.0, self.step * phase])
        base, rot, yaw, sway = self.pelvis(s, u)
        foot = {s: self.single(s, u, c), -s: self.single(-s, u + 1, c)}
        h = self.cap(s, u, foot[s][2])
        if self.run:
            h = float(self.bound[s](u))
        # Keep the ankle goals reachable, with a non-singular knee.
        for sign, j, _ in SIDES:
            pos, _, ang, lift = foot[sign]
            hip = rot @ (self.actor.b[j] - self.actor.b[0])
            dx, _, dz = pos - c - base - hip
            maximum = (
                self.shoe[sign].at(ang)[1]
                + lift
                - hip[1]
                + sqrt(
                    max(
                        0.001,
                        (sum(self.lengths[sign]) - (0.010 if self.run else 0.001)) ** 2
                        - dx**2
                        - dz**2,
                    )
                )
            )
            h = min(h, maximum)
        sc = cos(pi * u) * s
        self.level = h
        self.lateral = base[0]
        self.angles_now = rot
        return (
            c,
            0.0,
            foot,
            1.0,
            sway,
            -sc * (0.54 if self.run else 0.459 - 0.198 * self.o),
            yaw,
        )
