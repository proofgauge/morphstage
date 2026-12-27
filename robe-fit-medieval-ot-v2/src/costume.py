"""Reusable clothing only. GLB is Y up. This interface presents right-handed Z up."""

import numpy as np

from assemble import garment, styles
from check import Surface
from materials import MATS, ROOT
from mesh import collect


def zup(p):
    return np.ascontiguousarray(p[..., [0, 2, 1]] * np.float32([1.0, -1.0, 1.0]))


def costume(name, action="stand", frame=0, shape="mid", height=None):
    if name not in styles or action not in ("walk", "stand", "sit", "kneel", "lower"):
        raise ValueError("unknown key or posture")
    if height is not None and not 1.55 <= height <= 1.82:
        raise ValueError("height in metres must be 1.55 to 1.82")
    if shape not in ("slim", "mid", "stout") or int(frame) != frame or frame < 0:
        raise ValueError("shape or frame")
    out = {}
    for node, g in garment(name, action, frame, shape, height).items():
        for mat, (p, n, uv, col, f) in g.items():
            out[(node, mat)] = (zup(p), zup(n), uv, col, f)
    return out


def intersections(clothing, person_xyz, person_triangles):
    # Surface pairs, including all the small fastenings and ankle pieces.
    actor = Surface(person_triangles).update(person_xyz)
    p, _, _, _, f = collect(list(clothing.values()))
    return actor.hits(Surface(f).update(p))[0]


def material(key):
    title, tile, roughness, metalness = MATS[key]
    paths = (
        [ROOT / "maps" / (title + "_" + k + ".jpg") for k in ("color", "normal")]
        if title
        else [None, None]
    )
    return {
        "color": paths[0],
        "normal": paths[1],
        "tile_m": tile,
        "roughness": roughness,
        "metalness": metalness,
    }
