"""Foot locks, alternating support and terrain-aware swing, sampled at 24 Hz."""

from dataclasses import dataclass
from math import sin, cos, atan2, pi, sqrt, radians
from functools import lru_cache
import numpy as np
from scipy.interpolate import CubicHermiteSpline
from scipy.optimize import brentq, minimize
from scipy.spatial.transform import Rotation as R

from ground import WIDTH, STRIDE, RATE, SINK, Course, Sole, Line, blocked
from rig import Body, SIDES, V, X, UP, Z, unit, smooth, mix, ramp, align, rx, ry, rz
from human import Profile

FPS = 24


@dataclass(frozen=True)
class Person:
    age: int = 26
    height: float = 1.70
    kg: float = 68
    shape: str = "adult"
    load: float = 0
    cane: bool = False

    def __post_init__(self):
        if (
            not 18 <= self.age <= 100
            or not 1.35 <= self.height <= 2.05
            or not 35 <= self.kg <= 145
            or not 0 <= self.load <= 30
        ):
            raise ValueError("adult profile or load outside range")


@lru_cache(maxsize=6)
def body(person, gnm):
    return Body(
        person.height,
        person.age,
        person.kg,
        4,
        gnm,
        Profile(person.age, person.shape, person.height),
    )


def solve(b, p, r, j, goal, pole, base):
    a, c = np.diff(b[j : j + 3], axis=0)
    d = goal - p[j]
    length = np.linalg.norm(d)
    n = d / max(1e-10, length)
    span = min(length, np.linalg.norm(a) + np.linalg.norm(c) - 0.00011)
    u = (a @ a - c @ c + span**2) / (2 * span)
    h = sqrt(max(0.0, a @ a - u * u))
    p[j + 1] = p[j] + n * u + h * unit(pole - n * (pole @ n))
    p[j + 2] = p[j] + n * span
    for k, v in ((j, a), (j + 1, c)):
        r[k] = align(base @ v, p[k + 1] - p[k]) @ base


def smooth_height(preferred, lower):
    # A short convex obstacle problem: no smoothing across a stance boundary.
    # Penalize changes in vertical velocity and acceleration. Pad both ends
    # by one stationary sample so that takeoff and landing are quiet.
    y = np.array(preferred)
    eye = np.eye(len(y))
    ext = eye[[0, *range(len(y)), len(y) - 1]]
    h = eye.copy()
    for order, weight in ((2, 8.0), (3, 10.0)):
        d = np.diff(ext, n=order, axis=0)
        h += weight * d.T @ d
    bounds = [(a, None) for a in lower]
    bounds[0] = (y[0], y[0])
    bounds[-1] = (y[-1], y[-1])
    result = minimize(
        lambda x: (x @ h @ x * 0.5 - x @ y, h @ x - y),
        np.maximum(y, lower),
        jac=True,
        bounds=bounds,
        method="L-BFGS-B",
        options=dict(ftol=1e-13, gtol=1e-9, maxiter=600),
    )
    if not result.success:
        blocked("足の軌道")
    return result.x


@dataclass
class Frame:
    p: np.ndarray
    r: np.ndarray
    contacts: dict
    focus: np.ndarray
    hands: dict
    cane: np.ndarray | None = None
    skin: np.ndarray | None = None
    pack: tuple | None = None


class Walk:
    def __init__(
        self,
        ground,
        path,
        person=Person(),
        *,
        sideways=False,
        paired=None,
        gate=None,
        rest=None,
        brace=False,
        gnm=None,
        marks=None,
        schedule=None
    ):
        self.ground, self.person = ground, person
        self.sideways, self.gate = sideways, gate
        self.w = w = body(person, gnm)
        self.b = b = w.b * w.scale
        self.sole = {s: Sole(w, s, j) for s, j, _ in SIDES}
        self.lens = {
            s: np.linalg.norm(np.diff(b[j : j + 3], axis=0), axis=1)
            for s, j, _ in SIDES
        }
        self.line = Line(path)
        self.sink = SINK[ground.material]
        dry = STRIDE * 0.5 * w.scale * (1 - 0.22 * w.old - 0.005 * person.load)
        spacing = dry * (1 - 15 * self.sink)
        if self.sink and self.line.length > dry:
            # Keep a shorter step even when rounding both stride counts
            # would otherwise produce an identical set of footprints.
            count = int(np.ceil(self.line.length / dry)) + 1
            spacing = min(spacing, self.line.length / (count - 1.0e-8))
        self.marks = marks if marks is not None else self.line.stations(ground, spacing)
        self.paired = sideways or (person.age >= 67 if paired is None else paired)
        self.spread = WIDTH * w.scale * (1 + 0.079 * w.old)
        if sideways:
            self.spread = min(self.spread, 0.186)

        def plant(s, i):
            return self.sole[s].fit(
                ground, self.line, self.marks[i], self.spread, sideways
            )

        feet = {s: plant(s, 0) for s in (-1, 1)}
        self.states = [feet]
        self.moving = []
        self.rests = []
        durations = []
        swing = 1
        for i in range(1, len(self.marks)):
            for _ in range(2 if self.paired or i == len(self.marks) - 1 else 1):
                dst = plant(swing, i)
                rise = dst.aim[1] - feet[-swing].aim[1]
                if abs(rise) > 0.18 * w.scale:
                    blocked("段が高すぎる")
                feet = {**feet, swing: dst}
                self.states.append(feet)
                self.moving.append(swing)
                swing = -swing
                effort = 1 + 0.4 * w.old + 0.011 * person.load + 7 * self.sink
                effort += 2.6 * abs(rise) + 0.25 * sideways + 0.08 * self.paired
                duration = round(FPS * effort / (2 * RATE))
                durations.append(duration)
                self.rests.append(0)
            if i == rest:
                self.rests[-1] = round(0.88 * FPS)
        if schedule is not None:
            durations, pauses = schedule
            self.rests = list(pauses)
        self.schedule = (durations, self.rests)
        self.ends = np.cumsum([0, *np.add(durations, self.rests)])
        self.frames = int(self.ends[-1]) + 1
        self.targets = [self.transfer(pair) for pair in self.states]
        data = np.array(self.targets)
        data[:, 3] = np.unwrap(data[:, 3])
        v = np.zeros_like(data)
        for i in range(1, len(data) - 1):
            if not self.rests[i - 1]:
                v[i, :4] = (data[i + 1, :4] - data[i - 1, :4]) / (
                    durations[i] + durations[i - 1]
                )
        self.curves = [
            CubicHermiteSpline([0, n], data[i : i + 2], v[i : i + 2])
            for i, n in enumerate(durations)
        ]
        self.brace = None
        if brace:
            if rest is None or not sideways:
                raise ValueError("side rest required")
            idx = self.rests.index(max(self.rests))
            c, yaw = self.line.at(self.marks[rest])
            shelf = c + ry(yaw) @ V([-0.373, 0.0, 0.139])
            shelf[1] = ground(*shelf[::2]) + 1.049 * w.scale
            self.brace = (
                shelf,
                self.ends[idx + 1] - self.rests[idx],
                self.ends[idx + 1],
            )
        self.steps = [self.swing(i) for i in range(len(self.moving))]

    def leg_y(self, s, dx, dz, flex):
        a, b = self.lens[s]
        sq = a * a + b * b + 2 * a * b * cos(radians(flex)) - dx * dx - dz * dz
        if sq < 0.02:
            blocked("脚の届く距離を超える")
        return sqrt(sq)

    def level(self, s, j, ankle, root, pelvis, flex):
        hip = pelvis @ (self.b[j] - self.b[0])
        delta = root + hip - ankle
        return ankle[1] - hip[1] + self.leg_y(s, *delta[::2], flex)

    def transfer(self, pair):
        # The height demanded by each leg must be identical at load transfer.
        # Bias the centre downhill, then solve the remaining difference by roll.
        right, left = pair[1], pair[-1]
        delta = right.ankle - left.ankle
        yaw = left.yaw + 0.5 * atan2(
            sin(right.yaw - left.yaw), cos(right.yaw - left.yaw)
        )
        stride = delta @ ry(yaw)[:, 2]
        yaw -= 0.19 * stride
        root = 0.5 * (right.ankle + left.ankle)
        if abs(right.station - left.station) > 0.02:
            direction = unit((right.aim - left.aim) * V([1.0, 0.0, 1.0]))
            root -= (
                direction
                * delta[1]
                * min(1.4, 0.481 / max(0.1, abs(right.station - left.station)))
            )
        root[1] = 0.0

        def difference(theta):
            rot = ry(yaw) @ rz(theta)
            return self.level(1, 60, right.ankle, root, rot, 10) - self.level(
                -1, 56, left.ankle, root, rot, 10
            )

        if difference(-0.5) * difference(0.5) > 0:
            blocked("重心を移せない段")
        return [*root, yaw, brentq(difference, -0.5, 0.5)]

    def swing(self, i):
        n = self.schedule[0][i]
        s = self.moving[i]
        support = -s
        l, j = (56, 60) if s > 0 else (60, 56)
        a, b = self.states[i][s], self.states[i + 1][s]
        fixed = self.states[i][support]
        diff = b.aim[1] - fixed.aim[1]
        relative = R.from_matrix(a.rotation.T @ b.rotation).as_rotvec()
        frames = []
        desired, obstacle = [], []
        for k in range(n + 1):
            u = k / n
            bell = sin(pi * u) ** 2
            x, y, z, yaw, roll = self.curves[i](k)
            pelvis = ry(yaw) @ rz(roll)
            root = V([x, y, z])
            root += (
                ry(yaw)[:, 0] * support * bell * (0.031 if not self.sideways else 0.016)
            )
            # Early loaded bend, mid-stance extension, anticipation of the rise.
            flex = (
                10
                + 3.62 * sin(2 * pi * u) * sin(pi * u)
                + min(1.55, 12 * abs(diff)) * bell
            )
            root[1] = self.level(support, l, fixed.ankle, root, pelvis, flex)
            q = smooth(u)
            ankle = mix(a.ankle, b.ankle, q)
            turn = a.rotation @ R.from_rotvec(relative * q).as_matrix()
            pitch = (0.21 * sin(2 * pi * u) + 0.057) * bell * (1 - 0.74 * self.sideways)
            turn = turn @ rx(pitch)
            hip = root + pelvis @ (self.b[j] - self.b[0])
            dx, dz = (hip - ankle)[::2]
            low = hip[1] - self.leg_y(s, dx, dz, 8)
            clearance = self.sole[s].lift(self.ground, ankle, turn) + 0.0002

            # Optimize in flexion space. Equal vertical increments close to a
            # straight leg would give a discontinuous-looking knee velocity.
            def angle_at(y):
                first, second = self.lens[s]
                ratio = (
                    (hip[1] - y) ** 2 + dx * dx + dz * dz - first**2 - second**2
                ) / (2 * first * second)
                return np.degrees(np.arccos(np.clip(ratio, -1.0, 1.0)))

            obstacle.append(angle_at(max(low, clearance + 0.012 * bell)))
            h = (
                0.105
                - 0.021 * self.w.old
                + 0.46 * abs(b.aim[1] - a.aim[1])
                + 0.009 * self.sideways
            ) * self.w.scale
            soft = 10.0 + (51.0 + 78.0 * abs(diff) - 6.0 * self.w.old) * bell
            goal = mix(soft, angle_at(ankle[1] + h * bell), 0.26 * bell)
            desired.append(goal)
            feet = {s: (ankle, turn), support: (fixed.ankle, fixed.rotation)}
            contacts = {support: fixed}
            if k in (0, n):
                contacts[s] = b if k else a
            frames.append((root, pelvis, feet, contacts, yaw, u))
        for pose, angle in zip(frames, smooth_height(desired, obstacle)):
            hip = pose[0] + pose[1] @ (self.b[j] - self.b[0])
            ankle = pose[2][s][0]
            ankle[1] = hip[1] - self.leg_y(s, *(hip - ankle)[::2], angle)
        return frames

    def index(self, f):
        if not 0 <= f < self.frames:
            raise IndexError(f)
        i = min(len(self.steps) - 1, np.searchsorted(self.ends, f, side="right") - 1)
        return i, min(f - self.ends[i], len(self.steps[i]) - 1)

    def gaze(self, i, u):
        def look(k):
            return self.states[k + 1][self.moving[k]].aim

        return mix(look(i), look(min(i + 1, len(self.steps) - 1)), ramp(0.57, 0.97, u))

    def pose(self, f):
        i, k = self.index(f)
        root, pelvis, feet, contacts, yaw, u = self.steps[i][k]
        b = self.b
        p, r = np.zeros_like(b), np.repeat(np.eye(3)[None], len(b), axis=0)
        p[0], r[0] = root, pelvis
        base = ry(yaw)
        for s, j, arm in SIDES:
            p[j] = root + pelvis @ (b[j] - b[0])
            ankle, rot = feet[s]
            solve(b, p, r, j, ankle, np.cross(ankle - p[j], rot[:, 0]), ry(yaw))
            if np.linalg.norm(ankle - p[j + 2]) > 1.0e-6:
                blocked("遊脚の長さ")
            r[j + 2] = r[j + 3] = rot
            p[j + 3] = ankle + rot @ (b[j + 3] - b[j + 2])
        frame = Frame(p, r, contacts, self.gaze(i, u), {})
        self.trunk(frame, f, base, i, u)
        return frame

    def stick(self, i, u, frame, base):
        w = self.w

        def landing(k):
            # Follow the positive track in time, planting on the opposite side.
            d = self.states[k][-1 if self.sideways else 1].station
            mid, yaw = self.line.at(d)
            tip = mid + ry(yaw) @ (
                V([-0.192 * w.scale, 0.0, -0.122])
                if self.sideways
                else V([-0.31 * w.scale, 0.0, 0.074])
            )
            tip[1] = self.ground(*tip[::2]) - self.sink
            return tip

        a = landing(i)
        b = landing(i + 1)
        q = ramp(0.015, 0.96, u)
        tip = mix(a, b, q)
        tip[1] += (
            ((0.137 if self.sideways else 0.063) + abs(a[1] - b[1]) * 0.53)
            * sin(pi * q) ** 1.35
            * (np.linalg.norm(a - b) > 0.001)
        )
        target = frame.p[0] + base @ V([-0.282, 0.0, 0.261]) * w.scale
        span = target - tip
        span[1] = 0.0
        length = 1.036 * w.scale
        span[1] = sqrt(max(0.12, length**2 - span @ span))
        ideal = unit(span)
        direction = ideal
        reach = 0.935 * np.linalg.norm(np.diff(self.b[9:12], axis=0), axis=1).sum()
        # Intersect the pole sphere with the reachable wrist sphere.
        # Re-evaluate the effective shoulder for the rotating palm offset.
        for _ in range(5):
            hand = (
                align(base @ UP, direction)
                @ base
                @ rx(-pi / 2)
                @ align(V([-0.09, -0.405, 1.0]), Z)
            )
            offset = hand @ V([0.035, -0.085, 0.0]) * w.scale
            shoulder = frame.p[9] + offset - tip
            d = np.linalg.norm(shoulder)
            axis = shoulder / d
            edge = (length**2 + d * d - reach**2) / (2 * length * d)
            cone = np.arccos(np.clip(edge, -1.0, 1.0))
            desired = np.arccos(np.clip(axis @ ideal, -1.0, 1.0))
            angle = max(
                0.0, desired - np.logaddexp(0.0, (desired - cone) * 40.0) / 40.0
            )
            tangent = unit(ideal - axis * (axis @ ideal))
            direction = axis * cos(angle) + tangent * sin(angle)
        center = tip + length * direction
        wrist = center - offset
        frame.cane = V([tip, center])
        return wrist, hand

    def arm(self, frame, s, target, hand, grasp):
        a = 8 if s < 0 else 32
        p, r = frame.p, frame.r
        base = r[3]
        solve(self.b, p, r, a + 1, target, base @ V([s * 0.68, -0.94, -1.18]), base)
        r[a + 3 : a + 24] = hand @ self.w.hands[s].axes.T
        p[a + 4 : a + 24] = (
            p[a + 3] + (self.b[a + 4 : a + 24] - self.b[a + 3]) @ r[a + 3].T
        )
        frame.hands[s] = grasp

    def trunk(self, frame, f, base, i, u):
        b, p, r = self.b, frame.p, frame.r
        w = self.w
        s = self.moving[i]
        ahead = self.states[i + 1][s].aim[1] - self.states[i][-s].aim[1]
        lead = (p[62] - p[58]) @ base[:, 2]
        bend = 0.0
        if self.gate is not None:
            station = (p[0] - self.gate[0]) @ self.gate[1]
            bend = ramp(-1.26, -0.46, station) * ramp(0.69, 0.12, station)
        lean = 0.068 + 0.143 * w.old + 0.008 * self.person.load + 0.72 * bend
        lean += 0.78 * max(ahead, -0.024) * sin(pi * u) ** 2
        twist = 0.243 * lead
        reach = 0.0
        if self.brace:
            shelf, lo, hi = self.brace
            reach = ramp(lo - 25, lo - 7, f) * ramp(hi + 17, hi + 1, f)
            lean += 0.15 * reach
        for j in (1, 2, 3):
            phase = j / 3
            # Counter-rotate the spine while keeping the hip sockets on the pelvis.
            r[j] = (
                base
                @ ry(twist * phase)
                @ rx(lean * (0.37 + 0.63 * phase))
                @ rz(-0.025 * sin(f * 0.19))
            )
            p[j] = p[j - 1] + r[j - 1] @ (b[j] - b[j - 1])
        p[4] = p[3] + r[3] @ (b[4] - b[3])
        look = base.T @ (frame.focus - p[4])
        glance = 0.53 * sin(pi * u) ** 2
        tilt = atan2(-look[1], max(0.08, np.hypot(*look[::2])))
        azimuth = np.clip(atan2(look[0], max(0.292, look[2])), -1.0, 1.0)
        nod = 0.163 + 0.12 * w.old + 0.72 * bend + glance * (0.49 * tilt - 0.18)
        r[4] = base @ ry(azimuth * glance * 0.44) @ rx(0.58 * nod + 0.42 * lean)
        r[5] = base @ ry(azimuth * glance) @ rx(nod)
        p[5] = p[4] + r[4] @ (b[5] - b[4])
        for j in (6, 7):
            p[j] = p[5] + r[5] @ (b[j] - b[5])
            r[j] = align(r[5] @ Z, frame.focus - p[j]) @ r[5]
        for s, j, a in SIDES:
            p[a] = p[3] + r[3] @ (b[a] - b[3])
            r[a] = r[3]
            p[a + 1] = p[a] + r[3] @ (b[a + 1] - b[a] + X * 0.023 * s * w.scale)
            opposition = -s * lead * (0.93 - 0.26 * w.old)
            # A second, smaller lateral balance response for side-stepping.
            spread = (
                0.245
                + 0.077 * w.bulk
                + self.sideways
                * (0.33 - 0.76 * ((p[62] - p[58]) @ base[:, 0] - self.spread))
            )
            angle = opposition + 0.062
            upper = unit(V([s * spread, -cos(angle), sin(angle) - 0.163]))
            lower = unit(V([s * 0.024, -cos(angle + 0.245), sin(angle + 0.245)]))
            l, h = np.linalg.norm(np.diff(b[a + 1 : a + 4], axis=0), axis=1)
            target = p[a + 1] + base @ (l * upper + h * lower)
            hand = base @ rx(-angle - 0.273)
            grasp = (0.225, 0.16)
            if self.person.cane and s == -1:
                target, hand = self.stick(i, u, frame, base)
                grasp = (0.94, 0.77)
            if reach and s == 1:
                touch = shelf + base @ V([-0.025, 0.031, -0.059]) * w.scale
                target = mix(target, touch, reach)
                hand = (
                    base
                    @ rx(-mix(angle + 0.273, pi / 2 - 0.124, reach))
                    @ ry(-1.524 * reach)
                )
                grasp = (0.19 - 0.063 * reach, 0.1)
            self.arm(frame, s, target, hand, grasp)
        if self.person.load:
            frame.pack = (p[3] + r[3] @ V([0.0, -0.04, -0.17]) * w.scale, r[3])

    def finish(self, frame, f):
        w = self.w
        p, r = frame.p, frame.r
        v = w.deform(p / w.scale, r, frame.hands, 0.45, 0.63, "steps") * w.scale
        if frame.cane is not None:
            tip, center = frame.cane
            ids = w.hands[-1].dst
            q = v[ids] - tip
            axis = unit(center - tip)
            radial = q - np.outer(q @ axis, axis)
            rho = np.linalg.norm(radial, axis=1)
            v[ids] += (
                radial
                * np.maximum(0.0, 0.0188 * w.scale / np.maximum(rho, 0.0001) - 1.0)[
                    :, None
                ]
            )
        if self.brace:
            shelf, lo, hi = self.brace
            ids = w.hands[1].dst
            q = v[ids]
            d = q - shelf
            mask = (abs(d[:, 0]) < 0.149) & (abs(d[:, 2]) < 0.158)
            if np.any(mask):
                amount = ramp(lo - 14, lo - 4, f) * ramp(hi + 12, hi + 3, f)
                # Roll the thumb out from under the palm before loading it.
                thumb = (w.labels[ids] >= 36) & (w.labels[ids] < 40)
                travel = np.maximum(0.0, -(d[:, 1] - 0.008))
                q[thumb, 1] += amount * travel[thumb]
                q[thumb, 2] -= amount * 0.38 * travel[thumb]
                on_top = mask & ~thumb & (w.labels[ids] >= 35)
                if on_top.any():
                    q[mask, 1] -= (
                        np.clip(d[on_top, 1].min() + 0.002, -0.006, 0.012) * amount
                    )
                q[mask, 1] = np.maximum(q[mask, 1], shelf[1] + 0.0001)
                v[ids] = q
        frame.skin = v
        return frame

    def sample(self, f, skin=False):
        frame = self.pose(f)
        return self.finish(frame, f) if skin else frame


def walk(name="up", steps=6, person=Person(), gnm=None):
    return Walk(
        Course(name),
        [(0, 0), (0, Course.pitch * steps)],
        person,
        sideways=name == "rock",
        rest=steps // 2 if name == "rock" else None,
        brace=name == "rock",
        gnm=gnm,
    )


def ground(x, y):
    """Default horizontal coordinates in the card correspond to world X,Z."""
    return float(Course("up")(x, y))
