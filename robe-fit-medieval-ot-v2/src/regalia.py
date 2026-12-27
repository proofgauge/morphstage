"""Cut caps, pleats, beards and the curved gold plate. All follow the head."""

import numpy as np
from numpy import array as V
from numpy import cos, pi, sin

from ancient import copper, flax, gold, indigo, ink, lapis, madder, oat, teal, umber
from cut import Z, mix, soft, vec
from letters import runs
from mesh import add, pole, tube
from pattern import hair, orb, strip


def to(m, x, y, z):
    return m.head + vec(x, y, z) @ m.rot.T


def arc(m, name, a, b, y, r, z, tint=gold, mat="Gold", thick=0.003):
    t = np.linspace(a, b, 49)
    tube(name, mat, to(m, r * sin(t), y, z * cos(t)), thick, tint, 7)


def hatband(m, name, y, h, r, d, col, mat="Gold", wave=0):
    a, t = np.meshgrid(np.linspace(0, 2 * pi, 85), np.linspace(0, 1, 6))
    p = to(m, r * sin(a), y + (t - 0.5) * h + wave * sin(3 * a), d * cos(a))
    strip(name, mat, p, col, (0.672, h), False, False)


def cap(m, profile, col, mat="Wool", fold=0, flutes=20, n="Cap"):
    y, r, d = V(profile).T[:, :, None]
    a = np.arange(120) * pi / 60
    wave = 1 + fold * cos(flutes * a)
    p = to(m, r * wave * sin(a), y, d * wave * cos(a) - 0.004)
    strip(n, mat, p, col, (0.598, 0.214), True, False)
    return p


def inscription(m):
    # Each line of ink is mapped to quads on the cylindrical brow, right-to-left.
    def front(x, t, d):
        return to(m, 0.131 * sin(x), 0.075 + t, d * cos(x))

    u, t = np.meshgrid(np.linspace(-0.825, 0.825, 74), np.linspace(-0.027, 0.027, 7))
    strip("Plate", "Gold", front(u, t, 0.149), gold, (0.186, 0.053), False, False)
    for s in [-1, 1]:
        tube("Rim", "Gold", front(u[0], s * 0.025, 0.1497), 0.0017, gold)
        tube("Rim", "Gold", front(s * 0.81, t[:, 0], 0.1497), 0.0017, gold)
        tube(
            "Tie",
            "Cord",
            V(
                [
                    front(s * 0.791, 0, 0.148),
                    to(m, 0.124 * s, 0.047, 0.043),
                    to(m, 0.126 * s, 0.063, -0.028),
                    to(m, 0.111 * s, 0.059, -0.082),
                ]
            ),
            0.005,
            lapis,
        )
    a, b, c, d = runs().T
    x = np.stack([a, c, c, a], 1)
    y = np.stack([d, d, b, b], 1)
    p = front((x - 0.5) * 1.43, (0.5 - y) * 0.039, 0.1503)
    f = np.arange(len(x))[:, None, None] * 4 + V([[[0, 1, 2], [0, 2, 3]]])
    add("Letters", "Wood", p, f, np.stack([x, y], 2), [0.009, 0.005, 0.002])


def linen(m):
    cap(
        m,
        [
            (0.026, 0.105, 0.131),
            (0.082, 0.119, 0.131),
            (0.132, 0.095, 0.105),
            (0.153, 0.062, 0.062),
            (0.168, 0.002, 0.003),
        ],
        flax,
        "Flax",
        0.021,
    )
    for j in range(4):
        angle = np.linspace(0, 2 * pi, 113)
        y = 0.031 + j * 0.028 + 0.014 * sin(angle * (j % 2 + 1) + j * 1.441)
        t = np.linspace(-1, 1, 9)[:, None]
        k = 0.121 - 0.0038 * (j - 1.5) ** 2 + 0.004 * cos(t * pi / 2)
        p = to(m, k * sin(angle), y + t * 0.022, (k + 0.019) * cos(angle))
        strip("Turban", "Flax", p, flax * (0.913 + 0.026 * j), (0.729, 0.053))
        tube("Roll", "Cord", p[0], 0.0015, oat * 0.743, 5)
    if m.name == "ephod":
        inscription(m)


def beard(m):
    style = m.beard
    curled = style in ("assyria", "persia", "babylon")
    y = [0.093, 0.139, 0.221, 0.243, 0.207][
        ["point", "short", "assyria", "babylon", "persia"].index(style)
    ]
    t, u = np.meshgrid(
        np.linspace(0, 1, 34), np.linspace(-1.37, 1.37, 57), indexing="ij"
    )
    phase = cos(29 * u + 1.447 * t)
    k = 1 - 0.723 * t**1.6 if not curled else 1 - 0.183 * t
    # A stepped cut and a succession of rolls distinguish the three long beards.
    x = (0.082 + 0.003 * phase) * sin(u) * k
    h = (
        -0.024
        - 0.048 * (cos(u) ** 0.92)
        - y * t * 0.682
        - 0.045 * t * (1 - cos(u))
        + 0.018 * t * (1 - cos(u))
        + 0.0031 * sin(u * 19) * t**4
    )
    z = 0.024 + 0.077 * cos(u) + 0.002 * phase + 0.018 * t
    if curled:
        h += 0.0038 * phase - 0.006 * abs(u) * sin(6 * pi * t)
        z += 0.007 * cos(14 * pi * t + sin(24 * u + 5 * t))
        if style == "persia":
            x *= 1.03 - 0.402 * t * t
            h += 0.027 * (1 - cos(u)) * t
        if style == "babylon":
            x *= 1 + 0.192 * t
    world = to(m, x, h, z)
    # The lower curls are displaced forward as they meet the collar, especially when seated.
    for i in [0, 2, 5, 9, 13, 19]:
        neck = m.outer[i]
        base = neck[0, 1] + 0.016
        surface = neck[:7, 2].max() + (0.049 if m.group == "babylon" else 0.028)
        d = (surface - world[:, :, 2]) * soft(
            base + 0.036, base - 0.009, world[:, :, 1]
        )
        world[:, :, 2] += 0.5 * (d + np.sqrt(d * d + 0.000014))
    if curled:
        # Root each sideburn on the cheek. The curled part gains width below the jaw.
        root = soft(0.58, 1.31, abs(u)) * soft(0.40, 0.015, t)
        contact = to(m, 0.067 * sin(u), h, 0.009 + 0.083 * cos(u))
        world = mix(world, contact, root[:, :, None])
    c = V([0.082, 0.042, 0.022]) * (0.765 + 0.213 * phase[:, :, None])
    strip("Body.beard", "Wood", world, c, (0.31, 0.233))
    for s in [-1, 1]:
        line = to(
            m,
            s * V([0.005, 0.018, 0.041, 0.056]),
            V([-0.051, -0.05, -0.06, -0.079]),
            V([0.104, 0.106, 0.092, 0.088]),
        )
        tube("Body.beard", "Wood", line, 0.0067, hair, 7)
    if curled:
        for i in [15, 26, 32]:
            tube("Body.beard", "Wood", world[i] + 0.004 * Z, 0.0031, hair * 0.714, 6)


def cowl(m):
    warm = m.cap == "wrap"
    cap(
        m,
        [
            (0.034, 0.104, 0.117),
            (0.086, 0.099, 0.123),
            (0.125, 0.081, 0.081),
            (0.137, 0.041, 0.044),
            (0.142, 0.003, 0.003),
        ],
        oat if warm else flax,
        "Flax",
        0.013,
    )
    u, t = np.meshgrid(np.linspace(0.968, 2 * pi - 0.968, 91), np.linspace(0, 1, 32))
    x = (0.103 + 0.031 * t + 0.008 * sin(13 * u)) * sin(u)
    y = 0.071 - (0.154 if warm else 0.167) * t + 0.011 * cos(7 * u) * t
    z = (0.132 + 0.062 * t) * cos(u) - 0.021 * t
    p = to(m, x, y, z)
    strip("Kerchief", "Flax", p, oat if warm else flax, (0.731, 0.489))
    tube("RolledHem", "Cord", p[-1], 0.0046, umber, 6)
    for j in range(3):
        arc(
            m,
            "Cord",
            0,
            2 * pi,
            0.043 + j * 0.011,
            0.116,
            0.143,
            umber if warm else indigo,
            "Cord",
            0.006,
        )


def wig(m):
    a, v = np.meshgrid(np.arange(116) * 2 * pi / 116, np.linspace(0, 1, 32))
    theta = 0.026 + v * (1.698 - 0.491 * cos(a))
    ridge = 0.0035 * cos(35 * a + 0.199 * v) + 0.0021 * sin(51 * v + 14 * a)
    p = to(
        m,
        (0.111 + ridge) * sin(theta) * sin(a),
        0.148 * cos(theta),
        (0.137 + ridge) * sin(theta) * cos(a) - 0.003,
    )
    strip("Wig", "Wood", p, ink, (0.73, 0.36), True)
    u, t = np.meshgrid(np.linspace(0.926, 2 * pi - 0.926, 148), np.linspace(0, 1, 27))
    r = 0.109 + 0.026 * t + 0.004 * cos(49 * u) + 0.002 * sin(47 * t - 23 * u)
    p = to(
        m,
        r * sin(u),
        0.052 - t * (0.173 + 0.026 * cos(7 * u) ** 2),
        (r + 0.021) * cos(u) - 0.003 * t,
    )
    strip("Locks", "Wood", p, ink, (0.71, 0.171))
    for i in range(1, 147, 6):
        tube("Locks", "Wood", p[:, i], 0.0029, ink * 0.75)
    hatband(m, "Diadem", 0.043, 0.026, 0.127, 0.149, gold)


def nemes(m):
    a, t = np.meshgrid(np.arange(168) * 2 * pi / 168, np.linspace(0, 1, 25))
    phi = 0.032 + t * 1.283
    x = 0.164 * sin(a) * sin(phi)
    z = 0.148 * cos(a) * sin(phi)
    y = 0.046 + 0.141 * cos(phi) - 0.044 * t**4
    p = to(m, x, y, z)
    dye = np.broadcast_to(lapis, p.shape).copy()
    dye[(np.arange(25) % 4 < 2), :] = gold
    strip("CrownCloth", "Flax", p, dye, (0.801, 0.226), True)
    for s in [-1, 1]:
        u, t = np.meshgrid(np.linspace(0, 1, 26), np.linspace(0, 1, 58))
        x = s * (0.091 + 0.012 * t + u * (0.071 + 0.055 * sin(t * pi)))
        y = 0.086 - 0.387 * t + 0.037 * u * t**4
        z = 0.122 - 0.081 * u + 0.031 * t + 0.014 * sin(8 * u - 4 * t) + 0.106 * t**2
        p = to(m, x, y, z)
        c = np.broadcast_to(lapis, p.shape).copy()
        c[(np.arange(len(p)) % 4 < 2)] = gold
        strip("Lappet", "Flax", p, c, (0.151, 0.395))
        for j in [0, -1]:
            tube("Edge", "Gold", p[:, j], 0.0027, gold)
    u, t = np.meshgrid(np.linspace(1.164, 2 * pi - 1.164, 81), np.linspace(0, 1, 53))
    p = to(
        m,
        0.163 * sin(u) * (1 - 0.061 * t),
        0.067 - 0.221 * t,
        (0.143 + 0.068 * t) * cos(u) - 0.049 * t,
    )
    c = np.broadcast_to(lapis, p.shape).copy()
    c[(np.arange(53) % 4 < 2)] = gold
    strip("BackCloth", "Flax", p, c, (0.554, 0.292))
    hatband(m, "Brow", 0.049, 0.033, 0.16, 0.149, gold)
    q = to(m, 0, 0.124, 0.164)
    orb("Serpent", q, [0.023, 0.034, 0.019], gold, "Gold", 19, m.rot)
    tube(
        "Serpent",
        "Gold",
        V([to(m, 0, 0.047, 0.153), q, to(m, 0, 0.158, 0.167), to(m, 0, 0.158, 0.191)]),
        0.0081,
        gold,
        8,
    )
    orb(
        "FrontStone",
        q + m.rot @ [0, 0, 0.018],
        [0.013, 0.021, 0.009],
        teal,
        "Jewel",
        15,
        m.rot,
    )


def headwear(m):
    if m.beard:
        beard(m)
    k = m.cap
    if k == "linen":
        return linen(m)
    if k in ("kerchief", "wrap"):
        return cowl(m)
    if k == "wig":
        return wig(m)
    if k == "nemes":
        return nemes(m)
    if k in ["band", "circlet", "fillet"]:
        hatband(
            m,
            "Fillet",
            0.048,
            0.038,
            0.107,
            0.129,
            umber if k == "band" else gold,
            "Leather" if k == "band" else "Gold",
        )
        if k == "circlet":
            for j in range(16):
                u = j * pi / 8
                o = to(m, 0.109 * sin(u), 0.049, 0.132 * cos(u))
                orb(
                    "Circlet",
                    o,
                    [0.012, 0.016, 0.012],
                    lapis if j % 2 else madder,
                    "Jewel",
                    10,
                    m.rot,
                )
        if k == "band":
            arc(m, "Cord", 0, 2 * pi, 0.046, 0.109, 0.132, m.trim, "Cord", 0.0057)
        return
    profiles = {
        "bronze": [
            (0.027, 0.109, 0.126),
            (0.094, 0.093, 0.115),
            (0.139, 0.059, 0.068),
            (0.166, 0.008, 0.009),
        ],
        "taper": [
            (0.023, 0.108, 0.136),
            (0.179, 0.092, 0.117),
            (0.192, 0.089, 0.114),
            (0.202, 0.03, 0.03),
            (0.239, 0.011, 0.014),
        ],
        "spike": [
            (0.024, 0.108, 0.128),
            (0.081, 0.096, 0.121),
            (0.207, 0.041, 0.04),
            (0.291, 0.006, 0.006),
        ],
        "terrace": [
            (0.026, 0.112, 0.137),
            (0.162, 0.109, 0.128),
            (0.175, 0.126, 0.144),
            (0.223, 0.128, 0.146),
            (0.228, 0.002, 0.003),
        ],
        "dome": [
            (0.033, 0.119, 0.139),
            (0.094, 0.126, 0.14),
            (0.142, 0.101, 0.117),
            (0.167, 0.073, 0.076),
            (0.17, 0.003, 0.003),
        ],
        "round": [
            (0.031, 0.108, 0.131),
            (0.087, 0.108, 0.129),
            (0.143, 0.073, 0.081),
            (0.16, 0.004, 0.004),
        ],
        "fluted": [
            (0.026, 0.117, 0.138),
            (0.107, 0.125, 0.142),
            (0.171, 0.141, 0.155),
            (0.18, 0.137, 0.151),
            (0.18, 0.003, 0.003),
        ],
        "soft": [
            (0.033, 0.114, 0.129),
            (0.106, 0.108, 0.128),
            (0.156, 0.094, 0.117),
            (0.195, 0.044, 0.068),
            (0.224, 0.007, 0.009),
        ],
        "reed": [
            (0.026, 0.113, 0.134),
            (0.124, 0.108, 0.132),
            (0.153, 0.111, 0.133),
            (0.165, 0.032, 0.046),
            (0.168, 0.003, 0.003),
        ],
    }
    soldier = m.role == "soldier"
    cap(
        m,
        profiles[k],
        copper if soldier else m.base,
        "Gold" if soldier else "Felt",
        0.04 if k in ["fluted", "reed"] else 0,
        24,
    )
    hatband(
        m,
        "Headband",
        0.046,
        0.042,
        0.121,
        0.144,
        m.trim,
        "Gold" if soldier or m.rich else "Wool",
    )
    for h in [0.024, 0.067]:
        arc(m, "Ridge", 0, 2 * pi, h, 0.121, 0.146, gold, "Gold", 0.0047)
    if k in ["fluted", "taper", "terrace", "reed"]:
        for j in range(22):
            a = j * pi / 11
            if k == "fluted" or k == "reed":
                path = to(
                    m,
                    [0.128 * sin(a), 0.151 * sin(a)],
                    [0.069, 0.19],
                    [0.149 * cos(a), 0.166 * cos(a)],
                )
                pole(
                    "Ribs",
                    "Gold",
                    path[0],
                    path[1],
                    0.006,
                    gold if k == "fluted" else copper,
                    8,
                )
            elif k == "terrace":
                y = 0.209 + 0.016 * (j % 2)
                t = np.linspace(a - 0.123, a + 0.123, 6)
                p = to(
                    m, 0.136 * sin(t), V([0.181, y + 0.026])[:, None], 0.151 * cos(t)
                )
                strip("Crenel", "Gold", p, gold if j % 2 else teal)
            else:
                orb(
                    "Stud",
                    to(m, 0.11 * sin(a), 0.112, 0.13 * cos(a)),
                    0.009,
                    gold,
                    "Gold",
                    8,
                )
        if k == "taper":
            hatband(m, "Crown", 0.182, 0.02, 0.11, 0.126, gold)
    if k == "soft":
        u, v = np.meshgrid(np.linspace(-1, 1, 19), np.linspace(0, 1, 19))
        for s in [-1, 1]:
            strip(
                "Flap",
                "Wool",
                to(
                    m, s * (0.116 + 0.036 * v), 0.069 - 0.184 * v, 0.079 * u - 0.063 * v
                ),
                m.base,
            )
