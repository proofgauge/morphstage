"""Motion motifs and contact goals. All coordinates in local bind metres."""

from math import pi, sin, cos, floor
import numpy as np
from rig import V, X, UP, Z, ramp, curve, mix, unit


def ink(t):
    """Five lines, three unequal strokes of writing per line and one refill."""
    t = t % 14.0
    row = min(4, int(t / 2.6))
    s = t - row * 2.6
    z = 0.062 - 0.032 * row
    start = V([-0.133, 0, z])
    if s < 2.13:
        words = [(0, 0.546, 0.064), (0.736, 1.17, 0.048), (1.374, 2.13, 0.086)]
        x = 0
        tip = 0
        mark = False
        for a, b, d in words:
            x += d * ramp(a, b, s)
            if a < s < b:
                mark = True
            tip += 0.0065 * sin(pi * ramp(b, b + 0.16, s))
        return start + V([x, tip, 0.0031 * sin(x * 411) + 0.0012 * sin(x * 211)]), mark
    a = start + X * 0.198
    if row == 4:
        pot = V([-0.298, 0.027, 0.061])
        approach = ramp(2.13, 2.83, s)
        depart = ramp(3.04, 3.6, s)
        return (
            mix(mix(a, pot, approach), V([-0.133, 0, 0.062]), depart)
            + UP * 0.049 * sin(pi * (approach + depart) % pi),
            False,
        )
    m = ramp(2.13, 2.60, s)
    return mix(a, start - 0.032 * Z, m) + 0.032 * UP * sin(pi * m), False


def exchange(t):
    return ramp(0.62, 2.05, t)


def shift(t):
    return 2 * ramp(2.86, 5.22, t % 16) - 1 - 2 * ramp(10.86, 13.22, t % 16)


def phrase(t):
    return 0.5 * cos(pi * (floor(t / 1.55) + ramp(0.02, 0.46, (t / 1.55 % 1) * 1.55)))


def approach(u):
    return ramp(0.075, 0.36, u) * ramp(0.945, 0.745, u)


def arms(score, name, s, p, w, t, u, swing):
    """Return a wrist goal, pitch, yaw, roll, flex, opposition and envelope."""
    if score.partner is not None:
        q = score.partner.wrist(score, s, p, t, u)
        if q is not None:
            return q
    if name == "wait":
        style = score.wait
        breath = sin(t * 1.77 + w.phase[4])
        shift = sin(t * 1.273 + w.phase[2])
        y = 0.189 + 0.009 * breath
        z = 0.222 + 0.037 * w.old + 0.004 * shift
        if style == 0:
            # The palms face one another, just beyond the cloth.
            return (
                V([s * 0.02, y, z + 0.016 + 0.026 * w.young]),
                0.47,
                -s * 0.215,
                0.02,
                0.045,
                0.25,
                1.0,
            )
        if style == 1:
            return (
                V(
                    [
                        s * (0.155 + 0.012 * breath),
                        0.175 + 0.006 * shift,
                        0.157 + 0.029 * w.old,
                    ]
                ),
                0.68,
                -s * 0.62,
                0.1,
                0.42,
                0.43,
                1.0,
            )
        if style == 2:
            return (
                V(
                    [
                        -s * 0.03,
                        0.307 + 0.067 * s + 0.006 * breath,
                        z + 0.052 - 0.045 * s,
                    ]
                ),
                1.54,
                -s * 1.52,
                0.21,
                0.22,
                0.22,
                1.0,
            )
        if style == 3:
            if s < 0:
                return (
                    V([-0.081, y - 0.021, z + 0.041]),
                    1.34,
                    1.41,
                    0.53,
                    0.28,
                    0.37,
                    1.0,
                )
            return V([0.063, y + 0.042, z + 0.054]), 1.22, -1.44, 0.96, 0.32, 0.51, 1.0
        if style == 4:
            if s > 0:
                return V([0.195, 0.155, 0.171]), 0.94, -0.59, 0.33, 0.34, 0.35, 1.0
            return (
                V([-0.264, 0.175 + 0.005 * shift, 0.244]),
                1.53,
                0.22,
                0.15,
                0.94,
                0.78,
                1.0,
            )
        beat = sin(5.12 * t + w.phase[6]) * 0.44 + sin(3.1 * t + w.phase[0]) * 0.56
        return (
            V(
                [
                    s * (0.127 + 0.022 * beat),
                    y - 0.06 + s * 0.031 * shift,
                    z + 0.023 * beat,
                ]
            ),
            1.03 + 0.25 * beat,
            -s * 0.41,
            0.12,
            0.36 + 0.16 * beat,
            0.36,
            1.0,
        )
    if name == "talk":
        n = int(t / 1.55)
        style = score.gesture if score.gesture is not None else n % 6
        side = s * (-1 if n % 2 else 1)
        beat = (t / 1.55 % 1) * 1.55
        effort = ramp(0, 0.48, beat) * ramp(1.55, 0.91, beat)
        if style == 5:
            return None
        a = 0.57 if side > 0 and style < 3 else 1
        x, y, z, pitch, yaw, roll, curl = [
            (0.281, 0.19, 0.413, 1.71, 0.31, -0.97, 0.045),
            (0.163, 0.243, 0.336, 2.37, 0.13, -0.48, 0.82),
            (0.12, 0.266, 0.23, 2.27, 1.07, 0.015, 0.16),
            (0.224, 0.092, 0.376, 1.43, 0.14, 1.29, 0.069),
            (0.385, 0.216, 0.286, 1.77, -0.59, 0.107, 0.124),
        ][style]
        return (
            V([s * x, y + 0.014 * sin(t * 6), z]),
            pitch,
            -s * yaw,
            roll,
            curl,
            0.266,
            a * effort,
        )
    if name == "write":
        tip, _ = ink(t)
        if s < 0:
            return V([-0.117, 0.279, 0.403]) + tip, 1.36, 0.49, -0.42, 0.67, 0.88, 1.0
        return (
            V(
                [
                    0.18,
                    0.233,
                    0.388
                    - 0.087 * ramp(3, 4.5, t % 14)
                    + 0.087 * ramp(10.66, 12.04, t % 14),
                ]
            ),
            1.42,
            -0.31,
            1.09,
            0.096,
            0.16,
            1.0,
        )
    if name in ("sit", "rise") and s < 0:
        a = u if name == "sit" else 1 - u
        knee = p[57] - p[0]
        hip = p[56] - p[0]
        target = mix(hip, knee, 0.52) + V([-0.046, 0.14, 0.114])
        return (
            target,
            0.934,
            -0.255,
            1.36,
            0.096,
            0.17,
            ramp(0.043, 0.35, a) * ramp(1, 0.863, a),
        )
    if name in ("gate", "run"):
        f = s * swing
        return (
            V([s * 0.328, 0.184 + f * 0.202, 0.248 + 0.335 * f]),
            1.233 + 1.52 * f,
            0.04,
            0.042,
            0.74,
            0.61,
            1.0,
        )
    if name == "jar" and s == 1:
        target = p[33] - p[0] + V([0.163, 0.222, 0.164])
        return target, 2.909 - 0.48 * w.young, -0.45, 0.11, 0.27, 0.35, 1.0
    if name == "knead":
        a = t * (4.28 + 0.17 * sin(t)) + 0.27 * s
        target = V([s * 0.117, 0.01 + 0.048 * cos(a), 0.405 + 0.069 * sin(a)])
        return (
            target,
            1.02 + 0.22 * sin(a),
            -s * 0.14,
            1.24,
            0.245 + 0.151 * cos(a),
            0.21,
            1.0,
        )
    if name == "wrap":
        beat = 2.33 * t
        target = V(
            [
                s * (0.157 + 0.052 * cos(beat)),
                0.147 + 0.068 * sin(beat + s * 0.54),
                0.284 + 0.052 * sin(beat),
            ]
        )
        return target, 1.333 + 0.34 * cos(beat), -s * 0.275, 0.12, 0.586, 0.37, 1.0


def flatten(w, skin, p, s, normal, point, strength):
    """Compress the contacting patch against an oriented support plane."""
    ix = w.arms[s]
    d = (skin[ix] - point) @ normal
    skin[ix] += normal * (
        np.logaddexp(0, (0.00042 - d) * 740)[:, None] / 740 * strength
    )


def supports(score, name, w, skin, p, t, u):
    if name == "wait" and score.wait == 3:
        from touch import press

        actor = w, skin, p
        press(actor, actor, 1, ("hand", -1), UP)
    if name == "wait" and score.wait == 0:
        join = 1.0
        for s, h in ((-1, 11), (1, 35)):
            # Abduct thumbs to lie parallel to the index fingers, then
            # distribute pad compression over a small nonzero thickness.
            hand = w.hands[s]
            idx = hand.dst
            amount = curve(0.016, 0.068, hand.z) * curve(-0.002, 0.038, hand.s) * join
            skin[idx] += amount[:, None] * V([s * 0.061, 0.009, -0.001])
            ix = w.arms[s]
            d = (skin[ix] - p[0]) @ (s * X)
            skin[ix] += (
                s
                * X
                * (
                    np.logaddexp(0, (0.00098 - d) * 314)[:, None]
                    / 314
                    * ramp(0.0, 0.68, join)
                    * 0.984
                )
            )
    if name == "write":
        for s in (-1, 1):
            ix = w.pads[s][0]
            level = score.chair + 0.297
            skin[ix, 1] += np.logaddexp(0, (level - skin[ix, 1]) * 910) / 910
    if name in ("sit", "rise"):
        from touch import press

        m = u if name == "sit" else 1 - u
        a = ramp(0.311, 0.481, m) * ramp(0.935, 0.863, m)
        actor = w, skin, p
        if a:
            press(actor, actor, -1, ("leg", -1), unit(V([0, 1, 0.49])), a)
