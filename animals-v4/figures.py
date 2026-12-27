"""Small figure for scale and interaction. All lengths here are in metres."""

from shapes import *


def rod(g, a, b, r, c):
    a, b = V(a), V(b)
    d = b - a
    g.oval(0.5 * (a + b), [r, r, np.linalg.norm(d) * 0.5 + r * 0.59], c, frame(d), k=15)


def drape(g, profile, base, folds=9):
    m = np.linspace(0, 2 * pi, 49)
    p = []
    for x, z, r, d in profile:
        w = 1 + (0.056 * np.cos(m * folds + z * 2.76) + 0.027 * np.sin(15 * m)) * max(
            0.2, 1.1 - z
        )
        p.append(
            np.stack(
                [x + r * w * np.cos(m), d * w * np.sin(m), z + np.sin(3 * m) * 0.006], 1
            )
        )
    p = V(p)
    g.patch(
        p,
        np.broadcast_to(
            V(base)
            * (0.897 + 0.039 * np.cos(m * folds) + 0.032 * np.sin(m * 28))[
                None, :, None
            ],
            p.shape,
        ),
    )


def person(t, lod, riding=False, speed=0.91):
    g = Skin(72, lod)
    fabric = V([0.236, 0.121, 0.056])
    trim = V([0.368, 0.293, 0.187])
    skin = V([0.252, 0.133, 0.068])
    shoes = V([0.092, 0.051, 0.027])
    shift = 0 if riding else 0.93 + 0.017 * sin(2 * pi * t * speed / 0.653)
    # Seat or moving pelvis as local origin.
    drape(
        g,
        [
            (0, -0.128, 0.121, 0.192),
            (0, 0, 0.132, 0.183),
            (0, 0.138, 0.106, 0.157),
            (0.021, 0.356, 0.136, 0.211),
            (0.016, 0.514, 0.096, 0.177),
            (0.022, 0.546, 0.069, 0.099),
        ],
        fabric,
    )
    drape(g, [(0, 0.091, 0.139, 0.178), (0, 0.152, 0.129, 0.173)], shoes)
    drape(
        g,
        [
            (-0.105, -0.016, 0.094, 0.172),
            (-0.081, 0.321, 0.116, 0.226),
            (-0.018, 0.499, 0.144, 0.226),
            (0.011, 0.575, 0.093, 0.128),
        ],
        trim,
    )
    g.oval([0.018, 0, 0.593], [0.068, 0.069, 0.129], skin)
    g.oval([0.039, 0, 0.692], [0.095, 0.084, 0.115], skin)
    g.oval([0.123, 0, 0.672], [0.03, 0.024, 0.033], skin)
    g.oval([0.044, 0, 0.614], [0.079, 0.083, 0.076], shoes)
    drape(
        g,
        [
            (-0.067, 0.523, 0.09, 0.116),
            (-0.04, 0.707, 0.138, 0.124),
            (0.02, 0.76, 0.121, 0.117),
            (0.026, 0.813, 0.103, 0.092),
            (0.02, 0.844, 0.012, 0.011),
        ],
        trim * 1.12,
    )
    g.oval([0.019, 0, 0.749], [0.128, 0.129, 0.031], shoes)
    if not riding:
        drape(
            g,
            [
                (0, -0.615, 0.271, 0.242),
                (0, -0.584, 0.26, 0.235),
                (0, -0.526, 0.268, 0.236),
                (-0.013, -0.206, 0.176, 0.201),
                (0, 0, 0.139, 0.181),
            ],
            fabric * 0.847,
        )
    for side in (1, -1):
        if riding:
            knee = V([0.223, 0.342 * side, -0.237])
            foot = V([0.142, 0.354 * side, -0.64])
        else:
            cycle = (t * speed / 1.306 + (0.5 if side < 0 else 0)) % 1
            u = max(0, (cycle - 0.616) / 0.384)
            delta = 1.306 * (0.308 - cycle + u - sin(2 * pi * u) / (2 * pi))
            foot = V([delta, 0.094 * side, -shift + 0.054 + 0.125 * sin(pi * u) ** 2])
            knee = foot * 0.537 + [0.087 + 0.113 * sin(pi * u), 0.057 * side, 0]
        hip = V([0, 0.126 * side, 0])
        rod(g, hip, knee, 0.097, fabric)
        rod(g, knee, foot, 0.057, trim * 0.697)
        g.oval(foot + [0.061, 0, 0], [0.142, 0.052, 0.054], shoes)
        shoulder = V([0.013, 0.184 * side, 0.455])
        hand = V(
            [
                0.337 if riding else (0.33 if side < 0 else -0.235 * delta),
                0.123 * side if riding else 0.268 * side,
                0.203 if riding else (0.153 if side < 0 else -0.058),
            ]
        )
        elbow = 0.5 * (shoulder + hand) + [-0.093, 0.04 * side, -0.101]
        rod(g, shoulder, elbow, 0.084, fabric)
        rod(g, elbow, hand, 0.057, trim)
        g.oval(hand, [0.061, 0.044, 0.052], skin)
        if not riding and side < 0:
            rod(g, [0.453, -0.273, -shift + 0.018], [0.23, -0.265, 0.928], 0.017, shoes)
    return transform(g.finish(), [t * speed if not riding else 0, 0, shift])
