"""Flight meshes with stable indexing, a fixed wing chain, metres, +Z up."""

from functools import lru_cache
from math import cos, pi, radians, sin

import numpy as np

from flight import BIRDS, flight, rot, wing
from mesh import Shape, norm


@lru_cache(None)
def plumage(name, low):
    b = BIRDS[name]
    s = b.body
    g = Shape(low)

    def color(p):
        x, _y, z = p.transpose(2, 0, 1)
        q = np.clip(0.39 - 5.1 * z + 0.36 * x, 0, 1)[:, :, None]
        c = (1 - q) * b.feather + q * b.throat
        if name == "swallow":
            c = np.where(
                ((x > 0.176) & (z > 0.009) & (z < 0.083))[..., None],
                [0.387, 0.079, 0.026],
                c,
            )
        return c

    body = [
        (-0.342, 0.013, 0.009, 0.007, 0.009),
        (-0.25, 0.008, 0.065 * s, 0.061 * s, 0.072 * s),
        (-0.09, 0.004, 0.105 * s, 0.104 * s, 0.128 * s),
        (0.038, 0.0, 0.122 * s, 0.123 * s, 0.143 * s),
        (0.14, 0.01, 0.114 * s, 0.125 * s, 0.146 * s),
        (0.222, 0.051, 0.092 * s, 0.112 * s, 0.121 * s),
        (0.262, 0.08, 0.059 * s, 0.080 * s, 0.078 * s),
        (0.29, 0.093, 0.003, 0.009, 0.009),
    ]
    if name == "dove":
        body = body[:4] + [
            (0.128, 0.009, 0.114, 0.145, 0.148),
            (0.179, 0.027, 0.102, 0.151, 0.151),
            (0.212, 0.056, 0.089, 0.151, 0.141),
            (0.25, 0.099, 0.082, 0.130, 0.134),
            (0.287, 0.128, 0.078, 0.107, 0.099),
            (0.315, 0.137, 0.069, 0.088, 0.054),
            (0.352, 0.146, 0.050, 0.051, 0.039),
            (0.366, 0.146, 0.028, 0.026, 0.019),
            (0.371, 0.146, 0.005, 0.006, 0.007),
        ]
    g.loft("breast", body, color, -1, 14 if low else 51, 12 if low else 42)
    head_x = 0.287
    head_z = 0.146
    bill = b.bill
    if name == "stork":
        head_x = 0.655
        head_z = 0.162
        g.tubes(
            "neck",
            [
                [
                    [0.179, 0, 0.064],
                    [0.252, 0, 0.093],
                    [0.365, 0, 0.144],
                    [0.483, 0, 0.143],
                    [0.581, 0, 0.156],
                    [0.641, 0, 0.161],
                ]
            ],
            [[0.075, 0.060, 0.043, 0.038, 0.039, 0.045]],
            b.throat,
            -1,
            12 if low else 29,
        )
    hd = {
        "stork": 0.67,
        "eagle": 0.827,
        "crow": 0.965,
        "swallow": 0.841,
        "sparrow": 1.148,
    }.get(name, 1.0)

    def head_color(p):
        _x, _y, z = p.transpose(2, 0, 1)
        c = np.broadcast_to(b.feather, p.shape).copy()
        if name == "sparrow":
            c[z < 0.14] = (0.56, 0.49, 0.356)
            c[abs(z - 0.164) < 0.014] = (0.078, 0.036, 0.016)
            c[z > 0.196] = (0.21, 0.126, 0.066)
        if name == "swallow":
            c[z < 0.128] = (0.44, 0.12, 0.04)
        if name == "dove":
            c *= 1.053
        return c

    if name != "dove":
        g.ell(
            "crown",
            [head_x, 0, head_z],
            [0.091 * hd, 0.08 * hd, 0.087 * hd],
            head_color,
            -1,
            6 if low else 23,
        )
    length = {
        "stork": 0.325,
        "crow": 0.146,
        "eagle": 0.105,
        "swallow": 0.043,
        "sparrow": 0.074,
    }.get(name, 0.091)
    billx = head_x + 0.068 * hd
    billz = head_z - 0.012 * hd
    hook = 0.059 if name == "eagle" else 0.021 if name == "crow" else 0.012
    a = 1.26 if name in ("eagle", "sparrow", "crow") else 1.0
    if name == "dove":
        billx -= 0.009
        billz -= 0.003
    for j in (1, -1):
        profile = []
        for x, y, z in [
            (0, 0.029, 0.021),
            (0.25, 0.024, 0.019),
            (0.63, 0.014, 0.013),
            (0.87, 0.009, 0.009),
            (0.98, 0.003, 0.003),
            (1, 0.0008, 0.0008),
        ]:
            profile.append(
                (
                    billx + x * length,
                    billz - hook * x ** (4 if name == "eagle" else 2) + 0.0013 * j,
                    y * a,
                    z * a * (1 if j == 1 else 0.13),
                    z * a * (0.13 if j == 1 else 0.58),
                )
            )
        g.loft(
            "bill_" + str(j),
            profile,
            np.array(bill) * (1 if j == 1 else 0.65),
            0.039,
            6 if low else 18,
            6 if low else 16,
        )
    if not low:
        for side in (-1, 1):
            eye = np.array(
                [
                    head_x + 0.026 * hd,
                    (0.064 if name == "dove" else 0.071) * hd * side,
                    head_z + 0.013 * hd,
                ]
            )
            r = rot(2, -0.34 * side)

            def ring(tag, depth, radius, c, shine, side=side, eye=eye, r=r):
                g.ell(
                    tag + str(side),
                    eye + r @ np.array([0, side * depth * hd, 0]),
                    np.array([radius, 0.006, radius]) * hd,
                    c,
                    shine,
                    11,
                    r,
                )

            ring(
                "lid",
                0,
                0.021,
                (0.591, 0.334, 0.22) if name == "dove" else np.array(b.feather) * 0.5,
                0.027,
            )
            ring(
                "iris",
                0.0027,
                0.0166,
                (0.196, 0.063, 0.018) if name == "dove" else (0.31, 0.13, 0.024),
                0.092,
            )
            ring("pupil", 0.0043, 0.0122, (0.004, 0.003, 0.002), 0.155)
            g.ell(
                "light" + str(side),
                eye + r @ np.array([0.004, side * 0.0101, 0.005]) * hd,
                [0.0025 * hd] * 3,
                [0.94, 0.93, 0.84],
                0.073,
                6,
            )
            if name == "dove":
                g.ell(
                    "cere" + str(side),
                    [billx + 0.016, side * 0.012, billz + 0.015],
                    [0.02, 0.016, 0.011],
                    (0.785, 0.614, 0.465),
                    0.03,
                    11,
                )
            g.ell(
                "nares" + str(side),
                [billx + 0.028, side * 0.019 * a, billz + 0.006 * a],
                [0.007, 0.004, 0.003],
                np.array(bill) * 0.25,
                0.015,
                7,
            )
            # Scapular mantle on the torso, touching the leading edge.
            g.ell(
                "mantle" + str(side),
                [-0.034, side * b.body * 0.092, 0.027],
                [0.207, 0.036 * b.body, 0.076],
                b.feather,
                -1,
                20,
            )
            # Flattened shoulder contour runs against the inner wing edge.
            lengths = np.linspace(-0.219 if name == "eagle" else -0.169, 0.114, 21)
            angle = np.arange(20) * np.pi / 10
            amp = np.sin(np.linspace(0.03, 3.1, 21))[:, None] ** 0.26
            contact = np.broadcast_to(lengths[:, None], (21, 20))
            outer = (
                0.091
                + (0.03693 if name == "dove" else 0.03654)
                * np.sign(np.cos(angle))
                * abs(np.cos(angle)) ** 0.38
            ) * b.body
            contour = np.stack(
                (
                    contact,
                    np.broadcast_to(side * outer, (21, 20)),
                    0.026 + 0.036 * amp * np.sin(angle),
                ),
                axis=-1,
            )
            g.add("axillary" + str(side), contour, b.feather, -1, True)
            if name == "eagle":
                g.ell(
                    "flank" + str(side),
                    [-0.197, side * b.body * 0.071, 0.006],
                    [0.157, 0.056 * b.body, 0.058],
                    b.feather,
                    -1,
                    18,
                )
            if name == "dove" or name == "sparrow":
                g.ell(
                    "thigh" + str(side),
                    [-0.046, side * b.body * 0.048, -0.083],
                    [0.102, 0.043, 0.056],
                    b.throat,
                    -1,
                    14,
                    rot(1, -0.35),
                )
    return g.flush()


def tail(g, name, state):
    s = BIRDS[name]
    u = np.linspace(-1, 1, 6 if g.low else 12)
    gap = (1 - state["fold"] * 0.67) * (
        0.161
        + 0.042 * state["amp"]
        + 0.019
        * (1 - state["fold"])
        * (cos(state["beat"] - 0.6) if state["amp"] else cos(0.6))
    )
    reach = 0.621 - 0.083 * u * u
    if name == "swallow":
        gap = 0.202
        reach = 0.411 + 0.367 * abs(u) ** 5
    if name in ("eagle", "stork"):
        reach *= 0.77
    if name == "sparrow":
        gap *= 0.64
    if name == "eagle":
        gap *= 1.08
        reach = 0.417 - 0.044 * u * u
    if name == "dove":
        gap *= 1.07
    rear = np.stack(
        (-reach, u * gap, 0.033 - 0.034 * u * u + 0.040 * state["feet"] + 0 * u), -1
    )
    base = np.stack((-0.202 + 0 * u, u * 0.056, 0.042 - 0.027 * u * u), -1)
    g.feathers(
        "rectrices",
        base,
        rear,
        (0.045 if not g.low else 0.072) * (0.39 + 0.61 * (1 - state["fold"])),
        s.flight,
        [0, 0, 1],
    )


def vane_rows(g, name, state, side):
    b = BIRDS[name]
    bones, theta, returning = wing(state, side, name)
    p, e, w, m = bones
    fan = 1 - state["fold"]
    phase = state["beat"]
    phi = radians(theta * fan)
    up = np.array([0, -side * sin(phi), cos(phi)])
    back = np.array([-1.0, 0, 0])
    distal = np.array([0, side * cos(phi), sin(phi)])
    primary_count = 6 if g.low else 10
    ix = np.linspace(0, 1, primary_count)
    tight = returning * 0.39
    tips = 12 + 82 * ix**1.23
    lengths = 0.337 + 0.179 * np.sin(2.02 * ix)
    broad = name in ("eagle", "stork", "crow")
    if broad:
        tips = 9 + 91 * ix**1.07
        lengths = 0.381 + 0.181 * np.sin(2.19 * ix) - 0.04 * ix**8
    if name == "eagle":
        tips = 7 + 92 * ix**0.935
        lengths = 0.469 + 0.17 * np.sin(2.27 * ix) - 0.107 * ix**8
    if name == "dove":
        tips = 12 + 79 * ix**1.4
        lengths = 0.321 + 0.20 * ix + 0.044 * np.sin(pi * ix)
    if name == "swallow":
        tips = 13 + 60 * ix**1.13
        lengths = 0.235 + 0.331 * ix**1.95
    if name == "sparrow":
        lengths *= 0.922
    # Relative spread and sweep change during the recovery stroke.
    angle = np.radians(2 + (tips - 2) * fan * (1 - tight))
    root = w + (m - w) * ix[:, None]
    if name == "dove":
        root[:, 2] += state["fold"] * 0.052 * (0.75 - ix)
    end = (
        root
        + (distal * np.sin(angle[:, None]) + back * np.cos(angle[:, None]))
        * lengths[:, None]
    )
    end += (
        up
        * (
            (
                0.044 * ix**2
                - 0.019 * ix
                + 0.039 * sin(phase - 0.91) * state["amp"] * ix**3
            )
            * fan
        )[:, None]
    )
    width = (0.073 - 0.026 * ix**2) * (0.58 + 0.42 * fan) * (1.62 if g.low else 1)
    if name == "swallow":
        width *= 0.78
    if broad:
        width *= 1.13
    if name == "eagle":
        # Emarginated outside fingers with open slots.
        width *= 1.12 - 0.69 * ix
        end += np.sin(4.7 * ix)[:, None] * back * 0.021
    if name == "sparrow":
        width *= 1.33
    if name == "swallow":
        width *= 1.38
    fold = state["fold"]
    up = norm(up * fan + np.array([0.0, side, 0.001]) * fold)
    end[:, 2] += fold * (ix * 0.139 - 0.074)
    end[:, 1] -= side * fold * (0.074 * ix)

    tag = "L" if side == 1 else "R"
    g.feathers("primaries_" + tag, root, end, width, b.flight, up)
    # A continuous arc of secondaries around the ulna.
    axis = np.linspace(0, 1, 7 if g.low else 13)
    base = p + (w - p) * axis[:, None]
    base += (e - 0.5 * (w + p)) * np.sin(pi * axis[:, None]) * 0.56
    l = 0.282 + 0.061 * axis + 0.032 * np.sin(np.pi * axis)
    if name == "swallow":
        l *= 0.62
    if broad:
        l *= 1.047
    if name == "eagle":
        l *= 1.29
    lift = np.array([0, -side * (w[2] - p[2]), side * (w[1] - p[1])])
    lift = norm(lift)
    ext = (
        base
        + l[:, None] * back
        + np.array([0, side, 0]) * (0.037 * axis**2 * fan)[:, None]
    )
    ext += (
        lift
        * (0.018 * np.sin(pi * axis) - 0.036 * state["amp"] * cos(phase - 0.5))[:, None]
    )
    lift = norm(lift * fan + np.array([0.0, side, 0.001]) * fold)
    ext[:, 2] += fold * (0.132 * axis - 0.104)
    g.feathers(
        "secondaries_" + tag, base, ext, 0.044 if not g.low else 0.078, b.flight, lift
    )
    if not g.low:
        for label, cen, ends, vec, ww in [
            ("inner", base, ext, lift, 0.039),
            ("outer", root, end, up, 0.052),
        ]:
            for level, (sign, reach, amount) in enumerate(
                (
                    (1, 0.71, 0.022),
                    (-1, 0.67, 0.024),
                    (1, 0.495, 0.033),
                    (-1, 0.459, 0.031),
                    (1, 0.272, 0.039),
                    (-1, 0.25, 0.038),
                )
            ):
                start = cen + 0.003 * vec * sign
                finish = cen + (ends - cen) * reach + vec * amount * sign
                color = np.array(b.feather) * (0.874 + 0.033 * level)
                g.feathers(
                    label + str(level) + tag,
                    start,
                    finish,
                    ww,
                    color,
                    vec * sign,
                    cover=True,
                    short=True,
                )
    # Propatagium. Its front edge links shoulder, wrist and manus.
    chord = np.linspace(0, 1, 6 if g.low else 13)[:, None]

    def leading(x, z, secondary):
        top = x[:, None, :]
        finish = z[:, None, :]
        amount = 0.023 if secondary else 0.015
        return (
            top
            + (finish - top) * chord * (0.72 if g.low else 0.275)
            + secondary * lift * amount * (0.6 - chord) * 0.12
        )

    pat = np.concatenate([leading(base, ext, 1)[:-1], leading(root, end, 0)])
    g.add("web_" + tag, pat, b.feather, -1)
    # Flexible leading-edge cover, not part of the skeleton.
    if not g.low:
        edge = np.concatenate([base[:-1], root])
        g.tubes(
            "leading_" + tag,
            [edge],
            [0.018 - 0.014 * np.linspace(0, 1, len(edge))],
            b.feather,
            -1,
            11,
        )
    # Inner edge is trimmed against the shoulder plane. The mantle seals the join.
    return bones


def legs(g, name, state):
    BIRDS[name]
    f = state["feet"]
    if g.low and name != "stork":
        return
    for side in (-1, 1):
        base = np.array([-0.049, 0.051 * side, -0.089])
        ankle = (
            np.array([-0.132, 0.049 * side, -0.098]) * (1 - f)
            + np.array([-0.096, 0.076 * side, -0.187]) * f
        )
        ground = np.array([0.011, 0.079 * side, -0.331]) @ rot(
            1, -radians(state["pitch"])
        )
        toe = np.array([-0.205, 0.042 * side, -0.067]) * (1 - f) + ground * f
        if name == "stork":
            ankle = [-0.361, 0.052 * side, -0.113]
            toe = np.array([-0.73, 0.048 * side, -0.091])
        c = (0.39, 0.101, 0.063) if name in ("dove", "stork") else (0.352, 0.163, 0.044)
        g.tubes("tarsus" + str(side), [[base, ankle, toe]], [[0.021, 0.012, 0.009]], c)
        for j in [-1, 0, 1, 2]:
            dx = (0.125 if j == 0 else 0.096) if j < 2 else -0.048
            dy = 0.043 * j if j < 2 else 0
            end = np.array([dx, dy, -0.004]) @ rot(1, -radians(state["pitch"]))
            reach = end * f + np.array([-0.057, 0.011 * j, -0.006]) * (1 - f)
            g.tubes(
                "toe" + str((side, j)),
                [[toe, toe + reach * 0.63 + [0, 0, 0.007], toe + reach]],
                [[0.009, 0.006, 0.003]],
                c,
                0.013,
                7,
            )


def bird(kind="dove", seconds=0.0, action="hover", *, low=False, phase=0.0, rate=1.0):
    """Return vertices [XYZ, normal, linear RGB, finish, local], triangles, ranges and state."""
    state = flight(kind, seconds, action, phase=phase, rate=rate)
    g = Shape(low)
    v, f, areas = plumage(kind, low)
    g.put("body", v, f)
    g.ranges.update(areas)
    tail(g, kind, state)
    legs(g, kind, state)
    state["bones"] = []
    for side in (-1, 1):
        start = len(g.v)
        bones = vane_rows(g, kind, state, side)
        for item in g.v[start:]:
            margin = 0.127995 * BIRDS[kind].body
            delta = side * item[:, 1] - margin
            item[:, 1] = side * (
                margin + np.logaddexp(0, delta * 164) * (0.999 / 164) + 0.001 * delta
            )
        state["bones"].append(bones)
    v, f, names = g.flush()
    state["bones"] = (
        np.array(state["bones"]) * state["unit"] @ state["r"].T + state["root"]
    )
    v[:, :3] = v[:, :3] @ state["r"].T * state["unit"] + state["root"]
    v[:, 3:6] = v[:, 3:6] @ state["r"].T
    return v, f, names, state
