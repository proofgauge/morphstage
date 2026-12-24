"""Surface-bound short/medium hair prototype using verified GNM bind topology.

Root selection is based on the immutable neutral skin and head joint weights,
not a height in world space or the current expression. The same spec, stable
grid selection and directional tapered clump construction are used in Studio.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from .gnm_io import neutral_joint_bind

SPEC = json.loads((Path(__file__).resolve().parents[2] / "schema" / "hair-groom.json").read_text(encoding="utf-8"))


def _smooth(value):
    u = np.clip(value, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def _unit(v, fallback):
    norm = np.linalg.norm(v, axis=-1, keepdims=True)
    return np.where(norm > 1e-10, v / np.maximum(norm, 1e-10), fallback)


def _hash(ids, salt=0):
    return ((np.asarray(ids, dtype=np.uint64) + salt) * np.uint64(2654435761)) & np.uint64(0xFFFFFFFF)


def _scalp(asset):
    p = np.asarray(asset["positions"], dtype=np.float64)
    names = asset["manifest"]["jointNames"]
    head_id = names.index("head")
    joints = np.asarray(neutral_joint_bind(asset), dtype=np.float64)
    hb = joints[head_id]
    eye = (joints[names.index("left_eye")] + joints[names.index("right_eye")]) / 2
    weight = (np.asarray(asset["skin_weight"], dtype=np.float64)
              * (asset["skin_index"] == head_id)).sum(axis=1)
    admitted = (np.asarray(asset["masks"]["head"], dtype=bool)
                & np.asarray(asset["masks"]["skin"], dtype=bool)
                & (weight >= SPEC["root_weight_min"]))
    if not np.any(admitted):
        raise ValueError("Hair groom needs actual head-supported skin")
    x, y, z = p.T
    span = float(y[admitted].max() - eye[1])
    forward_span = float(eye[2] - hb[2])
    width = float(np.max(np.abs(x[admitted] - hb[0])))
    if min(span, forward_span, width) <= 1e-8:
        raise ValueError("Invalid neutral scalp reference geometry")
    front = _smooth((z - hb[2]) / forward_span)
    rear = _smooth((hb[2] - z) / (SPEC["rear_span_fraction"] * span))
    temple = eye[1] - SPEC["temple_drop_fraction"] * span
    cut = (temple - (temple - (hb[1] + SPEC["rear_raise_fraction"] * span)) * rear
           + (SPEC["front_rise_fraction"] + SPEC["temple_drop_fraction"]) * span * front)
    selected = admitted & (y > cut)
    # The low lateral edge near the outer ear is not scalp.
    selected &= ~((np.abs(x - hb[0]) > width * SPEC["ear_width_fraction"])
                  & (y < eye[1] + SPEC["ear_rise_fraction"] * span))
    tris = np.asarray(asset["indices"], dtype=np.int64).reshape(-1, 3)
    faces = tris[selected[tris].all(axis=1)]
    if not faces.size:
        raise ValueError("Hair groom has no connected scalp triangles")
    cap = np.unique(faces)
    remap = np.full(len(p), -1, dtype=np.int64)
    remap[cap] = np.arange(len(cap))
    # One deterministic source per neutral spatial cell, not every nth vertex
    # in the upstream file order. A fixed hash order gives nested densities.
    cells = np.floor((p[cap] - hb) / SPEC["root_spacing_m"]).astype(np.int64)
    # Choose a stable hashed native source within each cell to break up
    # obvious grid rows, without drifting roots or adding more geometry.
    order = np.lexsort((cap, _hash(cap, 131)))
    _, first = np.unique(cells[order], axis=0, return_index=True)
    roots = cap[order[first]]
    roots = roots[np.lexsort((roots, _hash(roots)))]
    return p, hb, eye, span, front, cut, cap, remap[faces], roots, remap


def build_hair_groom(asset, rest, style: str, density: float = 1.0):
    """Return positions, triangles, original skin source IDs and free-tip weights."""
    p, hb, eye, span, front, cut, cap, faces, roots, remap = _scalp(asset)
    rest = np.asarray(rest, dtype=np.float64)
    if rest.shape != p.shape or not np.isfinite(rest).all() or not math.isfinite(density):
        raise ValueError("Invalid groom rest surface or density")
    profile = SPEC["styles"].get(style, SPEC["styles"]["short_textured"])
    d = min(1.0, max(SPEC["density_floor"], density))
    roots = roots[:max(1, int(math.floor(len(roots) * d + .5)))]

    # Local normals from the actual morphed scalp triangles. Roots move with
    # their native vertices; the thin substrate follows the same surface.
    cap_p = rest[cap]
    tri = cap_p[faces]
    face_n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    accum = np.zeros_like(cap_p)
    for corner in range(3):
        np.add.at(accum, faces[:, corner], face_n)
    fallback = _unit(np.asarray(asset["normals"], dtype=np.float64)[cap], np.array([0., 1., 0.]))
    normals = _unit(accum, fallback)
    # Keep the accumulated normals oriented consistently with the source.
    normals = np.where((normals * fallback).sum(axis=1, keepdims=True) < 0, -normals, normals)
    cap_v = cap_p + normals * profile["cap_lift"]

    n = normals[remap[roots]]
    f = front[roots]
    r1 = _hash(roots, 17).astype(np.float64) / 4294967296.0
    r2 = _hash(roots, 83).astype(np.float64) / 4294967296.0
    rear = _smooth((hb[2] - p[roots, 2]) / (SPEC["rear_span_fraction"] * span))
    # A single continuous brush flow avoids the central posterior seam:
    # front up/back, crown swept back, posterior down to the nape.
    flow = np.stack((.22 + (r1 - .5) * .08,
                     .78 * f - .98 * rear - .15 * (1. - f - rear),
                     -1. + .87 * rear), axis=1)
    tangent = flow - n * (flow * n).sum(axis=1, keepdims=True)
    alt = np.array([0., 0., -1.]) - n * (-n[:, 2:3])
    alt2 = np.array([1., 0., 0.]) - n * n[:, 0:1]
    tangent = _unit(tangent, _unit(alt, _unit(alt2, np.array([0., 1., 0.]))))
    side_axis = _unit(np.cross(n, tangent), np.array([1., 0., 0.]))
    edge = .34 + .66 * _smooth((p[roots, 1] - cut[roots]) / (.20 * span))
    length = (profile["length"][0] + r1 * (profile["length"][1] - profile["length"][0])) * edge
    length *= 1. - (1. - profile["front_length_scale"]) * f
    lift = profile["lift"][0] + r2 * (profile["lift"][1] - profile["lift"][0])
    radius = SPEC["root_radius_m"][0] + r2 * (SPEC["root_radius_m"][1] - SPEC["root_radius_m"][0])
    rings, sides = SPEC["rings"], SPEC["sides"]
    # Root rings penetrate the tiny substrate; taper hides blunt bases
    # while broad shallow ellipses cover more scalp at the same guide budget.
    root = rest[roots] + n * (profile["cap_lift"] - SPEC["root_embed_m"])
    clumps = np.empty((len(roots), rings, sides, 3), dtype=np.float64)
    weights = np.empty((len(roots), rings, sides), dtype=np.float32)
    for row in range(rings):
        u = row / (rings - 1)
        center = (root + tangent * (length * u)[:, None]
                  + n * (lift * math.sin(math.pi * .65 * u) - profile["bend"] * length * u * u)[:, None]
                  + side_axis * (length * .06 * (r2 - .5) * math.sin(math.pi * u))[:, None])
        taper = radius * (1. - _smooth(u) * (1. - SPEC["tip_radius_fraction"]))
        for j in range(sides):
            angle = 2. * math.pi * j / sides
            clumps[:, row, j] = center + (side_axis * math.cos(angle) + n * (math.sin(angle) * SPEC["normal_radius_ratio"])) * taper[:, None]
        # The substrate and root rings are pinned to their skin sources.
        weights[:, row, :] = (u * u * np.minimum(1., length / .08))[:, None]
    one_faces = []
    for row in range(rings - 1):
        for j in range(sides):
            a, b = row * sides + j, row * sides + (j + 1) % sides
            c, e = (row + 1) * sides + j, (row + 1) * sides + (j + 1) % sides
            one_faces.extend([a, b, c, b, e, c])
    stride = rings * sides
    guide_faces = np.asarray(one_faces, dtype=np.int64)[None, :] + len(cap) + np.arange(len(roots))[:, None] * stride
    positions = np.concatenate([cap_v, clumps.reshape(-1, 3)]).astype(np.float32)
    indices = np.concatenate([faces.reshape(-1), guide_faces.reshape(-1)]).astype(np.uint32)
    sources = np.concatenate([cap, np.repeat(roots, stride)]).astype(np.int32)
    tip = np.concatenate([np.zeros(len(cap), dtype=np.float32), weights.reshape(-1)])
    return positions, indices, sources, tip


def apply_groom_wind(positions, force, time, turbulence, tip):
    """Hair-specific anchored wind; old four-corner-card wind remains for beard."""
    if not len(positions):
        return positions
    force = np.asarray(force, dtype=np.float64)
    tip = np.asarray(tip, dtype=np.float64)
    if force.shape != (3,) or tip.shape != (len(positions),) or not np.isfinite(force).all() or not np.isfinite(tip).all() or np.any((tip < 0) | (tip > 1)) or not np.isfinite(time) or not np.isfinite(turbulence):
        raise ValueError("Invalid hair wind input")
    p = np.asarray(positions, dtype=np.float64)
    ripple = np.sin(p[:, 0] * 9. + p[:, 1] * 6. + p[:, 2] * 7. + float(time) * 5.2) * turbulence
    shift = force[None, :] * .018 + np.stack([ripple * .004, np.abs(ripple) * .0015, ripple * .003], axis=1)
    out = np.asarray(positions, dtype=np.float32).copy()
    moving = tip > 0
    out[moving] = (p[moving] + shift[moving] * tip[moving, None]).astype(np.float32)
    return out


def groom_surface(wetness: float) -> dict:
    """Dielectric hair material parameters shared with Studio; beard unchanged."""
    if not math.isfinite(wetness):
        raise ValueError("Invalid groom wetness")
    w = min(1., max(0., wetness))
    surface = SPEC["surface"]
    return {
        **{key: value[0] + w * (value[1] - value[0])
           for key, value in surface.items() if key != "coat_roughness"},
        "coat_roughness": surface["coat_roughness"],
    }


def srgb_to_linear(rgb):
    """Convert three display-color channels to linear-light shading values."""
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in rgb)
