"""Procedural parametric humanoid with morph-target deltas.

Topology and morph names match the Web studio so a morphstage.scene.v1
document produces the same body controls in both runtimes.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from typing import Iterable

from .paths import MORPHS_PATH

SPEC = json.loads(MORPHS_PATH.read_text(encoding="utf-8"))
MORPH_NAMES: list[str] = list(SPEC["morphs"])
MORPH_DEFAULTS: dict[str, float] = dict(SPEC["defaults"])
OUTFITS: list[str] = list(SPEC["outfits"])
HEIGHT_M = SPEC["height_m"]
REF_HEIGHT = 1.7
SEGS = 18


def clamp01(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


BIPOLAR = {
    "face_depth",
    "brow_depth",
    "nose_projection",
    "cheek_prominence",
    "jaw_sharpness",
    "chest_volume",
    "bust_size",
    "pectoral_definition",
    "ribcage_width",
    "waist_hip_ratio",
}


def zero_morphs() -> dict[str, float]:
    values = {name: 0.0 for name in MORPH_NAMES}
    for name in BIPOLAR:
        if name in values:
            values[name] = 0.5
    return values


def normalize_morphs(raw: dict | None) -> dict[str, float]:
    values = dict(MORPH_DEFAULTS)
    if not raw:
        return values
    for name in MORPH_NAMES:
        if name in raw:
            values[name] = clamp01(raw[name])
    return values


@dataclass
class BuiltMesh:
    name: str
    source_positions: list[float]
    positions: list[float]
    normals: list[float]
    uvs: list[float]
    indices: list[int]
    morphs: dict[str, list[float]]
    material: str
    outfit_layer: bool
    pivot: tuple[float, float, float] = (0.0, 0.9, 0.0)


@dataclass
class MeshAccum:
    positions: list[float] = field(default_factory=list)
    uvs: list[float] = field(default_factory=list)
    indices: list[int] = field(default_factory=list)


def _push(mesh: MeshAccum, x: float, y: float, z: float, u: float, v: float) -> int:
    index = len(mesh.positions) // 3
    mesh.positions.extend((x, y, z))
    mesh.uvs.extend((u, v))
    return index


def add_loft(mesh: MeshAccum, rings: list[dict], segs: int, cap_start: bool, cap_end: bool) -> None:
    start = len(mesh.positions) // 3
    for r, ring in enumerate(rings):
        v = 0.0 if len(rings) == 1 else r / (len(rings) - 1)
        for s in range(segs + 1):
            u = s / segs
            angle = u * math.pi * 2.0
            x = ring["cx"] + math.cos(angle) * ring["rx"]
            z = ring["cz"] + math.sin(angle) * ring["rz"]
            _push(mesh, x, ring["cy"], z, u, v)
    stride = segs + 1
    for r in range(len(rings) - 1):
        for s in range(segs):
            a = start + r * stride + s
            b = a + 1
            c = a + stride
            d = c + 1
            mesh.indices.extend((a, c, b, b, c, d))
    if cap_start:
        ring = rings[0]
        center = _push(mesh, ring["cx"], ring["cy"], ring["cz"], 0.5, 0.0)
        for s in range(segs):
            mesh.indices.extend((center, start + s + 1, start + s))
    if cap_end:
        last = rings[-1]
        ring_start = start + (len(rings) - 1) * stride
        center = _push(mesh, last["cx"], last["cy"], last["cz"], 0.5, 1.0)
        for s in range(segs):
            mesh.indices.extend((center, ring_start + s, ring_start + s + 1))


def add_sphere(
    mesh: MeshAccum,
    cx: float,
    cy: float,
    cz: float,
    rx: float,
    ry: float,
    rz: float,
    segs: int,
    rings: int,
) -> None:
    start = len(mesh.positions) // 3
    for r in range(rings + 1):
        v = r / rings
        phi = v * math.pi
        sy = math.cos(phi)
        sr = math.sin(phi)
        for s in range(segs + 1):
            u = s / segs
            theta = u * math.pi * 2.0
            x = cx + math.cos(theta) * sr * rx
            y = cy + sy * ry
            z = cz + math.sin(theta) * sr * rz
            _push(mesh, x, y, z, u, v)
    stride = segs + 1
    for r in range(rings):
        for s in range(segs):
            a = start + r * stride + s
            b = a + 1
            c = a + stride
            d = c + 1
            mesh.indices.extend((a, c, b, b, c, d))


def compute_normals(positions: list[float], indices: list[int]) -> list[float]:
    normals = [0.0] * len(positions)
    for i in range(0, len(indices), 3):
        ia = indices[i] * 3
        ib = indices[i + 1] * 3
        ic = indices[i + 2] * 3
        ax, ay, az = positions[ia], positions[ia + 1], positions[ia + 2]
        bx, by, bz = positions[ib], positions[ib + 1], positions[ib + 2]
        cx, cy, cz = positions[ic], positions[ic + 1], positions[ic + 2]
        e1x, e1y, e1z = bx - ax, by - ay, bz - az
        e2x, e2y, e2z = cx - ax, cy - ay, cz - az
        nx = e1y * e2z - e1z * e2y
        ny = e1z * e2x - e1x * e2z
        nz = e1x * e2y - e1y * e2x
        for idx in (ia, ib, ic):
            normals[idx] += nx
            normals[idx + 1] += ny
            normals[idx + 2] += nz
    for i in range(0, len(normals), 3):
        length = math.sqrt(normals[i] ** 2 + normals[i + 1] ** 2 + normals[i + 2] ** 2) or 1.0
        normals[i] /= length
        normals[i + 1] /= length
        normals[i + 2] /= length
    return normals


def region_of(name: str, x: float, y: float) -> str:
    if "hair" in name or "head" in name or "hood" in name or "eye" in name:
        return "head"
    if "neck" in name:
        return "neck"
    if "hand" in name:
        return "handL" if x < 0 else "handR"
    if "fore" in name:
        return "foreL" if x < 0 else "foreR"
    if "upper_arm" in name or "sleeve" in name:
        return "armL" if x < 0 else "armR"
    if "foot" in name or "shoe" in name:
        return "footL" if x < 0 else "footR"
    if "calf" in name or "shin" in name:
        return "calfL" if x < 0 else "calfR"
    if "thigh" in name or "pant" in name:
        if y > 0.42:
            return "thighL" if x < 0 else "thighR"
        return "calfL" if x < 0 else "calfR"
    if y > 1.28:
        return "chest"
    if y > 1.05:
        return "belly"
    if y > 0.82:
        return "pelvis"
    return "torso"


def apply_morphs(name: str, positions: list[float], morphs: dict[str, float]) -> list[float]:
    out = [0.0] * len(positions)
    height_t = morphs["height"]
    target_h = HEIGHT_M["at_0"] + (HEIGHT_M["at_1"] - HEIGHT_M["at_0"]) * height_t
    height_scale = target_h / REF_HEIGHT
    limb = morphs["limb_length"] * 0.16
    gender = morphs["gender"]
    age = morphs["age"]
    fat = morphs["weight"]
    muscle = morphs["muscle"]
    belly = morphs["belly"]
    shoulder = morphs["shoulder"]
    hip = morphs["hip"]
    slouch = morphs["posture_slouch"]
    chest = (morphs.get("chest_volume", 0.5) - 0.5) * 2.0
    bust = (morphs.get("bust_size", 0.5) - 0.5) * 2.0
    pec = (morphs.get("pectoral_definition", 0.5) - 0.5) * 2.0
    rib = (morphs.get("ribcage_width", 0.5) - 0.5) * 2.0
    whr = (morphs.get("waist_hip_ratio", 0.5) - 0.5) * 2.0

    for i in range(0, len(positions), 3):
        x, y, z = positions[i], positions[i + 1], positions[i + 2]
        region = region_of(name, x, y)
        side = -1.0 if x < 0 else 1.0
        ax = abs(x)

        torso_like = region in {"chest", "torso"} or any(
            token in name for token in ("torso", "shirt", "jacket", "coat", "hoodie")
        )
        if torso_like:
            x *= 1 + fat * 0.38 + muscle * 0.12 - gender * 0.06
            z *= 1 + fat * 0.42 + muscle * 0.14
            if y > 1.22:
                x *= 1 + shoulder * 0.28 + muscle * 0.14 + (1 - gender) * 0.16
            if y < 1.12:
                x *= 1 + gender * 0.12
            if 1.28 < y < 1.46 and z > 0:
                z += gender * 0.055 + muscle * 0.03
            if 1.12 < y < 1.42:
                band = max(0.0, 1.0 - abs(y - 1.28) / 0.16)
                x *= 1.0 + chest * 0.08 * band + (rib * 0.10 * band if ax < 0.20 else 0.0)
                z *= 1.0 + chest * 0.10 * band
                if z > 0.02 and 1.22 < y < 1.34 and 0.03 < ax < 0.12:
                    z += bust * 0.045 * band + pec * 0.018 * band
                if z > 0.02 and ax < 0.025 and 1.22 < y < 1.34:
                    z -= pec * 0.012 * band
            if 0.98 < y < 1.16 and ax < 0.18:
                waist_band = max(0.0, 1.0 - abs(y - 1.07) / 0.09)
                x *= 1.0 + whr * 0.10 * waist_band

        torso_mesh = any(
            token in name
            for token in ("torso", "tee", "shirt", "jacket", "hoodie", "tank", "trench", "briefs", "coat")
        )
        if torso_mesh and 1.02 < y < 1.24 and ax < 0.18:
            falloff = max(0.0, 1.0 - abs(y - 1.12) / 0.12)
            if z > -0.01:
                z += (belly * 0.11 + fat * 0.03) * falloff
            x *= 1 + (belly * 0.1 + fat * 0.04) * falloff

        if region == "pelvis" or "pelvis" in name or "short" in name:
            x *= 1 + hip * 0.32 + gender * 0.14 + fat * 0.16
            z *= 1 + hip * 0.16 + fat * 0.18

        if region.startswith(("arm", "fore", "hand")):
            radial = 1 + fat * 0.32 + muscle * 0.26
            cx = side * (0.2 + shoulder * 0.04)
            x = cx + (x - cx) * radial
            z *= radial
            shoulder_y = 1.38
            y = shoulder_y + (y - shoulder_y) * (1 + limb)
            x += side * shoulder * 0.035

        if region.startswith(("thigh", "calf", "foot")):
            extra = hip * 0.12 + gender * 0.08 if region.startswith("thigh") else 0.0
            radial = 1 + fat * 0.34 + muscle * 0.2 + extra
            cx = side * 0.09
            x = cx + (x - cx) * radial
            z *= radial
            hip_y = 0.9
            y = hip_y + (y - hip_y) * (1 + limb * 1.15)

        if region in {"head", "neck"}:
            x *= 1 + fat * 0.08 + age * 0.02
            z *= 1 + fat * 0.06
            y += age * -0.01
            if region == "head" and z > 0.04 and y < 1.62:
                z += 0.012
            if age > 0:
                y -= age * 0.015 * max(0.0, 1.7 - y)

        y *= height_scale
        x *= 0.98 + height_scale * 0.02

        if slouch > 0 and y > 0.9 * height_scale:
            t = min(1.0, (y - 0.9 * height_scale) / (0.8 * height_scale))
            z += slouch * 0.2 * t * t
            y -= slouch * 0.08 * t
            if region == "head":
                z += slouch * 0.07

        if age > 0.55 and region.startswith(("arm", "thigh", "calf")):
            thin = 1 - (age - 0.55) * 0.12
            x *= thin

        out[i] = x
        out[i + 1] = y
        out[i + 2] = z
    return out


def inflate(positions: list[float], normals: list[float], amount: float) -> list[float]:
    out = [0.0] * len(positions)
    for i in range(0, len(positions), 3):
        out[i] = positions[i] + normals[i] * amount
        out[i + 1] = positions[i + 1] + normals[i + 1] * amount
        out[i + 2] = positions[i + 2] + normals[i + 2] * amount
    return out


def build_morph_targets(name: str, source: list[float]) -> dict[str, list[float]]:
    zero = zero_morphs()
    base = apply_morphs(name, source, zero)
    morphs: dict[str, list[float]] = {}
    for morph_name in MORPH_NAMES:
        posed = dict(zero)
        posed[morph_name] = 1.0
        deformed = apply_morphs(name, source, posed)
        morphs[morph_name] = [deformed[i] - base[i] for i in range(len(source))]
    return morphs


def pivot_for(name: str) -> tuple[float, float, float]:
    if any(token in name for token in ("head", "hair", "hood")):
        return (0.0, 1.56, 0.0)
    if "neck" in name:
        return (0.0, 1.5, 0.0)
    if "upper_arm_L" in name or "sleeve_L" in name:
        return (-0.168, 1.4, 0.0)
    if "upper_arm_R" in name or "sleeve_R" in name:
        return (0.168, 1.4, 0.0)
    if "fore_L" in name:
        return (-0.172, 1.12, 0.0)
    if "fore_R" in name:
        return (0.172, 1.12, 0.0)
    if "hand_L" in name:
        return (-0.174, 0.86, 0.0)
    if "hand_R" in name:
        return (0.174, 0.86, 0.0)
    if "thigh_L" in name:
        return (-0.09, 0.9, 0.0)
    if "thigh_R" in name:
        return (0.09, 0.9, 0.0)
    if "calf_L" in name:
        return (-0.09, 0.5, 0.0)
    if "calf_R" in name:
        return (0.09, 0.5, 0.0)
    if "foot_L" in name:
        return (-0.09, 0.1, 0.0)
    if "foot_R" in name:
        return (0.09, 0.1, 0.0)
    return (0.0, 0.9, 0.0)


def finish_mesh(
    name: str,
    raw: MeshAccum,
    material: str,
    outfit_layer: bool,
    inflate_amount: float = 0.0,
) -> BuiltMesh:
    positions = list(raw.positions)
    indices = list(raw.indices)
    normals = compute_normals(positions, indices)
    if inflate_amount > 0:
        positions = inflate(positions, normals, inflate_amount)
        normals = compute_normals(positions, indices)
    base = apply_morphs(name, positions, zero_morphs())
    return BuiltMesh(
        name=name,
        source_positions=positions,
        positions=base,
        normals=compute_normals(base, indices),
        uvs=list(raw.uvs),
        indices=indices,
        morphs=build_morph_targets(name, positions),
        material=material,
        outfit_layer=outfit_layer,
        pivot=pivot_for(name),
    )


def torso_rings(extra: float = 0.0) -> list[dict]:
    return [
        {"cx": 0, "cy": 0.9, "cz": 0, "rx": 0.13 + extra, "rz": 0.1 + extra},
        {"cx": 0, "cy": 0.98, "cz": 0.005, "rx": 0.145 + extra, "rz": 0.108 + extra},
        {"cx": 0, "cy": 1.08, "cz": 0.01, "rx": 0.132 + extra, "rz": 0.1 + extra},
        {"cx": 0, "cy": 1.18, "cz": 0.012, "rx": 0.128 + extra, "rz": 0.098 + extra},
        {"cx": 0, "cy": 1.28, "cz": 0.01, "rx": 0.15 + extra, "rz": 0.108 + extra},
        {"cx": 0, "cy": 1.38, "cz": 0.004, "rx": 0.188 + extra, "rz": 0.112 + extra},
        {"cx": 0, "cy": 1.46, "cz": 0, "rx": 0.17 + extra, "rz": 0.1 + extra},
        {"cx": 0, "cy": 1.5, "cz": 0, "rx": 0.07 + extra * 0.4, "rz": 0.06 + extra * 0.4},
    ]


def limb_rings(x: float, y0: float, y1: float, r0: float, r1: float, z: float = 0.0, count: int = 6) -> list[dict]:
    rings = []
    for i in range(count):
        t = i / (count - 1)
        y = y0 + (y1 - y0) * t
        r = r0 + (r1 - r0) * t
        rings.append({"cx": x, "cy": y, "cz": z, "rx": r, "rz": r * 0.92})
    return rings


def build_body() -> list[BuiltMesh]:
    meshes: list[BuiltMesh] = []
    torso = MeshAccum()
    add_loft(torso, torso_rings(), SEGS, True, False)
    meshes.append(finish_mesh("body_torso", torso, "skin", False))

    neck = MeshAccum()
    add_loft(
        neck,
        [
            {"cx": 0, "cy": 1.49, "cz": 0, "rx": 0.048, "rz": 0.046},
            {"cx": 0, "cy": 1.56, "cz": 0.004, "rx": 0.044, "rz": 0.042},
        ],
        SEGS,
        False,
        False,
    )
    meshes.append(finish_mesh("body_neck", neck, "skin", False))

    head = MeshAccum()
    add_sphere(head, 0, 1.64, 0.01, 0.092, 0.112, 0.1, 20, 14)
    meshes.append(finish_mesh("body_head", head, "skin", False))

    hair = MeshAccum()
    add_loft(
        hair,
        [
            {"cx": 0, "cy": 1.67, "cz": -0.06, "rx": 0.086, "rz": 0.05},
            {"cx": 0, "cy": 1.72, "cz": -0.045, "rx": 0.092, "rz": 0.062},
            {"cx": 0, "cy": 1.76, "cz": -0.025, "rx": 0.055, "rz": 0.042},
            {"cx": 0, "cy": 1.782, "cz": -0.012, "rx": 0.016, "rz": 0.014},
        ],
        16,
        False,
        True,
    )
    meshes.append(finish_mesh("body_hair", hair, "hair", False))

    for side, tag in ((-1, "L"), (1, "R")):
        eye = MeshAccum()
        add_sphere(eye, side * 0.034, 1.658, 0.098, 0.016, 0.012, 0.01, 10, 8)
        meshes.append(finish_mesh(f"body_eye_{tag}", eye, "hair", False))

    for side, tag in ((-1, "L"), (1, "R")):
        upper = MeshAccum()
        add_loft(upper, limb_rings(side * 0.168, 1.43, 1.12, 0.052, 0.044), 14, True, False)
        meshes.append(finish_mesh(f"body_upper_arm_{tag}", upper, "skin", False))

        fore = MeshAccum()
        add_loft(fore, limb_rings(side * 0.172, 1.12, 0.86, 0.04, 0.032), 14, False, False)
        meshes.append(finish_mesh(f"body_fore_{tag}", fore, "skin", False))

        hand = MeshAccum()
        add_sphere(hand, side * 0.174, 0.81, 0.01, 0.03, 0.044, 0.02, 12, 8)
        meshes.append(finish_mesh(f"body_hand_{tag}", hand, "skin", False))

        thigh = MeshAccum()
        add_loft(thigh, limb_rings(side * 0.09, 0.9, 0.5, 0.07, 0.052), 14, True, False)
        meshes.append(finish_mesh(f"body_thigh_{tag}", thigh, "skin", False))

        calf = MeshAccum()
        add_loft(calf, limb_rings(side * 0.09, 0.5, 0.1, 0.05, 0.034), 14, False, False)
        meshes.append(finish_mesh(f"body_calf_{tag}", calf, "skin", False))

        foot = MeshAccum()
        add_loft(
            foot,
            [
                {"cx": side * 0.09, "cy": 0.08, "cz": 0.01, "rx": 0.038, "rz": 0.05},
                {"cx": side * 0.09, "cy": 0.035, "cz": 0.05, "rx": 0.04, "rz": 0.09},
                {"cx": side * 0.09, "cy": 0.02, "cz": 0.07, "rx": 0.036, "rz": 0.1},
            ],
            12,
            True,
            True,
        )
        meshes.append(finish_mesh(f"body_foot_{tag}", foot, "skin", False))
    return meshes


def cloth_from_body(body: BuiltMesh, name: str, material: str, amount: float) -> BuiltMesh:
    source_normals = compute_normals(body.source_positions, body.indices)
    inflated = inflate(body.source_positions, source_normals, amount)
    raw = MeshAccum(positions=list(inflated), uvs=list(body.uvs), indices=list(body.indices))
    cloth = finish_mesh(name, raw, material, True, 0.0)
    cloth.pivot = body.pivot
    return cloth


def _named(meshes: Iterable[BuiltMesh], names: list[str]) -> list[BuiltMesh]:
    lookup = {mesh.name: mesh for mesh in meshes}
    return [lookup[name] for name in names]


def build_character_meshes(outfit: str) -> list[BuiltMesh]:
    if outfit not in OUTFITS:
        raise ValueError(f"Unknown outfit: {outfit}")
    body = build_body()
    clothes: list[BuiltMesh] = []
    torso = next(mesh for mesh in body if mesh.name == "body_torso")
    arms = _named(body, ["body_upper_arm_L", "body_upper_arm_R", "body_fore_L", "body_fore_R"])
    legs = _named(body, ["body_thigh_L", "body_thigh_R", "body_calf_L", "body_calf_R"])
    feet = _named(body, ["body_foot_L", "body_foot_R"])
    thighs = _named(body, ["body_thigh_L", "body_thigh_R"])

    if outfit == "minimal_base":
        briefs = MeshAccum()
        add_loft(
            briefs,
            [
                {"cx": 0, "cy": 0.9, "cz": 0, "rx": 0.142, "rz": 0.112},
                {"cx": 0, "cy": 0.98, "cz": 0.004, "rx": 0.15, "rz": 0.116},
                {"cx": 0, "cy": 1.05, "cz": 0.006, "rx": 0.138, "rz": 0.108},
            ],
            SEGS,
            True,
            False,
        )
        clothes.append(finish_mesh("cloth_briefs", briefs, "cloth", True, 0.008))

    if outfit == "casual_tee_jeans":
        clothes.append(cloth_from_body(torso, "cloth_tee", "shirt", 0.016))
        clothes.append(cloth_from_body(arms[0], "cloth_tee_sleeve_L", "shirt", 0.014))
        clothes.append(cloth_from_body(arms[1], "cloth_tee_sleeve_R", "shirt", 0.014))
        for leg in legs:
            clothes.append(cloth_from_body(leg, f"cloth_jeans_{leg.name}", "cloth", 0.014))
        for foot in feet:
            clothes.append(cloth_from_body(foot, f"cloth_shoe_{foot.name}", "shoe", 0.012))

    if outfit == "business_suit":
        clothes.append(cloth_from_body(torso, "cloth_shirt", "shirt", 0.012))
        clothes.append(cloth_from_body(torso, "cloth_jacket", "cloth", 0.024))
        for arm in arms:
            clothes.append(cloth_from_body(arm, f"cloth_jacket_{arm.name}", "cloth", 0.02))
        for leg in legs:
            clothes.append(cloth_from_body(leg, f"cloth_trousers_{leg.name}", "cloth", 0.014))
        for foot in feet:
            clothes.append(cloth_from_body(foot, f"cloth_shoe_{foot.name}", "shoe", 0.012))

    if outfit == "hoodie_joggers":
        clothes.append(cloth_from_body(torso, "cloth_hoodie", "cloth", 0.026))
        for arm in arms:
            clothes.append(cloth_from_body(arm, f"cloth_hoodie_{arm.name}", "cloth", 0.022))
        hood = next(mesh for mesh in body if mesh.name == "body_head")
        clothes.append(cloth_from_body(hood, "cloth_hood", "cloth", 0.028))
        for leg in legs:
            clothes.append(cloth_from_body(leg, f"cloth_jogger_{leg.name}", "cloth", 0.016))
        for foot in feet:
            clothes.append(cloth_from_body(foot, f"cloth_shoe_{foot.name}", "shoe", 0.012))

    if outfit == "sport_set":
        clothes.append(cloth_from_body(torso, "cloth_tank", "shirt", 0.014))
        for leg in thighs:
            clothes.append(cloth_from_body(leg, f"cloth_short_{leg.name}", "cloth", 0.013))
        for foot in feet:
            clothes.append(cloth_from_body(foot, f"cloth_shoe_{foot.name}", "shoe", 0.012))

    if outfit == "trench_coat":
        clothes.append(cloth_from_body(torso, "cloth_trench_shirt", "shirt", 0.012))
        clothes.append(cloth_from_body(torso, "cloth_trench", "cloth", 0.03))
        for arm in arms:
            clothes.append(cloth_from_body(arm, f"cloth_trench_{arm.name}", "cloth", 0.024))
        skirt = MeshAccum()
        add_loft(
            skirt,
            [
                {"cx": 0, "cy": 0.92, "cz": 0, "rx": 0.17, "rz": 0.13},
                {"cx": 0, "cy": 0.7, "cz": 0.01, "rx": 0.2, "rz": 0.15},
                {"cx": 0, "cy": 0.48, "cz": 0.015, "rx": 0.22, "rz": 0.16},
            ],
            SEGS,
            False,
            False,
        )
        clothes.append(finish_mesh("cloth_trench_skirt", skirt, "cloth", True, 0.01))
        for leg in legs:
            clothes.append(cloth_from_body(leg, f"cloth_trench_pant_{leg.name}", "cloth", 0.014))
        for foot in feet:
            clothes.append(cloth_from_body(foot, f"cloth_shoe_{foot.name}", "shoe", 0.012))

    return [*body, *clothes]


def apply_morph_state(mesh: BuiltMesh, morphs: dict[str, float]) -> list[float]:
    out = list(mesh.positions)
    for name in MORPH_NAMES:
        weight = morphs[name]
        signed = (weight - 0.5) * 2.0 if name in BIPOLAR else weight
        if not signed:
            continue
        delta = mesh.morphs[name]
        for i, value in enumerate(delta):
            out[i] += value * signed
    return out


def morph_delta_magnitude(mesh: BuiltMesh, morph: str) -> float:
    return sum(abs(value) for value in mesh.morphs[morph])


def is_body_part_visible(outfit: str, name: str) -> bool:
    if not name.startswith("body_"):
        return True
    if any(token in name for token in ("head", "hair", "eye", "neck", "hand")):
        return True
    if outfit == "minimal_base":
        return True
    if "torso" in name or "foot" in name:
        return False
    if outfit == "sport_set":
        return any(token in name for token in ("upper_arm", "fore", "calf"))
    if outfit == "casual_tee_jeans":
        return "fore" in name
    return False
