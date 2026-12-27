"""GNM Body 4.0 motion examples. All coordinates before sizing are on a common metre block."""

import os
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from numpy import array as V
from numpy import cos, pi, sin

import actors
from actions import hand, leg
from actors import SIDES, align, frame_axes, rx, ry, soft, unit
from poses import neutral, swivel

HEIGHTS = {"man": 1.79, "woman": 1.64, "child": 1.272, "elder": 1.68}


@lru_cache(None)
def model(profile):
    actors.GNM_DIR = Path(os.getenv("GNM", "../assets/gnm"))
    w = actors.make_actor({"woman": "turn", "elder": "elder"}.get(profile, "worker"))
    w.profile = profile
    w.idx = {"man": 2, "woman": 4, "child": 9, "elder": 6}[profile]
    w.old = 1.0 if profile == "elder" else 0.0
    w.seed = w.idx * 0.744
    w.base, w.rot = neutral(w)
    w.faces = np.concatenate(
        [w.a["parts"][k].reshape(-1, 3) for k in ("skin", "eye", "teeth")]
    )
    w.scale = 1.0
    ref = pose(w)
    w.scale = HEIGHTS[profile] / (np.ptp(grade(ref, ref.body)[:, 1]))
    return w


def pose(w, action="stand", f=0):
    if action not in ("stand", "walk", "sit", "kneel"):
        raise ValueError("Unexpected action")
    p, r = w.base.copy(), w.rot.copy()
    walk = float(action == "walk")
    sit = float(action == "sit")
    kneel = float(action == "kneel")
    period = 42 if w.old else 32 if w.profile == "child" else 36
    phase = f / period
    a = 2 * pi * phase
    step = 0.201 if w.old else 0.28
    chair = 0.431
    z = 2 * step * phase * walk
    breath = sin(2 * pi * f / 85)
    p[:56] += [
        -0.022 * sin(a - 0.17) * walk,
        sit * (chair + 0.154 - 0.89)
        - walk * (0.023 + 0.011 * cos(2 * a - 0.25))
        - 0.409 * kneel,
        z - 0.369 * sit - 0.027 * kneel,
    ]
    lean = (
        0.034
        + 0.007 * breath
        + walk * (0.033 + 0.012 * cos(2 * a))
        + 0.046 * sit
        + 0.115 * kneel
        + 0.107 * w.old
    )
    swivel(p, r, 1, 56, ry(0.054 * walk * cos(a)) @ rx(lean))
    swivel(p, r, 4, 8, rx(-0.56 * lean + 0.228 * kneel + 0.031 * w.old))
    swivel(p, r, 5, 8, ry(0.05 * walk * sin(a) + 0.007 * breath))
    for s, j, k in SIDES:
        p[j] += p[0] - w.base[0]
        u = phase + (0.5 if s == 1 else 0)
        swing = soft(0.5, 1.0, u % 1)
        ankle = w.base[j + 2].copy()
        ankle[0] += s * (0.037 + 0.009 * sit - 0.014 * walk)
        ankle[1] += 0.008 + 0.065 * walk * sin(pi * swing)
        ankle[2] += (
            walk * step * (0.56 + 2 * (np.floor(u) - (0.5 if s == 1 else 0) + swing))
            - 0.025 * sit
        )
        if kneel:
            ankle[1:] = [0.225, -0.31]
        leg(w, p, r, j, ankle, 1.49 * kneel)
        p[k + 1, 0] += s * (0.029 + 0.003 * sit)
        sway = s * 0.246 * cos(a - 0.185) * walk
        upper = unit(
            V(
                [
                    s * (0.398 - 0.013 * w.old),
                    -1.0,
                    0.7 * sway - 0.03 + 0.14 * sit + 0.22 * kneel,
                ]
            )
        )
        fore = unit(
            V(
                [
                    s * (0.161 + 0.05 * walk - 0.37 * sit - 0.34 * kneel),
                    -1.0 + 0.735 * sit + 0.11 * kneel,
                    0.134 + 0.86 * sway + 0.76 * sit + 0.46 * kneel,
                ]
            )
        )
        palm = unit(fore + [-s * 0.22 * sit, -0.21 * sit, 0.092 * sit])
        edge = V([-s * sit, -0.08 * sit, 1 - 0.875 * sit])
        for h, d in ((k + 1, upper), (k + 2, fore)):
            bone = w.b[h + 1] - w.b[h]
            r[h] = align(bone, d)
            p[h + 1] = p[h] + np.linalg.norm(bone) * d
        h = k + 3
        r[h] = (
            frame_axes(palm, edge)
            @ frame_axes(w.b[h + 9] - w.b[h], w.b[h + 5] - w.b[h + 17]).T
        )
        hand(w, p, r, k, 0.54 - 0.36 * sit - 0.17 * kneel)
    body = w.skin(p, r)
    return SimpleNamespace(
        w=w,
        role="bishop",
        action=action,
        f=f,
        p=p,
        r=r,
        body=body,
        scale=w.scale,
        breath=breath,
        sit=sit,
        kneel=kneel,
        chair=chair,
        lean=lean,
        a=a,
        z=z,
        walk=walk,
        offer=0.0,
        seed=w.seed,
    )


def grade(m, v):
    v = v.copy()
    rel = v - m.p[5]
    gate = soft(-0.154, -0.03, rel[:, 1])
    if m.w.profile == "child":
        v += rel * gate[:, None] * [0.176, 0.129, 0.176]
        v[:, 0] *= 1.029
        v[:, 1] *= 0.963
    if m.w.profile == "woman":
        v[:, 0] *= 0.957
    return v * m.scale
