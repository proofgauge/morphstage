"""Position the skeleton for the support surface before cutting the garment. Y up."""

from types import SimpleNamespace

import numpy as np
from numpy import array as V
from numpy import cos, pi, sin

from actions import hand, leg, limb
from actors import SIDES, align, frame_axes, rx, ry, rz, soft, unit
from people import model
from poses import swivel

POSES = ["chair", "low", "floor", "kneel", "lunge", "recline"]
PROFILES = ["man", "woman", "elder"]
FITS = {"lean": 0.874, "regular": 1.0, "broad": 1.156}


def control(motion, t):
    if motion == "rest":
        return 1.0, 0.0, 1.0
    if motion == "sit":
        return soft(0.08, 0.91, t), 0.02, 0.13
    if motion == "rise":
        return 1 - soft(0.12, 0.93, t), 0.04, 0.11
    if motion == "hands":
        return 1.0, 0.16, soft(0.12, 0.85, t)
    if motion == "lean":
        return 1.0, soft(0.09, 0.91, t), 1.0
    if motion == "return":
        return 1.0, 1 - soft(0.05, 0.9, t), 0.9
    raise KeyError(motion)


def pose(place="chair", profile="man", fit="regular", motion="rest", t=0.0):
    w = model(profile)
    blend, bend, release = control(motion, t)
    p, r = w.base.copy(), w.rot.copy()
    seated = place in ("chair", "low", "floor", "recline")
    low = place == "low"
    ground = place in ("floor", "recline")
    down = place == "kneel"
    recline = place == "recline"
    lunge = place == "lunge"
    high = place == "chair"
    sit = blend * int(seated)
    y, z = {
        "chair": (0.586, -0.364),
        "low": (0.393, -0.362),
        "floor": (0.15, -0.31),
        "recline": (0.153, -0.286),
        "kneel": (0.478, -0.035),
        "lunge": (0.479, -0.048),
    }[place]
    breath = 0.6 * sin(2 * pi * t * 0.89) + 0.3 * cos(2 * pi * t * 1.04)
    p[:56] += [0, (y - 0.890) * blend, z * blend + 0.036 * sin(pi * blend)]
    lean = (
        0.068
        + 0.069 * seated
        + 0.098 * down
        + 0.042 * lunge
        + 0.093 * w.old
        + 0.245 * bend
        + 0.28 * sin(pi * blend)
        - 0.387 * recline
        + 0.007 * breath
    )
    swivel(p, r, 1, 56, rz(0.831 * recline) @ ry(-0.19 * recline) @ rx(lean))
    swivel(p, r, 4, 8, rz(-0.49 * recline) @ rx(-0.38 * lean + 0.13 + 0.043 * bend))
    swivel(p, r, 5, 8, ry(0.022 * breath + 0.086 * recline))
    for side, j, k in SIDES:
        p[j] += p[0] - w.base[0]
        pitch = 0.0
        ankle = w.base[j + 2].copy()
        ankle[0] = side * (0.119 + 0.041 * blend)
        ankle[1] = 0.081
        ankle[2] = -0.028 + (0.035 * high + 0.178 * low) * blend
        if ground:
            ankle[0] = side * 0.167 + 0.044 * recline
            ankle[1:] = [0.083, z + 0.763 - 0.029 * (side > 0)]
            pitch = -1.042
        if down or (lunge and side < 0):
            ankle[1:] = [0.126, z - 0.272]
            pitch = 1.612
        if lunge and side > 0:
            ankle[1:] = [0.081, z + 0.434]
        if ground:
            limb(w, p, r, j, ankle, V([0.021 * side, 1.0, 0.08]))
            r[j + 2] = rx(pitch)
            p[j + 3] = p[j + 2] + r[j + 2] @ (w.b[j + 3] - w.b[j + 2])
            r[j + 3] = r[j + 2].copy()
        else:
            leg(w, p, r, j, ankle, pitch)
        if down or (lunge and side < 0):
            # Knee below the hip, foot trailing with instep on the mat.
            knee = p[j] + unit([0.11 * side, -1, 0.187]) * np.linalg.norm(
                w.b[j + 1] - w.b[j]
            )
            p[j + 1] = knee
            p[j + 2] = knee + unit([side * 0.062, -0.021, -1]) * np.linalg.norm(
                w.b[j + 2] - w.b[j + 1]
            )
            r[j] = align(w.b[j + 1] - w.b[j], knee - p[j])
            r[j + 1] = align(w.b[j + 2] - w.b[j + 1], p[j + 2] - knee)
            r[j + 2] = rx(2.73)
            p[j + 3] = p[j + 2] + r[j + 2] @ (w.b[j + 3] - w.b[j + 2])
            r[j + 3] = r[j + 2]
        # Bring the wrist in under a flexed elbow, then turn the palm down.
        p[k + 1, 0] += (0.028 + (0.022 if profile == "woman" and high else 0)) * side
        shoulder = p[k + 1]
        rest = shoulder + V([side * 0.106, -0.471, 0.043])
        knee = p[j + 1]
        desk = V(
            [
                side * 0.176,
                knee[1]
                + 0.169
                + 0.024 * lunge
                + 0.034 * (lunge and w.old)
                + 0.054 * (high and profile == "woman"),
                knee[2] - 0.092,
            ]
        )
        if down or (lunge and side < 0):
            desk = shoulder + [0.083 * side, -0.451, 0.172]
        if ground:
            desk = V([0.207 * side + 0.012, knee[1] + 0.175, knee[2] - 0.047])
        up = shoulder + [side * 0.066, -0.237, 0.304]
        end = rest + blend * ((1 - release) * up + release * desk - rest)
        if recline and side < 0:
            end = shoulder + [-0.286, -0.286, 0.170]
        if recline and side > 0:
            end = shoulder + [0.089, -0.113, 0.315]
        reach = end - shoulder
        lim = np.linalg.norm(np.diff(w.b[k + 1 : k + 4], axis=0), axis=1).sum() - 0.012
        end -= unit(reach) * np.logaddexp(0, 112 * (np.linalg.norm(reach) - lim)) / 112
        pole = V([side * 0.57, -1.0, -0.55])
        if recline and side < 0:
            pole = V([-0.64, -1.53, -0.19])
        if recline and side > 0:
            pole = V([1.5, -0.51, -0.31])
        limb(w, p, r, k + 1, end, pole)
        fore = unit(p[k + 3] - p[k + 2])
        palm = unit(
            (1 - blend) * fore
            + blend * V([-side * 0.147, -0.071 - 0.143 * release, 0.985])
        )
        if down or (lunge and side < 0):
            palm = unit(fore + [0, 0.01, 0.21])
        if recline and side > 0:
            palm = unit([-0.41, 0.49, 0.85])
        if recline and side < 0:
            palm = unit([0.832, 0.273, 0.495])
        edge = unit(V([-side * blend, 0.24, 1 - 0.973 * blend]))
        h = k + 3
        r[h] = (
            frame_axes(palm, edge)
            @ frame_axes(w.b[h + 9] - w.b[h], w.b[h + 5] - w.b[h + 17]).T
        )
        hand(w, p, r, k, 0.33 - 0.18 * release)
    body = w.skin(p, r)
    seed = w.seed + 0.77 * POSES.index(place) + 0.51 * list(FITS).index(fit)
    return SimpleNamespace(
        w=w,
        body=body,
        p=p,
        r=r,
        seed=seed,
        role="bishop",
        action=place,
        scale=w.scale,
        f=t,
        walk=0.0,
        offer=0.0,
        a=2 * pi * t,
        chair=0.405 if high else 0.237 if low else 0.0,
        lean=lean,
        sit=sit,
        kneel=down,
        breath=breath,
        z=z,
        ground=ground,
        bend=bend,
        shaped=FITS[fit],
        fold=blend,
        width=FITS[fit],
    )


def transform(m, v):
    return (
        v
        * V(
            [
                m.width * (0.957 if m.w.profile == "woman" else 1.0),
                1,
                1 + (m.width - 1) * 0.58,
            ]
        )
        * m.scale
    )
