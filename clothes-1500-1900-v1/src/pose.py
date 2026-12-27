"""A shared deformation field keeps the neutral body and clothes together."""

from wardrobe import *
from fit import Cut

ACTIONS = ("stand", "walk", "sit", "write")
FRAMES = 80
FPS = 24


def smooth(x):
    t = np.clip(x, 0, 1)
    return t * t * (3 - 2 * t)


def size(name):
    return 1.23 if name.startswith("child-") else 1.70


def heights(name):
    return (117, 132) if name.startswith("child-") else (168, 185)


class Player(Cut):
    def __init__(self, suit):
        super().__init__(suit)
        x, y, z = self.base.T
        self.tags = np.repeat(
            [
                k.split("-")[0] if not k.startswith("form-") else k
                for k, *_ in self.parts
            ],
            np.diff(self.offsets),
        )
        self.arm = np.isin(
            self.tags,
            [
                "form-upper",
                "form-wrist",
                "form-arm",
                "form-hand",
                "form-thumb",
                "sleeve",
                "rolled",
                "cuff",
                "slashed",
                "puff",
                "mend",
                "stitch",
                "lace-flounce",
            ],
        ) | np.isin(self.names, ["lace-flounce"])
        self.feet = [(self.tags == "sole") & (x * a > 0) for a in [-1, 1]]
        self.thigh = np.isin(
            self.tags,
            [
                "form-leg",
                "form-foot",
                "trouser",
                "crease",
                "breeches",
                "hose",
                "sole",
                "shoe",
                "vamp",
                "gaiter",
                "clasp",
                "knee",
                "half",
                "rolled-rim",
                "panes",
                "piping",
                "lining",
            ],
        )
        self.thigh |= (z < 0.60) & np.isin(self.tags, ["pin", "rolled"])
        self.arm[z < 0.60] = False
        self.arm |= (self.tags == "lining") & (abs(x) > 0.205) & (z < 1.242)
        self.right = x > 0
        self.upper = smooth((z - 0.94) * 1.43)
        self.amask = self.arm & (z < 1.225)
        self.under = (z < 0.954) & ~self.arm
        self.above = ~self.under
        self.drive = np.where(self.thigh, np.sign(x), np.clip(x / 0.107, -1, 1))
        self.lever = np.maximum(0, 0.88 - z) * smooth((0.885 - z) / 0.252)
        self.lift = smooth((0.891 - z) * 1.55)
        self.swing = smooth((1.253 - z) * 2.9) * self.arm
        self.chest = smooth((z - 0.95) * 2.2)
        self.height = size(suit.key)
        self.count = len(z)

    def frame(self, action, i, h=None):
        h = h or self.height
        t = 2 * pi * i / FRAMES
        p = self.base.copy()
        x, y, z = p.T
        body = self.base
        side = np.sign(x)
        # Small breath with a still pose at frame zero.
        y -= 0.0029 * sin(2 * t) * self.chest
        x += 0.0046 * sin(t) * self.upper
        if action == "walk":
            stride = sin(2 * t)
            y += 0.191 * self.lever * stride * self.drive
            up = np.maximum(0, -cos(2 * t) * self.drive)
            z += 0.051 * self.lift * up**2
            z += 0.0087 * stride**2 * smooth((z - 0.117) / 0.752)
            y -= 0.029 * stride * side * self.swing
            x += 0.018 * cos(2 * t) * smooth((z - 0.06) / 0.827)
        elif action in ("sit", "write"):
            # Roll the cross sections around the knee and hip. The outside of
            # the skirt has a shorter arc than the cloth over the lap.
            j = (~self.arm) & (z < 1.29)
            zz = z[j]
            u = ((zz - 0.43) / 0.5).clip(0, 1)
            y[j] -= 0.411 * (1 - u)
            # The second shear works at fixed *posed* depth, so hip and knee
            # sections don't turn inside out. Blend to rigid feet and chest.
            mid = np.clip((y[j] + 0.454) / 0.50, 0, 1)
            ramp = np.clip(np.minimum((zz - 0.073) / 0.357, (1.287 - zz) / 0.357), 0, 1)
            z[j] -= 0.363 * (u + 0.735 * ramp * (mid - u))
            z[~j] -= 0.363
            j = self.amask
            right = side[j] > 0
            drop = self.suit.drop
            # Full forearm swing, angled inward for the pen stroke.
            q = smooth((1.214 - body[j, 2]) / 0.174)
            tilt = np.arctan2(0.302, drop)
            a = (
                tilt
                - (0.055 if action == "write" else (0.114 if drop < 0.237 else 0.004))
            ) * q
            v = y[j] - 0.009
            w = body[j, 2] - 1.112
            y[j] = 0.009 + v * cos(a) + w * sin(a)
            z[j] = 1.112 - 0.363 + w * cos(a) - v * sin(a)
            reach = smooth((1.154 - body[j, 2]) / 0.348)
            if action == "write":
                x[j] += (
                    np.where(
                        right, -0.152 - 0.032 * cos(t) + 0.006 * sin(22 * t), 0.058
                    )
                    * reach**2.9
                )
                y[j] += np.where(right, 0.006 * sin(19 * t) + 0.008 * sin(t), 0) * reach
                z[j] += np.where(right, 0.002 * sin(17 * t), 0.013) * reach
                y -= 0.062 * self.upper
                z -= 0.013 * self.upper
            else:
                x[j] -= side[j] * 0.059 * reach**2.6
        elif action != "stand":
            raise ValueError(action)
        if self.suit.child:
            # Relatively larger head, slightly shorter legs. Use rest heights.
            weight = smooth((body[:, 2] - 1.36) / 0.148)
            x *= 0.938 + 0.219 * weight
            y *= 0.938 + 0.219 * weight
            z += 0.192 * np.maximum(0, body[:, 2] - 1.463)
            p *= h / (1.726 + 0.192 * 0.263)
        else:
            p *= h / 1.726
        return p

    def dressed(self, p):
        # Bake the pose with normals recalculated on each panel.
        obj = Model()
        for i, (name, k, v, f, _) in enumerate(self.parts):
            pts = p[self.offsets[i] : self.offsets[i + 1]]
            vv = v.copy()
            vv[:, :3] = pts
            if not np.allclose(
                p[self.offsets[i] : self.offsets[i + 1]], v[:, :3] * self.height / 1.726
            ):
                a, b, c = pts[f].transpose((1, 0, 2))
                n = unit(np.cross(b - a, c - a))
                grad = np.zeros_like(pts)
                for j in range(3):
                    np.add.at(grad, f[:, j], n)
                good = np.linalg.norm(grad, axis=1) > 1.0e-5
                vv[good, 3:6] = unit(grad[good])
            obj.add(name, k, (vv, f))
        return obj


def player(name, dirt=None, patch=None, wear=None):
    return Player(build(name, dirt, patch, wear))


def make(name, action="stand", frame=0, height=None, dirt=None, patch=None, wear=None):
    a = player(name, dirt, patch, wear)
    return a.dressed(a.frame(action, frame, height or a.height))


if __name__ == "__main__":
    for name in sys.argv[1:] or catalog:
        a = player(name)
        for action in ACTIONS:
            for i in range(0, FRAMES, 5):
                p = a.frame(action, i)
                if a.check(p):
                    print(name, action, i, end=" ")
                    a.check(p, True)
                    break
