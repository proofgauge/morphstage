"""Continuous pad-bending helper from the companion hand package. MIT, see LICENSE."""

from math import pi
import numpy as np


def hinge(local, s, theta, radius):
    # Circular arc through a finite hinge zone. No discontinuous vertex cuts.
    x, y, z = local.T
    k = np.clip((y - s + radius) * (0.5 / radius), 0, 1)
    a = theta * k
    arc = k * 2 * radius * np.sinc(a / (2 * pi))
    tail = np.maximum(y - s - radius, 0)
    b = np.minimum(y, s - radius)
    return np.stack(
        [
            x,
            b + arc * np.cos(a / 2) + tail * np.cos(a) - z * np.sin(a),
            arc * np.sin(a / 2) + tail * np.sin(a) + z * np.cos(a),
        ],
        1,
    )
