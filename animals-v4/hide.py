"""One indexed surface through the shoulder, axilla, elbow, hock and fetlock.
All colours, lock origins and weights are bound once on an upright animal."""

from shapes import *
from motion import pose
from coat import sheep_body, bone


def smooth(x):
    t = np.clip(x, 0, 1)
    return t * t * (3 - 2 * t)


def normals(p, f):
    q = p[f]
    a = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    return unit(
        np.stack(
            [
                np.bincount(f.ravel(), weights=np.repeat(u, 3), minlength=len(p))
                for u in a.T
            ],
            1,
        )
    )


def rings(top, bottom, side):
    """Zip two loops with an equal count or 2:1 reduction."""
    j = np.arange(len(top))
    u = bottom[(j * len(bottom) // len(top))]
    v = np.roll(u, -1)
    k = u != v
    tri = np.vstack([np.c_[top, np.roll(top, -1), v], np.c_[top[k], v[k], u[k]]])
    return tri if side == 1 else tri[:, ::-1]


def barrel(s, wool, dirty):
    if s.name == "sheep":
        rows = sheep_body(s, dirty, wool)
        knots = [-0.591, -0.533, -0.192, 0.143, 0.456, 0.527]
        extra = 0.019 + 0.067 * wool
    else:
        rows = [
            (-0.543, 0.747, 0.009, 0.022, 0.032),
            (-0.519, 0.753, 0.086, 0.144, 0.152),
            (-0.447, 0.763, 0.143, 0.211, 0.219),
            (-0.345, 0.776, 0.163, 0.219, 0.223),
            (-0.206, 0.756, 0.163, 0.228, 0.189),
            (-0.047, 0.738, 0.18, 0.23, 0.236),
            (0.103, 0.741, 0.18, 0.234, 0.248),
            (0.247, 0.754, 0.17, 0.242, 0.236),
            (0.337, 0.769, 0.154, 0.226, 0.224),
            (0.418, 0.751, 0.117, 0.185, 0.173),
            (0.477, 0.762, 0.009, 0.047, 0.058),
        ]
        knots = [-0.543, -0.488, -0.178, 0.132, 0.423, 0.477]
        extra = 0
    x = np.interp(np.arange(45), [0, 4, 16, 28, 40, 44], knots)
    c, w, h, b = PchipInterpolator(V(rows)[:, 0], V(rows)[:, 1:])(x).T
    u = extra * np.minimum(1, np.minimum(x - knots[0], knots[-1] - x) * 17)
    angle, x = np.meshgrid(np.arange(48) * pi / 24, x)
    y = np.cos(angle) * (w + u)[:, None]
    z = c[:, None] - np.sin(angle) * np.where(
        np.sin(angle) > 0, (b + u)[:, None], (h + u)[:, None]
    )
    pts = np.stack([x, y, z], 2)
    # Cut four windows, rounded into the large muscle masses below.
    keep = np.ones((44, 48), bool)
    rims = {}
    for label in ["LH", "LF", "RH", "RF"]:
        ix = 34 if label[1] == "F" else 10
        iy = 5 if label[0] == "L" else 19
        side = 1 if label[0] == "L" else -1
        keep[ix - 6 : ix + 6, np.arange(iy - 6, iy + 6) % 48] = False
        j = np.arange(48)
        xx = np.clip(12 - np.minimum(j, 48 - j), -6, 6)
        yy = np.clip(12 - np.abs(j - 12), -6, 6)
        yy[-6:] = np.arange(-6, 0)
        rims[label] = (ix + xx) * 48 + (iy + side * yy) % 48
    indices = np.arange(pts.size // 3).reshape(45, 48)
    a = indices[:-1][keep]
    b = np.roll(indices[:-1], -1, axis=1)[keep]
    triangles = np.vstack([np.c_[a, b + 48, b], np.c_[a, a + 48, b + 48]])
    for row, sign in [(indices[0], 1), (indices[-1], -1)]:
        tri = np.c_[np.full(46, row[0]), row[1:-1], row[2:]]
        triangles = np.vstack([triangles, tri[:, ::sign]])
    use, inv = np.unique(triangles, return_inverse=True)
    return (
        pts.reshape(-1, 3)[use],
        inv.reshape(-1, 3),
        {k: np.searchsorted(use, v) for k, v in rims.items()},
    )


class Hide:
    def __init__(self, s, seed, lod, dirty, wool):
        self.s = s
        self.wool = wool
        self.sheep = s.name == "sheep"
        self.dirty = dirty
        self.rng = np.random.default_rng(seed)
        self.lod = lod
        self.extent = {}
        self.rest = pose(s, 0, "idle")
        p, f, self.rims = barrel(s, wool, dirty)
        self.base = p
        self.weights = {}
        x, y, z = p.T
        faces = [f]
        count = len(p)
        for key, leg in self.rest["legs"].items():
            side = 1 if key[0] == "L" else -1
            cx = 0.33 if key[1] == "F" else -0.37
            w = (
                np.exp(-(((x - cx) / 0.217) ** 2))
                * smooth((side * y + 0.022) / 0.156)
                * smooth((1.015 - z) / 0.45)
            )
            self.weights[key] = w[:, None]
            loop = self.rims[key]
            for width in [48] * 5 + [24] * 4 + [12] * 20:
                ids = np.arange(count, count + width)
                count += width
                faces.append(rings(loop, ids, side))
                loop = ids
            self.extent[key] = (count - 576, count)
            cap = np.c_[np.full(10, loop[0]), loop[1:-1], loop[2:]]
            faces.append(cap[:, ::side])
        self.f = np.int32(np.vstack(faces))
        p = self.surface(self.rest)
        assert count == len(p)
        edges, freq = np.unique(
            np.sort(
                np.stack([self.f, np.roll(self.f, 1, axis=1)], 2).reshape(-1, 2), 1
            ),
            axis=0,
            return_counts=True,
        )
        assert (freq == 2).all() and len(p) - len(edges) + len(self.f) == 2
        n = normals(p, self.f)
        x, y, z = p.T
        # The transition zone in world space measures ten centimetres.
        boundary = (
            (0.413 + 0.015 * np.sin(5 * x + 1.53))
            if self.sheep
            else (0.505 + 0.021 * np.cos(14 * x))
        )
        self.blend = smooth((z - boundary) * s.height / 0.10 + 0.5)
        if self.sheep:
            self.blend[: len(self.base)] = 1.0
            self.relief = (
                0.0036 * self.rng.normal(size=len(p))
                + 0.0069 * np.sin(34 * x + 2 * np.sin(17 * y) + 17 * z)
            ) * self.blend
        else:
            for start, stop in self.extent.values():
                self.blend[start:stop] = np.repeat(
                    1 - smooth((np.arange(29) - 1) / 10),
                    [48] * 5 + [24] * 4 + [12] * 20,
                )
            self.relief = 0.0013 * np.sin(42 * x + 32 * z) * self.blend
        p = p + self.relief[:, None] * n
        n = normals(p, self.f)
        self.p = p
        self.n = n
        self.colors = self.dye(p)
        self.attach()
        self.mesh = self.pose(self.rest)

    def surface(self, r):
        b = self.base @ r["tilt"].T + r["center"]
        for label, leg in r["legs"].items():
            d = leg[3] - (r["tilt"] @ self.rest["legs"][label][3] + r["center"])
            b += self.weights[label] * (d * [0.36, 0.59, 0.51])
        if getattr(self.s, "pack", False):
            x, y, z = self.base.T
            b[:, 2] -= (
                r["compression"]
                * np.exp(-(((x - 0.015) / 0.198) ** 4))
                * smooth((z - 0.81) / 0.095)
            )
        points = [b]
        for key, leg in r["legs"].items():
            points.extend(self.limb(key, leg, b[self.rims[key]], r))
        return np.vstack(points)

    def limb(self, key, leg, edge, r):
        side = 1 if key[0] == "L" else -1
        fore = key[1] == "F"
        base, blade, root, elbow, knee, ankle, _ = leg
        forearm = knee - elbow
        shin = ankle - knee
        k = 0.81 if self.s.young else 1.0
        if not self.sheep:
            k *= 0.88
        a = np.arange(48) * pi / 24
        hx = np.cos(a)
        hy = -side * np.sin(a)
        # Broad outer thigh, short inner fold and two compressible axillary creases.
        radius = k * (0.054 if fore else 0.074)
        start = 0.44 if fore else 0.41
        ring = (
            elbow
            + start * forearm
            + np.stack([radius * hx, 0.80 * radius * hy, 0 * hx], 1)
        )
        d = elbow[0] - self.rest["legs"][key][3][0] - r["travel"]
        axial = 1 if fore else -1
        flex = smooth(0.51 - 2.5 * axial * d)
        mask = smooth((-axial * hx + 0.35) / 1.20)
        for j, u in enumerate([0.126, 0.253, 0.372, 0.51, 0.658, 0.805, 0.909, 1.0]):
            # A rounded outward turn at the outer rim and a quick return inside.
            outside = (1 + side * hy) / 2
            t = u - (0.19 if fore else 0.258) * np.sin(pi * u) * outside
            arm = edge + (ring - edge) * t[:, None]
            arm[:, 2] = edge[:, 2] + (ring[:, 2] - edge[:, 2]) * (
                u + 0.135 * sin(pi * u) * outside
            )
            # Lift the groin into a concave fold on the inside when the
            # limb reaches out. The lateral thigh stays rounded.
            tuck = smooth(0.48 + axial * d * 2.09)
            groin = mask * (0.34 + 0.66 * tuck)
            reach = sin(pi * u)
            arm[:, 2] += reach * groin * (0.072 if fore else 0.073)
            arm[:, 2] += reach * tuck * smooth(-side * hy + 0.12) * 0.048
            arm[:, 0] += axial * (0.082 if fore else 0.084) * groin * reach
            arm[:, 1] += side * reach * outside * (0.011 if fore else 0.019)
            bump = (0.024 if fore else 0.050) * k * reach
            crease = mask * flex * ([0, 0.004, -0.008, 0.004, -0.006, 0.004, 0, 0][j])
            arm[:, 0] += hx * (bump + crease) + 0.206 * d * reach
            arm[:, 1] += hy * (bump * 0.66 + crease)
            if not self.sheep:
                # A cubic patch continues from the rim of the pelvis into
                # the radius at the shin. Constrain the outgoing slope by
                # the axis of the actual moving forearm, not a rest angle.
                limb_t = unit(forearm)
                e1 = unit(np.cross(limb_t, [0, 1, 0]))
                e2 = unit(np.cross(e1, limb_t))
                span = 0.20 / self.s.height
                radius_end = (0.047 if fore else 0.067) * k
                radius_start = (0.092 if fore else 0.13) * k
                radial = hx[:, None] * e1 + 0.84 * hy[:, None] * e2
                end = elbow + start * forearm + radius_end * radial
                lookback = span * (0.47 + 0.22 * outside[:, None])
                last = (
                    end
                    - (limb_t - radial * ((radius_start - radius_end) / span))
                    * lookback
                )
                turn = edge + (end - edge) * (0.22 - 0.09 * outside[:, None])
                turn[:, 1] += hy * (0.045 if fore else 0.06)
                turn[:, 0] += (0.029 if fore else 0.041) * hx
                turn[:, 2] -= 0.024 * outside
                t = 1 - u
                arm = (
                    t**3 * edge
                    + 3 * t * t * u * turn
                    + 3 * t * u * u * last
                    + u**3 * end
                )
                arm[:, 2] += 0.026 * reach * groin
            yield arm[:: 1 if j < 5 else 2]
        # Rounded cap at the carpus, point of the hock, parallel flexor tendons.
        rows = V(
            [
                (0.60, 0.042),
                (0.747, 0.0295),
                (0.855, 0.029),
                (0.928, 0.039),
                (0.99, 0.049),
                (1.052, 0.043),
                (1.103, 0.034),
                (1.155, 0.029),
                (1.237, 0.025),
                (1.34, 0.023),
                (1.46, 0.022),
                (1.59, 0.021),
                (1.718, 0.020),
                (1.823, 0.021),
                (1.906, 0.031),
                (1.966, 0.037),
                (2.0, 0.035),
                (2.045, 0.025),
                (2.10, 0.024),
                (2.17, 0.023),
                (2.207, 0.018),
            ]
        )
        # Evaluate every distal cross-section at once.
        u, rad = rows.T
        t = smooth((u - 0.79) / 0.4)[:, None]
        lower = r["rolls"][key] @ V([0, 0, -0.244])
        axis = unit((1 - t) * forearm + t * shin)
        w = smooth((u - 1.85) / 0.31)[:, None]
        axis = unit(axis * (1 - w) + unit(lower) * w)
        along = unit(np.cross(axis, [0, 1, 0]))
        t = smooth((u - start) / 0.38)[:, None]
        along = unit((1 - t) * V([1, 0, 0]) + t * along)
        target = (
            elbow
            + np.minimum(1, u)[:, None] * forearm
            + np.clip(u - 1, 0, 1)[:, None] * shin
            + np.maximum(u - 2, 0)[:, None] * lower
        )
        size = rad * k
        if not fore:
            size *= (
                1
                + 0.102 * np.exp(-(((u - 0.95) / 0.27) ** 2))
                + 0.259 * np.maximum(0, 1 - u) * 2
            )
        if not self.sheep:
            # Matching taper at the shared loop.
            size[:4] = k * (
                V([0.040, 0.032, 0.029, 0.033])
                if fore
                else V([0.055, 0.042, 0.036, 0.04])
            )
            along = unit(np.cross(axis, [0, 1, 0]))
        size = size[:, None] * (
            1
            + 0.114
            * np.cos(5 * a[None, ::2])
            * (smooth((u - 1.1) * 5) * smooth((1.97 - u) * 5))[:, None]
        )
        spur = (0.0095 if fore else -0.022) * np.exp(-(((u - 0.971) / 0.092) ** 2))
        distal = (
            target[:, None, :]
            + (size * hx[::2] + spur[:, None])[:, :, None] * along[:, None, :]
        )
        distal[:, :, 1] += 0.826 * size * hy[::2]
        # Paired tendons on the caudal side of the cannon bone.
        ridge = np.exp(-(((np.abs(a[::2] - pi) - 0.52) / 0.345) ** 2))
        line = smooth((u - 1.027) / 0.186) * smooth((1.977 - u) / 0.163)
        distal -= (
            along[:, None, :] * (0.009 * line[:, None] * ridge[None, :])[:, :, None]
        )
        yield distal[0]
        yield distal[1:, ::2].reshape(-1, 3)

    def dye(self, p):
        x, y, z = p.T
        d = self.dirty
        b = self.blend[:, None]
        dirt = (0.85 + 0.14 * np.cos(z * 29 + 18 * x)) * smooth((0.76 - z) * 3)
        if self.sheep:
            wool = (
                bone
                * (
                    0.917
                    - 0.24 * d
                    - 0.43 * d * dirt
                    + 0.071 * np.sin(12 * x - 3 * z + np.sin(y * 13))
                    + self.relief * 9.4
                )[:, None]
            )
            leg = (
                V([0.45, 0.322, 0.212])
                * (0.64 + 0.86 * z + 0.12 * np.cos(21 * z + x))[:, None]
            )
            for a, end in self.extent.values():
                leg[end - 240 : end].reshape(20, 12, 3)[5:14, 5:8] *= np.array(
                    [1.16, 0.63, 1.21]
                )[None, :, None]
        else:
            stripe = np.exp(-((y / 0.022) ** 4)) * smooth((z - 0.82) * 14)
            cross = np.exp(-(((x - 0.299 - 0.69 * y * y) / 0.022) ** 2)) * smooth(
                (z - 0.65) * 5
            )
            pale = smooth((0.718 - z) * 6) * smooth((0.341 - np.abs(x)) * 7)
            wool = (
                V([0.208, 0.154, 0.12])
                + (V([0.708, 0.632, 0.49]) - [0.208, 0.154, 0.12]) * pale[:, None]
            )
            wool *= ((1 - d * 0.32 * dirt) * (1 - 0.846 * np.maximum(stripe, cross)))[
                :, None
            ]
            leg = (
                V([0.157, 0.114, 0.089])
                * (0.31 + 1.089 * z + 0.19 * np.cos(37 * z + 3 * x))[:, None]
            )
        return (b * wool + (1 - b) * leg) * self.rng.uniform(0.84, 1.096, (len(x), 1))

    def attach(self):
        self.locks = Locks(
            self.p,
            self.n,
            self.colors,
            self.f,
            self.rng,
            self.lod,
            self.blend,
            self.sheep,
            self.wool,
        )

    def transport(self, r):
        # Creases can turn a triangle's normal through pi in one frame.
        # Move bind normals on smooth bone frames instead. The root itself
        # remains barycentric on the actual surface, also along the joint.
        n = self.n @ r["tilt"].T
        rows = np.repeat(np.arange(29), [48] * 5 + [24] * 4 + [12] * 20)
        for key, (a, b) in self.extent.items():

            def axes(state):
                p = state["legs"][key]

                def pitch(dir):
                    return np.arctan2(-dir[0], -dir[2])

                return [
                    pitch(vec)
                    for vec in (
                        state["tilt"] @ [0, 0, -1],
                        p[4] - p[3],
                        p[5] - p[4],
                        state["rolls"][key] @ [0, 0, -1],
                    )
                ]

            d = V(axes(r)) - V(axes(self.rest))
            angle = np.interp(
                rows, [0, 1, 7, 10, 14, 22, 27, 28], d[[0, 0, 1, 1, 2, 2, 3, 3]]
            )
            x, y, z = self.n[a:b].T
            n[a:b] = np.stack(
                [
                    x * np.cos(angle) + z * np.sin(angle),
                    y,
                    z * np.cos(angle) - x * np.sin(angle),
                ],
                1,
            )
        return n

    def pose(self, r):
        p = self.surface(r)
        n = self.transport(r)
        p += self.relief[:, None] * n
        locks = self.locks.move(p, n)
        a = np.c_[
            p,
            n,
            self.colors,
            np.where(self.blend > 0.55, -2 if self.sheep else -1, -1),
            self.p,
        ]
        return join([(a, self.f), locks])


class Locks:
    """Area-weighted samples of a fixed triangular skin. Anchor and pigment
    stay in rest space. The tangent frame moves with the underlying triangle."""

    def __init__(self, p, n, c, f, rng, lod, blend, sheep, wool, neck=False):
        self.sheep = sheep
        self.rng = rng
        self.pieces = []
        self.roots = []
        tri = p[f]
        area = np.linalg.norm(
            np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1
        )
        b = blend[f].mean(1)
        counts = (
            [(1120, True), (1120, False)]
            if neck
            else [(3970, True), (6550, False)] if sheep else [(9400, False)]
        )
        for count, wide in counts:
            count = int(count * (lod / 0.39) ** 2)
            measure = area * (b if wide else (0.32 + 2.12 * (1 - b)) if sheep else 1)
            if sheep and not neck and wide:
                belly = smooth((0.67 - tri[:, :, 2].mean(1)) / 0.20)
                measure *= 1 + 1.1 * belly
            ids = f[rng.choice(len(f), count, p=measure / measure.sum())]
            w = rng.dirichlet([1, 1, 1], count)
            self.roots.append((ids, w))

            def interp(a):
                return (a[ids] * w[:, :, None]).sum(1)

            root = interp(p)
            color = interp(c)
            t = interp(blend[:, None])
            # Uniform ±30% about the local mean. Fine fibres follow the leg.
            var = rng.uniform(0.70, 1.30, (count, 1))
            length = var * (
                0.014
                + t * ((0.012 + 0.012 * wool) if wide else (0.006 if sheep else 0.008))
            )
            width = length * (
                rng.uniform(0.273, 0.455, (count, 1))
                if wide
                else rng.uniform(0.055, 0.107, (count, 1))
            )
            flow = np.hstack(
                [
                    -0.117 - 0.298 * t,
                    0.064 * np.sin(24 * root[:, 1:2]),
                    -0.949 + 0.251 * t,
                ]
            )
            if neck:
                flow[:] = [-0.858, 0, -0.458]
            jitter = rng.uniform(-1, 1, (count, 3))
            v = unit(interp(n))
            flow = flow + jitter * (0.465 if wide else 0.123)
            flow = unit(flow - v * (flow * v).sum(1, keepdims=True))
            wing = unit(np.cross(v, flow))
            # Store components in the local tangent frame, including a rounded crown.
            if wide:
                coords = [
                    (-0.74, 0.00, -0.049),
                    (0.74, 0.00, -0.049),
                    (-1.0, 0.37, 0.324),
                    (1.0, 0.37, 0.324),
                    (-0.64, 0.718, 0.262),
                    (0.67, 0.712, 0.216),
                    (0, 0.848, 0.129),
                ]
                faces = [[0, 1, 2], [2, 1, 3], [2, 3, 4], [4, 3, 5], [4, 5, 6]]
                tint = [0.882, 0.896, 0.987, 1.021, 1.039, 1.038, 1.076]
            else:
                coords = [(-1, 0, -0.035), (1, 0, -0.035), (0.12, 0.977, 0.20)]
                faces = [[0, 1, 2]]
                tint = [0.881, 0.867, 1.113]
            co = V(coords)
            rel = np.stack([width * co[:, 0], length * co[:, 1], length * co[:, 2]], -1)
            if wide:
                rel[:, 2:, 0] += rng.uniform(-0.31, 0.31, (count, 5)) * width
                rel[:, :, 2] *= rng.uniform(0.52, 1.03, (count, 1))
                rel[:, 2:, 1] += rng.uniform(-0.06, 0.06, (count, 5)) * length
            if sheep and not wide:
                color += 0.036
            pigment = color * rng.uniform(0.932, 1.064, (count, 1))
            col = pigment[:, None, :] * V(tint)[None, :, None]
            idx = np.arange(count)[:, None, None] * len(co)
            triangles = (V(faces)[None] + idx).reshape(-1, 3)
            normal = unit(v + 0.123 * jitter)
            local = np.stack([wing, flow, v], 1)
            d = rel @ local
            points = root[:, None, :] + d
            sn = unit(
                normal[:, None, :]
                + co[None, :, 0:1] * wing[:, None, :] * 0.166
                - (co[None, :, 1:2] - 0.31) * flow[:, None, :] * 0.33
            )
            bind = np.c_[
                points.reshape(-1, 3),
                sn.reshape(-1, 3),
                col.reshape(-1, 3),
                np.full(count * len(co), -5 if wide else -3),
                points.reshape(-1, 3),
            ]
            self.pieces.append(
                (np.float32(bind), triangles, rel, (flow, v), jitter, co)
            )

    def move(self, p, n):
        parts = []
        for (ids, w), (v, f, rel, d, jitter, co) in zip(self.roots, self.pieces):
            root = (p[ids] * w[:, :, None]).sum(1)
            up = unit((n[ids] * w[:, :, None]).sum(1))
            # Preserve tangent direction as the limb swings.
            tangent, rest = d
            bisector = unit(rest + up)
            direction = tangent - 2 * bisector * (tangent * bisector).sum(
                1, keepdims=True
            )
            wing = unit(np.cross(up, direction))
            flow = unit(np.cross(wing, up))
            a = v.copy()
            positions = root[:, None, :] + rel @ np.stack([wing, flow, up], 1)
            a[:, :3] = positions.reshape(-1, 3)
            sn = unit(up + 0.123 * jitter)
            a[:, 3:6] = unit(
                sn[:, None, :]
                + co[None, :, 0:1] * wing[:, None, :] * 0.166
                - (co[None, :, 1:2] - 0.31) * flow[:, None, :] * 0.33
            ).reshape(-1, 3)
            parts.append((a, f))
        return join(parts)


def fleece_neck(g, p, n, c, wool):
    flat = lambda a: a.reshape(-1, 3)
    locks = Locks(
        flat(p),
        flat(n),
        flat(c),
        grid(*p.shape[:2]),
        g.rng,
        g.lod,
        np.ones(p.size // 3),
        True,
        wool,
        True,
    )
    g.parts.extend((v, f) for v, f, *_ in locks.pieces)
