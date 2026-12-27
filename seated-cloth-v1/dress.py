"""Seated cut with contact-limited underside, in reference metres before grading."""

from functools import lru_cache

import numpy as np
from numpy import cos, pi, sin

import trousers
from actors import soft
from base import COTTON, WOOL, settle
from check import Surface
from cut import BAND, SKIRT, N, shoulder, vec
from details import hair, skin
from drape import make
from forge import Kit, rgb
from pose import model, pose, transform

PALETTE = {
    "first": ("c6ad83", "8e422b", "713b23"),
    "seventh": ("9c8254", "563122", "694020"),
    "jacket": ("354859", "b2895e", "272d34"),
    "skirt": ("6c3f35", "cfad89", "383127"),
}
FRONT = -0.182
BACK = -0.602


@lru_cache(None)
def skin_tree(profile):
    return Surface(model(profile).faces)


def block(g, name, center, span, color):
    p = np.array(
        [
            [-1, -1, -1],
            [-1, 1, -1],
            [1, 1, -1],
            [1, -1, -1],
            [-1, -1, 1],
            [-1, 1, 1],
            [1, 1, 1],
            [1, -1, 1],
        ]
    )
    f = np.array(
        [
            [0, 1, 2, 3],
            [7, 6, 5, 4],
            [4, 5, 1, 0],
            [1, 5, 6, 2],
            [3, 2, 6, 7],
            [4, 0, 3, 7],
        ]
    )
    g.add(name, p * span * 0.5 + center, f, color, 3)


def furniture(g, m):
    h = m.chair
    if m.action == "recline":
        # A linen bolster fits beneath the supporting elbow. Cap its height
        # against the loaded underside of the sleeve and the bare arm.
        g.frame(kind="seat")
        elbow = m.p[10]
        center = elbow[[0, 2]]
        v = np.concatenate([i.p for i in g.items])
        radius = np.array([0.183, 0.178])
        d = np.sum(((v[:, [0, 2]] - center) / radius) ** 2, axis=1)
        inlay = d < 1
        limit = (v[inlay, 1] - 0.009) / (1 + np.sqrt(1 - d[inlay]))
        thick = max(0.0008, limit.min())
        g.bead(
            "elbow cushion",
            [elbow[0], thick, elbow[2]],
            [radius[0], thick, radius[1]],
            "875238",
            WOOL,
            52,
        )
    if h == 0:
        return
    g.frame(kind="seat")
    side = 0.249
    for i in range(4):
        dz = (FRONT - BACK) / 4
        block(
            g,
            "seat plank",
            [0, h - 0.020, BACK + (i + 0.5) * dz],
            [2 * side, 0.04, dz - 0.0018],
            ["76452c", "855331", "774a2d", "79462a"][i],
        )
    for sx in (-1, 1):
        for z in (BACK + 0.032, FRONT - 0.032):
            block(
                g,
                "leg",
                [sx * (side - 0.042), 0.5 * (h - 0.04), z],
                [0.049, h - 0.04, 0.05],
                "663e28",
            )
        block(
            g,
            "stretcher",
            [sx * (side - 0.042), 0.34 * h, (FRONT + BACK) * 0.5],
            [0.031, 0.037, FRONT - BACK - 0.073],
            "673a21",
        )
        if m.action == "chair":
            block(
                g,
                "upright",
                [sx * (side - 0.023), h + 0.207, BACK - 0.05],
                [0.039, 0.478, 0.049],
                "65452d",
            )
    if m.action == "chair":
        for j in range(2):
            block(
                g,
                "slat",
                [0, h + 0.251 + j * 0.133, BACK - 0.05],
                [0.439, 0.076, 0.026],
                "75452c",
            )


def support(m, v):
    p = v.copy()
    y, z = p[:, 1], p[:, 2]
    if m.chair > 0:
        # Support is a rounded quadrant in the sagittal plane. Slide under the
        # thigh, release over the lip, never jump across the corner.
        load = np.maximum(0, m.chair + 0.009 - y)
        np.maximum(0, FRONT + 0.014 - z)
        # Any triangle at the turning edge gets a full strip of clearance.
        gap = FRONT + 0.038
        press = soft(m.chair + 0.126, m.chair - 0.006, y)
        soft(FRONT + 0.055, FRONT - 0.042, z)
        release = soft(-0.13, 0.08, z - FRONT)
        z += release * press * np.logaddexp(0, 91 * (gap - z)) / 91
        y += soft(gap + 0.023, gap - 0.016, z) * load
        z += soft(m.chair + 0.008, m.chair + 0.001, y) * np.maximum(0, gap - z)
        z[:] = np.maximum(z, BACK - 0.018)
    y[:] = 0.002 + np.logaddexp(0, 628 * (y - 0.002)) / 628
    return p


def resolve(m, body, p, f):
    p = support(m, p)
    q = Surface(f)
    fixed = (
        (m.action in ("floor", "recline", "low", "chair"))
        & (p[:, 1] < m.chair + 0.018)
        & (p[:, 2] < m.z + 0.108)
        & (abs(p[:, 0]) < 0.094)
    )
    lock = p[fixed].copy()
    for _ in range(3):
        p = settle(body, p, f)
        p = support(m, p)
        p[fixed] = lock
        if not q.update(p).hits(body)[0]:
            break
    return p


def wrap(g, m, surface):
    h = np.linspace(0, 1, 51)[:, None]
    x = np.linspace(-1, 1, 42)

    # Rectangular wrap passes over the wearer's right shoulder.
    def loc(u, v, w):
        return shoulder(m, vec(u, v, w))

    from scipy.interpolate import PchipInterpolator

    arc = np.array(
        [
            loc(-0.071 + 0.088 * x, 0.176 - 0.044 * x, 0.257 - 0.058 * x * x),
            loc(-0.105 + 0.093 * x, 0.314 - 0.055 * x, 0.252 - 0.036 * x * x),
            loc(-0.125 + 0.097 * x, 0.472 - 0.065 * x, 0.204 - 0.013 * x * x),
            loc(-0.181 + 0.102 * x, 0.575 - 0.048 * abs(x), 0.049 + 0.018 * x),
            loc(-0.155 + 0.104 * x, 0.549 - 0.028 * x, -0.089),
            loc(-0.104 + 0.153 * x, 0.36, -0.179 + 0.031 * x * x),
            loc(-0.051 + 0.197 * x, 0.118, -0.202 + 0.026 * x * x),
        ]
    )
    p = PchipInterpolator(np.linspace(0, 1, len(arc)), arc, axis=0)(h[:, 0])
    tuck = soft(0.34, 0.032, h)
    p[:, :, 0] += 0.057 * tuck
    p[:, :, 2] += 0.013 * sin(3.3 * pi * x + 0.141 * cos(h * 13)) + 0.006 * cos(
        20 * x + 11 * h
    )
    p[:, :, 1] += 0.012 * sin(14 * x + 3 * h)
    c = np.broadcast_to(rgb(PALETTE["first"][1]), p.shape).copy()
    c[:, [1, 3, -2, -4]] = rgb("ce9a59")
    g.frame(kind="mantle")
    item = g.sheet("shoulder wrap", p, c, WOOL, False)
    item.p = resolve(m, surface, item.p, item.f)


def pressure(p, m):
    # A descending palm has to deform the normal of the lap downwards,
    # even when the top of a wrinkle would pass through the finger.
    from scipy.spatial import cKDTree

    if m.action not in ("chair", "low", "lunge") or m.fold < 0.9:
        return
    hand = m.body[np.isin(m.w.labels, np.r_[12:32, 36:56])]
    hand = hand[hand[:, 1] > 0.49]
    if not len(hand):
        return
    front = (p[:, 2] > -0.103) & (p[:, 1] > 0.41) & (p[:, 1] < 0.7)
    idx = np.flatnonzero(front)
    d, j = cKDTree(hand[:, [0, 2]]).query(p[idx][:, [0, 2]], k=40)
    cap = np.min(hand[j, 1] + 0.71 * d, axis=1) - 0.012
    p[idx, 1] -= (
        soft(0.9, 0.99, m.fold) * np.logaddexp(0, 271 * (p[idx, 1] - cap)) / 271
    )


def cut(m, style, old=False):
    g = Kit()
    w = m.w
    body = skin_tree(w.profile).update(m.body)
    g.frame(kind="skin")
    g.add("Body", m.body, w.faces, skin(w), 0, w.a["uvs"][w.faces])
    shade, trim, pant = PALETTE[style]
    if style == "jacket":
        if old:
            trousers.make(g, m, body, WOOL, pant)
        else:
            lower(g, m, pant, body)
    p, f, uv, ids, cuffs, last, end = make(m, style, old)
    if not old:
        pressure(
            p[
                np.searchsorted(ids, N * (BAND + 3)) : np.searchsorted(
                    ids, N * (BAND + SKIRT + 1)
                )
            ],
            m,
        )
    p = resolve(m, body, p, f)
    row = ids // N
    col = ids % N
    arm = ids >= N * (BAND + SKIRT + 1)
    c = np.broadcast_to(rgb(shade), p.shape).copy()
    edging = arm & (cuffs >= end - 1) | (~arm & ((row <= 1) | (row == last)))
    c[edging] = rgb(trim)
    if style in ("first", "seventh"):
        band = (abs(abs((col + N // 2) % N - N // 2) - 10) < 1.5) & (row <= 31)
        c[band] = rgb("76472e" if style == "seventh" else "aa845a")
        c[(row >= 30) & (row <= 33)] = rgb("573923")
    elif style == "skirt":
        c[(row <= 31) & ~arm] = rgb("ced1c4")
        c[arm] = rgb("c1c2b8")
        c[(row >= 32) & (row <= 34)] = rgb("3a2b25")
    else:
        c[(col == 0) & ~arm] = rgb("1a2630")
    g.frame(kind="cloth")
    g.add(
        style,
        p,
        f,
        c,
        COTTON if style in ("first", "skirt") else WOOL,
        uv * [1.21, 1.57],
    )
    if style == "first":
        wrap(g, m, body)
    hair(g, m, body)
    furniture(g, m)
    for part in g.items:
        part.p = transform(m, part.p)
    return g.merge()


def outfit(
    style="seventh",
    place="chair",
    profile="man",
    fit="regular",
    motion="rest",
    t=0.0,
    old=False,
):
    m = pose(place, profile, fit, motion, t)
    return cut(m, style, old), m


def contacts(items):
    body = Surface(items[0].f).update(items[0].p)
    cloth = [part for part in items if part.group in ("cloth", "mantle", "trousers")]
    seat = [Surface(i.f).update(i.p) for i in items if i.group == "seat"]
    h = []
    for i in cloth:
        s = Surface(i.f).update(i.p)
        n, _pairs = s.hits(body, 5000)
        b = sum(s.hits(k)[0] for k in seat)
        h.append((i.name, n, b))
    return h


def lower(g, m, pant, body):
    g.frame(kind="trousers")
    p, q, uv = trousers.pattern(m, WOOL, shaped=True)
    c = np.broadcast_to(rgb(pant), p.shape).copy()
    for i in range(2):
        high = len(p) - i * (trousers.H + 8) * trousers.WIDTH
        c[high - 2 * trousers.WIDTH : high] *= 0.71
    item = g.add("Trousers", p, q, c, WOOL, uv)
    item.p = resolve(m, body, item.p, item.f)
