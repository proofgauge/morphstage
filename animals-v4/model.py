"""Reusable attached skin pieces. Stride, posture and support are evaluated in motion."""

from motion import *
from coat import *
from equid import *
from feline import *
import grazers
from hide import Hide


class Animal:
    def __init__(
        self,
        kind="sheep",
        age=3,
        weight=55,
        wool=0.7,
        dirty=0.4,
        seed=5,
        lod=1,
        female=False,
        load="none",
        ram=False,
    ):
        lod = min(
            lod, 0.33 if load != "none" else 0.375 if ram or kind == "lion" else 0.39
        )
        self.seed = seed
        self.lod = lod
        self.female = female
        self.load = load
        if kind == "sheep":
            self.s = sheep(age, weight)
            self.s.ram = ram
            self.color = V([0.572, 0.489, 0.36])
            self.base = (sheepskin, neck_skin, sheep_face, hoof)
        elif kind == "donkey":
            self.s = donkey(age, weight)
            self.s.pack = load == "pack"
            self.color = dun * 1.11
            self.base = (donkey_body, donkey_neck, donkey_face, hoof)
            if load != "none":
                self.s.duty = (0.655, 0.649)
                g = Skin(seed + 201, lod)
                equipment(g, load)
                self.tack = g.finish()
                self.fixed = g.fixed
        elif kind == "lion":
            self.s = lion(age, weight, female)
            self.color = tan * 0.948
            self.base = (torso, neck if female else ruff, cat_face, paw)
            g = Skin(seed + 212, lod)
            mandible(g)
            self.jaw = g.finish()
            g = Skin(seed, lod)
            canines(g)
            self.teeth = g.finish()
        else:
            if kind not in grazers.defaults:
                raise ValueError(kind)
            self.s = grazers.grazer(kind, weight)
            self.color = grazers.palette[kind]
            self.base = (grazers.body, grazers.collar, grazers.brow, grazers.pad)
        self.pieces = []
        for i, creator in enumerate(self.base):
            if i == 0 and kind in ("sheep", "donkey"):
                self.hide = Hide(
                    self.s, seed, lod, dirty, wool * (0.61 if self.s.young else 1)
                )
                self.pieces.append(self.hide.mesh)
                continue
            g = Skin(seed + 31 * i, lod)
            if i < 3:
                creator(g, self.s, dirty, wool * (0.61 if self.s.young else 1))
            else:
                creator(g, self.s)
            if i == 2 and self.s.ram:
                horns(g)
            v, f = g.finish()
            if i == 3:
                if self.s.young:
                    v[:, :2] *= 1.215
                v[:, 2] = np.maximum(
                    v[:, 2], np.maximum(0, (v[:, 0] - self.s.tip) * 0.5)
                )
            if i == 2 and self.s.young:
                v[:, :3] *= 1.15
            self.pieces.append((v, f))
        if kind == "lion":
            for v, f in (self.pieces[2], self.jaw, self.teeth):
                v[:, 1] *= 1.1 + 0.16 * np.clip((v[:, 0] - 0.17) * 10, 0, 1)
                v[:, 2] *= 1.045
        self.ears = {}
        for side in [-1, 1]:
            g = Skin(seed + side + 179, lod)
            if kind == "lion":
                rounded_ear(g, side)
            else:
                ear(g, kind, side)
            self.ears[side] = g.finish()
            if kind in grazers.defaults:
                v = self.ears[side][0]
                v[:, 1] -= 0.051 * side
                v[:, :3] *= dict(
                    goat=[0.78, 1.08, 0.65],
                    camel=[0.7, 0.65, 0.57],
                    horse=[0.78, 1.41, 0.63],
                    cow=[0.96, 1.251, 0.81],
                )[kind]

        self.fur = {}
        if not hasattr(self, "hide"):
            rest = pose(self.s, 0, "idle")
            for key, leg in rest["legs"].items():
                self.fur[key] = {}
                limb(
                    self.s,
                    rest,
                    key[1] == "F",
                    1 if key[0] == "L" else -1,
                    leg,
                    lod,
                    self.color,
                    self.fur[key],
                )

    def tail_points(self, r, t):
        v = np.linspace(0, 1, self.s.vertebrae[-1] + 1)
        pts = np.stack(
            [
                -0.526 - 0.174 * v + 0.035 * v**2,
                0.071 * v * np.sin(4 * t + v * 3),
                0.838 - 0.375 * v,
            ],
            1,
        )
        if self.s.name == "donkey":
            pts = np.stack(
                [
                    -0.477 - 0.184 * v**0.42 + 0.031 * v**4,
                    0.153 * v * np.sin(3.142 * t - 4.22 * v),
                    0.903 - 0.667 * v + 0.053 * v * np.cos(3 * t),
                ],
                1,
            )
            pts[:, 2] += 0.282 * v * r["fold"]
            pts[:, 1] += 0.19 * v * r["fold"]
        if self.s.name == "lion":
            v2 = v * v
            pts = np.stack(
                [
                    -0.608 - 0.462 * v + 0.092 * np.sin(5 * v) * v,
                    v * (0.179 * np.sin(t * 3.36 - v * 4.2) + 0.201 * r["fold"]),
                    0.865
                    - 0.773 * v
                    + 0.283 * v**6
                    + 0.061 * np.sin(t * 3.514 - v * 4) * v2,
                ],
                1,
            )
            pts[:, 2] += (
                (0.163 + 0.544 * max(0, -r["tilt"][0, 2]) / 0.383) * v * r["fold"]
            )
        if self.s.name in grazers.defaults:
            k = self.s.name
            length = dict(horse=0.698, goat=-0.131, cow=0.673, camel=0.667)[k]
            x = dict(horse=-0.492, goat=-0.523, cow=-0.596, camel=-0.483)[k]
            pts = np.stack(
                [
                    x - 0.135 * v**0.49 - 0.033 * np.sin(3 * v),
                    0.113 * np.sin(t * 2 - 4 * v) * v,
                    0.886 - length * v,
                ],
                1,
            )
        return pts @ r["tilt"].T + r["center"]

    def tail(self, r, t):
        pts = self.tail_points(r, t)
        v = np.linspace(0, 1, len(pts))
        g = Skin(self.seed, self.lod)
        if self.s.name == "lion":
            g.path(pts, 0.047 - 0.031 * v, tan * 0.836, 17)
            end = frame(pts[-1] - pts[-3])
            g.oval(pts[-1], [0.039, 0.039, 0.091], charcoal, end, k=24)
            for j in range(max(10, int(48 * self.lod))):
                a = pts[-1] + end @ [0.032 * cos(8 * j), 0.032 * sin(8 * j), 0]
                g.path(
                    [pts[-3], a, a + end[:, 2] * g.r(0.044, 0.102)],
                    [0.016, 0.009, 0.001],
                    charcoal * g.r(0.469, 1.49),
                    6,
                )
            return g.finish()
        if self.s.name == "donkey":
            donkey_tail(g, pts)
            return g.finish()
        if self.s.name in grazers.defaults:
            grazers.brush(g, pts, self.s.name)
            return g.finish()
        g.path(pts, (0.066 - 0.049 * v) * (1 - v**8) + 0.001, bone * 0.655, 13)
        if self.s.name == "sheep":
            for j in (2, 6, 11, 15):
                g.oval(
                    pts[j],
                    [0.087 - 0.003 * j, 0.071 - 0.0026 * j, 0.139 - 0.004 * j],
                    bone * 0.702,
                    ry(0.29),
                    16,
                )
        return g.finish()

    def skin(self, r, t):
        s = self.s
        one = hasattr(self, "hide")
        out = [
            (
                self.hide.pose(r)
                if one
                else transform(self.pieces[0], r["center"], r["tilt"])
            )
        ]
        if s.name == "lion":
            # Scapular bulge deforms a local shoulder mask, never the spine.
            body = out[0][0]
            x, y, z = self.pieces[0][0][:, :3].T
            for label, side in [("LF", 1), ("RF", -1)]:
                blade = r["legs"][label][1]
                q = (blade - r["center"]) @ r["tilt"]
                mask = np.exp(
                    -(((x - q[0] + 0.34 * (z - 0.9)) / 0.11) ** 2)
                    - ((y - side * 0.133) / 0.121) ** 2
                    - ((z - 0.85) / 0.235) ** 2
                )
                body[:, 2] += mask * (0.051 + q[2] - 0.9)
                body[:, 1] += mask * side * 0.017
        d = r["poll"] - r["neck"]
        axis = rz(r["yaw"]) @ ry(-np.arctan2(d[2], np.hypot(*d[:2])))
        out.append(transform(self.pieces[1], r["neck"], axis))
        head = r["head"]
        out.append(transform(self.pieces[2], r["poll"], head))
        for side in [-1, 1]:
            a = side * (
                0.247
                + 0.144 * sin(t * 3.1 + side * 1.361)
                + 0.126 * max(0, cos(4.6 * t + side + 0.37 * self.seed)) ** 6
            )
            rot = head @ rx(a)
            attach = [-0.023, 0.047 * side, 0.022]
            if self.s.name == "donkey":
                attach = [-0.029, 0.033 * side, 0.052]
                rot = (
                    rz(r["yaw"])
                    @ ry(
                        -0.217
                        + 0.143 * side
                        + 0.109 * sin(3.8 * t + side)
                        + r["graze"] * 0.714
                    )
                    @ rx(0.77 * a + 0.936 * side)
                )
            elif self.s.name in grazers.defaults:
                attach = [-0.029, 0.053 * side, 0.033]
                rot = (
                    rz(r["yaw"])
                    @ ry(-0.422)
                    @ rx(
                        (1.022 if s.name in ("horse", "camel") else -0.31) * side
                        + 0.41 * a
                    )
                )
            elif self.s.name == "lion":
                attach = [0.062, 0.108 * side, 0.109]
                rot = rz(r["yaw"]) @ rz(a * 0.647) @ rx(-0.44 * a)
            out.append(transform(self.ears[side], r["poll"] + head @ attach, rot))
        out.append(self.tail(r, t))
        for key, leg in r["legs"].items():
            fo = key[1] == "F"
            side = 1 if key[0] == "L" else -1
            if not one:
                out.append(
                    limb(s, r, fo, side, leg, self.lod, self.color, self.fur[key])
                )
            roll = r["rolls"][key]
            boot, faces = self.pieces[3]
            relative = boot.copy()
            relative[:, 0] -= np.float32(s.tip)
            out.append(transform((relative, faces), r["tips"][key], roll))
        if self.s.name == "lion":
            pivot = V([0.088, 0, -0.109])
            jaw = ry(0.864 * r["roar"] - 0.146)
            out.append(
                transform(
                    self.teeth, r["poll"] + head @ [0, 0, 0.066 * (1 - r["roar"])], head
                )
            )
            out.append(
                transform(
                    self.jaw, r["poll"] + head @ (pivot - jaw @ pivot), head @ jaw
                )
            )
        if self.load != "none":
            tack = transform(self.tack, r["center"], r["tilt"])
            if self.load == "pack":
                pivot = V([0, 0, 0.895])
                tack[0][: self.fixed, 2] -= r["compression"]
                a = self.tack[0]
                rot = r["tilt"] @ rx(r["cargo_roll"])
                fixed = self.fixed
                tack[0][fixed:, :3] = (
                    (a[fixed:, :3] - pivot) @ rot.T + pivot + r["cargo"]
                )
                # The ties, seam and bag move together. The lower parts of
                # the suspended parcels travel farther than the upper edge.
                x, y, z = a[fixed:, :3].T
                drop = np.clip((0.974 - z) / 0.355, 0, 1)
                tack[0][fixed:, 2] -= 0.038 * drop**1.4 * (1 - 0.31 * np.cos(28 * x))
                tack[0][fixed:, 0] += drop * (0.014 + 1.1 * r["pulse"])
                tack[0][fixed:, 1] += np.sign(y) * drop * (0.018 - 0.4 * r["pulse"])
                tack[0][fixed:, 3:6] = a[fixed:, 3:6] @ rot.T
            out.append(tack)
            if self.load == "rider":
                g = Skin(self.seed, self.lod)
                reins(g, r)
                out.append(g.finish())
                p, f = person(t, self.lod, True)
                p[:, :3] /= s.height
                out.append(
                    transform(
                        (p, f),
                        r["center"] + r["tilt"] @ SEAT,
                        r["tilt"] @ ry(0.037 * sin(r["phase"] * 2)),
                    )
                )
        self.chunks = [(len(v), len(f)) for v, f in out]
        v, f = join(out)
        # Compress soft tissue against the ground; rigid feet retain their flat soles.
        if r["fold"] > 0:
            for part in (0, 1, 5) if one else (0, 1, 5, 6, 8, 10, 12):
                start = sum(len(a[0]) for a in out[:part])
                z = v[start : start + len(out[part][0]), 2]
                soft = z < 0.075
                z[soft] = 0.075 * np.exp((z[soft] - 0.075) / 0.075)
        return v, f

    def evaluate(self, t, gait="walk", speed=1.1, seconds=4, offset=0):
        r = pose(self.s, t, gait, speed, seconds, offset)
        v, f = self.skin(r, t)
        v[:, :3] *= self.s.height
        return v, f, r
