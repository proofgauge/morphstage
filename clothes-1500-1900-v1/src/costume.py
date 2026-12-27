"""Layered dress on a neutral, removable fitting form. Metres. Front at -Y."""

from builders import *
from scipy.interpolate import PchipInterpolator
import sys

roles = [
    "faculty",
    "friar",
    "pressman",
    "trader",
    "matron",
    "field",
    "crown",
    "clerk",
    "guard",
]
years = [1520, 1600]
K = V([0.028, 0.032, 0.042])
ivory = V([0.842, 0.836, 0.798])
flour = V([0.677, 0.611, 0.493])
wine = V([0.257, 0.017, 0.028])
vermilion = V([0.536, 0.058, 0.022])
ink = V([0.026, 0.053, 0.099])
indigo = V([0.041, 0.121, 0.191])
jade = V([0.021, 0.136, 0.097])
bark = V([0.109, 0.048, 0.026])
mustard = V([0.52, 0.239, 0.026])
caramel = V([0.191, 0.074, 0.029])
copper = V([0.33, 0.141, 0.054])
steel = V([0.106, 0.116, 0.129])
gilt = V([0.921, 0.555, 0.115])
hide = V([0.077, 0.035, 0.021])
wood = V([0.314, 0.21, 0.138])


def sample(profile, z):
    return PchipInterpolator(V(profile)[:, 0], V(profile)[:, 1:])(z)


class Suit(Model):
    def __init__(self, key, year):
        super().__init__(years.index(year) * 13 + roles.index(key) + 202)
        self.late = year == 1600
        self.role = key
        self.rich = key in ("trader", "matron", "clerk", "crown")
        self.f = key == "matron"
        self.order = "leather"
        self.variant = ""
        self.drop = (
            0.258
            if self.f and self.late
            else (
                0.185
                if key in ("crown", "clerk", "trader", "guard", "matron")
                else 0.137
            )
        )
        self.dirt = self.wear = 0.0
        self.patch = 0

    def armline(self, z):
        # Elbow just outside the ribcage. The wrist turns towards the lap.
        x = np.interp(
            z,
            [0.80, 0.887, 1.109, 1.236, 1.369, 1.446],
            [0.273, 0.279, 0.276, 0.26, 0.211, 0.172],
        )
        y = np.interp(
            z, [0.80, 0.887, 1.109, 1.375], [-self.drop - 0.032, -self.drop, 0.009, 0.0]
        )
        return x, y

    def cord(self, name, path, r, c, k=FLAT, n=7):
        p = V(path)
        e = unit(np.gradient(p, axis=0))
        axis = np.eye(3)[np.argmin(abs(e).max(0))]
        a = unit(np.cross(e, axis))
        b = np.cross(e, a)
        t, s = np.meshgrid(
            lin(0, 2 * pi, n),
            np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))],
        )
        self.grid(
            name,
            k,
            p[:, None]
            + r * (a[:, None] * cos(t)[..., None] + b[:, None] * sin(t)[..., None]),
            t * r,
            s,
            c,
        )

    def cut(
        self,
        name,
        pr,
        c,
        k=FLAX,
        fold=0.0,
        pleats=14,
        opening=0,
        trim=None,
        band=None,
        offset=(0, 0, 0),
        arm=0,
        ornament=False,
        drape=0.0,
        n=64,
        warp=0.0,
        seam=False,
    ):
        # Interpolate radii along the length. Use one material chart per panel.
        lo, hi = pr[0][0], pr[-1][0]
        q = lin(lo, hi, max(len(pr) * 2, 8, round((hi - lo) * 36)))
        z = np.unique(np.r_[q, V(pr)[:, 0]])
        if arm and lo < 1.2 and hi > 1.04:
            z = np.unique(np.r_[z, lin(max(lo, 1.04), min(hi, 1.2), 37)])
        a, b = np.meshgrid(lin(0, 1, n), z)
        t = (b - lo) / (hi - lo)
        o = opening if np.isscalar(opening) else opening[0] * (1 - t) + opening[1] * t
        u = o + a * (2 * pi - 2 * o)
        r = sample(pr, b)
        x, y = r[..., 0], r[..., 1]
        ph = pleats * u + warp * sin(6 * b + 2 * u) + 0.27 * sin(3 * u - 2 * b)
        fold_h = (
            fold
            * (0.71 + 0.29 * cos(t * pi))
            * (sin(ph) + 0.211 * cos(2 * ph) + 0.136 * sin(7 * u + 3 * b))
        )
        fold_h += fold * 0.112 * sin(7 * u + 25 * b)
        fold_h = np.maximum(fold_h, -0.71 * np.minimum(x, y))
        if arm:
            # Slack gathers on the inside of the elbow, not along the whole arm.
            inward = cos(u + 0.38 * arm)
            pinch = np.exp(-(((b - 1.114 + 0.018 * sin(u) * arm) / 0.058) ** 2))
            wave = sin(
                129 * b
                + 2.68 * inward
                + 1.48 * sin(46 * b)
                + 1.22 * sin(3 * u - 0.9 * arm + 18 * b)
            )
            fold_h = fold_h * 0.28 + pinch * wave * (0.004 + 0.0038 * inward)
            if name.startswith("form"):
                fold_h = 0.0
            if name == "puff":
                fold_h = fold * sin(ph)
        px = (x + fold_h) * sin(u)
        py = -(y + fold_h) * cos(u)
        if r.shape[-1] > 2:
            py += r[..., 2]
        vertical = b - drape * (1 - t) ** 2 * (0.185 * sin(5 * u) + 0.82 * cos(u))
        if arm:
            elbow, forward = self.armline(b)
            px += arm * elbow
            py += forward
            if name == "sleeve":
                vertical = (
                    vertical + (0.017 * cos(u) - 0.009 * arm * sin(u)) * (1 - t) ** 2
                )
        p = xyz(px, py, vertical) + offset
        if name == "breeches":
            p[..., 0] = np.sign(offset[0]) * np.maximum(
                0.009, np.sign(offset[0]) * p[..., 0]
            )
        # Woven lozenges are locked to the material, independent of lighting.
        color = np.broadcast_to(c, p.shape).copy()
        color *= np.clip(
            1 + 0.092 * sin(4 * u + b * 3) + 0.049 * cos(8 * u + 2 * b), 0.7, 1.2
        )[..., None]
        if ornament:
            d = abs(cos(11 * u) + 0.818 * cos(47 * b + 1.68 * sin(2 * u)))
            color += np.where((d > 1.33)[..., None], V(c) * 0.76, 0.0)
        if k in (FLAX, TAR):
            edge = np.exp(-(((b - lo) / 0.024) ** 2))
            if name in (
                "sleeve",
                "gown",
                "habit",
                "skirt",
                "trouser",
                "breeches",
                "kirtle",
                "jacket",
                "coat",
                "smock",
                "shorts",
                "bib",
                "cuff",
                "dress",
            ):
                # Grime pools at the knee and hem, thread loss along raw edges.
                grime = (
                    0.55 * edge
                    + 0.49 * np.exp(-(((b - 0.54) / 0.16) ** 2))
                    + 0.23 * np.exp(-(((b - 1.1) / 0.11) ** 2))
                )
                dirt = self.dirt * np.clip(
                    (0.21 + grime)
                    * (0.82 + 0.33 * cos(7 * u + 39 * b) + 0.29 * sin(13 * u - 34 * b)),
                    0,
                    1,
                )
                color *= 1 - 0.79 * dirt[..., None]
                w = (
                    self.wear
                    * edge
                    * np.maximum(
                        0, 0.5 + 0.33 * sin(149 * u) + 0.3 * cos(61 * u + 45 * b)
                    )
                )
                color += w[..., None] * V([0.176, 0.123, 0.096])
                p[..., 2] += 0.005 * w
            if name == "sleeve" and self.patch and (arm < 0 or self.patch > 1):
                rows = np.flatnonzero((z >= max(1.061, lo + 0.004)) & (z <= 1.176))
                if len(rows) > 2:
                    q = p[rows, n // 2 - 5 : n // 2 + 6].copy()
                    x0, y0 = self.armline(q[..., 2])
                    q += 0.0039 * unit(q - xyz(arm * x0, y0, q[..., 2]))
                    u0, v0 = np.meshgrid(lin(0, 0.106, 10), lin(0, 0.108, len(q) - 1))
                    self.grid(
                        "mend", FLAX, q, u0, v0, c * 0.46 + V([0.084, 0.052, 0.021])
                    )
                    for path in [q[0], q[-1], q[:, 0], q[:, -1]]:
                        for j in range(0, len(path) - 1, 2):
                            self.bar(
                                "stitch",
                                path[j],
                                path[j + 1],
                                0.0018,
                                flour * 0.76,
                                FLAX,
                                5,
                            )
        self.grid(name, k, p, u * np.mean(x), b, color)
        if trim:
            tc, tr, tk = trim
            self.cord(name + "-hem", p[0], tr, tc, tk)
            if np.any(o):
                for i in [0, -1]:
                    self.cord(name + "-front", p[:, i], tr * 1.21, tc, tk)
        if seam:
            self.cord(name + "-piping", p[-1], 0.0038, flour, FLAX)
        if band:
            tc, tr, tk = band
            self.cord(name + "-braid", p[np.argmin(abs(z - lo - 0.028))], tr, tc, tk)
        return p

    def head(self):
        # No hair, eyes or portrait. All visible wood can be hidden by node prefix.
        self.cut(
            "form-core",
            [
                (0.819, 0.106, 0.076),
                (0.878, 0.138, 0.091),
                (1.08, 0.127, 0.089),
                (1.25, 0.153, 0.111),
                (1.363, 0.173, 0.089),
                (1.419, 0.128, 0.071),
                (1.446, 0.061, 0.055),
            ],
            wood,
            WOOD,
            n=32,
        )
        self.cut(
            "form-neck",
            [(1.36, 0.056, 0.059), (1.45, 0.049, 0.051), (1.549, 0.041, 0.041)],
            wood,
            WOOD,
            n=30,
        )
        self.cut(
            "form-head",
            [
                (1.483, 0.019, 0.025, -0.033),
                (1.502, 0.052, 0.05, -0.026),
                (1.537, 0.069, 0.069, -0.015),
                (1.608, 0.083, 0.093, 0),
                (1.671, 0.078, 0.086, 0.004),
                (1.708, 0.049, 0.057, 0.006),
                (1.726, 0.002, 0.002, 0.008),
            ],
            wood,
            WOOD,
            n=46,
        )
        for a in [-1, 1]:
            self.cut(
                "form-leg",
                [
                    (0.048, 0.034, 0.032),
                    (0.159, 0.03, 0.031),
                    (0.339, 0.045, 0.049),
                    (0.494, 0.043, 0.045),
                    (0.701, 0.071, 0.076),
                    (0.839, 0.074, 0.083),
                    (0.886, 0.049, 0.047),
                ],
                wood,
                WOOD,
                offset=0.104 * a * X,
                n=24,
            )
            self.ball(
                "form-foot",
                [a * 0.104, -0.037, 0.048],
                [0.036, 0.095, 0.018],
                wood,
                16,
                WOOD,
            )
            self.cut(
                "form-upper",
                [
                    (0.886, 0.023, 0.025),
                    (0.967, 0.035, 0.036),
                    (1.081, 0.037, 0.039),
                    (1.134, 0.036, 0.04),
                    (1.291, 0.051, 0.051),
                    (1.367, 0.047, 0.05),
                    (1.412, 0.031, 0.033),
                ],
                wood,
                WOOD,
                arm=a,
                n=22,
            )
            self.ball(
                "form-ear",
                [a * 0.081, -0.009, 1.571],
                [0.012, 0.012, 0.029],
                wood,
                14,
                WOOD,
            )
            self.ball(
                "form-hand",
                [a * 0.273, -self.drop - 0.03, 0.810],
                [0.028, 0.039, 0.082],
                wood,
                18,
                WOOD,
            )
            self.cut(
                "form-wrist",
                [
                    (0.783, 0.003, 0.003),
                    (0.804, 0.026, 0.034),
                    (0.842, 0.029, 0.035),
                    (0.882, 0.029, 0.034),
                    (0.918, 0.033, 0.04),
                    (0.946, 0.036, 0.042),
                ],
                wood,
                WOOD,
                arm=a,
                n=26,
            )
            self.ball(
                "form-thumb",
                [a * 0.254, -self.drop - 0.060, 0.827],
                [0.015, 0.017, 0.036],
                wood,
                14,
                WOOD,
            )

    def shoe(self, a, c):
        late = self.late
        x = a * 0.104
        o = x * X
        w = 0.058 if late else 0.069
        self.cut(
            "sole",
            [
                (0.0, w - 0.009, 0.131, -0.041),
                (0.006, w, 0.142, -0.042),
                (0.019, w, 0.144, -0.042),
                (0.024, w - 0.004, 0.141, -0.042),
            ],
            K,
            TAR,
            offset=o,
            n=36,
        )
        self.cut(
            "shoe",
            [
                (0.018, w - 0.004, 0.142, -0.042),
                (0.045, w, 0.143, -0.042),
                (0.066, w - 0.002, 0.132, -0.04),
                (0.084, 0.054, 0.091, -0.019),
                (0.096, 0.048, 0.059, 0),
                (0.117, 0.047, 0.051, 0),
            ],
            c,
            TAR,
            offset=o,
            trim=(c, 0.003, TAR),
            n=40,
        )
        self.brick("vamp", [x, -0.085, 0.089], [0.093, 0.026, 0.013], c * 1.46, TAR)
        if self.rich:
            self.loop(
                "clasp",
                [x, -0.069, 0.101],
                X * 0.024,
                Y * 0.015,
                0.003,
                gilt,
                GOLD,
                18,
                6,
            )

    def hose(self, c, pants=None, short=False, slash=False):
        for a in [-1, 1]:
            self.shoe(a, hide if not self.rich else K)
            o = X * 0.104 * a
            self.cut(
                "hose",
                [
                    (0.094, 0.044, 0.046),
                    (0.158, 0.036, 0.039),
                    (0.327, 0.058, 0.064),
                    (0.475, 0.053, 0.058),
                    (0.531, 0.059, 0.061),
                    (0.719, 0.086, 0.09),
                    (0.862, 0.093, 0.108),
                    (0.931, 0.088, 0.114),
                ],
                c,
                FLAX,
                fold=0.0016,
                offset=o,
                n=40,
            )
            if pants is not None:
                if short:
                    pr = [
                        (0.663, 0.095, 0.098),
                        (0.686, 0.119, 0.148),
                        (0.754, 0.132, 0.178),
                        (0.831, 0.126, 0.17),
                        (0.941, 0.081, 0.115),
                    ]
                else:
                    pr = [
                        (0.49, 0.062, 0.059),
                        (0.522, 0.068, 0.071),
                        (0.589, 0.093, 0.098),
                        (0.743, 0.108, 0.133),
                        (0.913, 0.096, 0.128),
                    ]
                p = self.cut(
                    "breeches",
                    pr,
                    pants,
                    FLAX,
                    0.007,
                    10,
                    offset=o,
                    trim=(hide, 0.006, TAR),
                    warp=0.718,
                )
                if slash:
                    for i in range(2, 64, 6):
                        q = p[:, i : i + 4].copy()
                        q += unit(q - (q[..., 2:] * Z + o)) * 0.0062
                        u, v = np.meshgrid(
                            lin(0, 0.028, q.shape[1] - 1), lin(0, 0.29, len(q) - 1)
                        )
                        self.grid("panes", FLAX, q, u, v, self.panec)
                        self.cord(
                            "piping",
                            q[:, 0],
                            0.0028,
                            (copper if self.role == "trader" else gilt)
                            if self.rich
                            else flour,
                            FLAT,
                        )
        self.cut(
            "seat",
            [
                (0.751, 0.191, 0.119),
                (0.812, 0.196, 0.126),
                (0.875, 0.19, 0.128),
                (0.956, 0.163, 0.127),
            ],
            pants if pants is not None else c,
            FLAX,
        )

    def waist(self, z=0.984, c=hide, w=0.056, rx=0.179, ry=0.134, pouch=False):
        self.cut(
            "girdle", [(z - w / 2, rx, ry), (z + w / 2, rx - 0.004, ry - 0.001)], c, TAR
        )
        self.loop(
            "buckle",
            [0, -ry - 0.008, z],
            X * 0.034,
            Z * w * 0.483,
            0.006,
            gilt,
            BRONZE,
            26,
        )
        self.bar(
            "tongue", [0, -ry - 0.009, z], [0.033, -ry - 0.009, z], 0.004, gilt, GOLD
        )
        if pouch:
            self.ball(
                "purse",
                [-rx * 0.769, -0.155, z - 0.111],
                [0.081, 0.048, 0.092],
                caramel,
                22,
                TAR,
            )
            self.brick(
                "flap",
                [-rx * 0.769, -0.203, z - 0.094],
                [0.117, 0.018, 0.053],
                hide,
                TAR,
                -0.14,
            )
            self.ball(
                "stud", [-rx * 0.767, -0.219, z - 0.104], [0.009] * 3, gilt, 10, GOLD
            )
            for j in [-1, 1]:
                self.bar(
                    "ties",
                    [-rx * 0.766 + j * 0.029, -0.132, z],
                    [-rx * 0.76 + j * 0.028, -0.138, z - 0.109],
                    0.008,
                    hide,
                    TAR,
                )

    def sleeve(self, c, style="plain", puff=None, cuff=None):
        for arm in [-1, 1]:
            broad = style in ["bell", "habit"]
            if style != "rolled":
                self.cut(
                    "cuff-inner",
                    [
                        (0.911, 0.0339, 0.0412),
                        (0.918, 0.0342, 0.0412),
                        (0.943, 0.037, 0.0434),
                        (0.946, 0.052, 0.057),
                        (0.961, 0.052, 0.058),
                    ],
                    c if cuff is None else cuff,
                    FLAX,
                    arm=arm,
                    n=44,
                )
            r = 0.084 if broad else 0.055
            pr = [
                (0.878, r, r),
                (0.976, r * 0.93, r * 1.16),
                (1.073, 0.075 if broad else 0.064, 0.084 if broad else 0.071),
                (1.148, 0.081 if broad else 0.072, 0.088 if broad else 0.079),
                (1.289, 0.089, 0.098),
                (1.379, 0.096, 0.109),
                (1.418, 0.086, 0.088),
                (1.456, 0.019, 0.023),
            ]
            if style == "rolled":
                pr = [
                    (0.855, 0.034, 0.039),
                    (0.991, 0.043, 0.047),
                    (1.072, 0.044, 0.046),
                    (1.167, 0.043, 0.045),
                ]
                self.cut("form-arm", pr, wood, WOOD, arm=arm)
                pr = [
                    (1.078, 0.066, 0.074),
                    (1.114, 0.086, 0.083),
                    (1.187, 0.091, 0.088),
                    (1.303, 0.082, 0.087),
                    (1.383, 0.09, 0.101),
                    (1.446, 0.021, 0.019),
                ]
            p = self.cut(
                "sleeve",
                pr,
                c,
                FLAX,
                0.0068 if broad else 0.0049,
                11,
                arm=arm,
                warp=1.46,
                n=44,
                trim=(c * 0.78, 0.0049, FLAX),
            )
            if style == "rolled":
                self.cut(
                    "rolled",
                    [
                        (1.052, 0.08, 0.079),
                        (1.077, 0.089, 0.086),
                        (1.091, 0.081, 0.08),
                        (1.113, 0.091, 0.091),
                        (1.148, 0.081, 0.089),
                    ],
                    c * 1.16,
                    FLAX,
                    0.0045,
                    12,
                    arm=arm,
                    warp=1.39,
                )
            if puff is not None:
                pr = [
                    (1.152, 0.082, 0.089),
                    (1.214, 0.114, 0.119),
                    (1.311, 0.125, 0.138),
                    (1.383, 0.105, 0.111),
                    (1.455, 0.049, 0.064),
                    (1.471, 0.008, 0.01),
                ]
                g = self.cut(
                    "puff",
                    pr,
                    puff,
                    FLAX,
                    0.008,
                    12,
                    arm=arm,
                    warp=0.716,
                    trim=(c, 0.009, FLAX),
                    n=72,
                )
                for i in range(0, 72, 6):
                    v = g[:, i : i + 4].copy()
                    v += unit(v - g[:, :72].mean(1)[:, None]) * 0.006
                    a, b = np.meshgrid(lin(0, 0.028, 3), lin(0, 0.33, len(v) - 1))
                    self.grid("slashed", FLAX, v, a, b, c)
                    self.cord(
                        "sleeve-trim",
                        v[:, 0],
                        0.0023,
                        (copper if self.role == "trader" else gilt) if self.rich else c,
                        FLAT,
                    )
            if cuff is not None:
                self.cut(
                    "cuff",
                    [
                        (0.85, 0.072, 0.079),
                        (0.905, 0.071, 0.082),
                        (0.938, 0.067, 0.079),
                    ],
                    cuff,
                    FLAX,
                    0.0039,
                    13,
                    arm=arm,
                    trim=(cuff, 0.004, FLAX),
                    seam=True,
                )

    def doublet(self, c, flat=False, motif=False):
        t = self.late
        pr = [
            (0.897, 0.189, 0.153, -0.011),
            (0.96, 0.169, 0.142, -0.011 if t else -0.001),
            (1.039, 0.159, 0.116, 0),
            (1.209, 0.182, 0.135, 0.004),
            (1.321, 0.214, 0.141, 0),
            (1.396, 0.231, 0.118, 0.002),
            (1.437, 0.168, 0.101, 0.004),
            (1.465, 0.078, 0.079, 0),
        ]
        p = self.cut("doublet", pr, c, FLAX, 0.003, 16, ornament=motif, n=96)
        if not flat:
            self.cord("binding", p[:, 0], 0.006, c * 0.61, FLAX)
            for j in range(1, 14):
                z = 0.931 + j * 0.038
                rz = sample(pr, z)
                self.ball(
                    "buttons",
                    [0.007, rz[2] - rz[1] - 0.01, z],
                    [0.0081, 0.0066, 0.0081],
                    gilt if self.rich else hide,
                    9,
                    GOLD if self.rich else FLAT,
                )

    def ruff(self, r=0.169, turns=31):
        u, v = np.meshgrid(lin(0, 2 * pi, turns * 12), lin(0, 1, 9))
        rad = 0.101 + (r - 0.101) * v
        p = xyz(
            rad * sin(u),
            -1.028 * rad * cos(u),
            1.474 + 0.032 * v - 0.022 * cos(u) + (0.015 + 0.021 * v) * sin(u * turns),
        )
        self.grid("ruff", FLAX, p, u * 0.16, v * 0.1, ivory)
        self.cord("selvage", p[-1], 0.0027, marble, FLAT, 5)
        self.cord("insert", p[-2], 0.0017, flour, FLAT, 5)
        self.grid(
            "fan", FLAX, p - xyz(0, 0, 0.01 + 0.008 * v), u * 0.13, v * 0.091, flour
        )
        self.cut("band", [(1.422, 0.087, 0.08), (1.488, 0.096, 0.113)], flour)

    def collar(self, w=0.131):
        self.cut(
            "collar",
            [(1.373, w * 1.17, w + 0.021), (1.438, w, 0.13), (1.471, 0.082, 0.077)],
            ivory,
            FLAX,
            0.002,
            10,
            opening=(0.114, 0.023),
            trim=(flour, 0.0037, FLAX),
            drape=0.018,
        )

    def cap(self, c, r=0.16, h=0.06, jewel=False):
        z = 1.633
        self.cut(
            "cap",
            [
                (z, 0.109, 0.124),
                (z + 0.029, 0.11, 0.124),
                (z + 0.041, max(0.106, r * 0.854), max(0.119, r * 0.74)),
                (z + 0.042 + h * 0.33, r, max(0.118, r * 0.91)),
                (z + h + 0.026, r * 0.76, r * 0.723),
                (z + h + 0.04, 0.003, 0.004),
            ],
            c,
            FLAX,
            0.0041,
            10,
            warp=0.88,
            drape=0.016 if not self.late else 0,
            offset=[0, 0, 0.008],
            trim=(c * 0.74, 0.007, TAR),
        )
        self.loop(
            "hat-band",
            [0, 0.006, z + 0.028],
            X * 0.11,
            Y * 0.122,
            0.007,
            c * 1.72,
            FLAX,
        )
        if jewel:
            self.ball(
                "hat-pin",
                [-0.077, -0.086, 1.666],
                [0.022, 0.018, 0.021],
                gilt,
                14,
                GOLD,
            )

    def brim(self, c, r, h, straw=False):
        self.cut(
            "crown",
            [
                (1.653, 0.107, 0.124),
                (1.677, 0.112, 0.126),
                (1.679 + h * 0.78, 0.09, 0.105),
                (1.683 + h, 0.077, 0.089),
                (1.685 + h, 0.001, 0.003),
            ],
            c,
            FLAX,
            0.002,
            9,
        )
        a, b = np.meshgrid(lin(0, 2 * pi, 96), lin(0.101, r, 14))
        self.grid(
            "brim",
            FLAX,
            xyz(
                b * sin(a),
                -b * 1.1 * cos(a),
                1.659 - (b - 0.1) * (0.173 + 0.22 * cos(a) + 0.109 * sin(3 * a)),
            ),
            a * 0.16,
            b,
            c,
        )
        self.loop("band", [0, 0.0, 1.682], X * 0.111, Y * 0.124, 0.011, hide, TAR)
        if straw:
            for j in range(1, 12, 2):
                rr = 0.102 + (r - 0.102) * j / 12
                angle = u[0]
                self.cord(
                    "plait",
                    xyz(
                        rr * sin(angle),
                        -rr * 1.1 * cos(angle),
                        1.659
                        - (rr - 0.1)
                        * (0.173 + 0.22 * cos(angle) + 0.109 * sin(3 * angle)),
                    ),
                    0.002,
                    c * 0.712,
                )

    def livery(self, c):
        t = lin(-1, 1, 80)
        q = xyz(0.192 * t, -0.169 + 0.066 * t * t, 1.192 + 0.215 * abs(t) ** 1.79)
        self.cord("chain", q, 0.008, gilt, GOLD)
        for v in q[::4]:
            self.ball("livery", v, [0.013, 0.009, 0.013], gold, 10, GOLD)
        self.loop("medal", [0, -0.173, 1.161], X * 0.034, Z * 0.041, 0.009, gilt, GOLD)
        self.ball("medal", [0, -0.178, 1.161], [0.032, 0.008, 0.038], c, 20, BRONZE)

    def cloak(
        self, c, border, end=0.21, wide=0.325, opening=(0.56, 0.29), ermine=False
    ):
        broad = self.role in ("clerk", "crown") and (self.late or self.role == "crown")
        width = 0.295 if broad else 0.245
        depth = 0.236 if broad else 0.193
        pr = [
            (end, wide, wide * 0.881, 0.006),
            (0.759, width, depth, 0.016),
            (0.869, width * 0.955, depth * 0.95, 0.013),
            (1.09, 0.206, 0.161, 0.008),
            (1.339, 0.239, 0.156, 0.007),
            (1.434, 0.217, 0.132, 0.011),
            (1.464, 0.092, 0.098, 0.009),
        ]
        p = self.cut(
            "gown",
            pr,
            c,
            FLAX,
            0.0169,
            16,
            opening,
            trim=(border, 0.012, FLAX),
            band=(border, 0.007, FLAX),
            warp=0.668,
            drape=0.034,
            n=100,
        )
        if not self.late or ermine:
            q = self.cut(
                "revers",
                [
                    (1.048, 0.195, 0.199),
                    (1.276, 0.231, 0.202),
                    (1.391, 0.278, 0.203),
                    (1.437, 0.246, 0.177),
                    (1.472, 0.167, 0.154),
                    (1.489, 0.113, 0.123),
                ],
                border,
                FLAX,
                0.007,
                16,
                opening=(0.838, 0.526),
                trim=(border * 0.72, 0.009, FLAX),
                n=74,
            )
            if ermine:
                for row in q[2:-1:4]:
                    for x in row[3:-1:6]:
                        v = unit(x * V([1, 1, 0]))
                        self.ball("spots", x + v * 0.001, [0.006, 0.006, 0.014], K, 8)
        if self.late and self.role == "faculty":
            self.cut(
                "stole",
                [
                    (0.86, 0.224, 0.181),
                    (1.271, 0.243, 0.179),
                    (1.383, 0.266, 0.174),
                    (1.429, 0.199, 0.132),
                    (1.45, 0.111, 0.093),
                ],
                K * 1.64,
                FLAX,
                0.005,
                8,
                opening=(0.759, 0.482),
                trim=(K * 0.5, 0.011, FLAX),
            )

    def scholar(self):
        t = self.late
        self.hose(K * 2)
        self.doublet(K * 2)
        self.sleeve(K, "bell", cuff=ivory)
        self.cloak(
            K * 1.17,
            hide if not t else K * 0.82,
            0.162 if not t else 0.092,
            0.342 if t else 0.307,
            (0.327, 0.199),
        )
        if t:
            self.ruff(0.152, 35)
            self.cut(
                "bonnet-band",
                [(1.636, 0.102, 0.122), (1.679, 0.108, 0.127)],
                K * 0.76,
                FLAX,
                0.0015,
                9,
            )
            a, t = np.meshgrid(lin(0, 2 * pi, 84), lin(0, 1, 32))
            crest = -cos(4 * a + 0.11)
            rad = sample(
                [(0, 0.103), (0.26, 0.129), (0.49, 0.142), (0.84, 0.108), (1, 0.001)], t
            )[..., 0]
            rad *= 1 + (0.128 * crest + 0.026 * sin(a * 7 + 6 * t)) * sin(t * pi)
            p = xyz(
                rad * sin(a) + 0.007 * t,
                -rad * cos(a) * 1.063,
                1.666
                + 0.096 * t
                + (0.024 * crest + 0.006 * sin(7 * a)) * sin(t * pi)
                - 0.017 * t**5,
            )
            self.grid("soft-cap", FLAX, p, a * 0.12, t * 0.19, K * 1.14)
        else:
            self.collar(0.109)
            self.cap(K, 0.169, 0.064)

    def habit(self):
        t = self.late
        self.hose(hide)
        c = K * 0.89 if self.order == "leather" else V([0.142, 0.066, 0.034])
        self.sleeve(c, "habit")
        self.cut(
            "habit",
            [
                (0.061, 0.327, 0.248),
                (0.346, 0.286, 0.23),
                (0.75, 0.226, 0.184),
                (0.972, 0.182, 0.148),
                (1.212, 0.217, 0.162),
                (1.381, 0.241, 0.156),
                (1.451, 0.091, 0.096),
            ],
            c,
            FLAX,
            0.017,
            15,
            warp=1.318,
            drape=0.022,
            n=92,
            trim=(c * 0.77, 0.005, FLAX),
        )
        self.cut(
            "cowl",
            [
                (1.236, 0.27, 0.189, 0.022),
                (1.361, 0.29, 0.187, 0.016),
                (1.425, 0.232, 0.151, 0.009),
                (1.488, 0.119, 0.133, 0.023),
            ],
            c * 1.28,
            FLAX,
            0.009,
            19,
            warp=0.895,
            drape=0.065,
        )
        if t:
            self.cut(
                "hood",
                [
                    (1.426, 0.155, 0.148, 0.023),
                    (1.57, 0.129, 0.141, 0.031),
                    (1.731, 0.112, 0.142, 0.01),
                    (1.782, 0.071, 0.094, 0.017),
                    (1.812, 0.003, 0.004, 0.027),
                ],
                c,
                FLAX,
                0.007,
                10,
                opening=(1.22, 0.463),
                trim=(c * 1.46, 0.007, FLAX),
            )
        else:
            self.cut(
                "hood",
                [
                    (0.968, 0.014, 0.039, 0.218),
                    (1.168, 0.121, 0.069, 0.224),
                    (1.334, 0.156, 0.066, 0.203),
                    (1.494, 0.115, 0.059, 0.129),
                    (1.508, 0.081, 0.047, 0.122),
                ],
                c * 1.073,
                FLAX,
                0.012,
                11,
                warp=1.13,
            )
        if self.order == "leather":
            self.waist(0.967, K * 0.71, 0.063, 0.209, 0.175)
            self.brick(
                "strap-end",
                [-0.062, -0.179, 0.908],
                [0.049, 0.014, 0.142],
                K * 0.65,
                TAR,
            )
            return
        for i in range(2):
            self.loop(
                "cord",
                [0, 0, 0.957 + 0.012 * i],
                X * 0.207,
                Y * 0.169,
                0.008,
                flour,
                FLAX,
                66,
            )
        for j in [0, 1]:
            q = lin(0, 1, 24)
            p = xyz(
                -0.087 + 0.032 * j + 0.023 * sin(q * 4),
                -0.167 - 0.064 * q,
                0.972 - (0.438 + 0.092 * j) * q,
            )
            self.cord("rope", p, 0.0076, flour, FLAX)
            for loc in p[12::5]:
                self.ball("knot", loc, [0.016, 0.016, 0.021], flour, 10, FLAX)

    def labour(self, craft):
        t = self.late
        c = (indigo if t else caramel) if craft else (moss if t else copper)
        if self.variant == "deck":
            c = indigo
        self.hose(bark if t else (ink if craft else hide), c * 0.83 if t else None)
        self.doublet(flour if craft else c, flat=craft)
        self.sleeve(flour, "rolled" if craft or not t else "plain")
        self.cut(
            "skirt",
            [
                (0.734 if t else 0.628, 0.23, 0.173),
                (0.846, 0.212, 0.153),
                (0.983, 0.177, 0.142),
            ],
            c,
            FLAX,
            0.009,
            12,
            opening=(0.29, 0.016),
            warp=0.81,
        )
        if craft:
            # A stained apron with a square bib and a tied back.
            u, z = np.meshgrid(
                lin(-1, 1, 36),
                lin(0.382 if not t else 0.621, 1.308 if not t else 1.047, 44),
            )
            w = np.interp(
                z,
                [0.419, 0.766, 1.012, 1.133, 1.308],
                [0.232, 0.232, 0.201, 0.139, 0.115],
            )
            y = np.interp(
                z,
                [0.419, 0.729, 0.971, 1.046, 1.297],
                [-0.162, -0.195, -0.172, -0.149, -0.173],
            )
            p = xyz(
                w * u,
                y + 0.039 * u * u + 0.012 * cos(17 * u + 6 * z),
                z + 0.009 * cos(u * 6) * np.maximum(0, 1 - z),
            )
            st = 0.74 + 0.173 * sin(6 * u + z) * sin(15 * z) + 0.11 * sin(3 * u + 2 * z)
            col = st[..., None] * (bark if t else caramel)
            for i in range(62):
                q = (u - self.r.uniform(-0.8, 0.8)) ** 2 + (
                    (z - self.r.uniform(0.6, 1.162)) * 4
                ) ** 2
                col[q < self.r.uniform(0.0004, 0.005)] *= 0.151
            self.grid("apron", TAR, p, u * 0.22, z, col)
            self.cord("top-edge", p[-1], 0.006, hide, TAR)
            for j in [0, -1]:
                self.cord("edge", p[:, j], 0.004, hide, TAR)
                a = p[-1, j]
                if not t:
                    self.cord(
                        "suspender",
                        [
                            a,
                            [a[0], -0.102, 1.406],
                            [a[0], -0.026, 1.463],
                            [a[0], 0.117, 1.395],
                            [a[0], 0.14, 1.021],
                        ],
                        0.016,
                        hide,
                        TAR,
                    )
            for j in [-1, 1]:
                v = lin(0, 1, 16)
                self.cord(
                    "tape",
                    xyz(0.066 * j * v, 0.183 + 0.01 * sin(5 * v), 0.981 - 0.202 * v),
                    0.009,
                    c,
                    TAR,
                )
            if t:
                self.collar(0.109)
                self.brim(K, 0.148, 0.091)
                self.cut(
                    "jerkin",
                    [
                        (0.889, 0.198, 0.162),
                        (1.17, 0.192, 0.156),
                        (1.386, 0.244, 0.151),
                        (1.452, 0.101, 0.09),
                    ],
                    c,
                    FLAX,
                    0.004,
                    10,
                    opening=(0.248, 0.481),
                    trim=(K, 0.007, TAR),
                )
            else:
                self.cap(burg, 0.129, 0.085)
        else:
            self.collar(0.121 if t else 0.101)
            if self.variant == "deck":
                self.cap(wine, 0.133, 0.062)
            elif t:
                self.cap(caramel, 0.156, 0.078)
            else:
                self.brim(pine, 0.232, 0.102)
        self.waist(
            0.981,
            w=0.034,
            rx=0.204 if craft else 0.183,
            ry=0.184 if craft else 0.149,
            pouch=not craft and self.variant != "deck",
        )

    def civilian(self, admin):
        t = self.late
        c = (ink if t else wine) if admin else (K * 1.49 if t else jade)
        if self.variant == "noble":
            c = V([0.106, 0.026, 0.067])
        base = (wine * 0.62 if admin else K * 4.12) if t else mustard * 0.71
        self.panec = c
        self.hose(K * 2.12, base if t else None, True, t)
        self.doublet(c * 1.4, motif=True)
        self.sleeve(c, "plain", base if (not admin or t) else None, ivory)
        if not t:
            self.cloak(
                c,
                caramel if admin else bark,
                0.342 if admin else 0.485,
                0.292,
                (0.654, 0.417),
            )
            self.cap(c * 0.715, 0.158, 0.082, True)
            self.collar(0.132)
        else:
            if admin:
                self.cloak(c, K, 0.561, 0.259, (1.01, 0.686))
            self.ruff(0.159 if admin else 0.207, 38)
            self.brim(c, 0.171 if admin else 0.146, 0.119 if admin else 0.152)
        self.waist(0.981, pouch=not admin and self.variant != "noble")
        if admin:
            self.livery(wine)

    def woman(self):
        t = self.late
        self.hose(K * 1.82)
        c = wine if not t else ink
        alt = mustard if not t else copper
        lo = 0.066
        if t:
            pr = [
                (lo, 0.552, 0.447),
                (0.252, 0.493, 0.402),
                (0.593, 0.388, 0.34),
                (0.85, 0.263, 0.249),
                (0.984, 0.153, 0.13),
            ]
        else:
            pr = [
                (lo, 0.429, 0.356),
                (0.28, 0.376, 0.298),
                (0.662, 0.26, 0.217),
                (0.879, 0.207, 0.178),
                (0.984, 0.154, 0.117),
            ]
        self.cut(
            "kirtle",
            [(h + 0.026 if h == lo else h, x - 0.008, y - 0.012) for h, x, y in pr],
            alt,
            FLAX,
            0.006,
            18,
            trim=(gilt, 0.008, GOLD),
            n=96,
            ornament=True,
        )
        pr2 = [(h, x + 0.026, y + 0.026) for h, x, y in pr]
        self.cut(
            "gown",
            pr2,
            c,
            FLAX,
            0.021,
            19,
            opening=(0.497 if t else 0.251, 0.053),
            trim=(gilt, 0.008, GOLD),
            band=(gilt, 0.006, GOLD),
            n=120,
            warp=0.752,
            drape=0.009,
        )
        self.sleeve(c, "plain", flour if not t else wine, ivory)
        self.cut(
            "bodice",
            [
                (0.922, 0.175, 0.156),
                (0.991, 0.164, 0.139),
                (1.082, 0.143, 0.11),
                (1.24, 0.174, 0.139),
                (1.334, 0.193, 0.159),
                (1.418, 0.214, 0.115),
                (1.447, 0.104, 0.099),
            ],
            c,
            FLAX,
            0.0028,
            10,
            ornament=True,
            trim=(gilt, 0.006, GOLD),
            n=80,
        )

        def lace(x, z):
            radii = sample(
                [
                    (0.922, 0.175, 0.156),
                    (0.991, 0.164, 0.139),
                    (1.082, 0.143, 0.11),
                    (1.24, 0.174, 0.139),
                    (1.334, 0.193, 0.159),
                    (1.418, 0.214, 0.115),
                ],
                z,
            )
            return xyz(
                x, -radii[..., 1] * np.sqrt(1 - (x / radii[..., 0]) ** 2) - 0.006, z
            )

        for i in [-1, 1]:
            q = lin(0, 1, 21)
            self.cord(
                "lace",
                lace(i * (0.008 + 0.109 * q), 0.976 + 0.397 * q),
                0.007,
                gilt,
                GOLD,
            )
            for j in range(8):
                x = 0.019 + 0.011 * j
                z = 1.035 + 0.034 * j
                self.cord(
                    "laces",
                    lace(
                        np.linspace(i * x, -i * (x + 0.009), 10),
                        np.linspace(z, z + 0.041, 10),
                    ),
                    0.0029,
                    gilt,
                    GOLD,
                )
        # Hand lacing replaces the chain of office.
        if t:
            self.ruff(0.191, 39)
            self.brim(K, 0.149, 0.119)
        else:
            self.collar(0.125)
            self.cut(
                "coif",
                [
                    (1.436, 0.084, 0.078, 0.096),
                    (1.548, 0.123, 0.142, 0.031),
                    (1.667, 0.127, 0.133, 0.014),
                    (1.716, 0.112, 0.122, 0.011),
                    (1.754, 0.007, 0.012, 0),
                ],
                ivory,
                FLAX,
                0.003,
                13,
                opening=(1.5, -0.088),
                trim=(flour, 0.005, FLAX),
            )
            self.cut(
                "wimple-band",
                [
                    (1.657, 0.129, 0.137, 0.012),
                    (1.679, 0.132, 0.143, 0.013),
                    (1.711, 0.121, 0.14, 0.01),
                    (1.751, 0.076, 0.088, 0.012),
                    (1.763, 0.004, 0.005, 0.013),
                ],
                flour * 1.12,
                FLAX,
                0.0014,
                8,
                drape=0.012,
            )
            self.loop(
                "coif-tie", [0, 0.007, 1.662], X * 0.136, Y * 0.144, 0.008, ivory, FLAX
            )
            self.cut(
                "veil",
                [
                    (1.421, 0.107, 0.117, 0.085),
                    (1.513, 0.133, 0.141, 0.043),
                    (1.62, 0.139, 0.149, 0.043),
                    (1.699, 0.125, 0.147, 0.026),
                    (1.747, 0.07, 0.085, 0.016),
                    (1.763, 0.001, 0.002, 0.012),
                ],
                ivory,
                FLAX,
                0.0037,
                12,
                opening=(1.65, 1.28),
                warp=0.97,
                trim=(flour, 0.004, FLAX),
            )
        if t:
            self.ball("bun", [0, 0.158, 1.566], [0.079, 0.06, 0.076], flour, 20, FLAX)

    def ruler(self):
        t = self.late
        c = wine * 0.811 if not t else V([0.033, 0.049, 0.151])
        self.panec = c * 0.98
        self.hose(ivory, mustard if t else wine, True, True)
        self.doublet(c, motif=True)
        self.sleeve(c, "plain", gold * 0.72, ivory)
        self.cloak(
            wine if not t else ink * 1.6,
            ivory,
            0.428 if not t else 0.129,
            0.353,
            (0.831, 0.591),
            True,
        )
        if t:
            self.ruff(0.206, 41)
        else:
            self.collar(0.12)
        self.livery(ink)
        self.waist(0.969, gilt)
        self.cap(wine, 0.12, 0.092)
        self.cut(
            "circlet",
            [(1.665, 0.132, 0.131), (1.677, 0.134, 0.136), (1.714, 0.139, 0.141)],
            gilt,
            GOLD,
            trim=(gilt, 0.007, GOLD),
            band=(gold, 0.004, GOLD),
        )
        for i in range(12):
            a = i * pi / 6
            pt = V([sin(a), -cos(a), 0])
            self.ball(
                "jewel",
                pt * 0.138 + Z * 1.685,
                [0.014, 0.014, 0.016],
                wine if i % 2 else jade,
                12,
                BRONZE,
            )
            self.bar(
                "point",
                pt * 0.137 + Z * 1.698,
                pt * 0.15 + Z * 1.763,
                0.021,
                gilt,
                GOLD,
                8,
                0.003,
            )
            self.ball("seed", pt * 0.15 + Z * 1.763, [0.011] * 3, ivory, 12)
        if t:
            for i in range(4):
                a = i * pi / 2
                u = V([cos(a), sin(a), 0])
                s = lin(0, pi / 2, 27)
                self.cord(
                    "arches",
                    u * 0.139 * cos(s)[:, None] + xyz(0, 0, 1.719 + 0.122 * sin(s)),
                    0.012,
                    gilt,
                    GOLD,
                )
            self.ball("orb", [0, 0, 1.855], [0.029] * 3, gilt, 20, GOLD)

    def soldier(self):
        t = self.late
        c = K * 1.47 if t else wine
        self.panec = c
        self.hose(bark if t else flour, c if t else mustard, not t, not t)
        self.doublet(c, flat=True)
        self.sleeve(c, "plain", None if t else mustard, bark)
        metal = steel * 0.78 if t else steel
        p = self.cut(
            "cuirass",
            [
                (0.951, 0.205, 0.186),
                (1.012, 0.196, 0.189),
                (1.069, 0.192, 0.176),
                (1.246, 0.221, 0.193),
                (1.363, 0.223, 0.169),
                (1.421, 0.194, 0.116),
                (1.448, 0.121, 0.11),
            ],
            metal,
            BRONZE,
            0.002 if t else 0.0057,
            28,
            trim=(iron, 0.009, BRONZE),
            n=140,
        )
        chest = p
        for j in [0, 1]:
            for q in p[2 + j * 11, :-1:7]:
                self.ball("rivet", q, [0.006, 0.006, 0.006], gilt, 8, GOLD)
        self.cut(
            "gorget",
            [
                (1.36, 0.235, 0.171),
                (1.412, 0.182, 0.153),
                (1.451, 0.104, 0.11),
                (1.483, 0.091, 0.088),
            ],
            metal,
            BRONZE,
            trim=(gilt, 0.004, GOLD),
        )
        self.waist(1.012, rx=0.209, ry=0.209)
        for side in [-1, 1]:
            if t:
                for i in range(7):
                    a, v = np.meshgrid(lin(0.048, 1.292, 26), lin(0, 1, 4))
                    u = side * a
                    h = 0.959 - i * 0.044 - 0.047 * v
                    r = 0.209 + i * 0.011 + 0.008 * v
                    p = xyz(
                        r * sin(u), -0.985 * r * cos(u), h + 0.028 * (a - 0.68) ** 2
                    )
                    self.grid("tasset", BRONZE, p, a * 0.25, h, metal)
                    self.cord("tasset-rim", p[-1], 0.0031, iron, BRONZE, 6)
                    for q in [1, 6, 20, 25]:
                        self.ball("rivet", p[2, q], [0.0056] * 3, gilt, 8, GOLD)
                for a0 in [0.189, 1.028]:
                    r = 0.22
                    u = side * a0
                    self.beam(
                        "buckle-tab",
                        [r * sin(u), -r * cos(u), 1.004],
                        [(r + 0.011) * sin(u), -(r + 0.011) * cos(u), 0.924],
                        0.012,
                        0.029,
                        hide,
                        TAR,
                    )
                    self.ball(
                        "pin",
                        [(r + 0.015) * sin(u), -(r + 0.015) * cos(u), 0.951],
                        [0.008] * 3,
                        gilt,
                        9,
                        GOLD,
                    )
            else:
                u, t0 = np.meshgrid(lin(-1, 1, 32), lin(-1, 1, 19))
                plate = xyz(
                    side * 0.104 + 0.073 * u * (1 - 0.174 * t0**4),
                    -0.090
                    + 0.056 * u * u
                    + 0.013 * t0 * t0
                    - 0.004 * np.exp(-32 * u * u),
                    0.507 + 0.071 * t0 * (1 - 0.194 * u * u),
                )
                self.grid("half-knee", BRONZE, plate, u * 0.073, t0 * 0.071, metal)
                for i in [0, -1]:
                    self.cord("rolled-rim", plate[i], 0.0029, iron * 0.66, BRONZE)
                    self.ball("pin", plate[9, i], [0.005] * 3, iron, 10, BRONZE)
                self.loop(
                    "knee-thong",
                    [0.104 * side, 0, 0.509],
                    X * 0.066,
                    Y * 0.069,
                    0.007,
                    hide,
                    TAR,
                )
        p = chest
        for j in range(46):
            row = self.r.integers(2, len(p) - 2)
            idx = int(self.r.integers(-22, 22))
            q = p[row, idx]
            v = unit(q * V([1, 1, 0]))
            self.bar(
                "scuff",
                q + v * 0.0006,
                q
                + v * 0.0012
                + V(
                    [
                        0.006,
                        self.r.uniform(-0.003, 0.003),
                        self.r.uniform(-0.012, 0.012),
                    ]
                ),
                0.00063,
                iron * 1.46,
                FLAT,
                5,
            )
        self.cut(
            "helmet",
            [
                (1.644, 0.108, 0.128),
                (1.683, 0.114, 0.133),
                (1.754, 0.083, 0.101),
                (1.782, 0.006, 0.008),
            ],
            metal,
            BRONZE,
            trim=(iron, 0.006, BRONZE),
        )
        u, r = np.meshgrid(lin(0, 2 * pi, 88), lin(0.105, 0.181 if t else 0.213, 10))
        self.grid(
            "guard-brim",
            BRONZE,
            xyz(
                r * sin(u),
                -r * 1.121 * cos(u),
                1.652 + (r - 0.105) * (0.521 * cos(2 * u) if t else -0.256),
            ),
            u * 0.16,
            r,
            metal,
        )
        for j in [-1, 1]:
            self.cord(
                "strap",
                [
                    [j * 0.167, -0.067, 1.362],
                    [j * 0.158, -0.041, 1.446],
                    [j * 0.151, 0.041, 1.446],
                    [j * 0.143, 0.111, 1.381],
                    [j * 0.108, 0.174, 1.278],
                ],
                0.022,
                hide,
                TAR,
            )
        if t:
            self.ball("comb", [0, 0, 1.776], [0.013, 0.128, 0.05], metal, 36, BRONZE)
            for j in [-1, 1]:
                self.ball(
                    "ear-plate",
                    [0.114 * j, 0.011, 1.568],
                    [0.016, 0.064, 0.094],
                    metal,
                    18,
                    BRONZE,
                )
        else:
            s = lin(0, 1, 25)
            for j in range(3):
                self.cord(
                    "plume",
                    xyz(
                        -0.059 - 0.139 * s + 0.034 * sin(4 * s + j),
                        0.061 + 0.141 * s,
                        1.75 + 0.095 * sin(2.868 * s) + 0.049 * s * j,
                    ),
                    0.018,
                    [vermilion, ivory, ochre][j],
                    FLAX,
                )

    def create(self):
        self.head()
        actions = dict(
            faculty=self.scholar,
            friar=self.habit,
            pressman=lambda: self.labour(True),
            trader=lambda: self.civilian(False),
            matron=self.woman,
            field=lambda: self.labour(False),
            crown=self.ruler,
            clerk=lambda: self.civilian(True),
            guard=self.soldier,
        )
        actions[self.role]()
        self.finish()
        return self

    def finish(self):
        self.flush()
        self.armholes()
        from lining import line

        line(self)
        self.parts = defaultdict(
            list,
            {
                key: [mesh for mesh in pieces if len(mesh[1])]
                for key, pieces in self.parts.items()
                if any(len(mesh[1]) for mesh in pieces)
            },
        )
        if self.role not in ("crown", "clerk"):
            old = self.parts
            self.parts = defaultdict(list)
            for (key, k), items in old.items():
                for v, f in items:
                    if k == GOLD or key in (
                        "buckle",
                        "sleeve-trim",
                        "piping",
                        "laces",
                        "cord-end",
                    ):
                        v[:, 8:11] = (
                            [0.117, 0.111, 0.106]
                            if k == GOLD or key == "buckle"
                            else [0.086, 0.065, 0.049]
                        )
                        m = BRONZE if self.role == "guard" else FLAT
                    else:
                        m = k
                    self.add(key, m, (v, f))

    def armholes(self):
        # Form the concealed openings in a multi-piece coat: inner shoulder,
        # the corresponding sleeve cap, fork of the breeches and neckband.
        for (name, k), pieces in self.parts.items():
            if name.startswith("form-"):
                continue
            for i, (v, f) in enumerate(pieces):
                x, y, z = v[:, :3].T
                j = abs(x)
                ax, ay = self.armline(z)
                mask = np.zeros(len(x), bool)
                if name.startswith(("puff", "sleeve", "slashed", "rolled", "cuff")):
                    mask |= (
                        (z > 1.153)
                        & (z < 1.438)
                        & ((x / 0.184) ** 2 + (y / 0.128) ** 2 < 1)
                    )
                elif name.startswith(
                    (
                        "gown",
                        "revers",
                        "jerkin",
                        "cowl",
                        "habit",
                        "bodice",
                        "doublet",
                        "stole",
                        "cuirass",
                        "gorget",
                        "spots",
                        "coat",
                        "vest",
                        "yoke",
                        "jacket",
                        "bib",
                        "trimming",
                        "fichu",
                    )
                ):
                    mask |= (
                        (z > 0.97)
                        & (z < 1.434)
                        & ((j - ax) ** 2 + (y - ay) ** 2 < 0.063**2)
                    )
                elif name.startswith(("collar", "band")):
                    mask |= (z < 1.447) & ((x / 0.167) ** 2 + (y / 0.108) ** 2 < 1)
                elif name.startswith(
                    ("hose", "breeches", "panes", "piping", "trouser", "shorts")
                ):
                    mask |= (z > 0.789) & ((x / 0.166) ** 2 + (y / 0.111) ** 2 < 1)
                    mask |= (j < 0.008) & (z > 0.678)
                if mask.any():
                    # All primitives use the same pair of triangles per quad.
                    ff = f.reshape(-1, 6)
                    ff = ff[~mask[ff].any(1)]
                    a, u = np.unique(ff.ravel(), return_inverse=True)
                    pieces[i] = (v[a], u.reshape(-1, 3))
