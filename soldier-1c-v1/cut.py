"""Quad patterns. Units here are metres on the reference actor, before grading."""

from functools import lru_cache

import numpy as np
from actors import align, soft, unit
from numpy import array as V
from numpy import cos, exp, pi, sin
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
from wear import grid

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
    return CubicSpline(np.linspace(0, 1, len(values)), values, axis=0, bc_type="natural")(samples)


@lru_cache(None)
def sheet(rows, cols, closed=True, reverse=True):
    _, q, t = grid(rows, cols, 0, closed)
    q, t = q.reshape(-1, 4), t.reshape(-1, 4, 2)
    if reverse:
        q, t = q[:, ::-1], t[:, ::-1]
    return q.astype(np.int32), t.astype(np.float32)


def panel(x, closed=True, reverse=True):
    return x.reshape(-1, 3), *sheet(*x.shape[:2], closed, reverse)


def combine(*parts):
    vs, fs, ts = [], [], []
    start = 0
    for v, f, t in parts:
        vs.append(v)
        fs.append(f + start)
        ts.append(t)
        start += len(v)
    return np.concatenate(vs), np.concatenate(fs), np.concatenate(ts)


@lru_cache(None)
def pattern():
    rows = BAND + SKIRT + 1
    index, q, t = grid(rows, N)
    mask = np.ones((rows - 1, N), bool)
    paths = []
    seams = []
    # Cut the armhole out of the ground cloth. Share every seam vertex.
    for k, side in enumerate((-1, 1)):
        mid = side * N // 4 % N
        mask[TOP:PIT, mid - SPAN : mid + SPAN] = False
        u = index[:, mid + side * np.arange(SPAN, -SPAN - 1, -1)]
        path = np.r_[
            u[TOP, SPAN:-1], u[TOP:PIT, -1], u[PIT, :0:-1], u[PIT:TOP:-1, 0], u[TOP, :SPAN]
        ]
        paths.append(path)
        f, uv = sheet(SLEEVE + 1, CIRC, True, side < 0)
        start = index.size + k * CIRC * SLEEVE
        ids = np.r_[path, start + np.arange(CIRC * SLEEVE)]
        seams.append((ids[f], uv))
    faces = np.concatenate([q[mask][:, ::-1]] + [s[0] for s in seams])
    uv = np.concatenate([t[mask][:, ::-1]] + [s[1] for s in seams])
    keep = np.unique(faces)
    return paths, keep, np.searchsorted(keep, faces).astype(np.int32), uv.astype(np.float32)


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
            exp(-g / width**2) - 0.44 * exp(-(2 - 2 * cos(delta - 0.16)) / (1.1 * width) ** 2)
        )
    return b


def shoulder(m, xyz):
    return (xyz - UP * 0.097) @ m.r[1].T + m.p[1]


def bodice(m):
    i = np.arange(BAND + 1)[:, None]
    knots = [0, 1, 2, 4, 6, 10, 14, 19, 22, 26, 29, 31, 33, 34]

    def line(values):
        return np.interp(i, knots, values)

    h = line(
        [
            0.568,
            0.567,
            0.561,
            0.547,
            0.521,
            0.47,
            0.413,
            0.346,
            0.293,
            0.234,
            0.194,
            0.163,
            0.14,
            0.128,
        ]
    )
    x = line(
        [
            0.10,
            0.107,
            0.155,
            0.212,
            0.225,
            0.226,
            0.215,
            0.187,
            0.184,
            0.188,
            0.188,
            0.18,
            0.172,
            0.172,
        ]
    )
    front = line(
        [
            0.118,
            0.127,
            0.137,
            0.148,
            0.16,
            0.182,
            0.199,
            0.205,
            0.199,
            0.204,
            0.207,
            0.21,
            0.19,
            0.19,
        ]
    )
    back = line(
        [
            0.081,
            0.086,
            0.097,
            0.106,
            0.114,
            0.124,
            0.126,
            0.121,
            0.115,
            0.116,
            0.124,
            0.125,
            0.114,
            0.114,
        ]
    )
    # Lift the belt and ease out the lumbar tilt when the thighs rise.
    h = h + 0.074 * m.sit * soft(16, 31, i)
    chin = soft(10, 0, i) * soft(-0.12, 1.06, C)
    h = h - chin * (0.087 + 0.032 * soft(0.15, 0.35, m.lean)) - 0.009 * S * S * soft(9, 1, i)
    seed = m.seed
    phase = A + 0.11 * sin(i * 0.125 + seed) + 0.086 * soft(2, 24, i) * sin(2 * A)
    gather = soft(34, 31, i) * soft(1, 9, i)
    tuck = exp(-(((i - 30.6 - 0.84 * sin(4 * A + seed)) / 1.15) ** 2))
    f = (
        0.011 * cos(8 * phase + seed)
        + 0.006 * sin(13 * phase + 1.7 * seed)
        + 0.004 * sin(5 * A + 0.22 * i)
    )
    f = gather * (
        f + 0.011 + 0.014 * tuck + 0.007 * cos(0.51 * i + 4 * A + seed) * soft(0.5, 0.92, C)
    )
    z = (
        np.where(C > 0, front, back + 0.020 * soft(2, 10, i) * soft(27, 19, i)) * power(C, 0.68)
        + f * C
    )
    z += 0.004 * m.breath * soft(30, 17, i) * soft(2, 12, i) * np.maximum(0, C)
    y = h - 0.007 * tuck + 0.003 * gather * sin(5 * A + seed)
    width = x * power(S, 0.84) + f * S
    under = soft(15, 20, i) * soft(35, 31, i)
    width = mix(
        width, np.sign(width) * (-np.logaddexp(-160 * abs(width), -160 * 0.181) / 160), under
    )
    suit = shoulder(m, vec(width, y, z))
    # Shoulder contact and rounding at neck edge.
    suit[:4, :, 1] += 0.021 * (1 - soft(1, 4, i[:4])) * (1 - 0.67 * chin[:4])
    return suit


def sleeve(m, side, root):
    k = 9 if side < 0 else 33
    a, e, b = m.p[k : k + 3]
    u, v = unit(e - a), unit(b - e)
    x = unit(side * X - u * (side * X @ u))
    z = side * np.cross(u, x)
    angle = 2 * pi * np.arange(CIRC) / CIRC
    direction = cos(angle)[:, None] * x + sin(angle)[:, None] * z
    bisector = unit(u + v)
    corner = direction - np.outer(direction @ bisector, u) / (bisector @ u)
    fore = direction @ align(u, v).T
    t = np.arange(SLEEVE + 1)[:, None] / SLEEVE
    upper, lower = np.minimum(1, 2 * t), np.maximum(0, 2 * t - 1)
    axis = mix(direction, corner, upper[..., None])
    axis = mix(axis, fore, lower[..., None])
    centers = a + (e - a) * upper[..., None] + (b - e) * (0.902 * lower[..., None])
    phi = angle + 0.4 * side + 0.52 * m.seed
    size = np.interp(
        t,
        [0, 0.25, 0.40, 0.5, 0.60, 0.82, 0.94, 1],
        [0.101, 0.087, 0.077, 0.074, 0.076, 0.062, 0.061, 0.057],
    )
    folds = 0.004 * cos(4 * phi + 3 * t) + 0.0033 * sin(7 * phi - 2 * t)
    folds += 0.006 * sin(39 * t + 1.8 * cos(phi + 0.34)) * exp(-(((t - 0.54) / 0.21) ** 2))
    folds += 0.004 * cos(58 * t + 2 * sin(2 * phi)) * soft(0.73, 0.88, t)
    slack = 0.011 * soft(0.5, -0.45, axis[:, :, 1])
    cuff = soft(0.75, 1, t)
    size = (
        size
        + (0.008 if m.walk else -0.001) * cuff
        + slack
        + folds
        + 0.003 * exp(-(((t - 0.975) / 0.021) ** 2))
    )
    rings = centers + size[..., None] * axis
    rings += (0.004 * cuff * sin(3 * phi + 1.2 * t) + 0.002 * cuff * sin(5 * phi))[..., None] * v
    # Fan out into the elbow ring from the full armhole contour.
    # The warp on the underside travels much less than the top.
    g = t[:20] * 2
    blend = g[..., None]
    base = mix(root, rings[20], blend)
    arc = sin(pi * g)
    base += (arc * (0.017 + 0.015 * cos(angle)))[..., None] * side * X
    base += (0.028 * arc * sin(angle))[..., None] * Z
    base += (0.024 * arc * cos(angle))[..., None] * UP
    rings[:20] = base
    # Spread the elbow crease towards the cuff.
    inside = soft(0.0, -0.72, cos(angle))
    edge = soft(0, 0.19, t) * soft(0.69, 0.46, t)
    rel = (rings[:, :, 0] - m.p[0, 0]) * side
    lo = 0.204
    rings[:, :, 0] += side * inside * edge * np.logaddexp(0, 155 * (lo - rel)) / 155
    for _ in range(5):
        rings[1:24] += 0.21 * (rings[:23] + rings[2:25] - 2 * rings[1:24])
    # Relax the inside of the entire elbow as a single patch.
    eased = gaussian_filter1d(
        gaussian_filter1d(rings, 4.4, axis=0, mode="nearest"), 2.0, axis=1, mode="wrap"
    )
    eased -= (eased[0] - root) * soft(0.29, 0, t)[..., None]
    weight = soft(0.75, 0.56, t) * (0.45 + 0.55 * soft(0.18, 0.8, v[2]))
    rings = mix(rings, eased, weight[..., None])
    return rings[1:]


def fall(m, waist):
    s = m.sit
    soldier = True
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
    yhem = (0.488 if soldier else 0.113) + 0.019 * s
    if not soldier:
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
            ystand, mix(mix(yback, yfront, 0.47), yfront, front) * (1 - back) + yback * back, s
        )
        sz = zcenter + np.where(C >= 0, zfront, zrear) * c
        return vec(p[0] + width * x, sy, sz)

    # Heights and depths are independent so the lap can bridge the knee
    # while the compressed underside stays nearly horizontal.
    path = [
        waist,
        station(
            0.197, high + 0.041, high + 0.112, high + 0.063, p[2] + 0.006, 0.201 + 0.026 * s, 0.174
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
            0.147 + 0.019 * s,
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
        station(0.267, 0.225, 0.232, 0.216, mix(knee, shin, 0.72) - 0.014 * s, 0.178, 0.164),
        station(0.275, yhem, yhem, yhem, shin + 0.033, 0.181, 0.175),
    ]
    if soldier:
        path = path[:6]
        path[-1][:, 1] = mix(yhem - 0.391 * m.kneel, ky + 0.049 - 0.026 * gap, s)
        if m.kneel:
            path[-1][:, 1] = ky + 0.025 + 0.014 * sin(5 * A + m.seed)
        if s:
            path[-1][:, 1] = ky + 0.069 * front - 0.066 * back + 0.009 * sin(5 * A + m.seed)
            path[-2][:, 1] += 0.048 * front
        path[-1][:, 2] = knee + (0.18 - 0.057 * s) * c
        if s:
            path[-1][:, 2] -= 0.013 + 0.063 * back
    result = spline(path, t.ravel())
    weight = soft(0, 0.29, t)
    amount = weight * (
        wave + 0.009 * sin(5 * a + 0.61 * t + m.seed) + 0.006 + 0.003 * cos(12 * a + 1.3)
    )
    amount *= 1 - 0.66 * s * front * exp(-(((t - 0.47) / 0.18) ** 2))
    result += amount[..., None] * vec(S, 0, C)
    result[:, :, 0] += 0.014 * delay * t**1.7
    result[:, :, 2] += (0.015 * cos(m.a - 1.4 * t) * m.walk + 0.003 * m.breath) * t * t
    if m.action not in ("write", "lookup"):
        # Loose warp below the seat. Preserve clearance at the passing wrist.
        hip = (
            soft(0.08, 0.29, t)
            * soft(0.97 if soldier else 0.89, 0.59 if soldier else 0.37, t)
            * (1 - s)
        )
        side = np.abs(result[:, :, 0] - p[0])
        ease = np.logaddexp(0, 170 * (side - 0.207)) / 170
        result[:, :, 0] -= np.sign(S) * ease * hip
        if not soldier:
            backwall = p[2] - 0.204 - 0.029 * t - 0.036 * m.walk * soft(0.46, 0.81, t)
            creases = 0.006 * cos(17 * a + 4 * t) + 0.014 * sin(9 * a + 1.4 * t) + 0.46 * wave
            load = (
                soft(-0.08, -0.84, C)
                * soft(0.19, 0.39, t)
                * ((1 - s) ** 4 if m.role == "bishop" else 1.0)
                * (1.0 if m.role == "monk" else 0.52)
            )
            result[:, :, 2] = mix(result[:, :, 2], backwall - creases, load)
    if s:
        # Tension lines fork at the kneecaps. Slack collects in the
        # centre and feeds the bias fold descending from each thigh.
        arc = s * front * exp(-(((t - 0.44) / 0.19) ** 2)) * soft(0.11, 0.34, t)
        crease = 0.011 * sin(23 * A + 4.9 * t + m.seed) + 0.006 * cos(37 * A - 5 * t)
        result[:, :, 1] += arc * (0.009 + crease - 0.005 * gap)
        result[:, :, 2] += arc * (crease - 0.011 * gap)
        result[:, :, 0] += (
            (0.009 if m.role == "monk" else 0.0)
            * s
            * soft(0.23, 0.5, t)
            * soft(0.85, 0.64, t)
            * sin(15 * A + 8 * t)
            * S
            * S
        )

        result[:, :, 1] += s * (1 - s) * 0.147 * back * soft(0.21, 0.48, t) * soft(0.84, 0.65, t)
        result[:, :, 2] -= s * 0.012 * back * exp(-(((t - 0.46) / 0.09) ** 2))
        result[:, :, 2] += 0.021 * s * back * soft(0.45, 0.64, t)
        strength = soft(0, 0.38, s)
        result[10:41] = mix(result[10:41], gaussian_filter1d(result, 1.33, axis=0)[10:41], strength)
    # Keep the last picks in the turned hem.
    result[:, :, 2] -= 0.073 * sin(pi * m.kneel) * soft(0.11, 0.49, t) * soft(0.02, -0.43, C)
    result[:, :, 1] += m.kneel * (0.028 + 0.177 * soft(0.35, -0.48, C)) * t**1.84
    result[-2:] += V([0.002, -0.002])[:, None, None] * vec(S, 0, C)
    return result


def tunic(m):
    top = bodice(m)
    skirt = fall(m, top[-1])
    outer = np.concatenate([top[:-1], skirt])
    paths, keep, q, t = pattern()
    torso = outer.reshape(-1, 3)
    arms = [sleeve(m, s, torso[path]).reshape(-1, 3) for s, path in zip((-1, 1), paths)]
    cloth = np.concatenate([torso, *arms])[keep]
    lap = tension()
    for _ in range(85):
        cloth = lap @ cloth
    # Shape the outside of the sleeve over the deltoid instead of using
    # a circular sleeve as a prop for the mantle. Work in torso space.
    local = (cloth - m.p[1]) @ m.r[1] + UP * 0.097
    x, y, z = local.T
    fitted = soft(0.218, 0.336, y) * soft(0.534, 0.46, y)
    passive = (
        (1.0 - m.sit)
        * (1.0 - m.offer)
        * (1.0 - m.walk * soft(0.0, -0.15, x) if m.role == "monk" else 1.0)
    )
    if m.action in ("write", "lookup"):
        passive = 0.0
    fitted *= passive
    x -= np.sign(x) * soft(0.197, 0.313, abs(x)) * fitted * (0.027 if m.role != "monk" else 0.033)
    z -= soft(0.107, 0.218, z) * soft(0.196, 0.378, y) * 0.025 * passive
    cloth = shoulder(m, local)
    lateral = soft(0.123, 0.241, abs(x)) * soft(0.313, 0.438, y) * soft(0.59, 0.51, y)
    local[:, 0] += np.sign(x) * (0.021 * m.sit + 0.021 * m.offer) * lateral
    return (shoulder(m, local), q, t), outer


@lru_cache(None)
def tension():
    from scipy.sparse import csr_matrix

    _, keep, q, _ = pattern()
    offset = keep - N * (BAND + SKIRT + 1)
    j = keep // N
    k = abs((keep % N) % (N // 2) - N // 4)
    # Solve on the sewn mesh, including the concave corners on the sleeve
    # side of each gusset. Permit more slip at the inside of the elbow.
    free = soft(3, 12, j) * soft(32, 25, j) * soft(20, 11, k)
    inside = soft(24, 13, abs(offset % CIRC - CIRC / 2))
    length = offset % (CIRC * SLEEVE) // CIRC
    elbow = soft(37, 25, length) * (0.08 + 0.92 * inside)
    free = np.where(offset >= 0, elbow, free)
    a, b = q.ravel(), np.roll(q, 1, axis=1).ravel()
    w = 0.92 * free / np.maximum(1, np.bincount(a))
    return csr_matrix(
        (
            np.r_[w[a], 1.0 - 0.92 * free],
            (np.r_[a, np.arange(len(keep))], np.r_[b, np.arange(len(keep))]),
        ),
        shape=(len(keep), len(keep)),
    )
