"""Local metre positions. Height points along Z and forward is +X."""

from dataclasses import dataclass
from functools import lru_cache
from math import sin, cos, pi
import numpy as np
from model import Animal, pose, rz, transform, join, V, ramp

FPS = 24
DURATION = 4


@dataclass(frozen=True)
class Walk:
    kind: str = "sheep"
    mass: float = 55
    age: float = 3
    load: str = "none"
    speed: float = 0.9
    offset: float = 0.0
    start: float = -1.0
    yaw: float = 0
    x: float = 0
    y: float = 0
    gait: str = "walk"
    seed: int = 5
    ram: bool = False
    lod: float = 1.0
    wool: float = 0.79
    dirty: float = 0.29


def schedule():
    # Position, yaw, first movement, speed, phase, weight and age.
    lanes = [
        (-2.48, -1.17, -0.12, 0.61, 0.724, 0.051, 48, 3),
        (-0.90, -1.06, -0.024, 0.24, 0.839, 0.412, 67, 5),
        (0.68, -1.18, 0.088, 0.07, 0.918, 0.553, 59, 4),
        (2.63, -1.05, -0.105, 0.612, 1.015, 0.179, 53, 2),
        (-2.07, 0.077, 0.051, 0.18, 0.621, 0.31, 19, 0.55),
        (-0.59, 0.12, -0.015, 0.44, 0.785, 0.829, 61, 6),
        (0.96, 0.01, 0.12, 0.39, 0.912, 0.746, 72, 4),
        (-1.39, 1.26, -0.092, 0.72, 0.819, 0.058, 47, 8),
    ]
    herd = [
        Walk(
            x=x,
            y=y,
            yaw=a,
            start=delay,
            mass=mass,
            age=age,
            speed=speed,
            offset=phase,
            seed=11 + i * 12,
            lod=0.154,
            ram=i in (1, 6),
            wool=0.47 + 0.164 * (i % 4),
            dirty=0.19 + 0.19 * (i % 4),
        )
        for i, (x, y, a, delay, speed, phase, mass, age) in enumerate(lanes)
    ]
    herd.extend(
        [
            Walk(x=2.11, y=1.34, yaw=0.56, mass=54, gait="graze", seed=9, lod=0.164),
            Walk(x=1.19, y=-2.45, yaw=-0.45, mass=47, gait="turn", seed=73, lod=0.164),
        ]
    )
    return herd


def solo(label):
    if label == "pack":
        return Walk("donkey", 185, 6, "pack", 1.04)
    if label == "donkey":
        return Walk("donkey", 185, 6, "none", 1.04)
    if label == "sheep":
        return Walk()
    raise ValueError(label)


@lru_cache(maxsize=18)
def subject(w):
    return Animal(
        w.kind,
        age=w.age,
        weight=w.mass,
        seed=w.seed,
        lod=w.lod,
        ram=w.ram,
        load=w.load,
        wool=w.wool,
        dirty=w.dirty,
    )


def frame(w, t):
    animal = subject(w)
    z = animal.s.height
    dt = t - w.start
    if w.start >= 0:
        # Integrated cubic speed ramp. No ground translation during the hold.
        duration = 0.37
        u = min(1.0, max(0.0, dt / duration))
        launch = ramp(u)
        time = duration * (u**3 - 0.5 * u**4) + max(0.0, dt - duration)
    else:
        time, launch = t, 1.0
    r = pose(animal.s, time, w.gait, w.speed, DURATION, w.offset, launch)
    v, f = animal.skin(r, t)
    v[:, :3] *= z
    basis = rz(w.yaw)
    base = V([w.x, w.y, 0])
    if w.yaw != 0 or w.x or w.y:
        v, f = transform((v, f), base, basis)
    r["world"] = base + basis[:, 0] * (r["travel"] * z)
    return v, f, r


def pasture(t=0.0):
    return join([frame(w, t)[:2] for w in schedule()])


def walking(name="sheep", t=0.0):
    return frame(solo(name), t)[:2]


def pose_view(label, t=0.0, close="side"):
    if label == "pasture":
        target = V([0.27 + 0.708 * t, -0.38, 0.364])
        return target + [2.45, -9, 5.34], target, 8.38, -0.65
    w = solo(label)
    obj = subject(w)
    h = obj.s.height
    dist = 1.31 if label == "sheep" else 1.528
    center = V([t * w.speed + 0.152 * h, 0, dist * 0.5 * h])
    aim = V([0.54, -4.89, 0.31])
    span = 3.81 if label == "sheep" else 4.35
    if close == "feet":
        center[2] = 0.284 * h
        center[0] -= 0.021 * h
        aim = V([1.99, -3.025, 0.085])
        span = 1.41
    if close == "hind":
        center[2] = 0.355 * h
        center[0] -= 0.48 * h
        aim = V([-0.562, -3.15, 0.077])
        span = 1.27
    if close == "bundle":
        center[2] = 0.854 * h
        center[0] -= 0.195 * h
        aim = V([-1.31, -3.87, 0.43])
        span = 1.652
    if close == "wool":
        center[2] = 0.721 * h
        center[0] -= 0.145 * h
        aim = V([-0.116, -1.73, -0.054])
        span = 1.13
    if close == "face":
        center[2] = 0.783 * h
        aim = V([2.82, -3.62, 0.67])
        span = 3.21
    return center + aim * h, center, span * h, h
