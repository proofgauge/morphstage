"""Quad patterns. Units here are metres on the reference actor, before grading."""

import numpy as np
from numpy import array as V
from numpy import cos, exp, pi, sin
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d


def soft(a, b, x):
    u = np.clip((x - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


N = 112
A = 2 * pi * np.arange(N) / N
S, C = sin(A), cos(A)
UP = V([0.0, 1.0, 0.0])
Z = V([0.0, 0.0, 1.0])
X = V([1.0, 0.0, 0.0])
BAND = 34
TOP, PIT, SPAN = 4, 20, 12
SLEEVE = 40
SKIRT = 52
CIRC = 4 * SPAN + 2 * (PIT - TOP)


def vec(x, y, z):
    return np.stack(np.broadcast_arrays(x, y, z), -1)


def power(x, k=0.77):
    return x * (0.002 + x * x) ** ((k - 1) * 0.5)


def mix(x, y, t):
    return x + (y - x) * t


def spline(values, samples):
    return CubicSpline(
        np.linspace(0, 1, len(values)), values, axis=0, bc_type="natural"
    )(samples)


def folds(a, t, seed, load=1.0):
    # Each fold is a shifted, tapered ridge with slack taken from one side.
    # Different shoulders, staggered origins, and delayed release at the hem.
    b = np.zeros(np.broadcast_shapes(np.shape(a), np.shape(t)))
    for i in range(13):
        root = i * (2 * pi / 13) + 0.14 * sin(5.3 * i + seed) + 0.16 * seed
        bias = 0.14 * sin(3.6 * i + 2.4 * seed)
        delta = a - root - bias * t - 0.044 * sin(4 * t + 1.31 * i + seed)
        width = 0.096 + 0.038 * cos(3.38 * i + seed) + 0.046 * t
        strength = (0.016 + 0.010 * cos(1.55 * i + seed)) * load
        g = 2 - 2 * cos(delta)
        b += strength * (
            exp(-g / width**2)
            - 0.44 * exp(-(2 - 2 * cos(delta - 0.16)) / (1.1 * width) ** 2)
        )
    return b


def pleat(a, f, seed):
    # Unequal spacing and variable fullness along each hanging pleat.
    r = np.random.default_rng(int(1105 + seed * 17))
    n = 10
    intervals = r.uniform(0.80, 1.23, n)
    edges = np.r_[0.0, np.cumsum(intervals)] * (2 * pi / intervals.sum())
    shape = 0
    for j in range(n):
        center = edges[j] + 0.13 * seed + 0.063 * sin(3.16 * f + j * 0.95 + seed)
        span = edges[j + 1] - edges[j]
        amp = r.uniform(0.046, 0.066) + 0.005 * sin(3.5 * f + j * 0.61)
        width = span * (0.173 + 0.056 * r.random() + 0.011 * f)
        shape += amp * exp(-(2 - 2 * cos(a - center)) / (width**2))
    return shape - 0.009


def fall(m, waist):
    s = m.sit

    p = m.p[0]
    t = np.linspace(0, 1, SKIRT + 1)[:, None]
    # Leg contacts at two moving stations, interpolated across the front
    # instead of rotating one cone about the spine.
    x = power(S, 0.77)
    c = power(C, 0.74)
    side = soft(-0.58, 0.58, S)

    def span(k):
        return mix(m.p[k, 2], m.p[k + 4, 2], side)

    knee = span(57)
    shin = span(58)
    ky = mix(m.p[57, 1], m.p[61, 1], side)
    gap = exp(-(((x - 0.018) / 0.285) ** 2))
    knee_high = exp(-(((abs(x) - 0.524) / 0.265) ** 2))
    delay = m.walk * sin(m.a - 1.42 * t)
    a = A + 0.115 * delay * t + 0.081 * s * sin(2 * A)
    wave = folds(a, t, m.seed, 1.32)
    yhem = 0.128 + 0.045 * s
    if m.walk:
        yhem += 0.027 * m.walk * (0.6 + 0.4 * soft(-0.05, 0.13, shin - p[2]))
    yhem += (
        0.009 * sin(4 * A + m.seed)
        + 0.006 * sin(7 * A + 2 * m.seed)
        + 0.008 * m.walk * cos(m.a * 2 - 1.9) * S
    )
    yhem += 0.012 * wave[-1] / 0.025 * t[-1] + 0.008 * m.walk * sin(m.a - 2.0) * C
    # The back returns under the thighs, turns over the edge, then
    # releases. At the front the same weft crosses both patellae.
    back = soft(0.14, -0.66, C)
    front = soft(0.02, 0.69, C)
    high = p[1]
    seat = m.chair

    def station(width, ystand, yfront, yback, zcenter, zfront, zrear):
        sy = mix(
            ystand,
            mix(mix(yback, yfront, 0.47), yfront, front) * (1 - back) + yback * back,
            s,
        )
        sz = zcenter + np.where(C >= 0, zfront, zrear) * c
        return vec(p[0] + width * x, sy, sz)

    # Heights and depths are independent so the lap can bridge the knee
    # while the compressed underside stays nearly horizontal.
    path = [
        waist,
        station(
            0.197,
            high + 0.041,
            high + 0.112,
            high + 0.063,
            p[2] + 0.006,
            0.201 + 0.026 * s,
            0.174,
        ),
        station(
            0.219,
            high - 0.058,
            high + 0.067,
            seat + 0.081,
            p[2] + 0.024 * s,
            0.198 + 0.052 * s,
            0.196,
        ),
        station(
            0.233,
            mix(high, ky, 0.32),
            high + 0.026 - 0.023 * gap,
            seat + 0.023,
            p[2] + 0.27 * (knee - p[2]),
            0.182 + 0.048 * s,
            0.186 + 0.053 * s,
        ),
        station(
            0.243,
            mix(high, ky, 0.60),
            ky + 0.125 - 0.042 * gap + 0.009 * knee_high,
            seat + 0.013,
            p[2] + 0.56 * (knee - p[2]),
            0.163 + 0.041 * s,
            0.163 + 0.041 * s,
        ),
        station(
            0.246,
            ky + 0.045,
            ky + 0.071 - 0.062 * gap + 0.011 * knee_high,
            seat + 0.006,
            mix(knee, p[2] + 0.70 * (knee - p[2]), s),
            0.147 + 0.045 * s,
            0.153 + 0.024 * s,
        ),
        station(
            0.252,
            ky - 0.05,
            ky + 0.006 - 0.044 * gap,
            seat - 0.045,
            mix(knee, shin, 0.18) - 0.048 * s,
            0.16 + 0.009 * s - 0.031 * gap * s,
            0.165 + 0.041 * s,
        ),
        station(
            0.256,
            0.298,
            ky - 0.137,
            seat - 0.137,
            mix(knee, shin, 0.48) - 0.036 * s,
            0.167 + 0.014 * s,
            0.16 + 0.018 * s,
        ),
        station(
            0.267, 0.225, 0.232, 0.216, mix(knee, shin, 0.72) - 0.014 * s, 0.178, 0.164
        ),
        station(0.275, yhem, yhem, yhem, shin + 0.033, 0.181, 0.175),
    ]
    if m.kneel:
        # Keep the fold over the knees, release the rear edge over the heels.
        k = m.kneel
        for j in range(1, len(path)):
            r = j / 9.0
            y = np.interp(
                r,
                [0, 0.30, 0.63, 0.85, 1],
                [high + 0.128, high - 0.092, 0.179, 0.049, 0.023],
            )
            z = m.p[0, 2] + np.interp(r, [0, 0.59, 0.87, 1], [0, 0.045, 0.015, 0.025])
            z -= soft(0.32, 0.827, r) * 0.489 * back
            z += np.where(c >= 0, 0.179, 0.175) * c
            path[j] = mix(
                path[j],
                vec(
                    p[0] + (0.186 + 0.143 * r**1.4) * x,
                    y + 0.007 * sin(6 * A + r) * r,
                    z,
                ),
                k,
            )
    grad = m.width + (1 - m.width) * soft(0.0, 0.85, t)
    l = np.minimum(1, t * m.length)
    result = spline(path, l.ravel())
    result[:, :, 0] = p[0] + (result[:, :, 0] - p[0]) * grad / np.where(
        t == 0, m.width, 1.0
    )
    result[:, :, 2] = p[2] + (result[:, :, 2] - p[2]) * (
        1.0 + (grad - 1.0) * 0.85 * soft(0, 0.11, t)
    )
    weight = soft(0, 0.29, t)
    amount = weight * (
        wave
        + 0.009 * sin(5 * a + 0.61 * t + m.seed)
        + 0.006
        + 0.003 * cos(12 * a + 1.3)
    )
    amount *= 1 - 0.66 * s * front * exp(-(((t - 0.47) / 0.18) ** 2))
    amount *= 0.69 + 0.45 * t
    result += amount[..., None] * vec(S, 0, C)
    result[:, :, 0] += 0.014 * delay * t**1.7
    result[:, :, 2] += (0.015 * cos(m.a - 1.4 * t) * m.walk + 0.003 * m.breath) * t * t
    if s:
        # Tension lines fork at the kneecaps. Slack collects in the
        # centre and feeds the bias fold descending from each thigh.
        arc = s * front * exp(-(((t - 0.44) / 0.19) ** 2)) * soft(0.11, 0.34, t)
        crease = 0.011 * sin(23 * A + 4.9 * t + m.seed) + 0.006 * cos(37 * A - 5 * t)
        result[:, :, 1] += arc * (0.009 + crease - 0.005 * gap)
        result[:, :, 2] += arc * (crease - 0.011 * gap)
        result[:, :, 0] += (
            0.009
            * s
            * soft(0.23, 0.5, t)
            * soft(0.85, 0.64, t)
            * sin(15 * A + 8 * t)
            * S
            * S
        )

        result[:, :, 1] += (
            s * (1 - s) * 0.147 * back * soft(0.21, 0.48, t) * soft(0.84, 0.65, t)
        )
        result[:, :, 2] -= s * 0.012 * back * exp(-(((t - 0.46) / 0.09) ** 2))
        result[:, :, 2] += 0.021 * s * back * soft(0.45, 0.64, t)
        strength = soft(0, 0.38, s)
        result[10:41] = mix(
            result[10:41], gaussian_filter1d(result, 1.33, axis=0)[10:41], strength
        )
    # Warp falls nearly straight in a relaxed stance. Measure pleats on the
    # actual section relative to the same cut before the cloth was gathered.
    f = t * m.length
    shaped = m.year >= 1300 and m.role in (
        "worker",
        "merchant",
        "spinner",
        "child",
        "elder",
    )
    flare = soft(0, 0.30, f)
    rx = (
        0.158
        + (0.024 if shaped else 0.032) * flare
        + 0.043 * f
        + 0.018 * max(0.0, (1.0 - m.width) / 0.14) * soft(0, 0.165, f)
    ) * (1 + (m.width - 1) * (1 - 0.65 * f))
    rear = (0.123 + 0.005 * flare - 0.004 * f) * max(0.94, m.width)
    fore = (0.129 + 0.015 * flare + 0.011 * f) * max(0.94, m.width)
    v = vec(
        p[0] + rx * S,
        waist[:, 1] * (1 - f) + yhem * f,
        p[2] + np.where(C > 0, fore, rear) * C,
    )
    bare = mix(v, waist + (v - v[:1]), (1 - soft(0, 0.21, f))[..., None])
    ripple = pleat(A, f, m.seed)
    offset = ripple * soft(0.01, 0.235, f)
    base = bare + soft(0.02, 0.55, f)[..., None] * vec(
        0.018 * delay * f, 0, 0.012 * m.walk * cos(m.a - 1.4 * t) * C**2
    )
    base[:, :, 2] += soft(0.14, 0.66, f) * (
        0.052 * front * (knee - p[2]) + 0.04 * back * (shin - p[2])
    )
    if m.walk:
        # Envelope of the advancing thigh and trailing heel. The leading
        # knee pulls on both sides of a single skirt with a small delay.
        zmax, zmin = m.p[[57, 61], 2].max(), m.p[[57, 61], 2].min()
        ztoe, zheel = m.p[[58, 62], 2].max(), m.p[[58, 62], 2].min()
        zf = np.interp(
            f,
            [0, 0.125, 0.35, 0.60, 0.95, 1],
            [
                0,
                0.029,
                0.093 + zmax * 0.61,
                0.088 + 0.8 * zmax,
                0.137 + ztoe * 0.805,
                0.147 + ztoe * 0.805,
            ],
        )
        zb = np.interp(
            f,
            [0, 0.125, 0.35, 0.60, 0.95, 1],
            [
                0,
                0.02,
                0.043 - zmin * 0.53,
                0.065 - 0.62 * zmin,
                0.135 - zheel * 0.78,
                0.146 - zheel * 0.78,
            ],
        )
        base[:, :, 2] += np.where(C > 0, zf, zb) * power(C, 0.7)
    m.bare = base.copy()
    line = base + offset[..., None] * vec(S, 0, C)
    result = mix(line, result, max(m.kneel, m.sit))
    if m.action == "lower":
        result[:, :, 2] += (
            sin(pi * m.sit) * 0.189 * soft(0.07, 0.41, f) * soft(-0.24, 0.8, C)
        )
    result[-2:] += V([0.001, -0.001])[:, None, None] * vec(S, 0, C)
    return result


def sample_surface(v, row, col):
    row, col = np.broadcast_arrays(row, col)
    i = np.minimum(np.floor(row).astype(int), len(v) - 2)
    j = np.floor(col).astype(int)
    u = (row - i)[..., None]
    a, b = j % v.shape[1], (j + 1) % v.shape[1]
    return mix(
        mix(v[i, a], v[i + 1, a], u), mix(v[i, b], v[i + 1, b], u), (col - j)[..., None]
    )


def girdle(m, outer):
    a = A
    across = np.linspace(-1, 1, 8)[:, None]
    width = 1.01 if m.role == "monk" else 1.67
    row = BAND + 0.73 + width * across + 0.43 * sin(2 * a + 0.57)
    band = sample_surface(outer, row, np.arange(N))
    n = vec(sin(a), 0.01, cos(a))
    buckle = exp(-((2 - 2 * cos(a + 0.48)) / 0.007))
    band += (
        0.005 + 0.001 * cos(5 * across) + 0.011 * buckle * (1 + 0.3 * sin(4 * across))
    )[..., None] * n
    # Strap slides over successive warp rows. Its free end follows the
    # pelvis with increasing phase delay, then lies along the seated thigh.
    t = np.linspace(0, 1, 36)[:, None]
    u = np.linspace(-1.0, 1.0, 7)
    swing = m.walk * (0.145 * sin(m.a - 2.15 * t) + 0.037 * sin(2 * m.a - 2.5 * t))
    angle = -0.48 + t * (0.068 + swing + 0.047 * cos(t * 5 + m.seed)) + 0.052 * u
    row = BAND + 0.49 + (14.0 + 2 * m.sit) * t
    tail = sample_surface(outer, row, angle * N / (2 * pi))
    high = soft(0.06, 0.39, t)
    bend = (
        0.007
        + 0.021 * (1 - high)
        + 0.005 * high * m.walk
        + 0.016 * high * m.walk * (1 + cos(m.a - 2.7 * t))
    )
    bend = bend + 0.002 * sin(7 * t + 0.33) + 0.002 * cos(2.5 * u)
    tail += bend[..., None] * vec(sin(angle), m.sit * soft(0.08, 0.45, t), cos(angle))
    return band, tail
