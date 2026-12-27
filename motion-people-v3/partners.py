"""Synchronous two-actor tracks. Fit contacts after transforming both meshes."""

from math import pi, sin, cos
import numpy as np
from rig import V, UP, X, Z, ry, rx, ramp, mix, unit, Body
from human import Profile
from score import Score
from cues import approach
from touch import gap, press

PAIR = ("lead", "lift", "assist", "hug", "handshake", "shoulder", "water")


def actor(age, shape="adult", height=None, seed=4):
    return Body(profile=Profile(age, shape, height), seed=seed)


def surfaces(score, f):
    return score.actor, f.body, f.joints


def lift(u):
    return ramp(0.229, 0.686, u)


class Take:
    def __init__(
        self,
        name,
        seconds,
        profile=None,
        second=None,
        speed=None,
        gesture=None,
        *,
        stoop=0.0,
        seed=4,
        wait=None,
        hem=None,
        path=None,
        slope=0.0,
        stair=0.0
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
        if not 0 <= stoop <= 1:
            raise ValueError("stoop outside 0..1")
        self.w = w = Body(profile=profile, seed=seed)
        if name in ("lead", "assist"):
            speed = speed or (0.85 if name == "lead" else 0.716)
        self.a = Score(w, [(name, seconds)], speed=speed, gesture=gesture)
        self.a.stoop = stoop
        self.a.wait = (seed - 4) % 6 if wait is None else wait
        if not 0 <= self.a.wait <= 5:
            raise ValueError("wait outside 0..5")
        self.a.hem = bool(profile.female) if hem is None else hem
        self.frames = self.a.frames
        if path is not None:
            from route import Route

            if name != "walk" or speed is not None:
                raise ValueError("Path duration sets walking speed")
            self.a.clips[0].walk = Route(w, (self.frames - 1) / 24, path, slope, stair)
        elif slope or stair:
            raise ValueError("Supply a path")
        self.tracks = [self.a]
        self.contacts = []
        if name not in PAIR:
            return
        if second is None:
            second = Profile(
                {"lead": 8, "lift": 6, "assist": 80}.get(name, 32),
                "man",
                w.height if name == "hug" else None,
            )
        self.b = Score(Body(profile=second, seed=17), [(name, seconds)], speed=speed)
        self.tracks.append(self.b)
        self.a.partner = self.b.partner = self
        self.scale = (w.scale + self.b.actor.scale) / 2
        self.parallel = name in ("lead", "assist")
        if self.parallel:
            a, b = (track.clips[0].walk for track in self.tracks)
            step = min(w.scale * a.step, self.b.actor.scale * b.step)
            for tr in (a, b):
                tr.step = step / tr.actor.scale
                tr.dt = step / speed
                tr.plan()
            b.reverse = name == "lead"
        self.rotation = ry(0 if self.parallel else pi)
        self.width = {
            "handshake": 0.918,
            "shoulder": 0.535,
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
            a = approach(u)
            root[0] = 0.094 * a + 0.009 * root[0]
            root[2] = mix(-0.126, 0.048 + 0.006 * self.w.profile.female, a)
            trunk = trunk @ rx(0.047 * a)
        if n == "lift" and b:
            from rig import rz

            root[0] = 0.0
            root[2] = 0.004
            trunk = trunk @ rz(0.25 * lift(u)) @ rx(0.051 * lift(u))
        if n == "lift" and not b:
            down = 1 - lift(u)
            root[0] = -0.009
            root[2] = -0.092 * down
            y -= 0.239 * down
            trunk = trunk @ rx(0.609 * down - 0.077 * lift(u))
        if n == "assist" and b:
            trunk = trunk @ rx(0.167)
        return y, root, trunk

    def offset(self, t, u):
        if self.parallel:
            return X * self.width + Z * (0.331 if self.name == "assist" else 0)
        if self.name == "lift":
            a = lift(u)
            return V(
                [
                    0.0 + 0.005 * a,
                    (1.134 * self.w.scale - 0.804 * self.b.actor.scale) * a
                    + 0.005 * a * sin(2.8 * t),
                    self.width
                    + 0.024
                    - (0.131 + 0.010 * self.w.profile.female) * ramp(0.435, 0.688, u),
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
                (0.48 - 0.028 * sign) * D,
                0.905 * self.w.scale + 0.012 * sin(4 * t) - 0.072 * self.a.stoop,
                p[0, 2] * h
                + (0.116 + 0.036 * self.a.stoop) * k
                - 0.048 * k * cos(pi * t / self.a.clips[0].walk.dt),
                (1.99 if self.b.actor.profile.age <= 6 else 1.7) if b else 0.70,
                s * 0.092,
                0.0,
                0.592,
            )
        if n == "assist" and s == sign:
            if b:
                return attach(
                    0.293 * self.w.scale + self.a.clips[0].walk.lateral * self.w.scale,
                    (self.a.clips[0].walk.level + 0.424) * self.w.scale,
                    0.062 * k + p[0, 2] * h,
                    2.53,
                    -1.87,
                    0.42,
                    0.38,
                )
            return attach(
                D - 0.04 * k, 1.097 * k, 0.139 + p[0, 2] * h, 1.51, 1.29, 0.06, 0.3
            )
        if n == "lift":
            e = self.offset(t, u)
            a = lift(u)
            big = self.w.scale
            small = self.b.actor.scale
            if b:
                amount = ramp(0.12, 0.465, u)
                return attach(
                    -s * (0.175 + 0.098 * (1 - a)) * big - 0.009,
                    (1.122 + 0.33 * a) * big,
                    (0.226 - 0.168 * a) * big,
                    1.76,
                    (0.16 + 0.91 * a if s < 0 else -0.16),
                    0.27,
                    0.24,
                    amount,
                )
            if s > 0:
                return attach(
                    e[0] + 0.166,
                    e[1] + (0.954 - 0.171 * a) * small,
                    e[2] + 0.066,
                    1.53,
                    -1.411,
                    -0.72,
                    0.31,
                )
            return attach(
                e[0] - 0.148,
                e[1] + 0.946 * small,
                e[2] + 0.081,
                1.566,
                1.31,
                0.12,
                0.29,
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
                (1.429 + 0.072 * (1 - a) + 0.038 * sin(pi * a)) * self.b.actor.scale,
                D - (0.113 + 0.126 * (1 - a)) * k,
                1.272,
                -0.057,
                1.52,
                0.219,
                0.883 + 0.117 * a,
            )
        if n == "hug":
            # Clear the partner's arms first. Fold around the scapula and
            # opposite ribs only as the two bodies finish moving together.
            h0 = 1.448 if s < 0 else 1.121
            x = 0.315 if s < 0 else 0.151
            return attach(
                sign
                * s
                * (mix(0.338, x, a) + (0.191 if s < 0 else 0.049) * sin(pi * a))
                * k,
                (
                    mix(1.100 if s < 0 else 0.931, h0, a)
                    + (0.284 if s < 0 else -0.04) * sin(pi * a)
                    + 0.007 * sin(2 * t)
                )
                * k,
                D * 0.5 + sign * mix(-0.238, 0.228 if s < 0 else 0.198, a) * k,
                1.23 + 0.21 * sin(pi * a) if s < 0 else 1.61,
                -s * mix(0.03, 1.31, a),
                0.09,
                0.23,
                0.55 + 0.45 * a,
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
            return [
                (
                    i,
                    s,
                    ("back", -s),
                    (1 - 2 * i) * unit(Z + s * 0.24 * X),
                    ramp(0.8, 1, a),
                    False,
                )
                for s in (-1, 1)
                for i in (0, 1)
            ]
        if n == "lift":
            return [
                (
                    0,
                    1,
                    ("seat", -1),
                    unit(Z - 0.79 * UP * ramp(0.31, 0.67, u)),
                    1.0,
                    False,
                ),
                (0, -1, ("back", 1), Z, 1.0, False),
            ] + [(1, s, ("top", -s), UP, ramp(0.38, 0.57, u), False) for s in (-1, 1)]
        if n == "assist":
            return [
                (1, -1, ("upper", 1), Z, 1.0, False),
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
            elif effort <= 0.0001 and self.name == "lift":
                out.append(0.0)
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
    if n in ("jar", "jar_rest"):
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
