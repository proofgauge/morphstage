"""Z up, +X towards the bill, +Y left. SI except unit coordinates in the mesh builder."""

from dataclasses import dataclass
from math import atan2, cos, pi, radians, sin, sqrt

import numpy as np


@dataclass(frozen=True)
class Species:
    ja: str
    span: float
    mass: float
    area: float
    body: float
    feather: tuple
    throat: tuple
    flight: tuple
    bill: tuple

    @property
    def hz(self):
        return 6.7 if self.ja == "白い鳩" else 0.88 * sqrt(self.mass) / self.area


BIRDS = {
    "dove": Species(
        "白い鳩",
        0.647,
        0.456,
        0.064,
        1,
        (0.87, 0.824, 0.715),
        (0.95, 0.906, 0.821),
        (0.831, 0.788, 0.714),
        (0.40, 0.126, 0.081),
    ),
    "swallow": Species(
        "つばめ",
        0.332,
        0.019,
        0.0102,
        0.76,
        (0.024, 0.052, 0.082),
        (0.81, 0.658, 0.455),
        (0.025, 0.040, 0.068),
        (0.025, 0.013, 0.011),
    ),
    "sparrow": Species(
        "すずめ",
        0.228,
        0.029,
        0.0108,
        1.08,
        (0.31, 0.13, 0.042),
        (0.566, 0.422, 0.271),
        (0.146, 0.068, 0.029),
        (0.19, 0.116, 0.054),
    ),
    "eagle": Species(
        "わし",
        1.75,
        1.84,
        0.363,
        0.76,
        (0.149, 0.071, 0.031),
        (0.283, 0.168, 0.075),
        (0.066, 0.033, 0.016),
        (0.611, 0.359, 0.06),
    ),
    "crow": Species(
        "からす",
        0.956,
        0.493,
        0.127,
        0.93,
        (0.018, 0.022, 0.037),
        (0.027, 0.041, 0.046),
        (0.017, 0.016, 0.023),
        (0.019, 0.023, 0.028),
    ),
    "stork": Species(
        "こうのとり",
        1.94,
        3.2,
        0.470,
        0.85,
        (0.851, 0.81, 0.712),
        (0.935, 0.897, 0.8),
        (0.019, 0.027, 0.045),
        (0.632, 0.086, 0.023),
    ),
}


def rot(axis, angle):
    c, s = cos(angle), sin(angle)
    a = np.eye(3)
    i, j = (axis + 1) % 3, (axis + 2) % 3
    a[i, i] = a[j, j] = c
    a[i, j] = -s
    a[j, i] = s
    return a


def smooth(x):
    x = min(1, max(x, 0))
    return x * x * (3 - 2 * x)


def flight(kind="dove", t=0.0, action="hover", *, phase=0.0, rate=1.0):
    bird = BIRDS[kind]
    unit = bird.span * 0.5
    beat = 2 * pi * (t * bird.hz * rate + phase)
    amplitude = 1.0
    fold = feet = bank = yaw = 0.0
    pos = np.array([0.0, 0.0, 2.065])
    pitch = 9
    if action == "hover":
        # Facing a headwind above a standing viewer.
        pitch = 16 + 2 * sin(t * 3.1)
        pos += [0.022 * sin(2.1 * t), 0.019 * sin(3.4 * t), 0.027 * sin(t * 2.6)]
        bank = 0.061 * sin(2.24 * t)
        feet = 0.094 + 0.06 * sin(3.3 * t)
    elif action == "loop":
        pitch = 16
        feet = 0.094
        pos[:] = 0
    elif action in ("spiral", "thermal"):
        large = action == "thermal"
        radius, speed = (24, 10.4) if large else (3.35, 4.68)
        theta = t * speed / radius
        pos = np.array(
            [
                radius * sin(theta),
                -radius * cos(theta),
                38.0 + 0.46 * t if large else 6.2 - 0.808 * t,
            ]
        )
        yaw = theta
        bank = -atan2(speed**2, radius * 9.81)
        pitch = 2 if large else -6
        amplitude = 0.0 if large else 0.58 + 0.41 * sin(t * 2.42) ** 4
    elif action in ("land", "launch", "perch"):
        u = t if action == "land" else 4 - t if action == "launch" else 4.0
        landing = smooth((u - 0.24) / 2.33)
        start = 1 - landing
        fold = smooth((u - 2.53) / 0.47)
        feet = smooth((u - 1.76) / 0.68)
        amplitude = (1 - 0.26 * start) * (1 - fold)
        pitch = 12 + smooth((u - 1.35) / 1.0) * 15 - 17 * fold
        pos = np.array(
            [
                start * (-2.4 if action == "land" else 2.4),
                0.0,
                0.34 * unit + start * (1.32 if action == "land" else 1.86),
            ]
        )
        if action == "launch":
            pos[2] += unit * 0.10 * (1 - fold)
    elif action == "cruise":
        pos[:] = 0
        amplitude = 0.85
        pitch = 4.0
    elif action == "spread":
        pos[:] = 0
        amplitude = 0
        pitch = 0.0
    else:
        raise ValueError(action)
    if kind in ("sparrow", "swallow"):
        amplitude *= 0.86 - 0.68 * smooth((sin(4.1 * t + phase * 11) - 0.33) * 2.0)
    if kind in ("stork", "eagle"):
        amplitude *= 0.65
    # Opposite wing loading, scaling an 8.5 mm published model by span.
    pos[2] -= (1 - feet**3) * amplitude * 0.0085 * bird.span / 0.647 * cos(beat - 0.45)
    pitch -= 1.9 * amplitude * cos(beat - 0.42)
    r = rot(2, yaw) @ rot(0, bank) @ rot(1, -radians(pitch))
    return {
        "root": pos,
        "r": r,
        "fold": fold,
        "feet": feet,
        "pitch": pitch,
        "beat": beat,
        "amp": amplitude,
        "unit": unit,
    }


def wing(state, side, kind):
    f, a, ph = state["fold"], state["amp"], state["beat"]

    # Separate proximal and distal planes, with a lag of 0.10 T.
    def axis(angle, sweep):
        c, s = cos(radians(angle)), sin(radians(angle))
        u = radians(sweep)
        return np.array([sin(u), side * c * cos(u), s * cos(u)])

    def blend(value, rest):
        return value * (1 - f) + rest * f

    high = 7 + a * (16.96 + 41.29 * cos(ph))
    tip = 4 + a * (-10.65 + 74.59 * cos(ph - 0.2 * pi))
    recovery = a * (0.5 - 0.5 * sin(ph))
    sweep = -3.0 - recovery * 19
    width = 0.122 * BIRDS[kind].body
    p = np.array([0.085, width * side, 0.032])
    e = p + 0.137 * axis(blend(high, 1), blend(-21 + sweep, -77))
    w = e + 0.169 * axis(blend(high, 1), blend(23 + sweep, 78))
    m = w + 0.119 * axis(blend(tip, 0), blend(4 + sweep, -73))
    return np.array([p, e, w, m]), tip, recovery
