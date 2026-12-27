"""Synchronous two-actor tracks. Fit contacts after transforming both meshes."""

from math import pi, sin, cos
import numpy as np
from rig import V, UP, X, Z, ry, rx, ramp, mix, unit, Body
from human import Profile
from score import Score
from cues import approach
from touch import gap, press, move

PAIR = ("lead", "lift", "assist", "hug", "handshake", "shoulder", "water")


def actor(age, shape="adult", height=None, seed=4):
    return Body(profile=Profile(age, shape, height), seed=seed)


def surfaces(score, f):
    return score.actor, f.body, f.joints


def lift(u):
    return ramp(0.229, 0.686, u)


class Take:
    def __init__(
        self, name, seconds, profile=None, second=None, speed=None, gesture=None
    ):
        self.name = name
        if profile is None:
            profile = (
                Profile(31, "mother")
                if name in ("lift", "lead")
                else (
                    Profile(78, "man") if name == "cane" else Profile(25, "adult", 1.70)
                )
            )
        self.w = w = Body(profile=profile)
        if name in ("lead", "assist"):
            speed = speed or (0.85 if name == "lead" else 0.716)
        self.a = Score(w, [(name, seconds)], speed=speed, gesture=gesture)
        self.frames = self.a.frames
        self.tracks = [self.a]
        self.contacts = []
        if name not in PAIR:
            return
        if second is None:
            second = Profile({"lead": 8, "lift": 4, "assist": 77}.get(name, 32), "man")
        self.b = Score(Body(profile=second, seed=17), [(name, seconds)], speed=speed)
        self.tracks.append(self.b)
        self.a.partner = self.b.partner = self
        self.scale = (w.scale + self.b.actor.scale) / 2
        self.parallel = name in ("lead", "assist")
        self.rotation = ry(0 if self.parallel else pi)
        self.width = {
            "handshake": 0.918,
            "shoulder": 0.572,
            "hug": 0.351,
            "water": 0.826,
            "lift": 0.438,
            "lead": 0.694,
            "assist": 0.596,
        }[name] * self.scale

    def posture(self, score, y, root, trunk, t, u):
        b = score is self.b
        n = self.name
        if not self.parallel:
            root[0] *= 0.54
            root[2] += 0.031 * approach(u)
        if n == "hug":
            root[0] += 0.071
            root[2] = 0.31 * root[2] + 0.011 * approach(u)
            trunk = trunk @ ry(0.17) @ rx(0.067 * approach(u))
        if n == "lift" and not b:
            down = 1 - lift(u)
            root[2] -= 0.172 * down
            y -= 0.239 * down
            trunk = trunk @ rx(0.609 * down - 0.077 * lift(u))
        if n == "assist" and b:
            trunk = trunk @ rx(0.167)
        return y, root, trunk

    def offset(self, t, u):
        if self.parallel:
            return X * self.width + Z * (0.134 if self.name == "assist" else 0)
        if self.name == "lift":
            a = lift(u)
            return V(
                [
                    0.022 + 0.108 * a,
                    0.59 * a + 0.009 * a * sin(2.8 * t),
                    self.width - 0.065 * a,
                ]
            )
        return Z * self.width

    def wrist(self, score, s, p, t, u):
        b = score is self.b
        n = self.name
        h = score.actor.scale
        sign = -1 if b else 1
        a = approach(u)

        def attach(x, y, z, pitch, angle, roll, curl, amount=1.0):
            world = V([x, y, z])
            if b:
                world = self.rotation.T @ (world - self.offset(t, u))
            goal = world / h - p[0]
            return goal, pitch, angle, roll, curl, 0.46, amount

        D = self.width
        k = self.scale
        if n == "lead" and s == sign:
            return attach(
                0.526 * D,
                0.904 + 0.017 * sin(4 * t),
                p[0, 2] * h + 0.104 * k + 0.03 * sin(4 * t),
                0.90,
                s * 0.092,
                0.0,
                0.592,
            )
        if n == "assist" and s == sign:
            if b:
                return attach(
                    0.231 * k,
                    1.459 * k,
                    -0.022 + p[0, 2] * h,
                    1.415,
                    -0.867,
                    0.37,
                    0.24,
                )
            return attach(
                D - 0.04 * k, 1.097 * k, -0.059 + p[0, 2] * h, 1.51, 1.29, 0.06, 0.3
            )
        if n == "lift":
            e = self.offset(t, u)
            if b:
                return attach(
                    e[0] - s * 0.208,
                    1.035 + 0.591 * lift(u),
                    e[2] - 0.084,
                    2.884,
                    0.116 * s,
                    0.12,
                    0.28,
                    1.0,
                )
            return attach(
                e[0] + s * 0.168,
                e[1] + 0.576,
                e[2] - 0.045,
                1.59,
                -s * 0.49,
                0.14,
                0.24,
            )
        if n == "handshake" and s < 0:
            return attach(
                -0.036 * sign * k,
                1.12 * k + 0.051 * sin(7 * t) * a,
                D * 0.5 - 0.066 * k * sign,
                1.42,
                0.107,
                0.00,
                0.52,
                0.52 + 0.48 * a,
            )
        if n == "water" and s < 0:
            r = ramp(0.311, 0.675, u)
            return attach(
                -0.011 * sign * k,
                (1.145 - 0.034 * sign + 0.023 * sin(3 * t)) * k,
                D * 0.5 + (0.102 * r - 0.051 - 0.082 * sign) * k,
                1.54,
                0.04,
                -1.39 * sign,
                0.184,
                1.0,
            )
        if n == "shoulder" and not b and s > 0:
            return attach(
                0.177 * k,
                (1.466 + 0.073 * (1 - a)) * self.b.actor.scale,
                D - (0.110 + 0.175 * (1 - a)) * k,
                1.40,
                0.009,
                1.33,
                0.219,
                0.883 + 0.117 * a,
            )
        if n == "hug":
            if s < 0:
                return attach(
                    -sign * (0.317 + 0.095 * (1 - a)) * k,
                    1.407 * k + 0.011 * sin(2 * t),
                    D * 0.5 + sign * D * 0.31,
                    1.46,
                    0.029,
                    0.29,
                    0.26,
                    1.0,
                )
            return attach(
                sign * (0.186 + 0.015 * (1 - a)) * k,
                1.065 * k + 0.008 * cos(2 * t),
                D * 0.5 + sign * D * (0.49 + 0.146 * (1 - a)),
                1.64,
                -0.924,
                0.14,
                0.23,
                1.0,
            )

    def links(self, u):
        n = self.name
        a = approach(u)
        if n == "lead":
            return [(0, 1, ("hand", -1), -X, 1.0, True)]
        if n == "handshake":
            return [(0, -1, ("hand", -1), -X, a, True)]
        if n == "water":
            return [(1, -1, ("hand", -1), UP, 1.0, True)]
        if n == "shoulder":
            return [(0, 1, ("top", -1), UP, a, False)]
        if n == "hug":
            return [(i, -1, ("top", 1), X * (2 * i - 1), a, False) for i in (0, 1)] + [
                (i, 1, ("flank", -1), unit(Z + 0.72 * X) * (1 - 2 * i), a, False)
                for i in (0, 1)
            ]
        if n == "lift":
            return [(0, s, ("flank", -s), s * X, 1.0, False) for s in (-1, 1)]
        if n == "assist":
            return [
                (1, -1, ("top", 1), UP, 1.0, False),
                (0, 1, ("flank", 1), -Z, 1.0, False),
            ]
        return []

    def connect(self, frames, audit=False):
        f, g = frames
        t, u = f.time, f.progress
        if not audit:
            offset = self.offset(t, u)
            for points in [g.body, g.joints, g.origin, g.object_pos]:
                points[:] = points @ self.rotation.T + offset
            g.yaw += 0 if self.parallel else pi
            g.object_rot[:] = self.rotation @ g.object_rot
        actors = [surfaces(s, frame) for s, frame in zip(self.tracks, frames)]
        out = []
        for i, s, target, normal, effort, both in self.links(u):
            A, B = actors[i], actors[1 - i]
            if audit:
                if effort >= 0.99999:
                    out.append(gap(A, B, ("hand", s), target, normal, step=0.00071))
            else:
                out.append(press(A, B, s, target, normal, effort, both))
        return out

    def __iter__(self):
        for frames in zip(*self.tracks):
            if len(frames) == 2:
                self.contacts = self.connect(frames)
            yield frames


def attachment(take, frames):
    """Origin and axes of the primary object, in the same frame as the cache."""
    f = frames[0]
    h = take.w.scale
    n = take.name
    if n == "jar":
        return "jar", f.joints[33] + V([-0.008, 0.067, 0.042]) * h, np.eye(3)
    if n == "water":
        g = frames[1]
        ix = take.b.actor.pads[-1][0]
        center = g.body[ix].mean(0)
        center[1] = g.body[ix, 1].max() + 0.0007
        center[2] = 0.5 * (f.joints[11, 2] + g.joints[11, 2])
        return "cup", center, np.eye(3)
    if n == "knead":
        return "dough", V([0, 0.817, 0.391]) * h, np.eye(3)
    if n == "wrap":
        from rig import align

        a, b = f.joints[[11, 35]] + Z * 0.088 * h
        return "roll", 0.5 * (a + b), align(X, b - a)
    return f.prop, f.object_pos, f.object_rot
