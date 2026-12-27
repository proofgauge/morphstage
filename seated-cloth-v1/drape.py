"""Pattern strips pass from the waist over a pair of thigh and shin supports."""

import numpy as np
from numpy import cos, exp, pi, sin
from scipy.interpolate import PchipInterpolator

from actors import soft
from cut import (
    BAND,
    CIRC,
    SKIRT,
    SLEEVE,
    A,
    C,
    N,
    S,
    bodice,
    fall,
    folds,
    pattern,
    power,
    sleeve,
    tension,
    vec,
)


def sag(angle, t, m):
    x = power(sin(angle), 0.84)
    # Three unequal tension ridges run out between the knees.
    g = exp(-(((x - 0.013) / 0.369) ** 2))
    v = -0.046 * g
    for j, c in enumerate((-0.289, -0.038, 0.231)):
        seed = m.seed + 2.403 * j
        middle = c + 0.056 * sin(5.6 * t + seed) + 0.095 * (t - 0.55) * sin(seed * 0.4)
        w = 0.068 + 0.016 * sin(seed + 0.83) + 0.026 * t
        v = v + (0.018 + 0.009 * cos(2.57 * seed + 0.82)) * exp(
            -(((x - middle) / w) ** 2)
        )
        v -= 0.007 * exp(-(((x - middle - 0.089) / (w * 0.49)) ** 2))
    v += (
        0.0029
        * sin(55 * x + 4.3 * t + sin(16 * t + angle * 13))
        * exp(-((x / 0.64) ** 2))
    )
    return (
        v * soft(0.12, 0.65, cos(angle)) * soft(0.12, 0.38, t) * soft(0.976, 0.671, t)
    )


def tailored(m, waist):
    p = m.p[0]
    u = power(S, 0.86)
    c = power(C, 0.64)
    across = soft(-0.641, 0.104, S) if m.action == "lunge" else soft(-0.39, 0.39, S)
    _left, _right = m.p[57], m.p[61]

    def leg_values(shift):
        a, b = m.p[57 + shift], m.p[61 + shift]
        return a[:, None] + (b - a)[:, None] * across

    _, ky, kz = leg_values(0)
    _, ay, az = leg_values(1)
    hi = soft(0.13, 0.366, ky)
    ground = m.ground
    kneel = m.action == "kneel"
    lunge = m.action == "lunge"
    seat = m.chair
    t = np.linspace(0, 1, SKIRT + 1)[:, None]
    wave = folds(A, t, m.seed, 0.826)
    high = m.sit

    # Place stations on the front and back seams independently.
    def ring(w, h, b, z, r, side=None):
        side = 0 if side is None else side
        return vec(
            p[0] + u * w + side * (1 - C * C),
            (b + h) * 0.5 + (h - b) * 0.5 * c,
            (r + z) * 0.5 + (z - r) * 0.5 * c,
        )

    a = p[1]
    b = p[2]
    b + 0.16
    knee_z = kz + 0.098
    ky + 0.114
    bt = seat + 0.009
    if kneel or lunge:
        # With one knee forward, release more length down just that side.
        z0 = b + 0.206
        np.where(C > 0, kz + 0.14, b - 0.221)
        kk = ky + 0.096
        path = [
            waist,
            ring(0.194, a + 0.05, a + 0.034, b + 0.189, b - 0.174),
            ring(
                0.212,
                a - 0.009 + 0.032 * hi,
                a - 0.071,
                b + 0.218 + 0.076 * hi,
                b - 0.208,
            ),
            ring(
                0.259,
                a + 0.30 * (ky - a) + 0.128 * hi,
                a - 0.164,
                0.32 * z0 + 0.68 * knee_z,
                b - 0.253,
            ),
            ring(
                0.255,
                a + 0.61 * (ky - a) + 0.151 * hi,
                a - 0.206,
                0.08 * z0 + 0.92 * knee_z,
                b - 0.283,
            ),
            ring(0.248, kk, 0.215, knee_z + 0.053, b - 0.318),
            ring(0.262, 0.068 + 0.326 * hi, 0.175, knee_z + 0.081, b - 0.37),
            ring(0.268, 0.029 + 0.236 * hi, 0.135, knee_z + 0.106, b - 0.435),
            ring(0.279, 0.019 + 0.145 * hi, 0.093, knee_z + 0.123, b - 0.534),
            ring(0.325, 0.010 + 0.068 * hi, 0.006, knee_z + 0.155, b - 0.682),
        ]
    else:
        soft(0.08, 0.46, a - ky)
        z0 = b + 0.205
        az + 0.103
        edge = -0.141
        soft(0.378, 0.2, ky)
        shape = [
            waist,
            ring(0.2, a + 0.107, a + 0.016, b + 0.194, b - 0.195),
            ring(0.218, a + 0.083, bt + 0.039, b + 0.241, b - 0.209),
            ring(
                0.23,
                0.49 * (a + ky) + 0.104,
                bt + 0.006,
                b * 0.175 + kz * 0.825,
                b - 0.157,
            ),
            ring(0.235, ky + 0.111, bt, kz - 0.014, b + 0.045),
            ring(0.24, ky + 0.084, bt, kz + 0.084, b + 0.145),
        ]
        if ground:
            path = shape + [
                ring(0.246, ky + 0.069, 0.016, kz + 0.141, kz - 0.175),
                ring(0.244, 0.5 * (ky + ay) + 0.092, 0.011, kz + 0.237, kz + 0.022),
                ring(0.255, ay + 0.091, 0.012, az - 0.117, az - 0.181),
                ring(0.254, ay + 0.061, 0.011, az - 0.048, az - 0.135),
            ]
        else:
            path = shape + [
                ring(0.246, ky + 0.017, seat + 0.017, kz + 0.133, edge),
                ring(
                    0.248,
                    0.5 * (seat + ky) - 0.109,
                    seat * 0.64,
                    kz * 0.61 + az * 0.39 + 0.139,
                    az - 0.119,
                ),
                ring(0.244, 0.199, min(0.189, seat * 0.45), az + 0.138, az - 0.127),
                ring(0.251, 0.092, 0.101, az + 0.157, az - 0.113),
            ]
    result = PchipInterpolator(np.linspace(0, 1, len(path)), np.array(path), axis=0)(
        t[:, 0]
    )
    r = soft(0.03, 0.38, t)
    bias = sin(6.7 * t + 2.6 * A + m.seed)
    # Pronounced load transfer across the outer kneecap, slack along the inner edge.
    crest = sag(A, t, m)
    face = soft(0.32, 0.685, t) if not ground else 0.0
    result[:, :, 1] += crest * (1 - 0.66 * face)
    result[:, :, 2] += crest * (0.29 + face * 0.91)
    ripple = 0.0052 * sin(t * 47 + 1.1 * bias + 4 * A) + 0.0023 * sin(
        t * 91 + A * 7 + m.seed
    )
    strain = 1 - 0.734 * exp(-(((abs(u) - 0.61) / 0.224) ** 2)) * exp(
        -(((t - 0.5) / 0.21) ** 2)
    )
    result += (strain * r * (wave + 0.004 * bias + ripple))[..., None] * vec(
        S, 0.28 * soft(0.47, 0.04, t), C
    )
    result[:, :, 1] += (
        r * r * (0.012 * sin(A * 9.3 + m.seed) + 0.005 * sin(21 * A + 1.4))
    )
    if ground:
        result[:, :, 1] += (
            soft(0, 0.196, t) * soft(0.51, 0.20, t) * 0.107 * soft(0.28, 0.76, C)
        )
        result[:, :, 0] += r * 0.021 * S + soft(0.4, 0.85, t) * (
            0.04 if m.action == "recline" else 0
        )
    if not (kneel or lunge):
        underside = soft(-0.68, -0.924, C) * soft(0.22, 0.337, t) * soft(0.692, 0.52, t)
        result[:, :, 1] += (seat + 0.006 - result[:, :, 1]) * underside
    if not kneel and not lunge and high < 1:
        hem = fall(m, waist)
        weight = soft(0.01, 1, high)
        result = hem + (result - hem) * weight
    return result


def make(m, style, old=False):
    top = bodice(m)
    if not old:
        i = np.arange(BAND + 1)[:, None]
        local = (top - m.p[1]) @ m.r[1]
        local[:, :, 0] *= 1 - 0.14 * soft(11, 0, i)
        local[:, :, 2] *= 1 - 0.09 * soft(19, 3, i)
        local[:, :, 1] += 0.026 * soft(6, 0, i)
        top = local @ m.r[1].T + m.p[1]
        if m.action == "recline":
            waist = local.copy()
            waist[:, :, 0] *= 1.135
            waist[:, :, 0] -= 0.071
            waist[:, :, 1] -= 0.143 * soft(0.34, -0.89, S)
            waist[:, :, 2] -= 0.018
            top += soft(15, 34, i)[..., None] * (waist + m.p[1] - top)
    if old:
        bottom = fall(m, top[-1])
    else:
        bottom = tailored(m, top[-1])
    cloth = np.concatenate([top[:-1], bottom]).reshape(-1, 3)
    paths, keep, q, uv = pattern()
    arms = []
    for side, path in zip((-1, 1), paths, strict=True):
        v = sleeve(m, side, cloth[path])
        if not old:
            t = np.linspace(0, 1, SLEEVE + 1)[1:, None]
            phase = np.linspace(0, 2 * pi, CIRC, endpoint=False)
            center = v.mean(axis=1, keepdims=True)
            radius = 1 - 0.133 * soft(0.05, 0.47, t) + 0.016 * soft(0.74, 1, t)
            folds = (
                0.064
                * sin(52 * t + 2 * sin(phase * 2 + 0.82) + m.seed)
                * exp(-(((t - 0.56) / 0.244) ** 2))
            )
            v = center + (v - center) * (radius + folds)[..., None]
            if m.action == "recline" and side < 0:
                v[:, :, 0] -= 0.014 * soft(0.3, 0.62, t)
        arms.append(v.reshape(-1, 3))
    p = np.concatenate([cloth, *arms])[keep]
    rows = keep // N
    arm = keep >= N * (BAND + SKIRT + 1)
    lap = tension()
    a = p.copy()
    for _ in range(85):
        a = lap @ a
    if not old:
        mix = np.where(arm, 0.84, 1 - 0.96 * soft(BAND - 1, BAND + 7, rows))
        p += mix[:, None] * (a - p)
    else:
        p = a
    rowmax = {
        "jacket": BAND + (30 if m.ground or m.action == "low" else 24),
        "skirt": BAND + 42,
    }.get(style, BAND + SKIRT)
    end = {"first": 25, "seventh": 36, "skirt": 32, "jacket": 36}[style]
    if m.action == "recline":
        end = min(end, 30)
    cuffs = (keep - N * (BAND + SKIRT + 1)) % (SLEEVE * CIRC) // CIRC + 1
    retain = (arm & (cuffs <= end)) | (~arm & (rows <= rowmax))
    sel = np.all(retain[q], axis=1)
    ids, quads = np.unique(q[sel], return_inverse=True)
    return p[ids], quads.reshape(-1, 4), uv[sel], keep[ids], cuffs[ids], rowmax, end
