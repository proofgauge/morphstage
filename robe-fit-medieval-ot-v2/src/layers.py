"""Outer cloth drafted on the new torso. Nothing above the tunic is a rigid shell."""

import numpy as np
from numpy import array as V
from numpy import cos, pi, sin

from cut import A, C, N, S, mix, power, sample_surface, soft, vec
from mesh import parts, tube
from pattern import orb, strip
from pose import spine
from wardrobe import bark, flax, gold, indigo, ink, madder, oat, steel, umber


def shoulder_wrap(m, base):
    # Shoulder width increases around the humerus. Across the sternum the mantle
    # shares the curved warp of the tunic with only the thickness of the overlap.
    a = A
    p = m.outer[:21].copy()
    t = np.linspace(0, 1, len(p))[:, None]
    side = soft(0.339, 0.992, abs(S))
    d = 0.014 + 0.004 * cos(7 * a - 3 * t) + 0.004 * sin(3 * a + 4 * t) + 0.004 * m.sit
    p += vec(d * S, 0.018 * (1 - t), d * C)
    # Across the shoulder follow the pitch of the arm socket back to gravity.
    v = V([m.hands[i][1] - m.hands[i][0] for i in (-1, 1)])
    swing = np.where(S > 0, v[1, 2], v[0, 2])
    shoulder = spine(m, 0.474)

    def curve(values):
        return np.interp(t, [0, 0.21, 0.41, 0.6, 0.81, 1], values)

    w = curve([0.103, 0.165, 0.226, 0.273, 0.295, 0.313]) * (1 + (m.width - 1) * 0.91)
    y = curve([0.121, 0.093, 0.066, 0.025, -0.044, -0.123])
    z = curve([0.106, 0.13, 0.154, 0.163, 0.171, 0.18])
    fall = soft(0.13, 1.21, t)
    q = vec(
        (w + (0.002 + 0.004 * t) * cos(11 * a + 2 * t)) * power(S, 0.876),
        y + 0.012 * cos(7 * a) * t,
        (z + 0.009 * cos(13 * a + 3 * t)) * power(C, 0.721) + swing * 0.613 * fall,
    )
    if m.role in ("elder", "child", "beggar"):
        q += vec(0.033 * S, 0.011, 0.029 * C) * soft(0.14, 0.61, t)[:, :, None]
    q += (
        vec(0.078 * S, 0.03, 0.114 * C)
        * soft(0.43, 1.0, t)[:, :, None]
        * max(float(m.action == "kneel"), m.sit, m.walk * 0.54)
    )
    p = mix(p, q + shoulder, side[None, :, None])
    if m.role in ("elder", "child", "beggar"):
        p += vec(0.006 * S, 0.007, 0.016 * C) * t[:, :, None]
    p += (
        vec(0.004 * S, 0.014 * sin(6 * a - 2.3) - 0.019 * C, 0.009 * C)
        * t[:, :, None] ** 2
    )
    p += (
        vec(S, 0, C)
        * (
            (0.008 * sin(14 * a + 0.5 * t) + 0.007 * sin(9 * a - 0.87 * t))
            * (1 - S**4)
            * t
        )[..., None]
    )
    strip("Cowl", "Wool", p, base, (1.345, 0.27), True)
    tube("Cowl", "Flax", np.vstack([p[-1], p[-1, 0]]), 0.0045, base * 0.86)
    m.gap = np.linalg.norm((p - m.outer[:21])[8:, C > 0.931], axis=-1).max()
    return p


def headdress(m):
    o = m.head
    r = m.rot
    scale = 1.15 if m.role == "child" else 1.0

    def local(q):
        return o + (q * scale) @ m.rot.T

    a = A
    t = np.linspace(0, 1, 31)[:, None]
    if m.cap in ("veil", "coif") or (m.female and m.cap == "crown"):
        mail = m.role == "knight"
        veil = m.cap == "veil" or m.female
        col = steel if mail else flax
        mat = "Mail" if mail else "Flax"
        angle = mix(
            0.01, 2.21 - 1.192 * soft(0.16, 0.84, C) + 0.041 * soft(-0.38, -1, C), t
        )
        width = 0.103 + 0.007 * soft(0.31, 0.94, t)
        p = local(
            vec(
                width * S * sin(angle),
                0.149 * cos(angle),
                0.135 * C * sin(angle) - 0.008,
            )
        )
        strip("Coif", mat, p, col, (0.721, 0.398), True)
        if veil:
            a = np.linspace(0.79, 2 * pi - 0.79, 75)
            q = np.linspace(0, 1, 27)[:, None]
            w = 0.093 + 0.016 * q + 0.007 * q * cos(13 * a + 3 * q)
            y = 0.036 - 0.163 * q + 0.008 * cos(5 * a)
            p = local(vec(w * power(sin(a)), y, (0.141 + 0.031 * q) * cos(a) - 0.003))
            strip("Veil", mat, p, col * 0.895, (0.561, 0.318))
            a = A
        if m.role == "nun":
            p = m.outer[:4] + vec(0.008 * S, 0.006, 0.009 * C)
            strip("Wimple", "Flax", p, flax, (0.85, 0.213), True)
    if m.hood:
        col = m.hoodcolor
        shoulder_wrap(m, col)
        if m.hood == "up":
            # Oval face opening, volume behind the crown and a softened tail.
            t = np.linspace(0, 1, 47)[:, None]
            gap = 0.819 * soft(0, 0.361, t) * soft(0.811, 0.637, t)
            a = gap + np.linspace(0, 1, N + 1) * (2 * pi - 2 * gap)
            y = -0.161 + 0.337 * t
            r = np.sqrt(1 - 0.999 * soft(0.653, 1, t) ** 1.3)
            x = (
                (
                    0.129
                    + 0.012 * cos(4 * t)
                    + 0.012 * sin(7 * a + 3 * t)
                    - 0.032 * soft(0.35, 0, t)
                )
                * r
                * sin(a)
            )
            z = (0.194 + 0.009 * cos(9 * a - 2 * t)) * r * cos(a) - 0.019
            z -= 0.046 * soft(0.25, -0.83, cos(a)) * (1 - t) ** 2
            y = y - 0.153 * soft(-0.21, -0.91, cos(a)) * (1 - t) ** 3
            p = mix(
                local(vec(x, y, z)),
                spine(m, 0.702 + y, x, 0.031 + z),
                soft(0.33, 0, t)[:, :, None],
            )
            strip("Hood", "Wool", p, col, (0.904, 0.382), False, False)
            tube(
                "Facing",
                "Wool",
                np.vstack([p[1:37, 0], p[36:0:-1, -1]]),
                0.008,
                col * 0.75,
                8,
            )
        else:
            # A folded bag of cloth that hangs from both sides of the neck.
            a = np.linspace(1.21, 2 * pi - 1.21, 85)
            t = np.linspace(0, 1, 26)[:, None]
            w = 0.099 + 0.012 * t + 0.009 * sin(13 * t + 1.2 * sin(5 * a))
            z = 0.143 + t * 0.044 + 0.02 * sin(16 * t + 1.2 * sin(4 * a))
            y = (
                -0.069
                - 0.063 * t
                - 0.187 * t * soft(0.22, -0.72, cos(a))
                + 0.013 * sin(15 * t + cos(a) * 3)
            )
            room = max(m.width - 1, 0.0)
            p = spine(
                m,
                0.699 + y,
                w * (1 + room) * sin(a),
                z * (1 + room) * cos(a) - 0.009 * t,
            )
            strip("HoodFold", "Wool", p, col * 0.915, (0.911, 0.325))
            tube("Facing", "Wool", p[-1], 0.009, col * 0.74, 9)
    if m.cap in ("brim", "cap", "roll", "crown", "mitre"):
        hat(m, local)


def hat(m, local):
    a = A
    t = np.linspace(0, 1, 23)[:, None]
    if m.cap == "mitre":
        height = 0.256 if m.year >= 1300 else 0.163
        # Two fabric points with a central saddle between the front and back.
        w = (1 - 0.817 * t**3.7) * (0.115 + 0.013 * sin(pi * t))
        y = 0.042 + t * height * (1 - 0.317 * abs(S) ** 1.63)
        p = local(vec(w * S, y, (0.126 - 0.03 * t**3) * power(C)))
        strip("Mitre", "Flax", p, oat, (0.843, 0.266), True)
        strip("Mitre", "Trim", p[:5] + 0.002 * vec(S, 0, C), flax, (0.84, 0.084), True)
        for i in (0, N // 2):
            ix = np.arange(-2, 3) + i
            strip(
                "Mitre",
                "Trim",
                p[:, ix] + 0.003 * vec(S[ix], 0, C[ix]),
                flax,
                (0.084, 0.336),
            )
        for side in (-1, 1):
            w = np.linspace(-1, 1, 8)
            p = local(
                vec(
                    0.052 * side + 0.019 * w + 0.023 * side * t,
                    0.081 - 0.372 * t,
                    -0.128 - 0.10 * t - 0.016 * sin(9 * t + side * 0.5),
                )
            )
            strip("Lappets", "Trim", p, flax, (0.084, 0.336))
    elif m.cap == "crown":
        w = 0.127 + 0.014 * t
        y = 0.048 + t * (0.066 + 0.049 * ((1 + cos(8 * a)) * 0.5) ** 5)
        p = local(vec(w * S, y, (w + 0.017) * C))
        strip("Circlet", "Gold", p, gold, (0.863, 0.088), True)
        for i in range(0, N, 7):
            orb(
                "Gems",
                p[9, i] + 0.004 * vec(S[i], 0, C[i]),
                0.012,
                madder if i % 2 else indigo,
                "Gold",
                10,
            )
            if i % 2 == 0:
                orb("Finial", p[-1, i], 0.01, gold, "Gold", 10)
    else:
        color = (
            m.trim if m.cap == "brim" else m.base * 0.75 if not m.old else madder * 0.74
        )
        h = 0.138 if m.cap == "brim" else 0.123
        r = (0.118 if m.cap != "roll" else 0.146) * np.maximum(0.012, 1 - t**5) ** 0.52
        p = local(
            vec(S * r + 0.036 * t * (m.cap == "roll"), 0.027 + h * t, (r + 0.017) * C)
        )
        strip("Cap", "Felt", p, color, (0.75, 0.225), True)
        if m.cap == "brim":
            r = 0.123 + 0.146 * t + 0.008 * t * sin(7 * a)
            p = local(
                vec(r * S, 0.042 - 0.027 * t + 0.018 * t**3 * cos(3 * a), 1.034 * r * C)
            )
            strip("Brim", "Felt", p, color * 0.926, (1.231, 0.166), True, False)
            tube("Brim", "Leather", np.vstack([p[-1], p[-1, 0]]), 0.005, bark, 7)
            orb(
                "Badge",
                local(vec(0.032, 0.089, 0.131)),
                [0.027, 0.031, 0.008],
                oat,
                "Gold",
            )
        else:
            tube(
                "Band",
                "Wool",
                np.vstack([p[2], p[2, 0]]),
                0.029 if m.cap == "roll" else 0.015,
                color * 0.84,
                12,
            )
            if m.cap == "roll":
                p = spine(
                    m,
                    0.737 - 0.374 * t,
                    -0.123 + 0.026 * np.linspace(-1, 1, 12),
                    -0.061
                    - (
                        0.191 * soft(0, 0.58, t) + 0.010 * sin(13 * t)
                        if m.hood
                        else 0.108 * soft(0, 0.56, t) - 0.013 * sin(13 * t)
                    ),
                )
                strip("Tail", "Wool", p, color, (0.084, 0.35))


def cover(m, p):
    from scipy.ndimage import map_coordinates, maximum_filter, uniform_filter

    support = np.zeros((201, 112))
    cloud = np.concatenate(
        [
            v[0]
            for k, g in parts.items()
            for group in g.values()
            for v in group
            if k
            not in (
                "Cowl",
                "Hood",
                "HoodFold",
                "Facing",
                "Coif",
                "Veil",
                "Wimple",
                "Body.head",
                "Body.hair",
            )
        ]
    )

    def cylindrical(q):
        dx = q[..., 0] - m.p[0, 0]
        dz = q[..., 2] - m.p[0, 2]
        return (
            q[..., 1] * 100 + 10,
            np.arctan2(dx, dz) * 112 / (2 * pi) % 112,
            np.hypot(dx, dz),
        )

    h, a, r = cylindrical(cloud)
    np.maximum.at(
        support,
        (np.clip(np.rint(h).astype(int), 0, 200), np.rint(a).astype(int) % 112),
        r,
    )
    # Constrain the cloth from beneath, then distribute excess over adjacent warps.
    support = maximum_filter(support, (11, 7), mode=("nearest", "wrap"))
    support = uniform_filter(support, (7, 5), mode=("nearest", "wrap"))
    h, a, r = cylindrical(p)
    need = map_coordinates(support, [h, a], order=1, mode="grid-wrap") + 0.017
    deficit = need - r
    add = 0.5 * (deficit + np.hypot(deficit, 0.018))
    add *= soft(0, 5, np.arange(len(p))[:, None])
    p += vec(sin(a * 2 * pi / 112), 0, cos(a * 2 * pi / 112)) * add[..., None]
    return p


def mantle(m):
    # Draft a single connected wrap. The arc of a semicircle becomes the
    # lower hem. Two selvages meet at the front, or over the left shoulder.
    mass, royal, short = m.cape == "mass", m.cape == "royal", m.cape == "rain"
    habit = m.cape == "preach"
    t = np.linspace(0, 1, 65)[:, None]
    u = np.linspace(0, 1, N + 1 if royal else N)[None, :]
    if not royal:
        u = np.arange(N)[None, :] / N
    if royal:
        gap = 0.012 + 0.40 * soft(0.046, 0.31, t) + 0.071 * t
        a = -pi / 2 + 2 * pi * u + gap * (1 - 2 * u)
    else:
        a = u * 2 * pi
    s, c = sin(a), cos(a)
    side = abs(s)
    # Length of each warp changes as the forearm takes the cloth.
    held = soft(0.30, 0.93, side) * (0.935 + 0.065 * cos(3 * a - 0.4))

    pick = held**1.44
    y0 = m.p[0, 1]
    if habit:
        low, high = 0.112, 0.121
    elif royal:
        low, high = 0.181, 0.76
    elif mass:
        low, high = 0.299, 0.787
    else:
        low, high = 0.539, 0.749
    bottom = mix(low, high, pick)
    if m.sit:
        seated = mix(
            0.163 + 0.246 * soft(0.33, -0.53, c),
            y0 + (0.15 if short or mass else 0.019),
            pick,
        )
        bottom = mix(bottom, seated, m.sit)
    if m.kneel:
        bottom = mix(
            bottom,
            0.052
            + (0.386 if short else 0.178 if mass else 0.037)
            + pick * (0.56 if short or mass else 0.043),
            m.kneel,
        )
    start = sample_surface(m.outer, 0.0, a * N / (2 * pi)) + 0.014 * vec(s, 1.25, c)
    shoulder = spine(m, 0.474)
    angle = m.a - 0.5
    phi = (
        a
        + 0.106 * sin(3 * a + m.seed + 1.7 * t)
        + 0.112 * t * m.walk * sin(angle - 1.63 * t)
    )
    pickup = pick * (0.036 * sin(7 * phi - 1.3 * t) + 0.016 * sin(4 * phi + 1.1 * t))
    y = mix(shoulder[1] - 0.064, bottom, soft(0.10, 1.0, t) ** 0.76)
    y += (
        (0.37 if habit else 1.0)
        * soft(0.10, 0.62, t)
        * (
            0.012 * sin(5 * phi + 2 * t)
            + pickup
            + (0.017 * sin(14 * phi + 0.42 * t) if mass else 0)
        )
    )
    grade = 1 + (m.width - 1) * 0.77
    rz = (0.211 + 0.048 * soft(0.2, 0.93, t)) * (1 + (m.width - 1) * 0.66)
    w = (
        0.303 + 0.028 * soft(0.15, 0.60, t) + 0.019 * t + (0.002 if habit else 0.0)
    ) * grade
    # Fold valleys lead down from each raised elbow. The same warp carries the trim.
    radius = (
        0.023 * sin(9 * phi - 0.23 * t)
        + 0.020 * sin(13 * phi + 1.25 * t)
        + 0.007 * sin(6 * phi + t)
    )
    if mass or short:
        radius += pick * (
            0.036 * cos(15 * phi + 2.3 * t) + 0.023 * sin(8 * phi + 3 * t)
        )
    radius *= soft(0.068, 0.44, t)
    seat = soft(y0 + 0.434, y0 + 0.038, y) * m.sit
    knee = soft(y0 + 0.26, y0 - 0.22, y) * m.kneel
    forward = (
        0.41 * seat + 0.12 * m.walk * soft(y0 + 0.065, 0.27, y) + 0.067 * knee
    ) * soft(-0.25, 0.91, c)
    rear = 0.38 * knee * soft(0.06, -0.89, c)
    qx = (w + radius) * power(s, 0.875)
    qz = (rz + radius + forward + rear) * power(c, 0.81) + 0.072 * held + 0.016
    # A continuous cap slopes over the shoulder joint, following arm pitch.
    cap = np.clip(t / 0.138, 0, 1)
    p = vec(
        qx + m.p[0, 0],
        y,
        qz + m.p[0, 2] + (shoulder[2] - m.p[0, 2]) * soft(y0 - 0.27, y0 + 0.469, y),
    )
    rim = vec(
        shoulder[0] + 0.243 * s * grade,
        shoulder[1] + 0.064 - 0.021 * c,
        shoulder[2] + 0.159 * c * grade,
    )
    p = mix(mix(start, rim, (1 - (1 - cap) ** 2)[..., None]), p, (cap**2)[..., None])
    # Drape outside the actual posed surface at each height. A rolling
    # support profile keeps adjacent sections linked across the elbow.
    if m.action == "kneel":
        # The arms reach forward. Lift cloth over the rotated sleeve head.
        rise = soft(0.26, 0.88, side) * soft(0.0, 0.054, t) * soft(0.195, 0.071, t)
        p[..., 1] += rise * 0.052
        p[..., 0] += s * rise * 0.019
    p = cover(m, p)
    # Lengthwise gathering. Curves run down to the hem even under the arm.
    radial = vec(s, 0, c)
    ripple = (
        (0.034 + 0.030 * pick) * (1 + cos(12 * phi + 3 * pick * sin(2.7 * t))) * 0.5
    )
    p += radial * (ripple * soft(0.13, 0.36, t))[..., None]
    col = m.trim if m.cape != "preach" else ink
    closed = not royal
    n = strip("Chasuble" if mass else "Mantle", "Wool", p, col, (2.42, 1.23), closed)
    if mass:
        # One ring and two dependent stems, evaluated after the arm-driven lift.
        outer = p + n * 0.003
        strip("Pall", "Trim", outer[2:6], flax, (1.26, 0.084), True)
        for i in (0, N // 2):
            ix = np.arange(-2, 3) + i
            strip("Pall", "Trim", outer[5:, ix], flax, (0.084, 1.092))
        strip("Orphrey", "Trim", outer[-3:], oat, (2.52, 0.084), True)
    if royal:
        for edge in [p[:, 0], p[:, -1]]:
            tube("Selvage", "Flax", edge, 0.009, flax * 0.884, 9)
        b = p[4, 0] + [-0.009, 0.009, 0.014]
        orb("Clasp", b, [0.038, 0.019, 0.04], gold, "Gold", 22)
        orb("Clasp", b + [-0.007, 0.011, 0.014], [0.024, 0.013, 0.021], madder, "Gold")
        strip("Guard", "Trim", p[-4:] + n[-4:] * 0.003, oat, (2.52, 0.084))
    if short:
        # Cross-body strap follows the outside of the weather cloak.
        i = np.arange(5, 65)
        j = (-11 + 18 * i / 64.0)[:, None] + np.linspace(-0.73, 0.73, 6)
        band = sample_surface(p, i[:, None], j) + vec(0.0, 0.012, 0.017)
        strip("Sling", "Leather", band, bark, (0.04, 0.85))
        o = band[-1, 2] + [0, -0.052, 0.029]
        orb("Satchel", o, [0.135, 0.108, 0.051], bark, "Leather", 26)
        orb(
            "Satchel", o + [0, 0.043, 0.029], [0.136, 0.081, 0.04], umber, "Leather", 22
        )
        orb("Satchel", o + [0, 0.001, 0.068], [0.017, 0.016, 0.008], gold, "Gold", 12)
    m.hem = p[-1]
    return p
