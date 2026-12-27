"""Outfits built from the two early patterns plus later cuts."""

from costume import *

names = dict(
    faculty="大学教師",
    friar="黒衣の修道士",
    pressman="印刷職人",
    trader="商人",
    matron="商家の妻",
    field="農民",
    crown="王",
    clerk="役人",
    guard="兵",
)
catalog = {
    f"{r}-{y}": ("オランダの町の商人" if (r, y) == ("trader", 1600) else names[r])
    for r in roles
    for y in years
}
catalog.update(
    {
        "rope-1520": "茶衣の修道士",
        "noble-1520": "貴族",
        "deck-1600": "船の乗組員",
        "puritan-1630": "清教徒の男",
        "coif-1630": "清教徒の女",
        "preacher-1760": "野外説教の牧師",
        "pit-1760": "炭鉱夫",
        "lady-1760": "貴婦人",
        "sailor-1780": "水夫",
        "mission-1870": "宣教師",
        "nurse-1880": "看護人",
        "mill-1870": "工場の働き手",
        "settler-1860": "開拓者",
        "child-1520": "村の子ども",
        "child-1630": "清教徒の子ども",
        "child-1780": "船の見習い",
        "child-1880": "学校の子ども",
    }
)
old = dict(rope="friar", noble="trader", deck="field")
coal = V([0.052, 0.046, 0.043])
denim = V([0.079, 0.162, 0.237])
rose = V([0.457, 0.156, 0.136])
tea = V([0.418, 0.252, 0.15])
cream = V([0.796, 0.733, 0.6])


class Later(Suit):
    def linen(self):
        self.cut(
            "neckband",
            [(1.443, 0.093, 0.101), (1.465, 0.081, 0.091), (1.489, 0.076, 0.084)],
            ivory,
            FLAX,
            0.0013,
        )

    def falls(self, fichu=False):
        self.linen()
        a, t = np.meshgrid(lin(0, 1, 142), lin(0, 1, 20))
        slit = 0.025 + 0.052 * t
        u = slit + a * (2 * pi - 2 * slit)
        rib = 0.004 * t * cos(27 * u + 0.6 * sin(7 * u + t))
        h = (
            1.479
            - t * (0.018 + (0.138 if fichu else 0.172) * cos(u) ** 4 + 0.014 * cos(u))
            + 0.014 * sin(t * pi)
            + rib
        )
        p = xyz(
            (0.094 + 0.158 * t + rib) * sin(u),
            -(0.111 + 0.086 * t + 0.026 * sin(t * pi) + rib) * cos(u),
            h,
        )
        self.grid("cape", FLAX, p, u * 0.174, t * 0.193, cream if fichu else ivory)
        self.cord("border", p[-1], 0.004, cream, FLAX)
        for edge in [0, -1]:
            self.cord("folded-edge", p[:, edge], 0.003, cream, FLAX)

    def tails(self, c, year, open_front=True):
        end, spread = (0.486, 0.279) if year < 1800 else (0.517, 0.241)
        pr = [
            (end, spread, 0.208),
            (0.765, 0.245, 0.171),
            (0.94, 0.201, 0.162),
            (1.061, 0.182, 0.144),
            (1.282, 0.233, 0.163),
            (1.396, 0.245, 0.138),
            (1.457, 0.113, 0.098),
        ]
        p = self.cut(
            "coat",
            pr,
            c,
            FLAX,
            0.005,
            16,
            opening=(0.86, 0.453) if open_front else (0.306, 0.051),
            trim=(c * 0.79, 0.004, FLAX),
            drape=0.034,
            warp=0.74,
            n=80,
        )
        for edge in (0, -1):
            line = p[:, edge]
            for point in line[abs(line[:, 2] - 1.114) < 0.197][::2]:
                self.ball(
                    "coat-button",
                    point - Y * 0.001,
                    [0.008, 0.006, 0.008],
                    K if year > 1800 else hide,
                    10,
                    TAR,
                )
            if year > 1800:
                s, t = np.meshgrid(lin(0, 1, 8), lin(0, 1, 18))
                w = np.interp(
                    t, [0, 0.65, 0.73, 0.782, 1], [0.001, 0.066, 0.043, 0.067, 0.032]
                )
                x = 0.083 + 0.025 * t + w * s
                panel = xyz(
                    x * (1 if edge == 0 else -1),
                    -0.162 + 0.048 * s * s - 0.009 * t + 0.047 * t**4,
                    1.163 + t * 0.269 + 0.016 * s,
                )
                self.grid("lapel", FLAX, panel, s * 0.07, t * 0.269, c * 1.48)
                self.cord("binding", panel[:, -1], 0.0027, c)

    def skirt(self, c, bustle=False, width=0.389):
        pr = [
            (0.064, width, 0.337, 0.072 if bustle else 0.017),
            (0.262, width * 0.96, 0.321, 0.073 if bustle else 0.018),
            (0.63, width * 0.76, 0.236, 0.054 if bustle else 0.009),
            (0.813, 0.229, 0.204, 0.028 if bustle else 0),
            (0.98, 0.166, 0.136, 0.0),
        ]
        self.cut(
            "dress",
            pr,
            c,
            FLAX,
            0.014,
            17,
            warp=1.281,
            drape=0.014,
            trim=(c * 0.71, 0.006, FLAX),
            n=104,
        )

    def apron(self, c, bib=True):
        u, z = np.meshgrid(lin(-1, 1, 40), lin(0.192, 1.368 if bib else 0.976, 55))
        w = np.interp(
            z, [0.192, 0.662, 0.968, 1.064, 1.368], [0.237, 0.183, 0.14, 0.123, 0.112]
        )
        d = np.interp(
            z,
            [0.192, 0.65, 0.842, 0.96, 1.103, 1.368],
            [0.378, 0.291, 0.248, 0.189, 0.171, 0.185],
        )
        p = xyz(
            w * u,
            -d + 0.054 * u * u + 0.008 * sin(17 * u + z * 3),
            z + 0.006 * sin(12 * u),
        )
        self.grid("apron", FLAX, p, u * 0.25, z, c)
        for line in (p[:, 0], p[:, -1], p[0]):
            self.cord("edging", line, 0.0043, c * 0.87, FLAX)
        if bib:
            for a in (-1, 1):
                self.cord(
                    "apron-ties",
                    [
                        [a * 0.109, -0.128, 1.352],
                        [a * 0.119, -0.071, 1.453],
                        [a * 0.118, 0.035, 1.47],
                        [a * 0.114, 0.146, 1.388],
                        [a * 0.057, 0.151, 0.989],
                    ],
                    0.023,
                    c,
                    FLAX,
                )
        self.cut(
            "sash", [(0.929, 0.211, 0.219), (0.995, 0.201, 0.205)], c, FLAX, 0.0029
        )
        for a in [-1, 1]:
            self.loop(
                "bow", [a * 0.047, 0.204, 0.982], X * 0.048, Z * 0.024, 0.013, c, FLAX
            )
            self.cord(
                "ends",
                [[0, 0.2, 0.971], [a * 0.064, 0.268, 0.82], [a * 0.08, 0.312, 0.611]],
                0.015,
                c,
                FLAX,
            )

    def bonnet(self, c, visor=False):
        self.cut(
            "cap-linen",
            [
                (1.524, 0.109, 0.132, 0.013),
                (1.608, 0.118, 0.145, 0.014),
                (1.69, 0.116, 0.134, 0.016),
                (1.745, 0.069, 0.085, 0.016),
                (1.769, 0.004, 0.006, 0.02),
            ],
            c,
            FLAX,
            0.003,
            17,
            opening=(1.579, -0.156),
            trim=(c * 0.91, 0.005, FLAX),
        )
        if visor:
            u, v = np.meshgrid(lin(-1.85, 1.85, 48), lin(0, 1, 10))
            p = xyz(
                (0.124 + 0.029 * v) * sin(u),
                -0.057 - v * (0.09 + 0.042 * cos(u)),
                1.623 + (0.125 + 0.053 * v) * cos(u),
            )
            self.grid("sunbonnet", FLAX, p, u * 0.122, v * 0.091, c)
            self.cord("rim", p[-1], 0.007, c * 0.78, FLAX)
            for a in [-1, 1]:
                self.cord(
                    "ribbon",
                    [
                        [a * 0.113, -0.083, 1.592],
                        [a * 0.072, -0.11, 1.493],
                        [a * 0.043, -0.158, 1.382],
                    ],
                    0.008,
                    c * 0.9,
                    FLAX,
                )
        else:
            self.cut(
                "crown-linen",
                [
                    (1.645, 0.125, 0.155, 0.012),
                    (1.706, 0.126, 0.15, 0.027),
                    (1.766, 0.059, 0.092, 0.039),
                    (1.78, 0.001, 0.002, 0.018),
                ],
                c,
                FLAX,
                0.002,
                12,
                trim=(c * 0.84, 0.008, FLAX),
            )

    def plain(self, f):
        self.hose(K * 2, None if f else K * 1.17)
        self.doublet(K * 1.23)
        self.sleeve(K, cuff=ivory)
        if f:
            self.skirt(K * 1.21)
            self.apron(flour, False)
            self.bonnet(ivory)
        else:
            self.cut(
                "skirt",
                [(0.704, 0.232, 0.186), (0.852, 0.215, 0.17), (0.997, 0.175, 0.142)],
                K,
                FLAX,
                0.006,
                14,
                opening=(0.294, 0.038),
            )
            self.waist(0.992, w=0.041, rx=0.199, ry=0.165)
            self.brim(K, 0.219, 0.134)
        self.falls()

    def breeches(self, c, w=0.1):
        for a in (-1, 1):
            pr = [
                (0.076, w * 0.91, 0.102),
                (0.224, w, 0.096),
                (0.46, w * 0.927, 0.092),
                (0.638, 0.103, 0.111),
                (0.821, 0.102, 0.123),
                (0.95, 0.09, 0.12),
            ]
            self.cut(
                "trouser",
                pr,
                c,
                FLAX,
                0.0033,
                11,
                offset=a * 0.104 * X,
                warp=0.94,
                trim=(c * 0.71, 0.004, FLAX),
            )
            self.cord(
                "crease",
                [
                    [a * 0.104, -0.106, 0.094],
                    [a * 0.104, -0.1, 0.477],
                    [a * 0.104, -0.122, 0.813],
                ],
                0.0015,
                c * 1.28,
                FLAX,
            )

    def cocked(self):
        self.cut(
            "felt",
            [
                (1.648, 0.112, 0.122),
                (1.713, 0.112, 0.126),
                (1.756, 0.097, 0.113),
                (1.767, 0.003, 0.004),
            ],
            K,
            FLAX,
            0.002,
            10,
        )
        a, t = np.meshgrid(lin(0, 2 * pi, 96), lin(0, 1, 18))
        rise = (1 - cos(3 * a)) * 0.5
        r = 0.104 + (0.136 - 0.094 * rise * t) * t
        brim = xyz(
            r * sin(a), -r * 1.119 * cos(a), 1.653 + 0.028 * t + 0.117 * rise * t * t
        )
        self.grid("cocked", FLAX, brim, a * 0.174, t * 0.133, K * 1.42)
        self.cord("binding", brim[-1], 0.0056, tea, FLAX)
        self.ball(
            "rosette", [-0.133, -0.088, 1.706], [0.029, 0.026, 0.031], K * 2, 18, FLAX
        )

    def tie(self, c):
        self.cut(
            "stock",
            [(1.432, 0.111, 0.113), (1.466, 0.098, 0.106), (1.479, 0.09, 0.102)],
            c,
            FLAX,
            0.002,
            12,
        )
        for a in [-1, 1]:
            q = lin(0, 1, 17)
            self.cord(
                "kerchief",
                xyz(
                    a * (0.022 + 0.057 * q),
                    -0.114 - 0.061 * sin(q * pi * 0.71),
                    1.444 - q * (0.154 + 0.027 * a),
                ),
                0.017,
                c,
                FLAX,
            )
        self.ball("tie", [0, -0.118, 1.438], [0.033, 0.022, 0.025], c, 16, FLAX)

    def pannier(self):
        self.hose(flour)
        self.cut(
            "dress",
            [
                (0.06, 0.513, 0.359),
                (0.324, 0.542, 0.336),
                (0.758, 0.497, 0.259),
                (0.889, 0.406, 0.198),
                (1.001, 0.158, 0.142),
            ],
            cream,
            FLAX,
            0.012,
            20,
            ornament=True,
            n=120,
        )
        p = self.cut(
            "gown",
            [
                (0.043, 0.558, 0.389),
                (0.271, 0.57, 0.375),
                (0.718, 0.546, 0.316),
                (0.869, 0.457, 0.239),
                (1.01, 0.18, 0.155),
            ],
            rose,
            FLAX,
            0.016,
            19,
            opening=(0.462, 0.168),
            trim=(tea, 0.009, FLAX),
            ornament=True,
            warp=1.141,
            n=120,
        )
        for edge in (0, -1):
            path = p[:, edge]
            self.cord(
                "ruffles",
                path + 0.015 * xyz(sin(76 * path[:, 2]), cos(76 * path[:, 2]), 0),
                0.014,
                cream,
                FLAX,
                8,
            )
        self.doublet(rose, True, True)
        self.sleeve(rose, "rolled")
        for a in [-1, 1]:
            self.cut(
                "lace-flounce",
                [(1.012, 0.122, 0.139), (1.087, 0.112, 0.131), (1.119, 0.108, 0.125)],
                ivory,
                FLAX,
                0.009,
                19,
                arm=a,
                drape=0.026,
            )
        self.falls(True)
        self.cut(
            "powder",
            [
                (1.621, 0.105, 0.129, 0.016),
                (1.713, 0.129, 0.142, 0.031),
                (1.777, 0.122, 0.128, 0.04),
                (1.828, 0.042, 0.061, 0.046),
                (1.831, 0.004, 0.005, 0.037),
            ],
            flour * 1.21,
            FLAX,
            0.007,
            22,
        )
        for a in [-1, 1]:
            for i in range(4):
                self.ball(
                    "curl",
                    [a * (0.124 - 0.002 * i), 0.025, 1.581 + i * 0.042],
                    [0.022, 0.091, 0.028],
                    flour * 1.15,
                    18,
                    FLAX,
                )
            self.loop(
                "ribbon",
                [0.055 * a, -0.192, 1.357],
                X * 0.049,
                Z * 0.026,
                0.014,
                rose,
                FLAX,
            )
        self.ball(
            "ribbon-centre", [0, -0.201, 1.357], [0.021, 0.021, 0.017], wine, 14, FLAX
        )
        self.ball(
            "flower",
            [0.097, -0.061, 1.787],
            [0.037, 0.034, 0.043],
            wine * 1.6,
            20,
            FLAX,
        )

    def make(self, r, y):
        self.head()
        if r in ("puritan", "coif"):
            self.plain(r == "coif")
        elif r == "lady":
            self.pannier()
        elif r == "preacher":
            self.hose(K, K * 1.57)
            self.doublet(K * 1.82)
            self.sleeve(K, cuff=flour)
            self.tails(K, y)
            self.linen()
            for a in [-1, 1]:
                t, q = np.meshgrid(lin(0, 1, 5), lin(0, 1, 13))
                self.grid(
                    "tabs",
                    FLAX,
                    xyz(
                        a * (0.004 + 0.053 * t + 0.014 * q),
                        -0.112 - 0.063 * sin(q * 1.4),
                        1.472 - 0.169 * q,
                    ),
                    t * 0.052,
                    q * 0.156,
                    ivory,
                )
                for j in range(3):
                    self.ball(
                        "curl",
                        [a * 0.113, 0.034, 1.536 + j * 0.044],
                        [0.024, 0.086, 0.027],
                        flour,
                        20,
                        FLAX,
                    )
            self.cocked()
        elif r in ("pit", "sailor", "settler"):
            pit = r == "pit"
            boat = r == "sailor"
            self.hose(K, coal if pit else None)
            if not pit:
                self.breeches(flour if boat else denim)
            self.doublet(flour * 0.91, True)
            self.sleeve(ink if boat else flour, "plain" if boat else "rolled")
            c = ink if boat else (coal if pit else caramel)
            self.cut(
                "vest",
                [
                    (0.786, 0.216, 0.178),
                    (0.951, 0.197, 0.168),
                    (1.21, 0.214, 0.161),
                    (1.377, 0.238, 0.152),
                    (1.438, 0.153, 0.108),
                ],
                c,
                FLAX,
                0.004,
                12,
                opening=(0.143, 0.682),
                trim=(c * 0.68, 0.007, FLAX),
            )
            self.waist(0.967, hide, 0.061, 0.211, 0.176)
            if boat:
                self.tie(wine)
                self.brim(K, 0.187, 0.069)
                for a in [-1, 1]:
                    for z in np.arange(1.03, 1.389, 0.064):
                        self.ball(
                            "button",
                            [
                                a * (0.064 + 0.176 * (z - 1)),
                                -0.153 + 0.052 * (z - 1),
                                z,
                            ],
                            [0.009] * 3,
                            cream,
                            10,
                            FLAX,
                        )
            elif pit:
                self.cap(coal, 0.136, 0.079)
                self.tie(tea * 0.68)
                for a in [-1, 1]:
                    self.cut(
                        "gaiter",
                        [
                            (0.089, 0.065, 0.065),
                            (0.263, 0.069, 0.076),
                            (0.456, 0.068, 0.069),
                        ],
                        hide,
                        TAR,
                        0.003,
                        9,
                        offset=a * 0.104 * X,
                        trim=(hide, 0.005, TAR),
                    )
            else:
                self.tie(ink)
                self.brim(tea, 0.218, 0.112)
        elif r == "mission":
            self.hose(K)
            self.breeches(coal, 0.085)
            self.doublet(flour, True)
            self.sleeve(K, cuff=ivory)
            self.tails(K, y)
            self.linen()
            self.cut(
                "vest",
                [(0.861, 0.222, 0.198), (1.173, 0.22, 0.179), (1.401, 0.254, 0.152)],
                coal,
                FLAX,
                0.002,
                opening=(0.0, 0.498),
            )
            for a in [-1, 1]:
                self.ball(
                    "bowtie",
                    [a * 0.033, -0.119, 1.433],
                    [0.039, 0.016, 0.023],
                    K,
                    12,
                    FLAX,
                )
            self.brim(K, 0.156, 0.081)
        elif r in ("mill", "nurse", "school"):
            nurse = r == "nurse"
            c = denim if nurse else (moss if r == "mill" else wine)
            self.hose(K)
            self.doublet(c, True)
            self.sleeve(
                c, "plain" if nurse else "rolled", cuff=ivory if nurse else None
            )
            self.skirt(c, True)
            self.apron(ivory if nurse else tea if r == "mill" else flour)
            self.collar(0.129)
            if nurse:
                self.bonnet(ivory)
                self.cut(
                    "veil",
                    [
                        (1.259, 0.207, 0.081, 0.18),
                        (1.46, 0.159, 0.061, 0.177),
                        (1.697, 0.12, 0.121, 0.067),
                        (1.752, 0.083, 0.09, 0.035),
                    ],
                    ivory,
                    FLAX,
                    0.004,
                    13,
                    opening=(1.21, 1.396),
                    trim=(cream, 0.005, FLAX),
                )
                self.ball(
                    "badge",
                    [0.078, -0.185, 1.278],
                    [0.017, 0.007, 0.017],
                    iron,
                    16,
                    BRONZE,
                )
            elif r == "mill":
                self.bonnet(tea * 0.86)
            else:
                self.bonnet(cream, True)
        else:
            raise KeyError(r)
        self.finish()
        return self


def build(name, dirt=None, patch=None, wear=None):
    if name not in catalog:
        raise KeyError(name)
    k, y = name.split("-")
    y = int(y)
    if k == "child":
        k = {1520: "field", 1630: "coif", 1780: "sailor", 1880: "school"}[y]
    later = k not in roles + list(old)
    s = Later("field", 1600) if later else Suit(old.get(k, k), y)
    s.variant = k
    if k == "rope":
        s.order = "rope"
    if k in ("mill", "nurse", "school", "coif"):
        s.drop = 0.223
    if k == "lady":
        s.drop = 0.326
    used = k in ("mill", "pit", "sailor", "settler", "deck", "field", "pressman")
    s.dirt = (0.99 if k == "pit" else 0.55 if used else 0.06) if dirt is None else dirt
    s.patch = (2 if k == "pit" else int(used)) if patch is None else patch
    s.wear = (0.84 if used else 0.11) if wear is None else wear
    if not (0 <= s.dirt <= 1 and s.patch in (0, 1, 2) and 0 <= s.wear <= 1):
        raise ValueError("dirt, wear 0..1 / patch 0,1,2")
    if later:
        s.make(k, y)
    else:
        s.create()
    s.key = name
    s.child = name.startswith("child")
    return s
