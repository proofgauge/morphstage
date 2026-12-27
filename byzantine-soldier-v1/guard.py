"""Metre-space equipment solver. Character geometry is generated, fit uses Body 4.0."""

import os
from functools import lru_cache
from math import sin, cos, pi, floor, sqrt
import numpy as np
from kit import (
    LEVELS,
    RANK,
    make,
    body,
    attach,
    spear,
    shield,
    head,
    mantle,
    loft,
    fist,
    HANDLE,
)
from mesh import X, Y, Z, V, rz, frame, unit, smooth, mix
from model import load_gnm_asset

DURATION = 4
FPS = 24
ACTIONS = ("watch", "escort", "wait", "open")
HINGE = V([1.036, -0.756, 0])
PUSH = V([-0.255, -0.473, 1.147])
GATE = 1.065
UP = np.eye(3)
SIDE = ((-1, 9, 56), (1, 33, 60))


@lru_cache(None)
def fitting():
    a = load_gnm_asset(os.environ.get("GNM_DIR", "assets/gnm"))

    def axes(v):
        return (v[:, [0, 2, 1]] * [1, -1, 1]) * (1.70 / 1.70835)

    b = axes(a["joint_bind"])
    q = axes(a["positions"])
    return b, q, a["skin_index"], a["skin_weight"], a["parts"]["skin"].reshape(-1, 3)


def rotate_between(u, v):
    u, v = unit(u), unit(v)
    x, y, z = np.cross(u, v)
    w = V([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return UP + w + w @ w / (1 + u @ v)


class Pose:
    def __init__(self):
        self.b = fitting()[0]
        self.p = self.b.copy()
        self.r = np.tile(UP, (len(self.b), 1, 1))

    def bend(self, j, target, pole):
        a, b = np.diff(self.b[j : j + 3], axis=0)
        d = target - self.p[j]
        n = unit(d)
        length = np.linalg.norm(d)
        if length > np.linalg.norm(a) + np.linalg.norm(b) + 0.0001:
            raise ValueError(("out of reach", j, length))
        k = (a @ a - b @ b + length**2) / (2 * length)
        self.p[j + 1] = (
            self.p[j]
            + k * n
            + sqrt(max(0, a @ a - k * k)) * unit(pole - n * (pole @ n))
        )
        self.p[j + 2] = target
        self.r[j] = rotate_between(a, self.p[j + 1] - self.p[j])
        self.r[j + 1] = rotate_between(b, target - self.p[j + 1])

    def extend(self, j, count, axis):
        self.r[j : j + count] = axis
        self.p[j : j + count] = self.p[j] + (self.b[j : j + count] - self.b[j]) @ axis.T

    def scan(self):
        b, v, ids, w, f = fitting()
        p = np.zeros_like(v)
        for j in range(w.shape[1]):
            idx = ids[:, j]
            p += w[:, j, None] * (
                self.p[idx] + np.einsum("ijk,ik->ij", self.r[idx], v - b[idx])
            )
        return p, f


def travel(action, t):
    if action == "escort":
        return V([0, 1.84 - 0.92 * t, 0]), UP
    if action == "open":
        r = rz(GATE * float(smooth(0.37, 3.62, t)))
        return HINGE - r @ HINGE, r
    return X * 0, UP


def stride(action, t, d):
    # Cubic foot progression between successive planted world targets.
    duration = 0.56 if action == "escort" else 0.653
    phase = t if action != "open" else t - 0.37
    step = floor(phase / (2 * duration) + 0.5 * (d == 1))
    mid = (2 * step - (d == 1) + 0.5) * duration + (0.37 if action == "open" else 0)
    a = mid - duration
    b = mid + duration
    if action == "open":
        a = max(0.37, min(3.62, a))
        b = max(0.37, min(3.62, b))
    u = float(smooth(mid - 0.42 * duration, mid + 0.42 * duration, t))
    return a, b, u


def shoe(s, p, d, R):
    temp = make("boots")
    loft(
        temp,
        [
            (0, 0.05, 0.136, -0.054),
            (0.009, 0.052, 0.139, -0.054),
            (0.017, 0.052, 0.137, -0.054),
        ],
        "sole",
    )
    loft(
        temp,
        [
            (0.016, 0.051, 0.135, -0.054),
            (0.044, 0.051, 0.134, -0.054),
            (0.056, 0.049, 0.122, -0.05),
            (0.064, 0.048, 0.098, -0.036),
            (0.088, 0.044, 0.066, -0.017),
            (0.114, 0.041, 0.055, -0.006),
            (0.126, 0.035, 0.047, -0.005),
        ],
        "boot",
    )
    temp.oval([0, -0.051, 0.05], [0.046, 0.067, 0.021], "boot")
    temp.oval([0, -0.003, 0.098], [0.041, 0.051, 0.038], "boot")
    temp.oval([0, -0.054, 0.009], [0.051, 0.135, 0.008], "sole", power=0.61)
    for h in [0.078, 0.105]:
        loft(
            temp,
            [(h, 0.048, 0.064, -0.012), (h + 0.012, 0.047, 0.062, -0.01)],
            "leather",
        )
    attach(s, temp, p, R)


def leg(s, d, p, k, f):
    s.node = "trousers"
    v = k - p
    l = np.linalg.norm(v)
    s.spin(
        p,
        v,
        [
            (0, 0.083),
            (0.07, 0.087),
            (0.38 * l, 0.085),
            (0.74 * l, 0.07),
            (0.78 * l, 0.075),
            (0.83 * l, 0.066),
            (0.89 * l, 0.071),
            (l, 0.056),
            (l + 0.027, 0.051),
        ],
        "sleeve",
        22,
    )
    s.oval(k, [0.062, 0.064, 0.061], "sleeve")
    s.node = "boots"
    axis = unit(k - f)
    s.spin(
        f,
        axis,
        [
            (0, 0.046),
            (0.04, 0.049),
            (0.067, 0.055),
            (0.076, 0.05),
            (0.17, 0.063),
            (0.24, 0.065),
            (0.27, 0.059),
            (0.289, 0.061),
            (0.306, 0.07),
            (0.32, 0.066),
            (0.321, 0.054),
        ],
        "boot",
        24,
    )
    for h, r in [(0.105, 0.055), (0.27, 0.062), (0.303, 0.071)]:
        s.ring(f + h * axis, axis, r, 0.004, "leather")
    s.line(
        [
            f + axis * h + X * d * r
            for h, r in [(0, 0.043), (0.08, 0.052), (0.17, 0.062), (0.29, 0.06)]
        ],
        0.002,
        "seam",
    )
    s.oval(f + axis * 0.268 + X * d * 0.063, [0.008, 0.014, 0.012], "bronze")


def sleeve(s, rank, d, a, b, c):
    mat = RANK[rank][1]
    s.node = "sleeves"
    v = b - a
    l = np.linalg.norm(v)
    s.oval(a, [0.067, 0.073, 0.068], mat)
    s.spin(
        a,
        v,
        [
            (-0.028, 0.052),
            (0, 0.067),
            (0.086, 0.071),
            (0.124, 0.064),
            (0.185, 0.057),
            (0.2, 0.059),
            (l, 0.047),
        ],
        mat,
        24,
    )
    s.oval(b, [0.052, 0.055, 0.055], mat)
    u = unit(c - b)
    l = np.linalg.norm(c - b)
    s.spin(
        b,
        u,
        [
            (0, 0.048),
            (0.032, 0.052),
            (0.066, 0.05),
            (0.11, 0.046),
            (0.125, 0.049),
            (0.143, 0.042),
            (0.158, 0.044),
            (l - 0.015, 0.036),
            (l, 0.034),
            (l, 0.025),
        ],
        mat,
        22,
    )
    s.rod(c - 0.066 * u, c - 0.009 * u, 0.044, RANK[rank][2], 20, 0.037)
    for h in [0.013, 0.057]:
        s.ring(c - h * u, u, 0.035 + h * 0.12, 0.003, RANK[rank][3], 20)


def soldier(rank="line", action="watch", t=0.0):
    if rank not in RANK or action not in ACTIONS or not 0 <= t <= DURATION:
        raise ValueError((rank, action, t))
    s = make(rank)
    w = Pose()
    s.fit = w
    civil = rank == "civil"
    walk = action in ("escort", "open")
    center, R = travel(action, t)
    if civil and walk:
        center = center + V([-1.19, 0.09, 0])
    speed = (
        1
        if action == "escort"
        else float(smooth(0.37, 1.27, t) * smooth(3.62, 2.72, t)) * 0.73 if walk else 0
    )
    phase = (
        pi
        * (t - (0.37 if action == "open" else 0))
        / (0.653 if action == "open" else 0.56)
    )
    swivel = (
        float(smooth(0.48, 1.91, t) - smooth(2.43, 3.87, t)) if action == "watch" else 0
    )
    yaw = -0.34 * swivel if not walk else 0.061 * sin(phase) * speed
    if action == "wait":
        yaw = 0.065 * sin(t * 1.74)
    torso = R @ rz(yaw)
    pelvis = center + R @ (
        X * (0.019 * sin(phase) * speed + 0.01 * sin(1.9 * t) * (1 - speed))
        + Z
        * (-0.017 + (-0.009 - 0.050 * cos(phase) ** 2) * speed + 0.002 * cos(t * 2.3))
    )
    w.p = pelvis + w.b @ torso.T
    w.r[:] = torso
    for j in [0, 1, 56, 60]:
        w.p[j] = pelvis + R @ w.b[j]
        w.r[j] = R
    attach(s, body(rank), pelvis, torso)
    attach(s, mantle(rank, t, speed), pelvis, torso)
    gaze = (
        -0.55 * swivel + 0.065 * sin(1.6 * t)
        if action == "watch"
        else (
            0.085 * sin(1.75 * t) + 0.19 * cos(1.55 * t)
            if action == "wait"
            else -0.09 * sin(1.5 * t)
        )
    )
    h = torso @ rz(gaze)
    pivot = V([0, -0.02, 1.48])
    attach(s, head(rank), pelvis + (torso - h) @ pivot, h)
    w.extend(5, 3, h)
    s.feet = []
    s.grips = []
    for d, i, j in SIDE:
        if walk:
            a, b, u = stride(action, t, d)
            A, Q = travel(action, a)
            B, T = travel(action, b)
            foot = d * 0.106 * X
            pos = mix(A + Q @ foot, B + T @ foot, u) + Z * 0.095 * sin(
                pi * u
            ) ** 1.18 * min(1, np.linalg.norm(A - B) / 0.46)
            if civil:
                pos += V([-1.19, 0.09, 0])
            rot = travel(action, mix(a, b, u))[1]
        else:
            pos = d * (0.134 * X + 0.064 * Y)
            rot = rz(d * 0.163)
        ankle = pos + 0.083 * Z
        w.bend(j, ankle, -Y @ R.T + d * 0.107 * R[:, 0])
        w.extend(j + 2, 2, rot)
        s.feet.append(pos)
        shoe(s, pos, d, rot)
        leg(s, d, *w.p[j : j + 3])
        if d == 1 and not civil:
            hand = pelvis + torso @ V([0.342, -0.337, 1.098 + 0.014 * sin(t * 2)])
            W = torso @ rz(0.544)
            attach(s, shield(), hand, W)
            s.plate = hand, W
        elif action == "open":
            W = R
            hand = center + R @ PUSH
        elif civil:
            W = R
            hand = pelvis + R @ V(
                [
                    d * 0.31,
                    -0.109 + d * 0.153 * cos(phase),
                    0.869 + 0.057 * abs(cos(phase)),
                ]
            )
        else:
            W = R
            low = center + R @ V(
                [-0.367, -0.299, (0.054 + 0.017 * sin(phase * 2)) if walk else 0]
            )
            hand = low + Z * (1.175 + 0.01 * sin(2.2 * t))
            s.butt = low
            attach(s, spear(), low, W)
        wrist = hand + W @ V([d * 0.037, 0.067, -0.024 if not civil else 0.045])
        w.bend(i, wrist, torso @ V([d * 0.71, 0.48, -0.86]))
        w.extend(i + 2, 21, rotate_between(w.b[i + 2] - w.b[i + 1], hand - wrist))
        sleeve(s, rank, d, *w.p[i : i + 3])
        s.node = "hand"
        s.rod(wrist, hand + W @ V([d * 0.035, 0.025, 0]), 0.029, "skin", 16, 0.026)
        attach(s, fist(d), hand, W)
        s.grips.append(hand)
    s.node = "skirt"
    a = np.linspace(0, 2 * pi, 96)
    rows = []
    for v in np.linspace(0, 1, 17):
        fold = (0.007 * np.sin(15 * a + v) + 0.005 * np.sin(23 * a - 2 * v)) * v
        y = (
            (0.146 + 0.078 * v * speed + 0.016 * v + fold) * np.sin(a)
            - 0.019
            - 0.02 * v
        )
        rows.append(
            np.column_stack(
                [
                    (0.181 + 0.039 * v + fold) * np.cos(a),
                    y,
                    0.965
                    - v * (0.291 + 0.038 * (rank == "civil"))
                    + v * 0.009 * np.sin(5 * a + speed * t),
                ]
            )
        )
    q = V(rows) @ torso.T + pelvis
    s.panel(q, RANK[rank][1], True)
    s.panel(q[-3:-1] + 0.0025 * unit((q[-3:-1] - pelvis) * [1, 1, 0]), RANK[rank][2])
    s.line(q[-1], 0.003, RANK[rank][3])
    return s
