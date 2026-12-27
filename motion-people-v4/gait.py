"""Cyclic resampling of measured motion with stance-space constraints."""

from functools import lru_cache
from math import atan, cos, pi, radians, sin, sqrt, tan, tanh
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline

from rig import V, mix, ramp, ry, rz
from stride import Travel


@lru_cache(None)
def recording(key):
    with np.load(Path(__file__).with_name("curves.npz"), allow_pickle=False) as archive:
        return archive[key].astype(float)


@lru_cache(None)
def cycle(key):
    data = recording(key)
    # Remove travel and lateral drift, retain residual acceleration.
    t = np.arange(len(data)) / len(data)
    raw = data.copy()
    raw[:, :3] -= t[:, None] * (data[-1, :3] - data[0, :3]) * (len(data) / (len(data) - 1))
    raw[:, :3] -= raw[:, :3].mean(0)
    # Subtract a periodic splice error, only in the final and initial few samples.
    n = max(4, len(data) // 10)
    slope = (raw[1] - raw[0] + raw[-1] - raw[-2]) / 2
    delta = raw[0] - raw[-1] - slope
    u = np.linspace(0, 1, n + 1)[:-1]
    raw[:n] -= (0.5 * (1 - u) ** 2)[:, None] * delta
    raw[-n:] += (0.5 * (1 - u[::-1]) ** 2)[:, None] * delta
    return CubicSpline(np.r_[t, 1.0], np.vstack([raw, raw[0]]), bc_type="periodic")


class Recorded(Travel):
    def pelvis(self, s, t):
        v = self.read(s, t)
        yaw = -v[6] * 0.85
        sway = sin(pi * t) * s
        return V([v[0] * 0.91, 0.0, 0.0]), ry(yaw) @ rz(-0.016 * sway), yaw, sway

    def read(self, s, t):
        return self.signal(((t + (s < 0) + self.offset) / 2) % 1)

    def __init__(self, w, name, key, T):
        self.signal = cycle(key)
        self.offset = 1 if key == "113_19" else 0
        self.duration = T
        super().__init__(w, name)
        if self.run:
            # Even number of footfalls, close to the recorded gait, at 24 Hz.
            frames = round(24 * T)
            # Choose a sampled number of whole strides. Avoid synchronising
            # airtime to a single frame on short integral strides.
            counts = range(2 * int(T / 0.357 / 2), 2 * int(T / 0.28 / 2) + 2, 2)

            def rate(n):
                phases = np.arange(frames) * n % frames / frames
                flight = ((phases > 0.735) & (phases < 0.984)).mean()
                return (
                    abs(T / n - 0.32)
                    + 0.18 * abs(0.25 - flight)
                    + (0 if 0.2 <= flight <= 0.30 else 5)
                    + (2 if T / n > 0.354 or T / n < 0.294 else 0)
                )

            n = min(counts, key=rate)
            self.speed = 3.2
            self.dt = T / n
            self.step = self.speed * self.dt / w.scale
            self.push_curve = [28, 41, 26.4, 19.4, 19.3, 23, 28]
            self.width = 0.083
            self.plan()
            return
        self.dt = T / (2 * round(T / (1.28 if key == "113_19" else 1.12)))
        self.lift_end = 1.0
        self.pitch = 0.46 if key == "113_19" else (0.47 if key == "74_15" else 0.43)
        self.step = self.pitch / w.scale
        self.speed = self.pitch / self.dt
        self.grade = tan(radians(10)) if key == "74_15" else 0.0
        self.roll = -atan(self.grade)
        self.riser = 0.133 if key == "113_19" else 0.0
        self.rise = (self.riser + self.pitch * self.grade) / w.scale
        self.z0 = 0.064 if self.riser else 0.0
        self.nodes = np.array([[0.0, 0.0], [0.0, self.speed * T]])
        self.count = round(T / self.dt)
        self.width = 0.104 + 0.01 * w.old
        # Determine the pelvis location where the old and new stance caps coincide.
        self.bridge = {}
        for s in [-1, 1]:
            L, _, _ = self.state(s, 0.0)

            def err(z):
                return self.cap_y(s, -z, L, 0) - self.cap_y(-s, -z - self.step, L, -self.rise)

            from scipy.optimize import brentq

            self.bridge[s] = brentq(err, -0.74, 0.1)

    def state(self, s, u):
        v = self.read(s, u)
        lateral = 0.018 * s * sin(pi * u) + 0.39 * v[0]
        rot = ry(-0.038 * tanh(10 * v[6]))
        return (lateral, rot), v, s * sin(pi * u)

    def cap_y(self, s, dz, L, y):
        lat, rot = L
        j = self.bones[s]
        hip = rot @ (self.actor.b[j] - self.actor.b[0])
        a, b = self.lengths[s]
        dx = s * self.width - lat - hip[0]
        return (
            y
            + self.shoe[s].at(0)[1] / cos(self.roll)
            - hip[1]
            + sqrt(
                max(
                    0.001,
                    a * a + b * b + 2 * a * b * cos(radians(8.6)) - dx**2 - (dz - hip[2]) ** 2,
                )
            )
        )

    def single(self, s, t, center):
        pos, yaw, a, lift = super().single(s, t, center)
        u = np.clip((t - self.lift_end) / (2 - self.lift_end), 0, 1)
        obs = self.read(s, t)[15 if s < 0 else 25]
        lift = (0.119 + 0.018 * tanh((obs + 0.67) * 6)) * sin(pi * u) ** 1.23
        pos[2] -= 0.079 * sin(pi * u) ** 2
        return pos, yaw, a, lift

    def sample(self, t):
        if self.run:
            return super().sample(t)
        phase = t / self.dt
        k = int(phase + 1e-9)
        u = max(0.0, phase - k)
        s = 1 if k % 2 == 0 else -1
        L, v, sway = self.state(s, u)
        self.lateral, self.angles_now = L
        z = mix(self.bridge[s], self.step + self.bridge[-s], u) + 0.14 * v[2] * sin(pi * u) ** 2
        center = V([0.0, 0.0, k * self.step + z])
        self.level = self.cap_y(s, -z, L, k * self.rise)
        self.level += sin(pi * u) ** 2 * 0.0009 * tanh(70 * v[1])

        # The floor in these coordinates is evaluated at the ankle projection.
        def anchor(sign, step, ground):
            return V([sign * self.width, ground, step * self.step])

        rear = 15 if s == 1 else 25
        # Use recorded ankle timing and asymmetric clearance. Keep the foot on
        # its tread until its lowest toe can clear the next riser.
        x = ramp(0.18 if self.riser else 0.03, 0.97, u)
        blend = sin(pi * u) ** 2
        x += blend * 0.066 * tanh((v[rear + 1] - 0.02) * 4)
        alt = (0.047 + 0.026 * tanh((v[rear] + 0.765) * 10)) * sin(pi * u) ** 1.12
        swing = k - 1 + 2 * x
        if self.riser:
            height = (k - 1 + ramp(0.0, 0.231, u) + ramp(0.26, 0.575, u)) * self.rise
        else:
            height = swing * self.rise
        alt += 0.007 * sin(pi * u) ** 0.65
        alt = max(alt, self.level - self.cap_y(-s, (2 * x - 1) * self.step - z, L, height))
        foot = {
            s: (anchor(s, k, k * self.rise), 0, self.roll, 0.0),
            -s: (anchor(-s, swing, height), 0, self.roll, alt),
        }
        return center, 0.0, foot, 1.0, sway, -s * cos(pi * u) * 0.26, -v[6] * 0.45


class Incline(Recorded):
    def terrain(self, points):
        z = points[:, 2]
        if self.riser:
            return np.floor((z - self.z0) / self.pitch + 0.5) * self.riser
        return z * self.grade

    def height(self, w, side, j, rot):
        return self.shoe[side].at(0)[1] / cos(self.roll)
