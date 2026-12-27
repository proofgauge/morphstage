"""Local contact, independent wrist and digit curves, then world placement."""

from dataclasses import dataclass
from math import cos, pi, sin

import numpy as np

from anatomy import V, X, Y, Z, normalize, ramp, rx, ry, rz
from grasp import Prop

FPS = 24
CYCLE = 2.12
DRAW = 1.60
KNOB = V([0.0, 76.0, 32.0])
RECEIVE = np.diag([1.0, -1.0, -1.0])


def handover(u):
    return ramp(0.45, 0.69, u), ramp(0.76, 0.99, u)


PAPER = normalize(V([-0.13, 0.73, 0.67]))
ACROSS = normalize(np.cross(PAPER, Y))
ALONG = np.cross(PAPER, ACROSS)


@dataclass
class Frame:
    t: float
    u: float
    hands: list
    skeleton: list
    angles: np.ndarray
    props: list
    squash: float
    gap: float
    clearance: float
    nail: float
    local: np.ndarray


class Sequence:
    def __init__(self, h, pose="write", seconds=4):
        self.h = h
        self.name = pose
        self.prop = Prop(h, pose)
        self.frames = round(FPS * seconds)
        if self.frames < 24:
            raise ValueError("Use at least one second")
        self.rest = self.prop.fit(h)
        self.s = h.scale / 1.06
        self.phase = (h.seed * 0.223) % 6.28
        self.count = 2 if pose in ("pray", "bread", "lamp") else 1
        if pose == "lamp":
            self.knob = Prop(h, "cloth")
            self.catch = self.knob.fit(h)
        self.bind_cache = None

    def stroke(self, t):
        k = t % CYCLE
        a = ramp(0, DRAW, k)
        b = ramp(DRAW, CYCLE, k)
        b = b * b * (3 - 2 * b)
        line = (t - k) / CYCLE + b
        x = 56 * (a - b) + 1.85 * sin(13 * t) + 0.43 * sin(21 * t)
        y = 11.5 * line + 2.5 * sin(14 * t + 0.41) + 0.76 * cos(21 * t)
        return self.s * (ACROSS * x + ALONG * y - PAPER * (5.2 * sin(pi * b)))

    def pose(self, index):
        t = index / FPS
        u = index / (self.frames - 1)
        o = self.prop
        h = self.h
        a = self.rest.copy()
        name = self.name
        s = self.s
        phase = 1.9 * t + self.phase
        b = sin(phase)
        x = cos(phase + 0.33)
        shift = s * V([1.55 * b, 1.35 * x, 1.1 * sin(t * 2.11)])
        R = rz(0.016 * b) @ rx(0.019 * x)
        pivot = V([0.0, 0.0, 0.0])
        center = o.center
        if name == "write":
            # Independent IP and MCP phases, constrained to the same reed.
            a[0, 3] += 0.75 * sin(10.4 * t + 0.3)
            a[0, 2] += 0.24 * sin(9.4 * t)
            a[1, 3] += 0.94 * sin(13 * t)
            a[1, 2] -= 0.29 * sin(13 * t + 0.13)
            a[2, 3] += 0.4 * sin(7.8 * t)
            a[3:, 2] += 0.94 * cos(5 * t)
            R = (
                ry(0.036 * sin(4.1 * t))
                @ rx(0.048 * sin(3.31 * t))
                @ rz(0.04 * sin(2.9 * t))
            )
            pivot = center + o.R[:, 1] * s * 64
            shift = self.stroke(t)
        elif name == "lamp":
            k = ramp(0.035, 0.64, u)
            close, release = handover(u)
            pivot = center
            shift += V([8, 89, 13]) * s * k + Z * (
                s * (12 * sin(k * pi) + 25 * release)
            )
            R = rz(-0.23 * k + 0.016 * b) @ ry(0.036 * x)
            a[:, 3] += 0.34 * b
            a[1:, 2] -= release * 9
        elif name == "cloth":
            k = ramp(0.19, 0.88, u)
            shift += s * V([23 * k, 4 * sin(pi * k), -95 * k])
            pivot = center
            R = rz(0.19 * k + 0.022 * x) @ ry(-0.17 * k)
            k = ramp(0.02, 0.33, u)
            a[3:, 1] += 7 * k - 15 * (1 - k)
            a[3:, 2] -= 17 * (1 - k)
            a[0:3, 3] += 0.36 * x
        elif name == "page":
            k = ramp(0.11, 0.9, u)
            pivot = center + o.R @ V([o.r[0], 0, 0])
            R = ry(-0.93 * k) @ rz(0.105 * b)
            shift += s * V([23 * k, 0, -5 * k])
        elif name == "bread":
            shift -= X * s * 34 * ramp(0.22, 0.85, u)
            pivot = center
            R = rx(0.085 * x)
        elif name == "scroll":
            shift = shift * 0.5 + o.R[:, 0] * (s * 14 * ramp(0.18, 0.87, u))
            R = rx(0.014 * b)
            pivot = center
        elif name == "warm":
            shift += V([16 * sin(2 * t), 12 * x, 9 * cos(2.3 * t)]) * s
            a[:, 2] += 4.8 * np.sin(2.86 * t + np.arange(5) * 0.38)
            R = rz(0.117 * b) @ ry(0.09 * x)
        elif name == "pray":
            shift = Y * 1.68 * b * s
            R = rx(0.015 + 0.032 * b)
        elif name == "relax":
            R = rx(0.19 - 0.29 * ramp(0.0, 0.54, u)) @ rz(0.14 * sin(pi * u))
            for i in range(5):
                lag = 0.13 + 0.038 * i
                a[i, 2:] += V([23, 12]) * (1 - ramp(lag, 0.69 + 0.038 * i, u))
                a[i, 1] += 3 * b
        elif name == "study":
            R = np.eye(3)
            shift = np.zeros(3)
        if self.bind_cache is not None and np.array_equal(a, self.bind_cache[0]):
            _, p, j, pressure, d = self.bind_cache
        else:
            p, j = h.pose(a)
            p, pressure = o.press(h, p)
            d = o.dist(p)
            self.bind_cache = (a.copy(), p, j, pressure, d)
        gap = max((d[h.members[i]].min() for i in o.contacts), default=0.0)
        nail = d[h.skin_count :].min() if len(d) > h.skin_count else 1e4
        trans = pivot + shift - R @ pivot

        def move(v):
            return v @ R.T + trans

        hands = [move(p)]
        sk = [move(j)]
        props = [(move(center), R @ o.R)]
        if name == "lamp":
            # Grip the terminal of a raised ear. The second hand arrives from
            # above. Transfer the weight before the supporting fingers open.
            base = (
                KNOB + V([0, 32 * (1 - ramp(0.02, 0.43, u)), 81 * (1 - close)])
            ) * s + center
            hand, js = h.pose(self.catch)
            offset = (base - center - KNOB * s) @ RECEIVE
            hand, sq = self.knob.press(h, hand + offset)
            q = (hand - self.knob.center) @ RECEIVE + center + KNOB * s
            hands.append(move(q))
            sk.append(move((js - self.knob.center) @ RECEIVE + base))
            dist = self.knob.dist(hand)
            clearance = dist.min()
            nail = min(nail, dist[h.skin_count :].min(initial=1e4))
            away = V([0, -23 * release**2, -71 * release]) * s
            if release > 0:
                raw, j = h.pose(a)
                p, pressure = o.press(h, raw + away)
            hands[0] = move(p)
            sk[0] = move(j + away)
            d = o.dist(p)
            if release > 0:
                gap = 0.0
            if close == 1.0:
                gap = max(
                    gap, max(dist[h.members[i]].min() for i in self.knob.contacts)
                )
            pressure = max(pressure, sq)
            d = np.r_[d, clearance]
        if name == "bread":
            F = np.diag([-1.0, 1.0, 1.0])
            delta = X * s * 152
            hands.append(hands[0] @ F + delta)
            sk.append(sk[0] @ F + delta)
            props.append((props[0][0] @ F + delta, F @ props[0][1]))
        if name == "pray":
            # Cup both hands. The plane of symmetry is tangent to the
            # thickest pads. The mirrored hand is a distinct left surface.
            sep = 2 * p[:, 2].max() + 0.12
            F = np.diag([1.0, 1.0, -1.0])
            hands.append(move(p @ F + sep * Z))
            sk.append(move(j @ F + sep * Z))
        if name == "pray":
            gap = max(sep - 2 * p[m, 2].max() for m in h.members)
        angles = np.stack([a, self.catch if name == "lamp" else a][: len(hands)])
        return Frame(
            t,
            u,
            hands,
            sk,
            angles,
            props,
            pressure,
            float(gap),
            float(d.min()),
            float(nail),
            p,
        )
