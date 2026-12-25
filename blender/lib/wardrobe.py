"""Parametric, era-spanning wardrobe skinned to the GNM anatomical rig."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .business_sleeve import business_top_faces
from .chiton_lower import SPEC as CHITON_LOWER_SPEC, build_chiton_lower

REPO_ROOT = Path(__file__).resolve().parents[2]
WARDROBE_SPEC = json.loads((REPO_ROOT / "schema" / "wardrobe.json").read_text(encoding="utf-8"))

HAIR_STYLES = tuple(WARDROBE_SPEC["hair_styles"])
BEARD_STYLES = tuple(WARDROBE_SPEC["beard_styles"])
PRESETS = tuple(WARDROBE_SPEC["presets"])
ACCESSORIES = tuple(WARDROBE_SPEC["accessories"])
FABRICS = WARDROBE_SPEC["fabrics"]
METALS = WARDROBE_SPEC["metals"]
UNCLAD_PRESETS = tuple(WARDROBE_SPEC.get("unclad_presets", ("none", "anatomical_figure")))
CLASSICAL_DRAPES = tuple(WARDROBE_SPEC.get("classical_drapes", ()))
HEM_TRIM_EXCLUDED_PRESETS = frozenset(WARDROBE_SPEC["hem_trim_excluded_presets"])
MODESTY_MODES = tuple(WARDROBE_SPEC.get("modesty_modes", ("classical", "youtube_safe")))
# Experimental scope is Greek chiton only; the old shell is available to the
# matched diagnostic, not a new public wardrobe API.
CHITON_LOWER_EXPERIMENT = True


def resolve_modesty_mode(character: dict, wardrobe: dict | None = None) -> str:
    incoming = dict(character.get("wardrobe") or {})
    flagged = [
        incoming.get("modesty_mode"),
        incoming.get("safe_mode"),
        character.get("modesty_mode"),
        character.get("safe_mode"),
        (wardrobe or {}).get("modesty_mode"),
        (wardrobe or {}).get("safe_mode"),
    ]
    if "youtube_safe" in flagged:
        return "youtube_safe"
    for raw in flagged:
        if raw in MODESTY_MODES:
            return raw
    return "classical"


def resolve_wardrobe(character: dict) -> dict:
    preset = character.get("outfit") or character.get("wardrobe", {}).get("preset") or "casual_tee_jeans"
    if preset not in PRESETS:
        preset = "casual_tee_jeans"
    resolved = dict(WARDROBE_SPEC["defaults"])
    resolved.update(WARDROBE_SPEC["preset_defaults"].get(preset, {}))
    incoming = dict(character.get("wardrobe") or {})
    if incoming.get("fold_depth") is not None and incoming.get("drape") is None:
        incoming["drape"] = incoming["fold_depth"]
    resolved.update({k: v for k, v in incoming.items() if v is not None})
    resolved["preset"] = preset
    preset_primary = WARDROBE_SPEC["preset_defaults"].get(preset, {}).get("primary")
    if "primary" in incoming:
        resolved["primary"] = incoming["primary"]
    elif preset_primary:
        resolved["primary"] = preset_primary
    elif character.get("outfit_color"):
        resolved["primary"] = character["outfit_color"]
    metal = resolved.get("metal", "gold")
    if metal in METALS and "accessory_color" not in incoming:
        resolved["accessory_color"] = METALS[metal]
    resolved["hem_length"] = float(np.clip(resolved.get("hem_length", 0.55), 0.0, 1.0))
    resolved["sleeve_length"] = float(np.clip(resolved.get("sleeve_length", 0.35), 0.0, 1.0))
    resolved["drape"] = float(np.clip(resolved.get("drape", 0.45), 0.0, 1.0))
    resolved["fold_depth"] = resolved["drape"]
    mode = resolve_modesty_mode(character, resolved)
    resolved["modesty_mode"] = mode
    resolved["safe_mode"] = mode
    accessories = resolved.get("accessories") or []
    resolved["accessories"] = [name for name in accessories if name in ACCESSORIES]
    if preset in UNCLAD_PRESETS:
        resolved["accessories"] = []
    if resolved.get("fabric") not in FABRICS:
        resolved["fabric"] = "cotton"
    gait = character.get("gait") or {}
    resolved["cane_hand"] = gait.get("cane_hand") or ("left" if gait.get("limp_side") == "right" else "right")
    return resolved


def _card(origin, direction, normal, length, width):
    tangent = direction / max(float(np.linalg.norm(direction)), 1e-6)
    side = np.cross(normal, tangent)
    if float(np.linalg.norm(side)) < 1e-5:
        side = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    side = side / max(float(np.linalg.norm(side)), 1e-6)
    hw = width * 0.5
    positions = np.stack(
        [
            origin - side * hw,
            origin + side * hw,
            origin + tangent * length + side * hw * 0.35,
            origin + tangent * length - side * hw * 0.35,
        ]
    ).astype(np.float32)
    indices = np.array([0, 1, 2, 0, 2, 3], dtype=np.uint32)
    return positions, indices


def scalp_mask(positions, head_mask):
    """Crown, temples, and nape. The forehead and face stay clear."""
    y = positions[:, 1]
    z = positions[:, 2]
    x = np.abs(positions[:, 0])
    crown = head_mask & (y > 1.605) & (z < 0.072)
    nape = head_mask & (y > 1.515) & (z < 0.015)
    temples = head_mask & (y > 1.555) & (x > 0.052) & (z < 0.048)
    return crown | nape | temples


def build_hair(positions, normals, head_mask, style, density=1.0):
    scalp = np.where(scalp_mask(positions, head_mask))[0]
    if scalp.size == 0:
        return np.zeros((0, 3), np.float32), np.zeros((0,), np.uint32), np.zeros((0,), np.int32)
    step = {"short_textured": 2, "medium_layered": 2, "ponytail_bob": 2}.get(style, 2)
    step = max(1, int(round(step / max(0.45, density))))
    length = {"short_textured": 0.028, "medium_layered": 0.072, "ponytail_bob": 0.055}.get(style, 0.04)
    width = 0.016 if style == "short_textured" else 0.018
    verts, faces, sources = [], [], []
    cursor = 0
    centroid = positions[scalp].mean(axis=0)
    for vi in scalp[::step]:
        origin = positions[vi] + normals[vi] * 0.006
        if style == "ponytail_bob" and positions[vi, 2] < -0.01:
            direction = np.array([0.0, -0.28, -1.0], dtype=np.float32)
            card_len = 0.14
        elif style == "medium_layered":
            direction = np.array(
                [
                    (positions[vi, 0] - centroid[0]) * 0.35,
                    -0.42,
                    min(-0.18, positions[vi, 2] - centroid[2] - 0.35),
                ],
                dtype=np.float32,
            )
            card_len = length
        else:
            # Short hair lies back along the skull instead of standing up.
            direction = normals[vi] * 0.18 + np.array([0.0, -0.08, -0.72], dtype=np.float32)
            card_len = length
        card_v, card_i = _card(origin, direction, normals[vi], card_len, width)
        verts.append(card_v)
        faces.append(card_i + cursor)
        sources.extend([int(vi)] * 4)
        cursor += 4
    if not verts:
        return np.zeros((0, 3), np.float32), np.zeros((0,), np.uint32), np.zeros((0,), np.int32)
    return np.concatenate(verts, axis=0), np.concatenate(faces, axis=0), np.asarray(sources, dtype=np.int32)


def build_beard(positions, normals, masks, style, density):
    if style == "none" or density <= 0.01:
        empty = np.zeros((0, 3), np.float32), np.zeros((0,), np.uint32), np.zeros((0,), np.int32)
        return empty
    skin = masks["skin"]
    y = positions[:, 1]
    z = positions[:, 2]
    jaw = skin & (y > 1.455) & (y < 1.535) & (z > 0.03)
    lip = skin & (y > 1.525) & (y < 1.555) & (z > 0.08) & (np.abs(positions[:, 0]) < 0.035)
    if style == "mustache":
        region, length, step = lip, 0.012, 4
    elif style == "stubble":
        region, length, step = jaw | lip, 0.006, 5
    elif style == "boxed":
        region, length, step = jaw, 0.016, 4
    else:
        region, length, step = jaw | lip, 0.028, 3
    idx = np.where(region)[0]
    step = max(2, int(step / max(0.3, density)))
    verts, faces, sources = [], [], []
    cursor = 0
    for vi in idx[::step]:
        origin = positions[vi] + normals[vi] * 0.002
        direction = normals[vi] * 0.4 + np.array([0.0, -0.6, 0.15], dtype=np.float32)
        card_v, card_i = _card(origin, direction, normals[vi], length, 0.007)
        verts.append(card_v)
        faces.append(card_i + cursor)
        sources.extend([int(vi)] * 4)
        cursor += 4
    if not verts:
        return np.zeros((0, 3), np.float32), np.zeros((0,), np.uint32), np.zeros((0,), np.int32)
    return np.concatenate(verts, axis=0), np.concatenate(faces, axis=0), np.asarray(sources, dtype=np.int32)


def _layer(name, positions, indices, skin_index, skin_weight, material, color_key, fabric):
    return {
        "name": name,
        "positions": positions.astype(np.float32),
        "indices": indices.astype(np.uint32),
        "skin_index": skin_index.astype(np.uint16),
        "skin_weight": skin_weight.astype(np.float32),
        "material": material,
        "color_key": color_key,
        "fabric": fabric,
    }


def _extract_shell(positions, indices, skin_mask, pred, offset, skin_index, skin_weight, normals=None, min_normal_y=None, face_mask=None):
    tris = indices.reshape(-1, 3)
    if face_mask is None:
        centroids = positions[tris].mean(axis=1)
        face_mask = pred(centroids)
    sel = skin_mask[tris].all(axis=1) & face_mask
    if min_normal_y is not None and normals is not None:
        face_normals = normals[tris].mean(axis=1)
        lengths = np.maximum(np.linalg.norm(face_normals, axis=1), 1e-6)
        sel = sel & ((face_normals[:, 1] / lengths) > min_normal_y)
    if not np.any(sel):
        return None
    used = np.unique(tris[sel])
    remap = -np.ones(positions.shape[0], dtype=np.int32)
    remap[used] = np.arange(used.size)
    if normals is not None:
        nrm = normals[used]
        lens = np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-6)
        cloth = positions[used] + nrm / lens * offset
    else:
        center = positions.mean(axis=0)
        direction = positions[used] - center
        lens = np.maximum(np.linalg.norm(direction, axis=1, keepdims=True), 1e-6)
        cloth = positions[used] + direction / lens * offset
    return cloth, remap[tris[sel]].reshape(-1), skin_index[used], skin_weight[used], used


def _skirt_mesh(center, y_top, y_bot, rx_top, rz_top, rx_bot, rz_bot, segs, stacks, pleat, skin_index_row, skin_weight_row):
    verts = []
    for i in range(stacks + 1):
        v = i / stacks
        y = y_top + (y_bot - y_top) * v
        rx = rx_top + (rx_bot - rx_top) * v
        rz = rz_top + (rz_bot - rz_top) * v
        for j in range(segs):
            a = (j / segs) * np.pi * 2.0
            fold = 1.0 + pleat * 0.10 * np.sin(a * 9.0 + v * 4.0)
            drop = pleat * 0.012 * np.sin(a * 5.0 + v * 3.0)
            verts.append(
                [
                    center[0] + np.cos(a) * rx * fold,
                    y - drop,
                    center[2] + np.sin(a) * rz * fold,
                ]
            )
    verts = np.asarray(verts, dtype=np.float32)
    faces = []
    for i in range(stacks):
        for j in range(segs):
            a = i * segs + j
            b = i * segs + (j + 1) % segs
            c = (i + 1) * segs + j
            d = (i + 1) * segs + (j + 1) % segs
            faces.extend([a, c, b, b, c, d])
    n = verts.shape[0]
    skin_i = np.repeat(skin_index_row[None, :], n, axis=0)
    skin_w = np.repeat(skin_weight_row[None, :], n, axis=0)
    return verts, np.asarray(faces, dtype=np.uint32), skin_i, skin_w


def _band_points(points, y, half, x_limit=None, side=0.0, y_min=None, y_max=None, z_min=None, z_max=None):
    mask = np.abs(points[:, 1] - y) <= half if y_min is None else (points[:, 1] >= y_min) & (points[:, 1] <= y_max)
    if x_limit is not None:
        mask &= np.abs(points[:, 0]) <= x_limit
    if side:
        mask &= points[:, 0] * side > 0.08
    if z_min is not None:
        mask &= points[:, 2] >= z_min
    if z_max is not None:
        mask &= points[:, 2] <= z_max
    return points[mask]


def _ellipse(points, margin):
    """Axis-aligned ellipse that clears a body slice, plus a cloth margin."""
    if points.shape[0] == 0:
        return 0.0, 0.0, 0.08 + margin, 0.08 + margin
    cx = 0.5 * (float(points[:, 0].min()) + float(points[:, 0].max()))
    cz = 0.5 * (float(points[:, 2].min()) + float(points[:, 2].max()))
    rx = 0.5 * (float(points[:, 0].max()) - float(points[:, 0].min())) + margin
    rz = 0.5 * (float(points[:, 2].max()) - float(points[:, 2].min())) + margin
    return cx, cz, max(rx, 0.02), max(rz, 0.02)


def _ring_mesh(center, radius_x, radius_z, y0, y1, segs, stacks, pleat, skin_index_row, skin_weight_row):
    verts = []
    for i in range(stacks + 1):
        v = i / stacks
        y = y0 + (y1 - y0) * v
        for j in range(segs):
            a = (j / segs) * np.pi * 2.0
            fold = 1.0 + pleat * 0.08 * np.sin(a * 10.0)
            verts.append(
                [
                    center[0] + np.cos(a) * radius_x * fold,
                    y,
                    center[2] + np.sin(a) * radius_z * fold,
                ]
            )
    verts = np.asarray(verts, dtype=np.float32)
    faces = []
    for i in range(stacks):
        for j in range(segs):
            a = i * segs + j
            b = i * segs + (j + 1) % segs
            c = (i + 1) * segs + j
            d = (i + 1) * segs + (j + 1) % segs
            faces.extend([a, c, b, b, c, d])
    n = verts.shape[0]
    skin_i = np.repeat(skin_index_row[None, :], n, axis=0)
    skin_w = np.repeat(skin_weight_row[None, :], n, axis=0)
    return verts, np.asarray(faces, dtype=np.uint32), skin_i, skin_w


def _joint_skin(joint_id: int):
    return np.array([joint_id, 0, 0, 0], dtype=np.uint16), np.array([1, 0, 0, 0], dtype=np.float32)


def _nearest_joint_skin(points, bind, names, prefer):
    ids = [names.index(n) for n in prefer if n in names]
    skin_i = np.zeros((points.shape[0], 4), dtype=np.uint16)
    skin_w = np.zeros((points.shape[0], 4), dtype=np.float32)
    for i, p in enumerate(points):
        dist = [(float(np.linalg.norm(p - bind[j])), j) for j in ids]
        dist.sort()
        chosen = dist[:2] if len(dist) > 1 else dist
        if len(chosen) == 1:
            skin_i[i, 0] = chosen[0][1]
            skin_w[i, 0] = 1.0
        else:
            w0 = 1.0 / max(chosen[0][0], 1e-4)
            w1 = 1.0 / max(chosen[1][0], 1e-4)
            s = w0 + w1
            skin_i[i, 0] = chosen[0][1]
            skin_i[i, 1] = chosen[1][1]
            skin_w[i, 0] = w0 / s
            skin_w[i, 1] = w1 / s
    return skin_i, skin_w


def _hem_y(hem_length: float, hip_y: float, ankle_y: float = 0.08) -> float:
    # 0 short, 0.35 knee, 0.65 calf, 1 ankle
    return float(hip_y - 0.08 - hem_length * (hip_y - ankle_y - 0.04))


def _sleeve_end(sleeve_length: float, shoulder, wrist):
    return shoulder + (wrist - shoulder) * float(np.clip(sleeve_length, 0.0, 1.0))


def _apply_folds(cloth: np.ndarray, drape: float, waves: float = 8.0) -> np.ndarray:
    if cloth.shape[0] == 0 or drape <= 0.01:
        return cloth
    out = cloth.copy()
    angle = np.arctan2(out[:, 2], out[:, 0])
    fold = drape * 0.016 * np.sin(angle * waves + out[:, 1] * 6.5)
    radial = out[:, [0, 2]]
    length = np.maximum(np.linalg.norm(radial, axis=1, keepdims=True), 1e-5)
    out[:, [0, 2]] += radial / length * fold[:, None]
    out[:, 1] -= np.abs(fold) * 0.15
    out[:, 1] = np.maximum(out[:, 1], 0.02)
    return out


def _panel(origin_x, origin_z, x0, x1, y_top, y_bot, cols, rows, drape, z_bias, skin_i, skin_w):
    panel = []
    faces = []
    for r in range(rows + 1):
        v = r / rows
        y = y_top + (y_bot - y_top) * v
        width = (x1 - x0) * (0.72 + 0.28 * v)
        mid = 0.5 * (x0 + x1)
        for c in range(cols + 1):
            u = c / cols
            x = mid + (u - 0.5) * width
            z = origin_z + z_bias + drape * 0.045 * np.sin(u * np.pi) + drape * 0.018 * np.sin(v * np.pi * 4.0 + u * 7.0)
            panel.append([origin_x + x, y, z])
    panel = np.asarray(panel, dtype=np.float32)
    for r in range(rows):
        for c in range(cols):
            a = r * (cols + 1) + c
            b = a + 1
            d = a + (cols + 1)
            e = d + 1
            faces.extend([a, d, b, b, d, e])
    count = panel.shape[0]
    si = np.repeat(skin_i[None, :], count, axis=0)
    sw = np.repeat(skin_w[None, :], count, axis=0)
    return panel, np.asarray(faces, dtype=np.uint32), si, sw


def _cloak_wrap(top, hem, drape, bind, names, silk=False):
    """Open cloak around the back and sides, so the front camera still sees the cloth."""
    rows, cols = 16, 20
    span = 2.25
    hem = max(float(hem), 0.04)
    rx = 0.23 + drape * 0.035
    rz = 0.20 + drape * 0.03
    verts = []
    faces = []
    for r in range(rows + 1):
        v = r / rows
        y = top + (hem - top) * v
        flare = 1.0 + v * (0.12 + drape * 0.18)
        for c in range(cols + 1):
            u = c / cols
            theta = -span + u * (2.0 * span)
            fold = drape * 0.018 * np.sin(theta * 6.0 + v * 4.0)
            x = np.sin(theta) * rx * flare + fold * np.cos(theta)
            z = -np.cos(theta) * rz * flare
            drop = drape * 0.03 * (0.5 + 0.5 * np.sin(theta)) if silk else 0.0
            verts.append([x, max(y - drop, 0.03), z])
    verts = np.asarray(verts, dtype=np.float32)
    for r in range(rows):
        for c in range(cols):
            a = r * (cols + 1) + c
            b = a + 1
            d = a + (cols + 1)
            e = d + 1
            faces.extend([a, d, b, b, d, e])
    si, sw = _nearest_joint_skin(verts, bind, names, ["left_shoulder", "right_shoulder", "left_arm", "right_arm", "spine_3", "spine_2", "hips"])
    return verts, np.asarray(faces, dtype=np.uint32), si, sw


def _business_bottom_skin_mask(asset: dict) -> np.ndarray:
    """Keep upper-limb-supported skin out of the business trouser shell.

    The previous Y-only cut also caught hands at thigh height.  Use all four
    source skin weights, not world X or just the highest individual joint.
    A sum of 0.5 or greater is upper-limb dominated or tied.  This threshold
    is a provisional rig classification, verified against real source data.
    """
    upper_ids = [
        i for i, name in enumerate(asset["manifest"]["jointNames"])
        if any(
            name in {f"{side}_shoulder", f"{side}_arm", f"{side}_elbow", f"{side}_hand"}
            or name.startswith(f"{side}_hand_")
            for side in ("left", "right")
        )
    ]
    upper = np.isin(asset["skin_index"], upper_ids)
    weight = np.sum(np.where(upper, asset["skin_weight"], 0.0), axis=1, dtype=np.float64)
    return np.asarray(asset["masks"]["skin"], dtype=bool) & (weight < 0.5)


def build_wardrobe(
    asset: dict,
    positions: np.ndarray,
    wardrobe: dict,
    *,
    fold_reference_positions: np.ndarray | None = None,
    single_chiton_material_chart: bool = False,
) -> list[dict]:
    names = asset["manifest"]["jointNames"]
    bind = asset["joint_bind"]
    skin_index = asset["skin_index"]
    skin_weight = asset["skin_weight"]
    indices = asset["indices"]
    skin = asset["masks"]["skin"]
    preset = wardrobe["preset"]
    fabric = wardrobe["fabric"]
    drape = wardrobe["drape"]
    hem = wardrobe["hem_length"]
    sleeve = wardrobe["sleeve_length"]
    modesty = wardrobe.get("modesty_mode", "classical")
    if type(single_chiton_material_chart) is not bool:
        raise TypeError("single_chiton_material_chart must be a bool")
    if single_chiton_material_chart and (
        preset != "greek_chiton" or modesty != "youtube_safe" or fold_reference_positions is None
    ):
        raise ValueError("single chiton material chart requires Greek youtube-safe chiton and a material reference")
    offset = 0.018 + drape * 0.016
    normals = asset.get("normals")
    layers = []
    if preset in UNCLAD_PRESETS:
        return layers
    hips = bind[names.index("hips")]
    l_sho = bind[names.index("left_arm")]
    r_sho = bind[names.index("right_arm")]
    l_wrist = bind[names.index("left_hand")]
    r_wrist = bind[names.index("right_hand")]

    def add_shell(name, pred, color_key="primary", mat="fabric", fold=True, source_mask=None, face_mask=None):
        admitted_skin = skin if source_mask is None else source_mask
        extracted = _extract_shell(positions, indices, admitted_skin, pred, offset, skin_index, skin_weight, normals, face_mask=face_mask)
        if extracted is None:
            return
        cloth, idx, si, sw, sources = extracted
        if fold:
            cloth = _apply_folds(cloth, drape)
        layer = _layer(name, cloth, idx, si, sw, mat, color_key, fabric)
        layer["sources"] = np.asarray(sources, dtype=np.int32)
        layers.append(layer)

    hip_y = float(hips[1])
    hem_y = _hem_y(hem, hip_y)
    sleeve_l = _sleeve_end(sleeve, l_sho, l_wrist)
    sleeve_r = _sleeve_end(sleeve, r_sho, r_wrist)

    if preset == "minimal_base":
        add_shell("briefs", lambda p: (p[:, 1] > 0.86) & (p[:, 1] < 1.02) & (np.abs(p[:, 0]) < 0.18), "secondary")
    elif preset in {"casual_tee_jeans", "hoodie_joggers", "sport_set", "business_suit", "trench_coat", "overcoat", "skirt_blouse", "trousers"}:
        top_bottom = 1.02 if preset != "trench_coat" and preset != "overcoat" else hem_y
        neck_top = 1.505 if preset in {"hoodie_joggers", "overcoat", "trench_coat"} else 1.488
        if preset == "business_suit":
            add_shell("top", None, face_mask=business_top_faces(asset, sleeve))
        elif preset != "trousers":
            add_shell(
                "top",
                lambda p, tb=top_bottom, nt=neck_top: (p[:, 1] > tb)
                & (p[:, 1] < nt)
                & ~((p[:, 1] > 1.455) & (np.abs(p[:, 0]) < 0.072) & (p[:, 2] > -0.01))
                & (
                    (np.abs(p[:, 0]) < 0.27)
                    | ((p[:, 0] > 0.07) & (p[:, 1] > min(float(sleeve_l[1]), 1.08) - 0.05))
                    | ((p[:, 0] < -0.07) & (p[:, 1] > min(float(sleeve_r[1]), 1.08) - 0.05))
                ),
            )
        if preset == "skirt_blouse":
            add_shell("skirt", lambda p: (p[:, 1] > hem_y) & (p[:, 1] < 1.02) & (np.abs(p[:, 0]) < 0.22), "secondary")
        elif preset not in {"minimal_base"}:
            pant_hem = 0.10 if hem > 0.7 else (0.48 if hem > 0.4 else 0.62)
            if preset == "sport_set":
                pant_hem = 0.58
            bottom_skin = _business_bottom_skin_mask(asset) if preset == "business_suit" else None
            add_shell(
                "bottom", lambda p, ph=pant_hem: (p[:, 1] > ph) & (p[:, 1] < 1.04),
                "secondary", source_mask=bottom_skin,
            )
        if preset in {"business_suit", "trench_coat", "overcoat"}:
            add_shell("lapel", lambda p: (p[:, 1] > 1.18) & (p[:, 1] < 1.42) & (np.abs(p[:, 0]) < 0.08) & (p[:, 2] > 0.04), "trim")
        if preset in {"trench_coat", "overcoat"}:
            add_shell("coat_body", lambda p: (p[:, 1] > hem_y) & (p[:, 1] < 1.50) & (np.abs(p[:, 0]) < 0.29), "primary")

    classical = preset in CLASSICAL_DRAPES or preset in {
        "egyptian_shendyt",
        "roman_toga",
        "greek_himation",
        "classical_cloak",
        "roman_tunica",
        "greek_chiton",
        "deity_drape",
        "venus_drape",
        "renaissance_drape",
    }
    if classical:
        hip_skin = _joint_skin(names.index("hips"))
        chest_skin = _joint_skin(names.index("spine_3") if "spine_3" in names else names.index("spine_2"))
        if preset == "egyptian_shendyt":
            verts, idx, si, sw = _ring_mesh(hips, 0.16 + drape * 0.03, 0.12 + drape * 0.02, hem_y, hip_y + 0.04, 28, 6, drape, hip_skin[0], hip_skin[1])
            layers.append(_layer("shendyt", verts, idx, si, sw, "fabric", "primary", fabric))
            apron, aidx, asi, asw = _panel(0.0, 0.0, -0.10, 0.10, hip_y + 0.02, hem_y, 8, 6, drape, 0.12, hip_skin[0], hip_skin[1])
            layers.append(_layer("shendyt_apron", apron, aidx, asi, asw, "fabric", "secondary", fabric))
        if preset == "venus_drape":
            # Venus de Milo: cloth gathered on the hips and falling as a skirt, clear of the legs.
            skirt, sidx, ssi, ssw = _skirt_mesh(
                hips,
                hip_y + 0.07,
                hem_y,
                0.248 + drape * 0.012,
                0.252,
                0.255 + drape * 0.016,
                0.205,
                36,
                12,
                drape,
                hip_skin[0],
                hip_skin[1],
            )
            layers.append(_layer("venus_drape", skirt, sidx, ssi, ssw, "fabric", "primary", fabric))
            wrap, widx, wsi, wsw = _ring_mesh(hips, 0.252 + drape * 0.01, 0.256, hip_y - 0.01, hip_y + 0.07, 32, 3, drape, hip_skin[0], hip_skin[1])
            layers.append(_layer("venus_wrap", wrap, widx, wsi, wsw, "fabric", "primary", fabric))
        if preset in {"greek_chiton", "roman_tunica"}:
            top = 1.47 if preset == "greek_chiton" else 1.455
            independent = preset == "greek_chiton" and CHITON_LOWER_EXPERIMENT
            bottom = hip_y - CHITON_LOWER_SPEC["upper_overlap_m"] if independent else hem_y
            add_shell(
                "chiton" if preset == "greek_chiton" else "tunica",
                lambda p, tb=bottom, nt=top: (p[:, 1] > tb)
                & (p[:, 1] < nt)
                & (np.abs(p[:, 0]) < 0.24)
                & ~((p[:, 1] > 1.455) & (np.abs(p[:, 0]) < 0.07) & (p[:, 2] > -0.01)),
            )
            if independent:
                cloth, idx, si, sw = build_chiton_lower(asset, positions, hem_y, drape, offset)
                # The lower panel's own coherent folds are already present.
                # No body sources or independent left/right leg weights.
                layers.append(_layer("chiton_lower", cloth, idx, si, sw, "fabric", "primary", fabric))
        if preset == "deity_drape":
            # One-shoulder deity drape: left shoulder covered, right shoulder and arm left bare.
            add_shell(
                "deity_drape",
                lambda p: (p[:, 1] > hem_y)
                & (p[:, 1] < 1.49)
                & (np.abs(p[:, 0]) < 0.25)
                & ~((p[:, 0] < -0.055) & (p[:, 1] > 1.34))
                & ~((p[:, 1] > 1.45) & (np.abs(p[:, 0]) < 0.07)),
            )
            fall, fidx, fsi, fsw = _panel(0.04, 0.0, -0.05, 0.20, float(l_sho[1] + 0.03), hem_y, 10, 14, drape, 0.10, chest_skin[0], chest_skin[1])
            layers.append(_layer("deity_fall", fall, fidx, fsi, fsw, "fabric", "secondary", fabric))
        if preset in {"classical_cloak", "renaissance_drape"}:
            top = float(l_sho[1] + (0.06 if preset == "renaissance_drape" else 0.04))
            panel, faces, si, sw = _cloak_wrap(top, hem_y, drape, bind, names, silk=preset == "renaissance_drape")
            layer_name = "renaissance_cloak" if preset == "renaissance_drape" else "cloak"
            layers.append(_layer(layer_name, panel, faces, si, sw, "fabric", "primary", fabric))
        elif preset in {"roman_toga", "greek_himation"}:
            rows, cols = 16, 14
            panel = []
            faces = []
            top = float(l_sho[1] + 0.04)
            for r in range(rows + 1):
                v = r / rows
                y = top + (hem_y - top) * v
                width = 0.20 + v * (0.12 + drape * 0.10)
                for c in range(cols + 1):
                    u = c / cols
                    x = 0.18 - u * (0.38 + drape * 0.08)
                    z = 0.09 + drape * 0.055 * np.sin(u * np.pi) + 0.022 * np.sin(v * np.pi * 4 + u * 5)
                    panel.append([x, y, z])
            panel = np.asarray(panel, dtype=np.float32)
            for r in range(rows):
                for c in range(cols):
                    a = r * (cols + 1) + c
                    b = a + 1
                    d = a + (cols + 1)
                    e = d + 1
                    faces.extend([a, d, b, b, d, e])
            si, sw = _nearest_joint_skin(panel, bind, names, ["left_shoulder", "left_arm", "spine_3", "spine_2", "hips"])
            layer_name = "toga" if preset == "roman_toga" else "himation"
            layers.append(_layer(layer_name, panel, np.asarray(faces, np.uint32), si, sw, "fabric", "primary", fabric))
            if preset == "roman_toga":
                add_shell("tunica", lambda p: (p[:, 1] > hem_y + 0.04) & (p[:, 1] < 1.42) & (np.abs(p[:, 0]) < 0.20), "secondary")
            if preset == "greek_himation" and modesty == "classical":
                # A himation can sit on a bare torso; the wrap itself carries the classical reading.
                pass
        if modesty == "youtube_safe":
            # Keep the ancient silhouette, and cover the chest with a classical wrap, chiton fold, or sash.
            if preset in {"venus_drape", "egyptian_shendyt", "deity_drape", "greek_himation", "classical_cloak", "renaissance_drape"}:
                chest_center = bind[names.index("spine_3") if "spine_3" in names else names.index("spine_2")]
                wrap_chest, wcidx, wcsi, wcsw = _ring_mesh(chest_center, 0.208, 0.258, 1.195, 1.368, 32, 6, drape * 0.35, chest_skin[0], chest_skin[1])
                layers.append(_layer("chest_wrap", wrap_chest, wcidx, wcsi, wcsw, "fabric", "secondary", fabric))
                sash, sidx, ssi, ssw = _ring_mesh(chest_center, 0.214, 0.262, 1.172, 1.228, 32, 2, 0.15, chest_skin[0], chest_skin[1])
                layers.append(_layer("safe_sash", sash, sidx, ssi, ssw, "fabric", "trim", fabric))
            if preset in {"greek_chiton", "roman_tunica", "roman_toga", "deity_drape"}:
                # Material membership is separate from pose-corrected
                # vertex geometry. Greek chiton's fold may use the
                # morph-only material reference of this exact character;
                # preserve original selection for every other caller/preset.
                def fold_region(p):
                    return (p[:, 1] > 1.10) & (p[:, 1] < 1.43) & (np.abs(p[:, 0]) < 0.22)

                fold_faces = None
                if preset == "greek_chiton" and fold_reference_positions is not None:
                    ref = np.asarray(fold_reference_positions)
                    if ref.shape != positions.shape or ref.dtype.kind != "f" or not np.isfinite(ref).all():
                        raise ValueError("chiton fold material reference must match the finite body vertex array")
                    fold_faces = fold_region(ref[indices.reshape(-1, 3)].mean(axis=1))
                if single_chiton_material_chart:
                    # This opt-in is a colour chart on ONE existing
                    # physical shell, not a separate folded textile.
                    # Match source-face identity, not compact array
                    # offsets; fail if the visual chart is not a subset.
                    base = next((x for x in layers if x["name"] == "chiton"), None)
                    if base is None or fold_faces is None or base.get("sources") is None:
                        raise ValueError("missing single chiton source shell or reference chart")
                    source_tris = indices.reshape(-1, 3)
                    wanted = source_tris[skin[source_tris].all(axis=1) & fold_faces]
                    keys = set(map(tuple, wanted.tolist()))
                    primary = base["sources"][base["indices"].reshape(-1, 3)]
                    source_order = list(map(tuple, primary.tolist()))
                    if len(keys) != len(wanted) or len(set(source_order)) != len(source_order):
                        raise ValueError("duplicate source face in material chart")
                    if not keys.issubset(source_order):
                        raise ValueError("fold colour chart not contained in chiton source shell")
                    base["face_material_ids"] = np.fromiter(
                        (int(key in keys) for key in source_order), dtype=np.uint8, count=len(source_order)
                    )
                    base["face_material_keys"] = ("primary", "secondary")
                else:
                    add_shell("chiton_fold", fold_region, "secondary", face_mask=fold_faces)
        # A body-derived chiton shell has no single joined skirt hem. A
        # separate rigid ring would span the gap between its leg surfaces.
        if preset not in HEM_TRIM_EXCLUDED_PRESETS:
            trim_y0 = max(hem_y, 0.08)
            hem, hidx, hsi, hsw = _ring_mesh(hips, 0.165 + drape * 0.03, 0.125 + drape * 0.02, trim_y0, trim_y0 + 0.018, 28, 1, drape * 0.4, hip_skin[0], hip_skin[1])
            layers.append(_layer("hem_trim", hem, hidx, hsi, hsw, "metal", "trim", "metal"))

    # Accessories, bone-anchored
    accessory_builders = {
        "belt": lambda: _ring_mesh(hips, 0.155, 0.115, hip_y - 0.02, hip_y + 0.025, 24, 1, 0.0, *_joint_skin(names.index("hips"))),
        "sash": lambda: _ring_mesh(hips + np.array([0, 0.03, 0], np.float32), 0.16, 0.12, hip_y - 0.01, hip_y + 0.05, 24, 2, 0.4, *_joint_skin(names.index("hips"))),
        "circlet": lambda: _fitted_ring(positions, float(positions[:, 1].max()) - 0.036, 0.016, 0.14, 0.014, float(positions[:, 1].max()) - 0.05, float(positions[:, 1].max()) - 0.022, 24, 1, names.index("head")),
        "headband": lambda: _fitted_ring(positions, bind[names.index("head")][1] + 0.08, 0.016, 0.14, 0.014, bind[names.index("head")][1] + 0.068, bind[names.index("head")][1] + 0.094, 24, 1, names.index("head")),
    }

    def _skin_shell(pred, offset, min_normal_y=None):
        extracted = _extract_shell(positions, indices, skin, pred, offset, skin_index, skin_weight, normals, min_normal_y)
        if extracted is None:
            return None
        cloth, idx, si, sw, sources = extracted
        return cloth, idx, si, sw, np.asarray(sources, dtype=np.int32)

    def _fitted_ring(points, y, half, x_limit, margin, y0, y1, segs, stacks, joint, side=0.0, z_min=None, z_max=None, y_min=None, y_max=None, joint_radius=None):
        if joint_radius is not None:
            delta = points - bind[joint]
            band = points[(np.linalg.norm(delta, axis=1) <= joint_radius) & (np.abs(delta[:, 1]) <= half)]
        else:
            band = _band_points(points, y, half, x_limit=x_limit, side=side, y_min=y_min, y_max=y_max, z_min=z_min, z_max=z_max)
        cx, cz, rx, rz = _ellipse(band, margin)
        return _ring_mesh(np.array([cx, y, cz], np.float32), rx, rz, y0, y1, segs, stacks, 0.0, *_joint_skin(joint))
    for name in wardrobe["accessories"]:
        if name in accessory_builders:
            verts, idx, si, sw = accessory_builders[name]()
            material = "metal" if name in {"usekh", "necklace", "circlet"} else "fabric"
            color_key = "accessory" if material == "metal" else "trim"
            layers.append(_layer(name, verts, idx, si, sw, material, color_key, "metal" if material == "metal" else fabric))
        elif name in {"usekh", "necklace"}:
            neck_y = float(bind[names.index("neck")][1])
            if name == "usekh":
                built = _skin_shell(
                    lambda p, neck_y=neck_y: (
                        ((p[:, 1] > neck_y - 0.02) & (p[:, 1] < neck_y + 0.125) & (np.abs(p[:, 0]) < 0.122))
                        | ((p[:, 1] > neck_y - 0.07) & (p[:, 1] < neck_y + 0.025) & (np.abs(p[:, 0]) < 0.16))
                    ),
                    0.014,
                )
            else:
                built = _skin_shell(
                    lambda p, neck_y=neck_y: (p[:, 1] > neck_y - 0.03) & (p[:, 1] < neck_y + 0.04) & (np.abs(p[:, 0]) < 0.12),
                    0.012,
                )
            if built is not None:
                cloth, idx, si, sw, sources = built
                layer = _layer(name, cloth, idx, si, sw, "metal", "accessory", "metal")
                layer["sources"] = sources
                layers.append(layer)
        elif name == "armband":
            for side, joint in (("l", "left_arm"), ("r", "right_arm")):
                c = bind[names.index(joint)]
                built = _skin_shell(lambda p, c=c: (np.linalg.norm(p - c, axis=1) < 0.09) & (np.abs(p[:, 1] - c[1]) < 0.03), 0.012)
                if built is None:
                    continue
                cloth, idx, si, sw, sources = built
                layer = _layer(f"armband_{side}", cloth, idx, si, sw, "metal", "accessory", "metal")
                layer["sources"] = sources
                layers.append(layer)
        elif name == "bracelet":
            for side, joint in (("l", "left_hand"), ("r", "right_hand")):
                c = bind[names.index(joint)]
                verts, idx, si, sw = _ring_mesh(c, 0.032, 0.028, c[1] - 0.012, c[1] + 0.012, 14, 1, 0.0, *_joint_skin(names.index(joint)))
                layers.append(_layer(f"bracelet_{side}", verts, idx, si, sw, "metal", "accessory", "metal"))
        elif name == "glasses":
            head = bind[names.index("head")]
            # two thin rings in front of the eyes
            for side, dx in (("l", 0.031), ("r", -0.031)):
                c = head + np.array([dx, 0.07, 0.11], np.float32)
                verts, idx, si, sw = _ring_mesh(c, 0.022, 0.008, c[1] - 0.012, c[1] + 0.012, 12, 1, 0.0, *_joint_skin(names.index("head")))
                layers.append(_layer(f"glasses_{side}", verts, idx, si, sw, "metal", "accessory", "metal"))
        elif name == "hood":
            head = bind[names.index("head")]
            verts, idx, si, sw = _ring_mesh(head + np.array([0, 0.02, -0.02], np.float32), 0.12, 0.13, head[1] - 0.02, head[1] + 0.14, 20, 5, drape, *_joint_skin(names.index("head")))
            layers.append(_layer("hood", verts, idx, si, sw, "fabric", "secondary", fabric))
        elif name in {"staff", "cane"}:
            hand = "left_hand" if wardrobe.get("cane_hand") == "left" else "right_hand"
            wrist = bind[names.index(hand)]
            radius = 0.017 if name == "staff" else 0.011
            top = float(wrist[1] + (0.22 if name == "staff" else 0.05))
            verts, idx, si, sw = _ring_mesh(
                np.array([wrist[0], 0.0, wrist[2] + 0.05], np.float32),
                radius,
                radius,
                0.0,
                top,
                12,
                10,
                0.0,
                *_joint_skin(names.index(hand)),
            )
            material = "leather" if name == "staff" else "metal"
            color_key = "leather" if name == "staff" else "accessory"
            layers.append(_layer(name, verts, idx, si, sw, material, color_key, material))
            if name == "cane":
                crook, cidx, csi, csw = _ring_mesh(
                    np.array([wrist[0], top - 0.01, wrist[2] + 0.05], np.float32),
                    0.028,
                    0.012,
                    top - 0.018,
                    top + 0.012,
                    12,
                    2,
                    0.0,
                    *_joint_skin(names.index(hand)),
                )
                layers.append(_layer("cane_crook", crook, cidx, csi, csw, "metal", "accessory", "metal"))
        elif name in {"sandals", "boots"}:
            top = 0.048 if name == "sandals" else 0.22
            for side, joint in (("l", "left_foot"), ("r", "right_foot")):
                sign = 1.0 if joint == "left_foot" else -1.0
                built = _skin_shell(lambda p, sign=sign, top=top: (p[:, 1] < top) & (p[:, 0] * sign > 0.09), 0.012, min_normal_y=-0.08)
                if built is None:
                    continue
                cloth, idx, si, sw, sources = built
                layer = _layer(f"{name}_{side}", cloth, idx, si, sw, "leather", "leather", "leather")
                layer["sources"] = sources
                layers.append(layer)
    return layers


def skin_layer(layer: dict, bind, posed_joints, posed_rot) -> np.ndarray:
    from .lbs import linear_blend_skin

    return linear_blend_skin(layer["positions"], bind, layer["skin_index"], layer["skin_weight"], posed_joints, posed_rot)


def plant_staff(bind_positions: np.ndarray, posed: np.ndarray, hand: np.ndarray) -> np.ndarray:
    """Keep a staff or cane grounded: tip on the floor, grip at the posed hand."""
    y0 = float(bind_positions[:, 1].min())
    y1 = float(bind_positions[:, 1].max())
    span = max(y1 - y0, 1e-4)
    axis = bind_positions[:, [0, 2]].mean(axis=0)
    ground = np.array([hand[0], 0.0, hand[2] + 0.04], dtype=np.float32)
    grip = np.array([hand[0], max(float(hand[1]), 0.12), hand[2] + 0.02], dtype=np.float32)
    out = posed.copy()
    for i, src in enumerate(bind_positions):
        u = float(np.clip((src[1] - y0) / span, 0.0, 1.0))
        target = (1.0 - u) * ground + u * grip
        radial = np.array([src[0] - axis[0], 0.0, src[2] - axis[1]], dtype=np.float32)
        out[i] = target + radial
    return out
