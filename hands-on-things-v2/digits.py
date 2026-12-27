from functools import lru_cache

import numpy as np
from numpy import cos, sin

"""Index through little finger curl towards the palm. Thumb opposition is separate."""

from scipy.optimize import least_squares

from kin import (
    RADIUS,
    T,
    V,
    Y,
    alignv,
    apply,
    mag,
    palm,
    parents,
    unit,
    xyz,
)

# radius, distance into palm, distal offset, number of pads
TOOLS = {
    "coin": (0.0025, 0.036, 0.116, 2),
    "cane": (0.016, 0.038, 0.096, 5),
    "book": (0.011, 0.034, 0.107, 5),
    "pinch": (0.003, 0.034, 0.115, 2),
    "cup": (0.009, 0.036, 0.113, 3),
    "cord": (0.003, 0.036, 0.111, 3),
    "pen": (0.003, 0.035, 0.116, 3),
    "needle": (0.0025, 0.033, 0.116, 3),
}


def grip(s, key):
    _, x, z, _ = TOOLS[key]
    return V([-s * x, 0.003, z])


def axis(s, key):
    return unit([0.218 * s, 0.90, -0.39]) if key in ("pen", "needle") else Y


COIN = V([0, 0.011, 0.023])
COIN_AXIS = unit([0, 1, 0.08])


def solid(q, key):
    if key == "coin":
        v = q - COIN
        y = v @ COIN_AXIS
        a = abs(y) - 0.0025
        d = mag(v - y[..., None] * COIN_AXIS) - 0.022
        return np.hypot(a.clip(min=0), d.clip(min=0)) + np.minimum(0, np.maximum(a, d))


def sdf(v, s, key):
    q = v - grip(s, key)
    if key == "coin":
        return solid(q, key)
    d = axis(s, key)
    radial = q - (q @ d)[..., None] * d
    return mag(radial) - TOOLS[key][0]


def path(a, side, thumb):
    # MCP, PIP and DIP angles about the local flexion axis. Elevation in palm plane.
    yaw = np.deg2rad(a[..., :3])
    phi = yaw[..., 0:1] + np.cumsum(
        yaw * (V([0, -1, -1]) if thumb else V([0, 1, 1])), axis=-1
    )
    el = np.deg2rad(a[..., 3:])
    return xyz(-side * sin(phi) * cos(el), sin(el), cos(phi) * cos(el))


def repose(style):
    row = [8, 8, 5] if style == "flat" else [13, 20, 12]
    a = np.array(
        [[37, 7, 10, 27, 23, 12], *[row + [(2.6 - i) * 3] * 3 for i in range(1, 5)]],
        float,
    )
    if style == "flat":
        a[0] = [2, 6, 7, 38, 31, 19]
        a[1:, :3] = [2, 1, 1]
    return a


@lru_cache(128)
def contact(side, key, bind):
    b = np.array(bind).reshape(-1, 3)
    _h, _w, q = palm(side, b)
    q = q.reshape(5, 4, 3)
    result = repose("loose")
    for i in range(5):
        start = q[i, 0]
        L = mag(np.diff(q[i], axis=0))
        thumb = not i
        if thumb:
            init = V([53, 34, 31, 7, -8, -10])
            lo = [22, 0, 0, -16, -27, -43]
            hi = [70, 54, 74, 43, 32, 37]
        else:
            init = V([34, 68, 43, -1, 0, 0])
            lo = [0, 0, 0, -17, -22, -22]
            hi = [88, 106, 77, 18, 22, 22]
            if i >= TOOLS[key][-1]:
                init = V([26, 56, 33, -8, -8, -8])
        if key == "coin" and i >= 1:
            init = V([18, 35, 32, 13, 7, 0]) if i == 1 else V([44, 86, 61, -9, -7, -5])
        if key in ("needle", "pen") and i == 1:
            init = V([19, 42, 50, 7, 6, 4])

        def cost(a, thumb=thumb, L=L, start=start, i=i, init=init):
            seg = path(a, side, thumb) * L[:, None]
            v = start + np.cumsum(seg, axis=0)
            samples = v[:, None] - np.linspace(0, 1, 11)[None, :, None] * seg[:, None]
            g = sdf(samples, side, key) - RADIUS[i]
            touch = i < TOOLS[key][-1]
            avoid = np.minimum(0.0, g - 0.00046)
            target = g.min() - 0.00055 if touch else 0.0
            bend = np.diff(a[3:]) * 0.035
            return np.r_[avoid.ravel() * 3600, target * 4300, (a - init) * 0.017, bend]

        guess = least_squares(cost, init, bounds=(lo, hi), max_nfev=90)
        if not thumb and guess.cost > 2:
            alt = least_squares(
                cost, [12, 88, 59, 0, 0, 0], bounds=(lo, hi), max_nfev=100
            )
            if alt.cost < guess.cost:
                guess = alt
        result[i] = guess.x
    return result


def fingers(body, side, W, style="loose", key=None, amount=None):
    m = body.m
    h, axes, _q = palm(side, m.b)
    body.r[:, h] = W @ axes.T
    f = np.broadcast_to(repose(style), (m.n, 5, 6)).copy()
    if key:
        a = contact(side, key, tuple(m.b.ravel()))
        f += (a - f) * (amount[:, None, None] if amount is not None else 1)
    body.curl[side] = f
    for i in range(5):
        k = h + 1 + i * 4
        d = path(f[:, i], side, i == 0)
        for j in range(k, k + 4):
            a = parents[j]
            body.p[:, j] = body.p[:, a] + apply(body.r[:, a], m.b[j] - m.b[a])
            if j == k + 3:
                body.r[:, j] = body.r[:, j - 1]
            else:
                body.r[:, j] = (
                    W @ alignv(axes.T @ (m.b[j + 1] - m.b[j]), d[:, j - k]) @ axes.T
                )


def measure(body, side, key, active):
    m = body.m
    c, w = body.centres[side]
    h, _, _ = palm(side, m.b)
    p = apply(T(w[active])[:, None], body.p[active, h + 1 : h + 21] - c[active, None])
    p = p.reshape(-1, 5, 4, 3) + grip(side, key)
    a = p[:, :, :-1, None, :]
    b = p[:, :, 1:, None, :]
    samples = a + (b - a) * np.linspace(0, 1, 31)[None, None, None, :, None]
    gap = sdf(samples, side, key).min((2, 3)) - RADIUS
    return gap
