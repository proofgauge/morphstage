"""GNM 4.0, metres, Y up. Negative X is the wearer's sword hand."""

import os
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

import actors
import numpy as np
from actions import hand, leg, limb
from actors import SIDES, align, frame_axes, rx, ry, rz, soft, unit
from numpy import array as V
from numpy import cos, pi, sin
from poses import neutral, swivel

actors.GNM_DIR = Path(os.environ.get("GNM", "../assets/gnm"))
NAMES = ["recruit", "veteran", "centurion", "watchman"] + [f"rank{i:02d}" for i in range(5, 14)]
MOVES = ["march", "watch", "dice", "lean", "torch", "kneel"]
CAST = [0, 1, 2, 0, 3, 1]
HEIGHTS = (172, 176, 180, 169, 165, 174, 182, 168, 179, 173, 171, 183, 167)
FRAMES = 72


@lru_cache(32)
def model(i):
    w = actors.make_actor("worker")
    # Use GNM shape controls for identity; keep the verified rig lengths.
    age = [0.09, 0.85, 0.56, 0.64, 0.25, 0.37, 0.61, 0.7, 0.3, 0.19, 0.26, 0.46, 0.71][i]
    rng = np.random.default_rng(831 + i)
    v = actors.apply_morphs(
        w.a,
        {
            "age": age,
            "weight": 0.08 + 0.14 * rng.random(),
            "muscle": 0.24,
            "face_depth": rng.random(),
            "nose_projection": 0.2 + 0.8 * rng.random(),
            "jaw_sharpness": rng.random(),
            "brow_depth": rng.random(),
            "cheek_prominence": rng.random(),
        },
    )
    head = np.isin(w.labels, [5, 6, 7])
    w.rest[head] = v[head]
    # A small amount of variation across the trunk, preserving wrists and ankles.
    torso = np.isin(w.labels, [0, 1, 2, 3, 4, 8, 32])
    w.rest[torso] += 0.27 * (v[torso] - w.rest[torso])
    w.base, w.rot = neutral(w)
    w.idx = i
    w.old = age
    w.guard = i == 3
    w.chief = i == 2
    w.scale = 1.0
    w.helmet = (0, 1, 2, -1, 2, 1, 0, 2, 1, 0, 2, 0, 1)[i]
    w.geom = np.concatenate([w.a["parts"][k].reshape(-1, 3) for k in ("skin", "eye", "teeth")])
    w.seed = 0.89 + i * 1.816
    ref = pose(w, "watch", 0)
    w.scale = HEIGHTS[i] * 0.01 / np.ptp(ref.body[:, 1])
    return w


def pose(w, action, f):
    t = f / 71
    a = 2 * pi * f / 32
    march = float(action == "march")
    dice = float(action == "dice")
    kneel = soft(0.048, 0.766, t) if action == "kneel" else 0.0
    leanon = 0.7 - 0.3 * cos(2 * pi * t) if action == "lean" else 0.0
    hold = soft(0.052, 0.72, t) if action == "torch" else 0.0
    throw = (soft(0.19, 0.38, t) - 0.6 * soft(0.46, 0.73, t)) if dice else 0.0
    bow = soft(0.53, 0.94, t) * kneel
    breath = sin(2 * pi * t * 0.87 + 0.6 * w.seed)
    p, r = w.base.copy(), w.rot.copy()
    chair = 0.449
    p[:56] += V(
        [
            -0.017 * sin(a - 0.05) * march - 0.046 * leanon,
            0.018
            - dice * (0.89 - chair - 0.166)
            - march * (0.014 + 0.008 * cos(a * 2))
            - 0.397 * kneel
            - 0.0397 * kneel**2,
            0.59 * march * f / 32 - 0.345 * dice - 0.016 * kneel,
        ]
    )
    lean = (
        0.032
        + 0.007 * breath
        + 0.12 * leanon
        + 0.05 * kneel
        + 0.135 * bow
        + 0.23 * sin(kneel * pi)
        + (0.185 + 0.058 * throw) * dice
    )
    swivel(p, r, 1, 56, rz(0.069 * leanon) @ ry(0.05 * cos(a - 0.17) * march) @ rx(lean))
    nod = -0.45 * lean + 0.011 * breath + 0.32 * dice + 0.18 * bow - 0.14 * hold
    yaw = 0.26 * sin(t * pi * 1.5 - 0.43) if action == "watch" else 0.038 * sin(t * 4.4)
    swivel(p, r, 4, 8, ry(yaw * 0.48) @ rx(nod * 0.48))
    swivel(p, r, 5, 8, ry(yaw * 0.52) @ rx(nod * 0.52))
    grips = []
    for side, j, k in SIDES:
        p[j] += p[0] - w.base[0]
        u = f / 32 + (0.5 if side > 0 else 0.0)
        swing = soft(0.50, 1.0, u % 1)
        step = march * sin(pi * swing)
        ankle = w.base[j + 2].copy()
        ankle[0] += side * (0.028 + 0.028 * dice - 0.021 * march + 0.005 * kneel)
        ankle[1] += 0.018 + 0.055 * step
        ankle[2] += (
            0.295 * march * (0.56 + 2 * (np.floor(u) - (0.5 if side > 0 else 0.0) + swing))
            - 0.046 * dice
            + 0.047 * side * leanon
        )
        q = soft(0.02, 0.87, kneel)
        pitch = 1.12 * q
        if kneel:
            ankle[2] -= 0.321 * q
            sole = w.rest[np.isin(w.labels, [j + 2, j + 3])] - w.b[j + 2]
            ankle[1] = 0.019 + 0.002 * q - (sole @ rx(pitch).T)[:, 1].min() + 0.052 * sin(pi * q)
        leg(w, p, r, j, ankle, pitch)
        if kneel:
            limb(w, p, r, j, ankle, V([0.019 * side, -0.82 * q, 1.0]))
        # Elbow flexion precedes the weight at the end of the shaft.
        p[k + 1, 0] += 0.024 * side
        s = sin(a + 0.18) * march * side
        upper = V([side * 0.46, -1.0, 0.05 + 0.13 * s])
        fore = V([side * 0.11, -0.3 + 0.07 * s, 1.0])
        palm = V([0.13 * side, -0.03, 1.0])
        edge = V([0.0, 1.0, 0.0])
        grip = 1.22
        if side < 0:
            upper += V([-0.14 * hold, 0.37 * hold, 0.79 * hold + 0.23 * leanon])
            fore = V([-0.11, 0.26 + 0.21 * leanon + 1.16 * hold + 0.052 * s, 1.0 - 0.48 * hold])
            palm = V([-0.06, 0.09 + 0.44 * hold, 1.0])
        if dice:
            roll = 0.12 * sin(20 * t) * (1 - soft(0.21, 0.35, t)) if side < 0 else 0.0
            upper = V([side * 0.31, -0.82, 0.35 + (0.46 * throw if side < 0 else 0.18)])
            fore = V([-side * 0.70, -0.60 + 0.64 * roll - 0.24 * throw, 1.0])
            palm = V([-side * 0.5, -0.34 - 1.1 * throw, 1.0])
            edge = V([side, 0.22, 0])
            grip = 0.52 + 0.65 * (1 - soft(0.24, 0.39, t)) if side < 0 else 0.3
        if action == "kneel" or (action == "lean" and side > 0):
            upper = V([side * 0.54, -1.0, 0.19 * kneel + 0.495 * float(action == "lean")])
            fore = V([side * 0.02, -1.0, 0.38 + 0.25 * bow])
            grip = 0.39
            palm, edge = fore, V([0.02, 0.03, 1.0])
        for h, d in [(k + 1, upper), (k + 2, fore)]:
            bone = w.b[h + 1] - w.b[h]
            r[h] = align(bone, d)
            p[h + 1] = p[h] + unit(d) * np.linalg.norm(bone)
        h = k + 3
        r[h] = frame_axes(palm, edge) @ frame_axes(w.b[h + 9] - w.b[h], w.b[h + 5] - w.b[h + 17]).T
        hand(w, p, r, k, grip)
        swivel(p, r, k + 4, k + 8, ry(side * 0.28))
        # Rigid handles follow the centre between palm and curled fingers.
        grips.append(p[h] + unit(palm) * 0.091 + V([-side * 0.032, 0.0, 0.003]))
    body = w.skin(p, r)
    m = SimpleNamespace(
        w=w,
        role="soldier",
        action=action,
        f=f,
        p=p,
        r=r,
        body=body,
        scale=w.scale,
        breath=breath,
        sit=dice,
        chair=chair,
        lean=lean,
        a=a,
        z=p[0, 2],
        walk=march,
        offer=hold,
        seed=w.seed,
        hold=hold,
        bow=bow,
        kneel=kneel,
        throw=throw,
        grips=grips,
        t=t,
        leanon=leanon,
    )
    return m
