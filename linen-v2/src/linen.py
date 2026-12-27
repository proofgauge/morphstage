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


@lru_cache(None)
def cloth_grid(key, rows=441, cols=55):
    if key not in ("arms", "shoulder"):
        return grid(rows, cols)
    # Matching diagonals on coincident layers in the physical configuration.
    a = np.arange(rows * cols).reshape(rows, cols)[:-1, :-1].reshape(-1, 1)
    f = grid(rows, cols).copy()
    start = a.size // 2
    f[start : a.size] = a[start:] + [0, cols, 1]
    f[a.size + start :] = a[start:] + [cols, cols + 1, 1]
    return f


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


# Control clocks are shared by the grip and surface solvers (seconds).
# Closing precedes the pull, release lifts the fingers clear of the fabric.
TIMING = dict(
    roll=(0.19, 0.24, 3.61, 3.65, 3.97),
    fold=(0.15, 0.18, 3.83, 2.68, 3.35),
    spread=(0.14, 0.16, 3.51, 2.28, 3.61),
)


def drive(sc, t):
    close, start, stop, release, leave = TIMING[sc.key]
    sc.reference["close"] = sweep(0, close, t) * (1 - sweep(release, leave, t))
    sc.reference["pull"] = sweep(start, stop, t)
    return sc.reference["pull"]


PER_TURN = 28
TURNS = 880 / PER_TURN
CORE = 0.00885
PITCH = (L / (pi * TURNS) - 2 * CORE) / TURNS
K = PITCH / (2 * pi)
ROLL_R = np.linspace(CORE + PITCH * TURNS, CORE, 881)[:, None]
ROLL_U = L - (ROLL_R**2 - CORE**2) / (2 * K)
ROLL_U[0] = 0


def bolt(sc, t):
    laid = 0.169 + 2.147 * drive(sc, t)
    # Keep material samples a whole number of angular steps per turn apart.
    # Otherwise the chords of one layer can pierce the preceding turn.
    a = np.minimum(ROLL_U, laid)
    r = sqrt(CORE**2 + 2 * K * (L - np.maximum(laid, ROLL_U)))
    R = sqrt(CORE**2 + 2 * K * (L - laid))
    angle = (R - r) / K
    X0 = 1.044 * r * sin(angle)
    h = R - r * cos(angle)
    x = a + X0 + 0.00136 * (sin(16 * B) + 0.74 * cos(23 * B)) * smooth(0, 0.145, a)
    y = B + 0.00094 * sin(x * 6.9 + B * 5) + 0.00035 * cos(71 * ROLL_U)
    z = (0.921 + 0.013 * sin(21 * B)) * h + 0.00118 + 0.00034 * (1 + sin(23 * B + 2 * x))
    z += smooth(0.02, 0.15, laid - x) * (
        0.0026 * bend(B - 0.16 * sin(x * 5), 0.035)
        + 0.0037 * bend(x - 0.413 - 0.17 * B, 0.042)
        + 0.0026 * bend(x - 1.14 + 0.13 * B, 0.021)
    )
    sc.add(xyz(x, y, z), ROLL_U, B)
    sc.reference["roll"] = [laid, 0, 0.921 * R + 0.00152]
    sc.reference["radius"] = R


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
    q = 0.132 + 0.868 * drive(sc, t)
    r = 0.00643 + 0.119 * sin(pi * q) ** 1.18
    start = L - (L / 2 + 0.00643 * pi / 2) * q
    u0 = L / 2 + np.interp(
        U - L / 2, [-2.2, -0.14, -0.05, 0.05, 0.14, 2.2], [-2.2, -0.14, -0.012, 0.012, 0.14, 2.2]
    )
    d = u0 - start
    low, high, phi = turn(q, d, r)
    x = u0 - low + r * sin(phi) - high
    h = r * (1 - cos(phi))
    h *= 1 - 0.908 * sweep(0.843, 1, q) * smooth(0.024, 0.121, d)
    a = 0.078 * sin(pi * q) * (1 - smooth(0.768, 0.942, q))
    side = 0.023 * sin(5 * B + 3 * q) + 0.052 * B
    x = x + side * 2.6 * sin(pi * q) * smooth(-0.25, 0.18, d)
    y = B + 0.009 * cos(2.26 * x + 0.722) * cos(B * 3.13)
    # The held corners travel first, the middle falls under its own weight.
    z = h * (1 - 0.48 * smooth(0.09, 1.29, d) * sin(pi * q) * cos(2.731 * B))
    z += a * bend(d, 0.291) * (1 + sin(10 * B + 3 * d)) + 0.021 * q * sin(pi * q) ** 2 * cos(
        14 * d + 5 * B
    ) * smooth(0.15, 0.53, d)
    z += crinkle(x, y) + 0.002 * bend((x - 1.1) % 1.1 - 0.55, 0.036)
    # Shape the small patch under each fingertip with the wrist tangent.
    # Its hold drops smoothly to zero before the returning layer lands.
    grip_angle = -0.047 + 0.063 * sin(2 * pi * sc.reference["pull"])
    sc.reference["tilt"] = grip_angle
    patch = bend(u0 - 4.35, 0.053) * bend(0.5 - abs(B), 0.041) * (1 - sweep(2.68, 3.07, t))
    z += patch * (z[435] + (x - x[435]) * np.tan(grip_angle) - z)
    # Lay the turned layer onto the actual supporting triangles. Its rightward
    # branch remains a monotone graph right up to the nose of the fold.
    i = x[:, B.size // 2].argmax() + 1
    settle = smooth(0.8, 0.91, q)
    if settle:
        base = np.column_stack([np.interp(x[i:, j], x[:i, j], z[:i, j]) for j in range(B.size)])
        margin = base + 0.00107 + 0.00036 * sin(pi * q)
        z[i:] += settle * smoothplus(margin - z[i:], 0.00017) * smooth(0.0, 0.019, d[i:] - pi * r)
    sc.add(xyz(x, y, z), u0, B)
    sc.reference["angle"] = phi
    sc.reference["start"] = start


def carried(sc, t, shoulder=False):
    # A continuous doubled strip goes around one or two rounded supports.
    # The far hairpin is parameterized by arc length so the two layers never teleport.
    phase = 2 * pi * 0.914 * t
    stride = 1.03 * t
    bob = 0.023 * sin(2 * phase - 0.47) + 0.007 * sin(phase)
    hi = (1.451 if shoulder else 1.176) + bob
    turn = 0.00555 if not shoulder else 0.00662
    reach = L * 0.5 - pi * turn * 0.5
    # More material samples within the hairpin. The topology stays fixed.
    u0 = L / 2 + np.interp(
        U - L / 2, [-2.2, -0.14, -0.05, 0.05, 0.14, 2.2], [-2.2, -0.14, -0.012, 0.012, 0.14, 2.2]
    )
    sweep_angle = np.clip((u0 - reach) / turn, 0, pi)
    w = np.minimum(u0, L - u0)
    gap = 0.00112 + 0.00014 * sin(16 * w + 4 * B) + 0.00008 * cos(11 * w - 19 * B)
    offset = (1 - cos(sweep_angle)) * (turn + (0.5 * gap - turn) * smooth(0, 0.073, reach - w))
    w = np.minimum(w, reach) + turn * sin(sweep_angle)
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
    if shoulder:
        sag = 0.0051 + 0.069 * (1 - exp(-10.2 * (B + 0.008) ** 2))
    else:
        sag = (
            0.00138
            + 0.00126 * smooth(-0.11, 0.11, x)
            + 0.0258 * smooth(0.112, 0.394, -B)
            + 0.062 * smooth(0.023, 0.265, B)
            + (0.0061 - 0.00135 * smooth(-0.11, 0.11, x)) * smooth(0.367, 0.445, -B)
        )
    z -= sag * (1 - smooth(0.08, 0.56, hi - z))
    if not shoulder:
        z -= 0.023 * end**2
    p = xyz(x, y + stride, z)
    upper = p[:221]
    n = unit(np.cross(*np.gradient(upper, axis=(0, 1))))
    s0 = smooth(0.01, 0.069, reach - w[:220])[..., None]
    p[:220:-1] += s0 * (upper[:220] + gap[:220, ..., None] * n[:220] - p[:220:-1])
    sc.add(p, u0, B)
    sc.reference.update(crest=[pc, stride + 0.026 * sin(phase), hi], travel=stride, pace=phase)


def spread(sc, t):
    drive(sc, t)
    t = max(t, TIMING["spread"][1])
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


@lru_cache(None)
def small():
    u = lin(0, 0.619, 136)[:, None]
    v = lin(-0.216, 0.216, 32)[None, :]
    # An uneven winding. One short corner remains free and turns up toward us.
    lead = 0.015 + 0.083 * bend(v + 0.129, 0.117) + 0.021 * bend(v - 0.171, 0.059)
    pitch = 0.00152
    core = 0.0053 + 0.0014 * cos(26 * v)
    R = sqrt(core**2 + 2 * pitch * (0.619 - lead))
    r = sqrt(core**2 + 2 * pitch * (0.619 - np.maximum(lead, u)))
    a = (R - r) / pitch
    X0 = r * sin(a)
    H = R - r * cos(a)
    dx = (1.116 - 0.28 * bend(v - 0.03, 0.069) + 0.064 * cos(57 * v)) * X0 + np.minimum(0, u - lead)
    dz = (0.584 + 0.041 * sin(v * 48) + 0.044 * bend(v + 0.11, 0.037)) * H
    # Fanned edges expose the individual layers at the near end.
    y = v * 0.535 + 0.011 * sin(39 * u + 0.61) + 0.004 * cos(78 * u - 0.34)
    x = dx + 0.010 * sin(57 * y) + 0.006 * sin(133 * y) + 0.011 * cos(21 * y)
    z = dz + 0.00133 + 0.008 * bend(y + 0.046, 0.021) + 0.005 * bend(y - 0.033, 0.015)
    z += (0.009 + 0.005 * sin(88 * y)) * bend(dx + 0.081, 0.018) + 0.005 * bend(
        dx + 0.037 + 0.2 * y, 0.016
    )
    z += smooth(0, 0.043, dz) * (0.005 * sin(110 * y + 17 * dx) + 0.007 * sin(65 * dx + 28 * y))
    return xyz(x - 0.181, y - 0.037, z), u, v


@lru_cache(None)
def creased():
    rng = np.random.default_rng(312)
    y = B + 0.005 * sin(3.4 * U - 1.21) * cos(5 * B) + 0.0029 * cos(7.1 * U + B * 4)
    z = 0.00128 + 0.00048 * (1 + sin(2.6 * U + 0.688)) * bend(B, 0.34)
    for a, b, c, d, e, w, h in [
        (0.45, 0.054, 0.268, 0.827, 0.77, 0.026, 0.0097),
        (1.87, -0.202, -0.226, 1.99, 0.902, 0.041, 0.0143),
        (3.69, 0.216, 0.037, 3.4, 0.55, 0.021, 0.011),
    ]:
        q = y - b - c * (U - a) - 0.037 * sin(2.61 * U + a) - 0.013 * cos(5.12 * U + d)
        z += h * bend(q, w * (1 + 0.32 * cos(3.61 * U + a))) * bend(U - d, e)
    for i in range(81):
        a = rng.uniform(-0.02, L + 0.02)
        b = rng.uniform(-0.55, 0.55)
        tilt = rng.uniform(-pi, pi)
        w = rng.uniform(0.015, 0.056)
        size = rng.uniform(0.058, 0.251)
        along = cos(tilt) * (U - a) + sin(tilt) * (y - b)
        d = cos(tilt) * (y - b) - sin(tilt) * (U - a) + rng.uniform(-1.6, 1.6) * along**2
        z += rng.uniform(0.0018, 0.0108) * bend(d, w) * bend(along, size)
    return y, z


def morning(sc, t):
    y, z = creased()
    z = z + 0.012 * exp(-1.7 * t) * bend(U - 1.23 + 0.271 * y - 0.107 * t, 0.22) * bend(
        y + 0.409, 0.18
    )
    dx = 0.01 * sqrt(np.maximum(0.12, 1 - (np.diff(z, axis=0) * 100) ** 2))
    x = np.vstack([U[:1] + 0 * B, np.cumsum(dx, axis=0)])
    sc.add(xyz(x, y, z), U, B)
    sc.add(*small(), False)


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
    elif key == "dawn":
        morning(sc, t)
    elif key == "breeze":
        quiet(sc, t, True)
    else:
        raise KeyError(key)
    return sc
