"""Door leaf, paving, daylit courtyard and four camera tracks."""

from math import pi
from functools import lru_cache
import numpy as np
from guard import HINGE, PUSH, travel, soldier
from kit import make, attach
from mesh import X, Y, Z, V, rz


@lru_cache(None)
def court(gate):
    s = make("court")
    s.box([0, 0, -0.109], [180, 180, 0.2], "stone")
    for i in range(-8, 9):
        for j in range(-10, 11):
            p = V([0.72 * (i + 0.5 * (j % 2)), j * 0.538, -0.047])
            s.block(
                p,
                [0.717, 0.534, 0.094],
                "lime" if s.rng.random() < 0.66 else "cream",
                0.008,
            )
    if gate:
        h = HINGE
        s.node = "entry"
        for d in [-1, 1]:
            for k in range(11):
                s.block(
                    [d * 1.291, h[1] - 0.086, 0.18 + 0.36 * k],
                    [0.465, 0.663, 0.357],
                    "chalk",
                )
                for i in range(5):
                    s.block(
                        [d * (2.012 + 0.98 * i), h[1] - 0.08, 0.18 + 0.36 * k],
                        [0.975, 0.53, 0.356],
                        "sandy",
                    )
            for k in range(2):
                s.block(
                    [1.309 * d, h[1] - 0.086, 2.58 + 0.094 * k],
                    [0.582 + 0.112 * k, 0.781 + 0.106 * k, 0.091],
                    "pale",
                )
        s.block([0, h[1] - 0.07, 2.868], [3.51, 0.742, 0.374], "lime")
        s.block([0, h[1] - 0.09, 3.496], [2.16, 0.63, 0.875], "stone")
    return s


@lru_cache(None)
def leaf():
    s = make("leaf")
    for i in range(11):
        s.block(
            [0.188 * (i - 5), HINGE[1], 1.344],
            [0.185, 0.108, 2.63],
            "cedar" if i % 3 == 1 else "pine",
            0.005,
        )
    for z in [0.21, 0.42, 1.345, 2.302, 2.499]:
        s.block([0, HINGE[1] + 0.062, z], [2.044, 0.039, 0.088], "iron")
        for x in np.arange(-0.972, 1, 0.156):
            s.oval([x, HINGE[1] + 0.084, z], [0.013, 0.009, 0.013], "bronze", n=8, b=4)
    for d in [-1, 1]:
        p = PUSH + 0.101 * d * Z
        s.rod(p, p - 0.258 * Y, 0.013, "bronze")
        s.rod(p - 0.205 * Y, p - 0.231 * Y, 0.034, "bronze")
    s.rod(PUSH - 0.115 * Z, PUSH + 0.115 * Z, 0.016, "brass", 24)
    for z in [0.376, 2.28]:
        s.rod(HINGE + (z - 0.11) * Z, HINGE + (z + 0.11) * Z, 0.047, "iron", 18)
    return s


CONFIG = dict(watch="command", escort="line", wait="palace", open="line")


def scene(act, t):
    s = make("process")
    attach(s, court(act in ["open", "wait"]))
    if act == "escort":
        attach(s, soldier("civil", act, t))
    if act in ["open", "wait"]:
        c, r = travel(act, t)
        attach(s, leaf(), c, r)
    attach(s, soldier(CONFIG[act], act, t))
    return s


def camera(act, t):
    c, r = travel(act, t)
    if act == "escort":
        return c + [-4.2, -4.66, 1.47], c + [-0.66, 0, 1.175], 45, 0
    if act == "open":
        return V([-2.66, 4.12, 1.87]), V([-0.03, -0.79, 1.074]), 49, 0
    if act == "wait":
        return V([2.92, 4.56, 1.38]), V([0, -0.19, 1.19]), 50, 0
    return V([-2.21, -4.95, 1.425]), V([0, -0.09, 1.19]), 50, 0
