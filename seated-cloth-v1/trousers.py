"""One continuous waist, a curved shared crotch seam and two mitered trouser legs."""

import numpy as np
from numpy import array as V
from numpy import cos, pi, sin

from actors import align, soft, unit
from base import COTTON, DENIM, KNIT, WOOL, settle, smooth, smooth_n
from forge import rgb
from wear import grid

N = 72
R = 12
H = 48
J = 24
INNER = 20
WIDTH = N // 2 + INNER


def leg(m, side, material, root, start=None):
    j = 56 if side < 0 else 60
    a, b, c = m.p[j : j + 3]
    u = unit(b - a)
    v = unit(c - b)
    x = unit([side, 0, 0] - u * u[0] * side)
    z = side * np.cross(u, x)
    # Allocate the inner third of the circumference to the inseam.
    angle = 2 * pi * ((np.arange(WIDTH) - N / 4) / WIDTH) + pi * 0.5
    direct = cos(angle)[:, None] * z + sin(angle)[:, None] * x
    bisector = unit(u + v)
    corner = direct - np.outer(direct @ bisector, u) / (bisector @ u)
    t = np.linspace(0, 1, H + 1)[:, None]
    upper = np.minimum(1, t * 2)
    lower = np.maximum(t * 2 - 1, 0)
    if start is None:
        start = 0.46 if m.kneel else (0.602 if not m.sit else 0.706)
    shin = direct @ align(u, v).T
    center = a + (b - a) * (start + upper * (1 - start)) + (c - b) * lower * 0.895
    axis = (
        direct
        + upper[..., None] * (corner - direct)
        + lower[..., None] * (shin - corner)
    )
    # Outer knee is rounded and inside bends compress into a much shorter strip.
    bulge = soft(-0.26, 0.58, cos(angle))
    axis -= (
        0.59
        * bulge[:, None]
        * np.exp(-(((t[:, :, None] - 0.50) / 0.118) ** 2))
        * (corner - (direct + shin) * 0.5)
    )
    k = {WOOL: 57, COTTON: 93, DENIM: 72, KNIT: 64}[material]
    size = np.interp(
        t,
        [0, 0.204, 0.43, 0.50, 0.631, 0.847, 0.949, 1],
        [0.112, 0.105, 0.092, 0.092, 0.088, 0.077, 0.077, 0.072],
    )
    width = 1.0 - 0.15 * soft(-0.2, -0.84, sin(angle))
    slow = sin(6 * angle + 0.6 * cos(11 * t + m.seed) + side)
    knee = np.exp(-(((t - 0.477) / 0.118) ** 2))
    gather = soft(0.81, 0.934, t)
    wrinkles = 0.0034 * slow + 0.0018 * sin(3 * angle + 0.9 * t + m.seed)
    wrinkles += (knee + gather) * (
        0.005 * sin(t * k + sin(angle * 3)) + 0.003 * sin(t * k * 1.39 + angle)
    )
    size += 0.01 if material == COTTON else 0.003
    size = size * width + wrinkles
    p = center[:, None] + axis * size[..., None]
    mid = m.p[0, 0]
    p[:, :, 0] = mid + side * (
        0.001 + np.logaddexp(0, (side * (p[:, :, 0] - mid) - 0.001) * 260) / 260
    )
    # Root to first free leg ring.
    transition = np.linspace(0, 1, 9)[1:, None, None]
    curve = root + (p[0] - root) * transition
    curve += sin(pi * transition) * V([0.003 * side, 0.002, 0.002]) * direct**2
    return np.concatenate([curve[:-1], p])


def pattern(m, material, shaped=False):
    a = 2 * pi * np.arange(N) / N
    cs, ss = cos(a), sin(a)
    p = m.p[0]
    # Successive waist contours close around the pelvis, then turn under it.
    t = np.linspace(0, 1, R + 1)[:, None]
    front = soft(-0.17, 0.79, cs)
    along = m.sit
    dx = (
        (0.157 + 0.052 * sin(t * 1.873) + 0.005 * sin(6 * a + t * 2))
        * np.sign(ss)
        * abs(ss) ** 0.76
    )
    y = 0.138 - (0.258 - 0.178 * along * front) * t + 0.012 * (1 - t) * cs
    z = (0.135 + 0.053 * sin(t * 2)) * np.sign(cs) * abs(cs) ** 0.74 + 0.016 * front
    z += 0.056 * along * t * front + 0.009 * ss * sin(m.a) * m.walk
    if shaped:
        bent = m.ground or m.action in ("low", "lunge")
        lift = soft(0.05, 0.75, cs) * (
            soft(-0.36, 0.38, ss) if m.action == "lunge" else 1.0
        )
        if bent:
            y += lift * (0.029 + 0.115 * t)
            z += lift * (0.03 + 0.045 * t)
            dx = dx * (1 + 0.092 * t)
        if m.action == "lunge":
            z += 0.056 * t * lift
            y += 0.053 * t * lift
    hip = p + np.stack(np.broadcast_arrays(dx, y, z), -1)
    hip[-1, 0, 0] = hip[-1, N // 2, 0] = p[0]
    b = np.linspace(0, 1, INNER + 1)[:, None]
    seam = hip[-1, N // 2] + b * (hip[-1, 0] - hip[-1, N // 2])
    seam[:, 1] -= (0.084 + 0.081 * along) * sin(pi * b[:, 0]) ** 0.75
    seam[:, 2] += 0.066 * along * sin(pi * b[:, 0])
    ids, q, t = grid(R + 1, N)
    q = [q.reshape(-1, 4)]
    tex = [t.reshape(-1, 4, 2) * [1.27, 0.32]]
    vs = [hip.reshape(-1, 3), seam[1:-1]]
    inn = np.arange(INNER - 1) + ids.size
    for side in [-1, 1]:
        x = side * np.arange(N // 2 + 1) % N
        root = np.vstack([hip[-1, x], seam[1:-1]])
        p0 = leg(m, side, material, root)
        _k, part, uv = grid(len(p0) + 1, WIDTH)
        lut = np.r_[ids[-1, x], inn, sum(map(len, vs)) + np.arange(p0.shape[0] * WIDTH)]
        part = part.reshape(-1, 4)
        uv = uv.reshape(-1, 4, 2)
        if side < 0:
            part = part[:, ::-1]
            uv = uv[:, ::-1]
        q.append(lut[part])
        tex.append(uv * [0.55, 0.829])
        vs.append(p0.reshape(-1, 3))
    q = np.vstack(q).astype("i")
    uv = np.vstack(tex)
    points = np.vstack(vs)
    sm = smooth(q, len(points))
    ease = smooth_n(points, sm, 12)
    blend = np.where(np.arange(len(points)) < ids.size + INNER + WIDTH * 9, 0.77, 0.29)[
        :, None
    ]
    for j in range(2):
        begin = ids.size + INNER - 1 + j * len(vs[-1])
        blend[begin : begin + WIDTH * 9] = 0.78
    points += (ease - points) * blend
    # The shared inseam ends at the saddle. Keep the free legs on opposite sides.
    for j, side in enumerate([-1, 1]):
        begin = ids.size + INNER - 1 + j * len(vs[-1])
        col = points[begin : begin + len(vs[-1]), 0]
        gap = side * (col - m.p[0, 0])
        col[:] = m.p[0, 0] + side * (0.002 + np.logaddexp(0, 185 * (gap - 0.002)) / 185)
    if shaped and (m.action == "low" or m.ground):
        x, y, z = points.T
        stress = (
            soft(0.11, 0.041, abs(x))
            * soft(m.chair + 0.092, m.chair + 0.055, y)
            * soft(m.z + 0.228, m.z + 0.144, z)
        )
        y += (m.chair + 0.007 - y) * stress
    return points, q, uv


def make(g, m, surface, mat, color):
    v, q, uv = pattern(m, mat)
    v = settle(surface, v, q)
    base = rgb(color)
    dye = np.broadcast_to(base, v.shape).copy()
    g.frame(kind="trousers")
    for i in range(2):
        legcount = (H + 8) * WIDTH
        start = N * (R + 1) + INNER - 1 + i * legcount
        y, x = np.indices((H + 8, WIDTH))
        fade = 0.86 + 0.14 * soft(0, 3, (x - N // 4) % WIDTH) * soft(
            0, 3, (N // 4 - x) % WIDTH
        )
        fade += (
            0.17
            * soft(0.24, 0.03, abs(y / (H + 7) - 0.52))
            * (mat == DENIM)
            * soft(0.0, 1, cos((x - N / 4) * 2 * pi / WIDTH - pi / 2))
        )
        dye[start : start + legcount] *= fade.reshape(-1, 1)
        dye[start + legcount - WIDTH * 2 : start + legcount] *= 0.69
    g.add("Trousers", v, q, dye, mat, uv)
    return v, q
