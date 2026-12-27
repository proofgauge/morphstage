"""Metric centre surface. Coordinates X longitudinal, Y transverse, Z vertical."""

from pathlib import Path
from functools import lru_cache
import numpy as np
from numpy import array as V, sin, cos, pi, exp, sqrt, tanh

ROOT = Path(__file__).resolve().parents[1]
L = 4.4
W = 1.0
RHO = 0.230
MASS = L * W * RHO
THICK = 0.00065
HZ = 48
N = 191
KEYS = ("roll", "touch", "fold", "arms", "shoulder", "spread", "breeze", "dawn")
X, Y, Z = np.eye(3)


def xyz(*a):
    return np.stack(np.broadcast_arrays(*a), axis=-1)


def unit(a):
    return a / np.maximum(1e-12, np.linalg.norm(a, axis=-1, keepdims=True))


def sat(x):
    return np.clip(x, 0.0, 1.0)


def smooth(a, b, t):
    q = sat((t - a) / (b - a))
    return q * q * (3 - 2 * q)


def sweep(a, b, t):
    q = sat((t - a) / (b - a))
    return q * q * q * (10 + q * (-15 + 6 * q))


def lin(a, b, n):
    return np.linspace(a, b, n + 1)


def bend(x, h):
    return np.exp(-((x / h) ** 2))


@lru_cache(None)
def grid(rows, cols):
    a = np.arange(rows * cols).reshape(rows, cols)[:-1, :-1].reshape(-1, 1)
    return np.vstack([a + [0, cols, cols + 1], a + [0, cols + 1, 1]]).astype("i")


def axes(a):
    return V([[cos(a), 0, sin(a)], [0, 1, 0], [-sin(a), 0, cos(a)]])


# Fine edge sampling on both sides for the doubled warp. Surface topology never changes.
U = lin(0, L, 440)[:, None]
B = np.r_[-0.5, -0.496, -0.489, lin(-0.476, 0.476, 48), 0.489, 0.496, 0.5][None, :]


class Scene:
    def __init__(self, key, t):
        self.key = key
        self.t = t
        self.sheet = []
        self.hand = []
        self.reference = {}

    def add(self, p, u, v, main=True):
        u, v = np.broadcast_arrays(u, v)
        assert p.shape == u.shape + (3,)
        self.sheet.append((p, xyz(u, v + 0.5, 0), 1 if main else 2))


def crinkle(x, y):
    a = (
        0.0037
        + 0.00134 * cos(15 * x + 8 * y)
        + 0.00085 * sin(63 * y - 11 * x)
        + 0.00053 * cos(51 * x + 13 * y)
    )
    a += 0.011 * abs(y) ** 2 * (1 + sin(16 * x + 19 * y))
    a += 0.014 * bend(y - 0.29 * cos(2.13 * x) - 0.192, 0.058) * (0.63 + 0.37 * cos(8 * x))
    a += 0.006 * bend(y + 0.36 - 0.036 * cos(6 * x), 0.037) * (1 + 0.91 * cos(9 * x + 0.19))
    for i in range(-1, 5):
        q = x - 0.514 - i * 0.717 - 0.026 * cos(6.1 * y + i) - 0.027 * y
        a += (0.0081 + 0.0055 * cos(9 * y - 0.4 * i)) * bend(q, 0.024 + 0.007 * cos(i + 11 * y))
    a += 0.0069 * bend(y - 0.167 * sin(x * 2.8), 0.043) * (0.5 + 0.483 * sin(8 * x))
    return np.maximum(0.00088, a)


def bolt(sc, t):
    laid = 0.169 + 2.147 * sweep(0.24, 3.61, t)
    # Archimedean spiral with a 5.8 mm pitch including trapped air.
    k = 0.0058 / (2 * pi)
    start = 0.037
    a = np.minimum(U, laid)
    r = sqrt(start**2 + 2 * k * (L - np.maximum(laid, U)))
    R = sqrt(start**2 + 2 * k * (L - laid))
    angle = (R - r) / k
    x = a + r * sin(angle)
    z = R - r * cos(angle)
    y = B + 0.0023 * sin(x * 6.9 + B * 5)
    z = (
        z
        + 0.54 * crinkle(x, y)
        + 0.004 * (1 + sin(20 * y + 3 * x))
        + 0.008 * (1 + cos(9 * y - 1.51 * x)) * (z / 0.197)
    )
    sc.add(xyz(x, y, z), U, B)
    sc.reference["roll"] = [laid, 0, R + 0.006]


def touch(sc, t):
    # Two pads pass the selvedge through the fingers, the supporting hand rises.
    x0 = 0.674 + 0.122 * sweep(0.36, 3.64, t)
    z0 = 0.048 + 0.091 * sweep(0.12, 1.33, t) * (1 - sweep(2.42, 3.96, t)) + 0.011 * sin(t * 4.28)
    y = B + 0.0037 * sin(5 * U + 0.245) * cos(B * 3)
    amp = bend(U - x0, 0.249) * bend(B + 0.5, 0.267)
    v = U - x0
    corr = (
        0.017
        * sin(32 * v - 9 * B + 0.26 * sin(5 * t))
        * bend(B + 0.5, 0.248)
        * bend(v, 0.312)
        * (1 - bend(v, 0.066))
    )
    z = crinkle(U, y) * (1 - amp) + z0 * amp + corr + 0.0047 * (1 + sin(18 * U + B * 8))
    x = U - 0.043 * tanh(v / 0.198) * amp * z0 / 0.154
    sc.add(xyz(x, y, np.maximum(0.00088, z)), U, B)
    sc.reference["stroke"] = [x0, -0.5, z0]


def smoothplus(x, w):
    return 0.5 * (np.hypot(x, w) + x)


def turn(q, d, r):
    w = 0.607 * r
    low = smoothplus(d, w)
    high = smoothplus(d - r * pi, w)
    return low, high, (low - high) / r


def folding(sc, t):
    # Pull back the loose end over a travelling bight. The neutral line keeps
    # the exact material length through a straight run, a half turn and a return.
    q = sweep(0.18, 3.83, t)
    r = 0.019 + 0.119 * sin(pi * q) ** 1.18
    start = L - (L / 2 + 0.019 * pi / 2) * q
    d = U - start
    low, high, phi = turn(q, d, r)
    x = U - low + r * sin(phi) - high
    h = r * (1 - cos(phi))
    h *= 1 - 0.84 * sweep(0.78, 1, q) * smooth(0.05, 0.42, d)
    a = 0.078 * sin(pi * q)
    side = 0.023 * sin(5 * B + 3 * q) + 0.052 * B
    x = x + side * 2.6 * sin(pi * q) * smooth(-0.25, 0.18, d)
    y = B + 0.009 * cos(2.26 * U + 0.722) * cos(B * 3.13)
    # The held corners travel first, the middle falls under its own weight.
    z = h * (1 - 0.48 * smooth(0.09, 1.29, d) * sin(pi * q) * cos(2.731 * B))
    z += a * bend(d, 0.291) * (1 + sin(10 * B + 3 * d)) + 0.021 * q * sin(pi * q) * cos(
        14 * d + 5 * B
    ) * smooth(0.15, 0.53, d)
    z += crinkle(x, y) + 0.002 * bend((U - 1.1) % 1.1 - 0.55, 0.036)
    sc.add(xyz(x, y, z), U, B)
    sc.reference["angle"] = phi
    sc.reference["start"] = start


def carried(sc, t, shoulder=False):
    # A continuous doubled strip goes around one or two rounded supports.
    # The far hairpin is parameterized by arc length so the two layers never teleport.
    phase = 2 * pi * 0.914 * t
    stride = 1.03 * t
    bob = 0.023 * sin(2 * phase - 0.47) + 0.007 * sin(phase)
    hi = (1.451 if shoulder else 1.176) + bob
    turn = 0.0139
    reach = L * 0.5 - pi * turn * 0.5
    sweep_angle = np.clip((U - reach) / turn, 0, pi)
    w = np.minimum(U, L - U)
    w = np.minimum(w, reach) + turn * sin(sweep_angle)
    offset = turn * (1 - cos(sweep_angle))
    center = reach * 0.5 - 0.024
    # Integrate the tangent on a dense 1D strip for a stable material coordinate.
    s = lin(0, reach + 0.018, 1540) - center
    ds = s[1] - s[0]
    q = abs(s)
    if shoulder:
        phi = -np.sign(s) * np.minimum(q / 0.111, 1.454) + 0.067 * sin(phase - 2 * q) * smooth(
            0.13, 0.7, q
        )
        phi += 0.092 * sin(phase - 3.9 * q + 0.28) * smooth(0.19, 0.88, q)
    else:
        # Convex saddle between the two arms and a turn over each sleeve.
        phi = np.sign(s) * np.where(
            q < 0.139, 0.62 * q / 0.139, np.maximum(-1.459, 0.62 - (q - 0.139) / 0.064)
        )
        phi += 0.113 * sin(phase - 3.72 * q - 0.37) * smooth(0.28, 0.97, q)

    def integral(a):
        v = np.r_[0, np.cumsum(0.5 * (a[:-1] + a[1:]) * ds)]
        return v - np.interp(0, s, v)

    xx = integral(cos(phi))
    zz = integral(sin(phi))
    crest = zz.argmax()
    pc = abs(xx[crest])
    zc = zz[crest]
    u = w - center
    theta = np.interp(u, s, phi)
    x = np.interp(u, s, xx) - offset * sin(theta)
    z = hi + np.interp(u, s, zz) - zc + offset * cos(theta)
    end = smooth(0.217, 0.831, abs(u))
    # Geometric gathers preserve width with a meandering cross-section.
    beta = 1.197 * sin(2 * pi * 4 * B + 0.243) + 0.226 * sin(2 * pi * 7 * B + 0.26)
    if shoulder:
        beta *= 1.036
    db = np.diff(B, axis=1)
    Y0 = np.cumsum(np.c_[0.0, (0.5 * db * (cos(beta)[:, 1:] + cos(beta)[:, :-1]))], axis=1)
    Y0 -= Y0.mean()
    ribbon = np.cumsum(np.c_[0.0, (0.5 * db * (sin(beta)[:, 1:] + sin(beta)[:, :-1]))], axis=1)
    ribbon -= ribbon.mean()
    scale = 1.0 / np.hypot(np.diff(Y0), np.diff(ribbon)).sum()
    Y0 *= scale
    ribbon *= scale
    # A horizontal bend of the whole stack is a bijection even across a hairpin.
    lag = phase - 3.7 * (hi - z)
    gather = smooth(0.025, 0.501, hi - z)
    x = (
        x
        + ribbon * (0.084 + 0.932 * gather + 0.036 * sin(3.79 * z + 4 * B))
        + 0.018 * sin(lag + 8 * B) * end
    )
    y = (
        (Y0 * gather + B * (1 - gather))
        + 0.026 * sin(phase)
        + end * (0.028 * sin(lag + 0.81) + 0.012 * cos(3.3 * x + 8 * B))
    )
    z = z + 0.0033 * sin(9.3 * x + 32 * B) + 0.009 * (1 + sin(6.2 * B + 1.71)) * end
    z += 0.041 * cos(5.6 * B - 2.8 * x + 1.1) * end**2
    z += 0.17 * B * end + 0.008 * cos(17 * x - 7 * B) * end
    # Several tension lines converge below the support; the edge trails the step.
    x += end * (
        0.012 * sin(16 * B + 8 * z) + 0.024 * sin(11 * B - 5 * z + 2.1 * end + 0.47 * sin(lag))
    )
    z += 0.038 * end * sin(8 * B + lag * 0.77)
    sc.add(xyz(x, y + stride, z), U, B)
    sc.reference.update(crest=[pc, stride + 0.026 * sin(phase), hi], travel=stride, pace=phase)


def spread(sc, t):
    h = 1 - sweep(0.35, 3.51, t)
    d = U - L
    y = B + 0.026 * sin(2.3 * U) * cos(3.1 * B)
    raised = h * (0.94 + 0.061 * sin(t * 3 - 3 * B)) * smooth(-2.08, 0.213, d)
    wave = (
        0.28
        * sweep(0.07, 0.74, t)
        * (1 - sweep(2.48, 3.53, t))
        * bend(d + 0.16 + (3 - t) * 0.77, 0.57)
    )
    z = raised + wave * (1 + 0.22 * cos(6 * B + 5 * U)) + 0.043 * h * bend(d, 0.31)
    z += 0.077 * smooth(-0.81, 0.0, d) * h * (B * 2) ** 2
    derivative = np.diff(z, axis=0) / 0.01
    dx = sqrt(np.maximum(0.028, 1.0 - derivative**2)) * 0.01
    x = np.vstack([np.zeros((1, len(B[0]))), np.cumsum(dx, axis=0)])
    sc.add(xyz(x, y, z + crinkle(U, y)), U, B)


def quiet(sc, t, air):
    amp = (
        (0.022 + 0.135 * sweep(0.07, 1.32, t) * (1 - sweep(1.41, 3.84, t)))
        if air
        else (0.016 * exp(-t * 1.7))
    )
    y = B + 0.017 * cos(2.6 * U + 7 * B) * cos(3.12 * B) + 0.003 * sin(17 * U + B * 8)
    a = U + (0.701 * t if air else 0.114 * t) + B * 0.306
    swell = (
        amp
        * (0.5 + 0.5 * cos(6.22 * a)) ** 2
        * (0.27 + 0.73 * bend(y + 0.46, 0.271))
        * bend(U - 1.86, 0.928)
    )
    swell += 0.058 * bend(U - 3.73 + 0.213 * y, 0.129) * (0.65 + 0.33 * sin(6 * B))
    z = (
        crinkle(U, y)
        + swell
        + 0.017 * (0.53 + 0.46 * sin(18 * U + 8 * B)) * bend(U - 2.72 - 0.41 * B, 0.591)
    )
    z += 0.012 * bend(7 * y - 1.03 * cos(U * 2.38), 0.59) * (0.63 + 0.37 * cos(7.2 * U))
    dx = np.sqrt(np.maximum(0.12, 1.0 - (np.diff(swell, axis=0) * 100) ** 2))
    x = np.vstack([U[:1] + 0 * B, 0.01 * np.cumsum(dx, axis=0)])
    sc.add(xyz(x, y, z), U, B)
    if not air:
        # An independently rolled smaller textile placed beyond the short end.
        u = lin(0, 0.619, 136)[:, None]
        v = lin(-0.216, 0.216, 32)[None, :]
        r = sqrt(0.058**2 - 2 * 0.00141 * u)
        a = (0.058 - r) / 0.00141
        x = -0.243 + r * sin(a) + 0.046 * sin(11 * v) + 0.013 * cos(v * 26)
        z = 0.062 - r * cos(a) + 0.021 * (0.5 + 0.5 * cos(19 * v)) + 0.011 * sin(9 * v)
        y = v + 0.073 + 0.134 * x
        sc.add(xyz(x, y, z + 0.012), u, v, False)


def motion(key="roll", t=0.0):
    sc = Scene(key, t)
    if key == "roll":
        bolt(sc, t)
    elif key == "touch":
        touch(sc, t)
    elif key == "fold":
        folding(sc, t)
    elif key in ("arms", "shoulder"):
        carried(sc, t, key == "shoulder")
    elif key == "spread":
        spread(sc, t)
    elif key in ("breeze", "dawn"):
        quiet(sc, t, key == "breeze")
    else:
        raise KeyError(key)
    return sc
