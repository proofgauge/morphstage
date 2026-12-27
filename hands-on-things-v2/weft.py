import numpy as np
from numpy import cos, sin

"""Moving textile positions use the same 24 Hz clock as the hands."""

from kin import apply, ramp, xyz


def cloth(a):
    m = a.m
    t = m.u[:, None, None]
    l = np.linspace(-0.7, 0.7, 53)[None, :, None]
    v = np.linspace(-0.7, 0.7, 47)[None, None, :]
    fall = ramp(t, 0.041, 0.498)
    settle = ramp(t, 0.431, 0.711)
    rest = m.seat + 0.51
    # Behind the rail, in front, then turn onto the seat pan.
    wrap = (
        0.508
        - 0.063 * np.tanh(v / 0.051)
        + 0.498 * np.logaddexp(0, (v - 0.465) * 61) / 61
    )
    y = rest - 0.982 * np.sqrt(v * v + 0.0012) + np.logaddexp(0, (v - 0.472) * 64) / 64
    right, left = (a.centres[s][0] for s in (-1, 1))
    c = (right + left)[:, None, None] * 0.5
    span = (left - right)[:, None, None, 0] * 0.5
    width = 0.602 + 0.398 * settle
    x = c[..., 0] + l * (span / 0.231) * (1 - settle) + l * width * settle
    x = x + 0.008 * sin(12 * l + 5 * v + t * 4)
    z = c[..., 2] - 0.09 * np.tanh(v / 0.089) + 0.152 * fall
    h = c[..., 1] - 0.904 * np.sqrt(0.001 + v * v) - 0.06 * cos(6.1 * l) ** 2
    y = h * (1 - settle) + y * settle
    z = z * (1 - settle) + wrap * settle
    f = (
        0.036 * sin(32 * l + 1.7 * v + 2.3 * t)
        + 0.011 * sin(59 * l + 4 * v)
        + 0.006 * sin(19 * v + l * 7)
    )
    z = z + f * (0.51 + 0.49 * ramp(abs(v), 0, 0.27))
    y += 0.022 * sin(24 * l + 2 * v + sin(3 * t)) - 0.21 * settle * ramp(
        abs(l), 0.191, 0.65
    )
    v0 = xyz(x, y, z)
    for j, side in [(9, -1), (43, 1)]:
        grip = a.centres[side][0]
        delta = grip - v0[:, j, 23]
        att = np.exp(
            -(((np.arange(53) - j) / 6.7) ** 2)[:, None]
            - ((np.arange(47) - 23) / 8.8) ** 2
        )
        v0 += delta[:, None, None, :] * att[None, :, :, None] * (1 - settle[..., None])
    m.fabric["cloak"] = v0


def net(a):
    m = a.m
    t = m.u[:, None, None]
    # A short repair shuttle crosses a single opening twice.
    c, w = a.centres[-1]
    from digits import axis

    tip = c - 0.103 * apply(w, axis(-1, "needle"))
    m.needle = tip
    anchor = a.centres[1][0]
    i = np.linspace(-0.42, 0.42, 25)[None, :, None]
    j = np.linspace(-0.28, 0.28, 17)[None, None, :]
    strain = ramp(t, 0.641, 0.872)
    u = ramp(t, 0.053, 0.405)
    x = (
        i
        + 0.012 * sin(j * 10 + i * 7)
        - 0.023
        * strain
        * np.tanh((i + 0.056) / 0.075)
        * np.exp(-(((i + 0.056) / 0.139) ** 2) - (j / 0.128) ** 2)
    )
    z = j - 0.031 + 0.009 * sin(i * 12) + 0.011 * cos(j * 13 + t)
    y = (
        0.562
        + 0.023 * sin(i * 17 + j * 8)
        - 0.085 * ramp(abs(i), 0.173, 0.403)
        - 0.11 * ramp(j, 0.088, 0.251)
    )
    y += 0.057 * np.exp(-(((abs(i) - 0.132) / 0.082) ** 2))
    v = xyz(x, y, z)
    weight = np.exp(-(((i - 0.14) / 0.135) ** 2) - (j / 0.106) ** 2)
    v += weight[..., None] * (anchor - v[:, 16, 8])[:, None, None, :]
    pull = np.exp(-(((i + 0.025) / 0.093) ** 2) - (j / 0.09) ** 2)
    v[:, :, :, 1] += 0.037 * strain * pull
    v[:, :, :, 0] += u * 0.028 * pull * np.tanh((i + 0.019) / 0.023)
    m.fabric["net"] = v
