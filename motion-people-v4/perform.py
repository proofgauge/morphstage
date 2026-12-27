"""Recorded action layer for the Body 4.0 cache writer."""

import argparse
from math import atan2, cos, pi, radians, sin, sqrt, tanh
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline

from cues import approach
from gait import Incline, Recorded, recording
from human import Profile
from motion import export
from partners import Take, lift
from rig import V, X, Z, curve, mix, ramp, rx, ry, rz, unit

IDLES = ["Neutral", "Akimbo", "ArmsFolded", "Old", "WalkingStickRight", "ArmsBySide"]
KEYS = {f"wait{i}": [k + "_ID"] for i, k in enumerate(IDLES)}
KEYS.update(
    run=["09_02"],
    lift=["26_11", "26_11"],
    hug=["22_10", "23_10"],
    shoulder=["23_04", "22_04"],
    assist=["20_02", "21_02"],
    slope=["74_15"],
    stairs=["113_19"],
)


class Driver:
    def __init__(self, take, score, case, i, key):
        self.take, self.score, self.case, self.i, self.key = take, score, case, i, key
        self.name = take.name
        self.w = score.actor
        self.T = take.frames / 24
        self.motion = score.clips[0].walk
        self.cycles = max(1, round(self.T / 5.6), int(np.ceil(self.T / 7.65)))
        raw = recording(key)
        if self.name == "wait":
            # Select a recorded transfer between stable, separated extrema.
            span = min(199, len(raw) // 2)
            j = np.argmax(np.abs(raw[span:, 0] - raw[:-span, 0]))
            raw = raw[j : j + span + 1]
        self.center = (raw.max(0) + raw.min(0)) / 2
        self.radius = np.maximum(0.0005, np.ptp(raw, axis=0) * 0.5)
        self.curve = CubicSpline(np.linspace(0, 1, len(raw)), raw)

    def sample(self, index):
        t = index / 24
        phase = index / self.take.frames * self.cycles % 1.0
        wave = 0.5 - 0.5 * cos(2 * pi * phase)
        self.clock = wave * (1.71 if self.name in ("lift", "hug") else self.T / self.cycles * 0.57)
        if self.motion:
            self.v = self.motion.signal((t / self.motion.dt / 2 + self.motion.offset / 2) % 1.0)
        else:
            self.v = self.curve(wave)
        self.dev = self.v - self.center
        self.weight = self.dev[0] / self.radius[0]
        if self.name == "lift":
            progress = (self.v[1] - self.center[1]) / self.radius[1]
            self.descent = (1 - progress) * 0.5
            # Map the recorded recovery only to the lift. The approach is
            # constrained independently while the child's feet still bear load.
            # Use the actual vertical recovery to pace the crouch and lift.
            self.u = 0.035 + 0.712 * (
                0.8 * wave + 0.2 * (1 - self.descent) * ramp(0.43, 0.80, wave)
            )
        elif self.name in ("hug", "shoulder"):
            self.u = 0.027 + 0.962 * phase
        else:
            self.u = wave
        return self.u

    def spine(self, root, trunk, pelvis, lean, tilt, hunt):
        v, d = self.v, self.dev
        if self.name == "wait":
            shift = self.weight
            root[0] = 0.037 * shift
            root[2] = -0.009 + 0.006 * tanh(d[2] * 53)
            pelvis = ry(-d[6] * 0.22) @ rz(0.004 * shift)
            lean += 0.024 * tanh(10 * d[4])
            trunk = ry(-0.4 * d[5]) @ rx(lean) @ rz(-0.7 * d[3])
            hunt += (0.085 if self.case == "wait4" else 0.22) * tanh(19 * d[7])
        elif self.motion:
            lean = (0.21 if self.i else 0.026) + 0.047 * tanh(6 * d[4])
            if self.name == "run":
                lean = self.v[4]
            trunk = ry(-0.7 * v[5]) @ rx(lean) @ rz(-0.51 * v[3])
            tilt = 0.074 + 0.28 * d[4]
            hunt = -0.32 * v[5]
        elif self.name == "lift":
            if not self.i:
                root[0] += 0.45 * d[0]
                tilt += 0.14 * self.descent
            else:
                tilt -= 0.16
        else:
            strength = 0.22 if self.name == "shoulder" else 0.05
            root[0] += strength * 0.078 * tanh(8 * d[0])
            root[2] += strength * 0.048 * tanh(8 * d[2])
            trunk = trunk @ ry(-strength * d[5]) @ rz(-0.14 * d[3]) @ rx(strength * d[4])
            hunt += (0.12 if self.name == "shoulder" else 0.42) * tanh(d[7] * 6)
        return root, trunk, pelvis, lean, tilt, hunt

    def height(self, y, c, goals):
        if self.name == "lift" and self.i == 0:
            return y + 0.008 * ramp(0.18, 0.01, self.u)
        return y

    def arm(self, s, p, j, l1, l2, target, pole, pitch, act, angle, roll, curl):
        k = 9 if s < 0 else 19
        a, b = self.v[k : k + 3], self.v[k + 3 : k + 6]
        hand = l1 * a + l2 * b
        if self.name == "run":
            elbow = radians(np.clip(np.degrees(np.arccos(np.clip(a @ b, -1.0, 1.0))), 76, 103))
            reach = sqrt(l1 * l1 + l2 * l2 + 2 * l1 * l2 * cos(elbow))
            theta = 0.04 + 0.92 * atan2(hand[2], -hand[1])
            theta = np.clip(theta, -0.21, 1.28)
            target = p[j] + reach * unit(
                V([s * (0.19 + 0.06 * cos(theta)), -cos(theta), sin(theta)])
            )
            pole = V([s * 0.35, -sin(theta), -cos(theta)])
            pitch = theta + 0.85
        if self.name == "wait":
            if self.case == "wait5":
                target = p[j] + V(
                    [
                        s * (0.068 + 0.024 * tanh(a[0])),
                        -0.472 + 0.007 * self.weight,
                        0.055 + 0.063 * hand[2] + s * 0.017 * self.weight,
                    ]
                )
                pitch, angle, roll, curl = (
                    0.21 + 0.07 * self.weight,
                    -s * 0.09,
                    0.1,
                    0.22 + 0.068 * self.weight,
                )
            elif self.case == "wait2":
                if s < 0:
                    target = p[0] + V([0.057, 0.312 + 0.002 * self.weight, 0.225])
                    pole = V([-1.43, -1.13, -0.086])
                    pitch, angle, roll, curl = 2.22, 2.22, 0.22, 0.29
                else:
                    target = p[0] + V([-0.05, 0.372 + 0.002 * self.weight, 0.311])
                    pole = V([1.29, -1.23, 0.72])
                    pitch, angle, roll, curl = 1.62, -1.72, 0.35, 0.20
            else:
                target[1] += 0.008 * tanh(self.dev[k + 5] * 21)
                if self.case not in ("wait0", "wait3", "wait4"):
                    curl += 0.09 * self.weight
        if self.name == "walk" or (self.name == "assist" and (s < 0) != bool(self.i)):
            target = p[j] + V(
                [s * 0.082, -0.448 + 0.035 * hand[1], 0.043 + 0.28 * tanh(hand[2] * 2.1)]
            )
            act, pitch, curl, roll, angle = 1.0, 0.24 + hand[2], 0.23, 0.06, 0.0
        if self.name == "hug" and s > 0:
            pole[0] += 0.94 * ramp(0.7, 1, approach(self.u))
        if self.name == "hug" and s < 0:
            pole[0] -= 0.85 * ramp(0.7, 1, approach(self.u))
        if self.name == "assist":
            if self.i and s < 0:
                pole = V([-0.2, -1, 0.25])
            if not self.i and s > 0:
                pole = V([0.23, -0.55, -1.09])
        return target, pole, pitch, act, angle, roll, curl

    def finish(self, w, skin, p):
        if self.case == "wait2":
            from touch import press

            a = (w, skin, p)
            press(a, a, -1, ("arm", 1), unit(V([-0.85, 0.2, -0.29])))
            press(a, a, 1, ("arm", -1), unit(V([0, 0.96, 0.42])))


class Capture(Take):
    def __init__(self, case, seconds=6.0, height=None, other=None, profile=None):
        if case not in KEYS or not 3 <= seconds <= 20:
            raise ValueError("Expected a listed action and 3..20 seconds")
        wait = case.startswith("wait")
        name = "wait" if wait else "walk" if case in ("stairs", "slope") else case
        self.case = case
        if profile is None:
            age, shape = {
                "wait5": (8, "man"),
                "wait4": (80, "man"),
                "wait3": (28, "woman"),
                "lift": (31, "mother"),
            }.get(case, (25, "man"))
            profile = Profile(
                age,
                shape,
                height
                if height is not None or case in ("lift", "wait3", "wait4", "wait5")
                else 1.70,
            )
        second = (
            Profile(32, "man", other or profile.height) if case in ("shoulder", "hug") else None
        )
        super().__init__(
            name, seconds, profile, second, wait=int(case[-1]) if wait else 0, hem=False
        )
        if case == "shoulder":
            self.width = 0.461 * self.scale
        if case == "assist":
            self.width = 0.664 * self.scale
        for i, (tr, key) in enumerate(zip(self.tracks, KEYS[case])):
            if tr.clips[0].walk:
                cls = Incline if name == "walk" else Recorded
                tr.clips[0].walk = cls(tr.actor, name, key, self.frames / 24)
            tr.driver = Driver(self, tr, case, i, key)

    def offset(self, t, u):
        if self.name == "assist":
            return X * self.width - Z * 0.126
        if self.name == "lift":
            a = lift(u)
            shift = super().offset(0, u)
            shift[2] -= 0.004 * a
            return shift
        return super().offset(t, u)

    def connect(self, frames, audit=False):
        if self.name != "lift":
            result = super().connect(frames, audit)
            if not audit and self.name in ("hug", "assist", "shoulder"):
                from contact_fit import settle
                from partners import surfaces

                people = [surfaces(sc, f) for sc, f in zip(self.tracks, frames)]
                for i, s, key, n, effort, both in self.links(frames[0].progress):
                    if effort > 0.9 and (self.name != "assist" or i):
                        area = {"hug": "back", "assist": "support", "shoulder": "upper"}[self.name]
                        settle(people[i], people[1 - i], s, area, ramp(0.9, 1.0, effort))
                        from touch import press

                        press(people[i], people[1 - i], s, key, n, ramp(0.9, 1.0, effort))
            return result
        adult, child = frames
        c = adult.joints[0].copy()
        spine = adult.joints[4] - c
        a = ramp(0.394, 0.69, adult.progress)
        R = rx((-radians(10) - atan2(spine[2], spine[1])) * a)
        if audit:
            # Evaluate against the same co-moving normals as in the solve.
            self.auditing = adult.contact_frame
            try:
                return super().connect(frames, True)
            finally:
                self.auditing = None
        result = super().connect(frames, False)
        adult.contact_frame = R
        # Co-rotate the held child and both arms. Blend over the adult sacrum.
        for v in (child.body, child.joints, adult.joints[1:56]):
            v[:] = (v - c) @ R.T + c
        wt = np.where(
            (self.w.labels >= 8) & (self.w.labels < 56), 1.0, curve(0.82, 1.03, self.w.v[:, 1])
        )
        adult.body += (((adult.body - c) @ R.T + c) - adult.body) * wt[:, None]
        return result

    def wrist(self, score, s, p, t, u):
        i = int(score is self.b)
        a = approach(u)
        if self.name == "shoulder" and i == 0 and s == 1:
            h = self.b.actor.scale
            pos = V(
                [
                    (
                        0.274
                        + 0.012 * (1 - a)
                        + 0.076
                        * (1 - a) ** 2
                        * ramp(0.0, 0.18, self.w.height - self.b.actor.height)
                    )
                    * h,
                    (1.341 - 0.176 * (1 - a)) * h,
                    self.width - (0.068 + 0.131 * (1 - a)) * h,
                ]
            )
            return pos / self.w.scale - p[0], 1.58, -0.20, 0.02, 0.14, 0.33, 1.0
        if self.name == "hug":
            goal, pitch, angle, roll, curl, opp, act = super().wrist(score, s, p, t, u)
            reach = ramp(0.81, 1, a)
            if s < 0:
                goal += reach * V([0.108, -0.012, 0.009])
                pitch = mix(pitch, 0.57, reach)
                angle = mix(angle, 1.45, reach)
            else:
                goal += reach * V([-0.112, 0.014, 0.023])
                pitch = mix(pitch, 1.68, reach)
                angle = mix(angle, -1.22, reach)
            return goal, pitch, angle, roll, mix(curl, 0.108, reach), opp, act
        if self.name == "assist" and s == (1 - 2 * i):
            k = self.scale
            here = p[0, 2] * score.actor.scale
            tr = self.a.clips[0].walk
            if i:
                pos = V(
                    [
                        (0.282 + tr.lateral) * self.w.scale,
                        (tr.level + 0.378) * self.w.scale,
                        here + 0.003,
                    ]
                )
                return (
                    (pos - self.offset(t, u)) / score.actor.scale - p[0],
                    1.69,
                    -1.04,
                    -1.03,
                    0.18,
                    0.34,
                    1.0,
                )
            return V([self.width / k - 0.079, 0.213, -0.277]), 1.57, 1.11, 0.0, 0.27, 0.32, 1.0
        return super().wrist(score, s, p, t, u)

    def verify(self, tracks, results, bad):
        from examine import inspect_take

        inspect_take(self, tracks, results, bad)

    def links(self, u):
        if self.name == "shoulder":
            return [(0, 1, ("upper", -1), unit(X - 0.41 * Z), approach(u), False)]
        links = super().links(u)
        if getattr(self, "auditing", None) is not None:
            return [(i, s, key, self.auditing @ n, e, b) for i, s, key, n, e, b in links]
        return links


def action(name="wait0", seconds=6.0):
    return Capture(name, seconds)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("name", choices=KEYS)
    ap.add_argument("out", type=Path)
    ap.add_argument("--seconds", type=float, default=6.0)
    ap.add_argument("--height", type=float)
    ap.add_argument("--other", type=float)
    args = ap.parse_args()
    take = Capture(args.name, args.seconds, args.height, args.other)
    print(export(take, args.out, args.out.with_suffix(".csv"))[0])
