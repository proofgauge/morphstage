"""Load bearing blocks, through-openings, arcade rings and carpentry."""

import itertools
from math import cos, pi, sin

import numpy as np
from scipy.spatial import ConvexHull

from mesh import Model, V, Z, rz, unit

# Albedo, roughness and scale of the relief field, metres.
SURF = {
    "lime": ("dfcdaa", 0.87, 4.37),
    "cream": ("f0dfbc", 0.84, 3.36),
    "chalk": ("c6a67d", 0.9, 3.5),
    "stone": ("bca078", 0.92, 2.78),
    "sandy": ("c99e69", 0.91, 2.83),
    "basalt": ("716863", 0.89, 2.97),
    "clay": ("ae653e", 0.87, 1.72),
    "mud": ("bd8553", 0.92, 1.87),
    "soil": ("aa8459", 0.93, 4.75),
    "joint": ("958266", 0.96, 3.17),
    "ash": ("67584b", 0.95, 2.41),
    "slate": ("796758", 0.85, 2.51),
    "pine": ("976038", 0.79, 1.95),
    "cedar": ("704028", 0.73, 1.38),
    "oak": ("573621", 0.83, 1.51),
    "reed": ("c09055", 0.91, 1.52),
    "red": ("9b4230", 0.78, 2.61),
    "indigo": ("346479", 0.43, 2.6),
    "tile": ("ac5331", 0.68, 2.5),
    "gold": ("d8a24b", 0.31, 1.24),
    "iron": ("514b41", 0.45, 0.88),
    "marble": ("eee4cd", 0.48, 4.14),
    "green": ("758654", 0.84, 2.12),
    "olive": ("4e603a", 0.89, 2.56),
    "aqua": ("417378", 0.24, 3.25),
    "cloth": ("c68147", 0.98, 3.41),
    "pale": ("ead5a5", 0.95, 3.1),
    "figure": ("4b7183", 0.78, 1.71),
    "lamp": ("ffb362", 0.66, 0.71),
}
WOOD = {"pine", "cedar", "oak", "reed"}
MASON = {
    "stone",
    "chalk",
    "basalt",
    "clay",
    "mud",
    "lime",
    "cream",
    "sandy",
    "joint",
    "marble",
    "slate",
    "ash",
}
CORNER = np.repeat(V(list(itertools.product([-1.0, 1.0], repeat=3))), 3, axis=0)
DIR = np.tile(np.eye(3), (8, 1))
BEVEL_N = unit(CORNER * (0.151 + 0.849 * DIR))


def hull_faces(p):
    hull = ConvexHull(p)
    f = hull.simplices.copy()
    a, b, c = p[f].transpose(1, 0, 2)
    flip = np.einsum("ij,ij->i", np.cross(b - a, c - a), hull.equations[:, :3]) < 0
    f[flip] = f[flip, ::-1]
    return f


BEVEL_F = hull_faces(CORNER * (0.8 + DIR * 0.2))


class Site(Model):
    def __init__(self, kind, seed, age, rich, lod):
        super().__init__(kind)
        self.rng = np.random.default_rng(seed)
        self.seed = seed
        self.age = age
        self.rich = rich
        self.lod = lod
        self.openings = []
        self.places = []
        self.walks = []
        self.beams = []
        self.drains = []
        self.wallmat = "stone"
        self.thick = 0.51
        self.stone_size = 0.59
        self.centre = (0, 0, 2)
        self.view = (8, -14, 6)
        self.inside = (0, -2, 1.65)
        self.target = (0, 3, 1.5)
        self.bound = None

    def add(self, p, f, m, n=None):
        super().add(p, f, m, n)
        var = 0.106 if m in MASON | WOOD else 0.058
        self.parts[-1].tint = float(self.rng.uniform(1 - var, 1 + var))

    def block(self, c, size, m, edge=0.018, R=None):
        size = V(size)
        if np.min(size) <= 1e-6:
            raise ValueError("Nonpositive block " + str(size))
        if not edge or self.lod == 2 or (self.lod == 1 and min(size) < 0.105):
            self.box(c, size, m, R)
            return
        a = self.age
        radius = min(edge * (0.56 + a * 0.81), 0.21 * min(size))
        cutoff = radius * self.rng.uniform(0.64, 1.41, (24, 3))
        p = CORNER * (size * 0.5 - (1 - DIR) * cutoff)
        # The bearing planes stay put. Worn corners stop at the original face.
        n = BEVEL_N
        if m in MASON and min(size) > 0.062:
            # Shear the two corners of each leading edge individually.
            r = self.rng.uniform(0.08, 0.55, (8, 1)) * radius * a
            p -= CORNER * np.repeat(r, 3, axis=0) * DIR
            n = unit(BEVEL_N + self.rng.uniform(-0.11, 0.11, (24, 3)) * a)
        if R is not None:
            p = p @ R.T
            n = n @ R.T
        self.add(c + p, BEVEL_F, m, n)


SURF.update(
    {
        "gold": ("ffc449", 0.205, 1.4),
        "bronze": ("c67541", 0.262, 1.39),
        "brass": ("dd993e", 0.318, 1.17),
        "silver": ("d4d7de", 0.209, 1.42),
        "ink": ("202336", 0.66, 1.34),
        "baked": ("bd7042", 0.91, 1.8),
        "lapis": ("154f98", 0.157, 0.9),
        "deep": ("103573", 0.218, 0.93),
        "turq": ("1e908e", 0.247, 1.17),
        "honey": ("f5ae35", 0.217, 1.08),
        "glaze": ("eee0a5", 0.231, 1.2),
        "onyx": ("162632", 0.291, 1.2),
        "water": ("247279", 0.119, 4.77),
        "linen": ("f3e0bc", 0.926, 0.457),
        "fleece": ("644437", 0.92, 0.944),
        "goat": ("352c29", 0.87, 0.664),
        "ramskin": ("9a4231", 0.75, 1.72),
        "hide": ("8d614a", 0.713, 1.19),
        "purple": ("612759", 0.728, 0.734),
        "scarlet": ("ac2834", 0.765, 0.737),
        "blue": ("193e7e", 0.75, 0.783),
        "meadow": ("879452", 0.9, 2.3),
        "rush": ("476c39", 0.941, 1.73),
        "dune": ("d7a864", 0.958, 4.65),
        "sandstone": ("e8c493", 0.846, 4.21),
        "porphyry": ("984d37", 0.69, 2.11),
        "acacia": ("aa6134", 0.68, 1.01),
        "char": ("37241c", 0.92, 1.06),
        "plumage": ("edcb78", 0.46, 0.725),
        "skin": ("94604a", 0.86, 1.55),
    }
)
METAL = {"gold": 0.956, "bronze": 0.902, "brass": 0.842, "silver": 0.94, "iron": 0.787}
WOOD.add("acacia")

# Sampled means for the adjoining ashlar, arch, road and curtain.
SURF.update(
    {
        "ashlar": ("b9a993", 0.88, 1.74),
        "arch": ("b8a68e", 0.897, 1.563),
        "road": ("aa9b7f", 0.847, 1.122),
        "curtain": ("b8ae9c", 0.897, 1.236),
        "coping": ("cbb696", 0.904, 1.556),
        "wallrock": ("cab394", 0.89, 1.978),
        "worn": ("baaa92", 0.708, 1.194),
        "cobble": ("93836b", 0.943, 1.117),
        "fieldstone": ("b4a893", 0.899, 1.319),
        "silt": ("9a7049", 0.932, 1.446),
        "burnt": ("361a0e", 0.86, 0.968),
        "void": ("291c17", 0.981, 1.0),
        "wicker": ("cda262", 0.761, 0.64),
        "terracotta": ("bd663e", 0.728, 0.619),
        "fresh": ("7b8648", 0.89, 1.21),
        "leaf": ("4c592d", 0.817, 1.216),
        "straw": ("c5ad72", 0.89, 1.812),
        "flax": ("e7c897", 0.916, 0.977),
        "dye": ("884033", 0.922, 0.984),
        "teal": ("3a5961", 0.93, 0.991),
        "bond": ("84745d", 0.937, 1.588),
        "dry": ("d5b083", 0.86, 1.677),
    }
)
MASON.update(
    [
        "ashlar",
        "arch",
        "road",
        "curtain",
        "coping",
        "wallrock",
        "worn",
        "cobble",
        "fieldstone",
    ]
)
WOOD.update(["burnt", "wicker"])
