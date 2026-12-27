"""Age-conditioned, nonuniform repose of the verified GNM skeleton and surface."""

from dataclasses import dataclass
import numpy as np
from rig import V, curve, ramp


@dataclass(frozen=True)
class Profile:
    age: float = 25
    shape: str = "adult"
    height: float | None = None

    def __post_init__(self):
        if self.shape not in ("adult", "woman", "mother", "man"):
            raise ValueError("Unsupported body profile")
        if not 4 <= self.age <= 100:
            raise ValueError("Age must be 4..100")
        h = (
            self.height
            if self.height is not None
            else float(
                np.interp(
                    self.age,
                    [4, 8, 12, 18, 34, 62, 80, 100],
                    [1.032, 1.281, 1.493, 1.69, 1.707, 1.683, 1.61, 1.55],
                )
            )
        )
        if self.height is None and self.age >= 14 and self.shape in ("woman", "mother"):
            h -= 0.074 * ramp(14, 20, self.age)
        if not 0.85 <= h <= 2.05:
            raise ValueError("Height outside range")
        object.__setattr__(self, "height", h)

    @property
    def young(self):
        return float(np.interp(self.age, [4, 8, 12, 18], [1, 0.59, 0.245, 0]))

    @property
    def old(self):
        return ramp(51, 82, self.age)

    @property
    def female(self):
        return float(self.shape in ("woman", "mother")) * ramp(13, 20, self.age)

    @property
    def head(self):
        return 1 + 0.305 * self.young - 0.023 * self.female + 0.018 * self.old

    def reshape(self, w):
        v = w.v
        b = w.b
        c = self.young
        f = self.female
        o = self.old

        # Bone landmarks are transformed with the same map as the skin.
        # Local translations along the trunk are left to joint rotations.
        def fit(q):
            x, y, z = q.T.copy()
            top = curve(1.354, 1.514, y)
            shoulders = curve(0.986, 1.297, y) * curve(1.54, 1.404, y)
            hip = (
                curve(0.633, 0.833, y)
                * curve(1.097, 0.84, y)
                * curve(0.376, 0.215, abs(x))
            )
            waist = (
                curve(0.865, 1.002, y)
                * curve(1.19, 1.034, y)
                * curve(0.312, 0.196, abs(x))
            )
            skull = self.head
            shoulder_width = 1 - 0.09 * f - 0.038 * o - 0.053 * c
            breadth = 1 - 0.054 * f - 0.037 * c
            amp = breadth + (shoulder_width - breadth) * shoulders
            amp += 0.114 * f * hip - 0.069 * f * waist + 0.046 * c * waist
            amp = amp * (1 - top) + skull * top
            q[:, 0] = x * amp
            q[:, 2] = z * (
                1 - 0.036 * f + 0.061 * c * waist + 0.031 * hip * f + (skull - 1) * top
            )
            landmarks = [0, 0.0784, 0.464, 0.888, 1.201, 1.379, 1.47, 1.708]
            new = [
                0,
                0.0784,
                0.464 - 0.039 * c,
                0.888 - 0.106 * c,
                1.201 - 0.064 * c,
                1.379 - 0.058 * c,
                1.708 - 0.238 * skull,
                1.708,
            ]
            q[:, 1] = np.interp(y, landmarks, new)

        morph = w.asset["morphs"]
        if f or o:
            gate = (
                curve(0.62, 0.81, v[:, 1])
                * curve(1.434, 1.322, v[:, 1])
                * curve(0.282, 0.189, abs(v[:, 0]))
            )
            v += gate[:, None] * (0.34 * f * morph["gender"] + 0.44 * o * morph["age"])
        # The fitting dummy uses one smooth breastplate for the torso.
        x, y, z = v.T
        apron = (
            curve(1.095, 1.185, y)
            * curve(1.381, 1.292, y)
            * curve(0.027, 0.115, z)
            * curve(0.182, 0.104, abs(x))
        )
        z += apron * ((0.125 - 0.944 * x * x + 0.005 * f) - z)
        x *= 1 + 0.104 * c * curve(0.624, 0.85, y) * curve(1.181, 1.0, y) * curve(
            0.27, 0.18, abs(x)
        )
        fit(v)
        fit(b)
        # Keep the neutral geometry and its age mapping continuous at adulthood.
        w.age = self.age
        w.old = o
        w.young = c
        w.profile = self
        w.scale = self.height / 1.708
        w.height = self.height
