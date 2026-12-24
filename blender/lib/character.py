from __future__ import annotations

import numpy as np

from .gnm_io import actor_eye_asset, apply_morphs, load_gnm_asset
from .scene import validate_cast_members
from .groom_controls import resolve_hair_controls, validate_hair_render
from .facial_controls import REGIONS, facial_active, resolve_facial_controls, validate_facial_render
from .lbs import linear_blend_skin, recompute_normals, skin_normals
from .motion import evaluate_animation, solve_pose
from .orient import apply_orient_and_plant, orient_points
from .collide import couple_shell_wind, resolve_garment_collisions
from .wardrobe import build_beard, build_hair, build_wardrobe, plant_staff, resolve_wardrobe, skin_layer
from .weather import darken_hex, rain_streaks, resolve_weather, wet_surface, wind_damp_factor
from .wind import apply_wind_to_cards, apply_wind_to_garment, body_velocity, resolve_wind, wind_vector


_ASSET = None
_WIND_STATE: dict[str, tuple] = {}


def get_asset() -> dict:
    global _ASSET
    if _ASSET is None:
        _ASSET = load_gnm_asset()
    return _ASSET


def _xform(points: np.ndarray, placement: dict | None) -> np.ndarray:
    if points is None or getattr(points, "size", 0) == 0 or not placement:
        return points
    yaw = np.deg2rad(float(placement.get("yaw_deg", 0.0)))
    c, s = float(np.cos(yaw)), float(np.sin(yaw))
    out = points.copy()
    x = out[:, 0] * c + out[:, 2] * s
    z = -out[:, 0] * s + out[:, 2] * c
    out[:, 0] = x + float(placement.get("x", 0.0))
    out[:, 2] = z + float(placement.get("z", 0.0))
    return out


def cast_members(scene: dict) -> list[dict]:
    extras = validate_cast_members(scene)
    if extras:
        members = []
        base = scene.get("character") or {}
        for index, item in enumerate(extras):
            merged = dict(base)
            merged.update(item)
            if item.get("hair_detail") == "legacy" and "hair_length_m" not in item:
                merged.pop("hair_length_m", None)
            merged["morphs"] = {**(base.get("morphs") or {}), **(item.get("morphs") or {})}
            merged.setdefault("id", item.get("id") or f"cast_{index}")
            members.append(merged)
        return members
    primary = dict(scene["character"])
    primary.setdefault("id", "hero")
    return [primary]


def evaluate_character(scene: dict, time: float = 0.0, character: dict | None = None) -> dict:
    source_asset = get_asset()
    asset = source_asset
    character = character or scene["character"]
    hair_controls = resolve_hair_controls(character)
    validate_hair_render(hair_controls, scene.get("render") or {})
    face_controls = resolve_facial_controls(character)
    validate_facial_render(face_controls, scene.get("render") or {})
    if any(facial_active(face_controls, r) for r in REGIONS) and "facial_groom_groups" not in asset:
        raise ValueError("Native facial groom requires a compatible semantic pack extension from the verified local exporter; no fallback")
    morphs = character["morphs"]
    asset = actor_eye_asset(asset, morphs)
    animation = dict(scene.get("animation") or {})
    animation["posture"] = character.get("posture")
    animation["gait"] = character.get("gait")
    animation["pose"] = character.get("pose")
    pose = evaluate_animation(animation, time, motion_root=_repo_root())
    joints, rots, _local, correctives = solve_pose(asset, pose)
    rest = apply_morphs(asset, morphs, correctives)
    body = linear_blend_skin(rest, asset["joint_bind"], asset["skin_index"], asset["skin_weight"], joints, rots)
    normals = recompute_normals(body, asset["indices"])

    wardrobe = resolve_wardrobe(character)
    clip = (scene.get("animation") or {}).get("clip")
    if (
        clip == "walk_cane"
        and wardrobe.get("preset") not in {"none", "anatomical_figure"}
        and not any(name in wardrobe["accessories"] for name in ("staff", "cane"))
    ):
        wardrobe["accessories"] = [*wardrobe["accessories"], "cane"]
    # Build garments on the morphed bind pose, then skin with the same rig.
    wind = resolve_wind(scene)
    weather = resolve_weather(scene, time)
    key = str(character.get("id") or "hero")
    prev_root, prev_time = _WIND_STATE.get(key, (None, None))
    # A repeated or rewound timestamp is a new evaluation, not a 0.1 ms leap.
    if prev_time is None or time <= prev_time + 1e-6:
        velocity = np.zeros(3, dtype=np.float32)
    else:
        velocity = body_velocity(prev_root, pose.root, time - prev_time)
        speed = float(np.linalg.norm(velocity))
        if speed > 3.0:
            velocity *= 3.0 / speed
    _WIND_STATE[key] = (pose.root.copy(), time)
    force = wind_vector(wind, time, velocity)
    damp = wind_damp_factor(weather["wetness"], wardrobe["fabric"])
    force = force * damp

    layers = []
    for layer in build_wardrobe(asset, rest, wardrobe):
        posed = skin_layer(layer, asset["joint_bind"], joints, rots)
        skinned = posed
        if layer["name"] in {"staff", "cane", "cane_crook"}:
            hand_name = "left_hand" if wardrobe.get("cane_hand") == "left" else "right_hand"
            hand_i = asset["manifest"]["jointNames"].index(hand_name)
            posed = plant_staff(layer["positions"], posed, joints[hand_i])
        else:
            posed = apply_wind_to_garment(posed, force, time, wind["turbulence"], layer["name"], hem_bias=0.7 + wardrobe["drape"] * 0.6)
        layers.append({**layer, "posed": posed, "skinned": skinned})
    layers = couple_shell_wind(layers)

    hair_style = character.get("hair", "short_textured")
    if hair_controls["present"] and hair_controls["detail"] == "legacy":
        hv, hi, hs = build_hair(rest, asset["normals"], asset["masks"]["head"], hair_style, hair_controls["density"])
    else:
        # Native hair is generated from the *final* posed body in GnmScene.
        # Do not keep legacy-card hair, or let a preview mesh move the actor.
        hv = np.empty((0,3), dtype=np.float32)
        hi = np.empty(0, dtype=np.uint32)
        hs = np.empty(0, dtype=np.int32)
    if face_controls["detail"] == "legacy":
        beard_style = character.get("beard", "none")
        beard_density = float(character.get("beard_density", 0.7))
        bv, bi, bs = build_beard(rest, asset["normals"], asset["masks"], beard_style, beard_density)
    else:
        bv, bi, bs = np.empty((0,3),dtype=np.float32), np.empty(0,dtype=np.uint32), np.empty(0,dtype=np.int32)

    def skin_cards(verts, sources):
        if verts.shape[0] == 0:
            return verts
        skin_i = asset["skin_index"][sources]
        skin_w = asset["skin_weight"][sources]
        return linear_blend_skin(verts, asset["joint_bind"], skin_i, skin_w, joints, rots)

    placement = character.get("placement")
    hair = apply_wind_to_cards(skin_cards(hv, hs), force, time, wind["turbulence"], 1.0) if hv.shape[0] else hv
    beard = apply_wind_to_cards(skin_cards(bv, bs), force * 0.45, time, wind["turbulence"], 0.55) if bv.shape[0] else bv
    evaluated = apply_orient_and_plant(
        {
            "asset": asset,
            "body": body,
            "normals": normals,
            "joints": joints,
            "pose": pose,
            "layers": layers,
            "hair": hair,
            "beard": beard,
            "time": time,
            "id": key,
        }
    )
    body = evaluated["body"]
    normals = evaluated["normals"]
    collision_normals = skin_normals(asset["normals"], asset["skin_index"], asset["skin_weight"], rots)
    collision_normals = orient_points(collision_normals, np.zeros(3, dtype=np.float32), np.asarray(getattr(pose, "orient", np.zeros(3)), dtype=np.float32))
    layers = resolve_garment_collisions(
        body,
        collision_normals,
        asset["masks"]["skin"],
        evaluated["layers"],
        evaluated["joints"],
        asset["manifest"]["jointNames"],
    )
    body = _xform(body, placement)
    hair = _xform(evaluated["hair"], placement)
    beard = _xform(evaluated["beard"], placement)
    for layer in layers:
        layer["posed"] = _xform(layer["posed"], placement)
    normals = evaluated["normals"]
    joints = evaluated["joints"]
    return {
        "asset": asset,
        "source_asset": source_asset,
        "body": body,
        "normals": normals,
        "rest": rest,
        "joints": joints,
        "rotations": rots,
        "pose": pose,
        "wardrobe": wardrobe,
        "layers": layers,
        "hair": hair,
        "hair_indices": hi,
        "hair_controls": hair_controls,
        "hair_style": hair_style,
        "hair_authored_color": character.get("hair_color", "#1b1410"),
        "beard": beard,
        "beard_indices": bi,
        "facial_controls": face_controls,
        "id": key,
        "colors": resolve_colors(character, wardrobe, weather),
        "wind": wind,
        "weather": weather,
        "wind_force": force,
        "rain": rain_streaks(weather["rain_intensity"], force, time),
        "wet_skin": wet_surface("skin", weather["wetness"]),
        "wet_hair": wet_surface("hair", weather["wetness"]),
        "wet_fabric": wet_surface("fabric", weather["wetness"], wardrobe["fabric"]),
    }


def resolve_colors(character: dict, wardrobe: dict, weather: dict | None = None) -> dict:
    skin = character.get("skin_hex") or character.get("resolved_skin") or "#c68642"
    if isinstance(character.get("skin"), str) and character["skin"].startswith("#"):
        skin = character["skin"]
    wet = float((weather or {}).get("wetness", 0.0))
    fabric_dark = wet_surface("fabric", wet, wardrobe["fabric"])["darken"]
    return {
        "skin": darken_hex(skin, wet, 0.12),
        "iris": character.get("eye_color", "#3d5c4a"),
        "hair": darken_hex(character.get("hair_color", "#1b1410"), wet, 0.22),
        "beard": darken_hex(character.get("beard_color", character.get("hair_color", "#1b1410")), wet, 0.22),
        "primary": darken_hex(wardrobe["primary"], fabric_dark / 0.38 if fabric_dark else 0.0, 0.38),
        "secondary": darken_hex(wardrobe["secondary"], fabric_dark / 0.38 if fabric_dark else 0.0, 0.38),
        "trim": wardrobe["trim"],
        "accessory": wardrobe["accessory_color"],
        "gem": wardrobe.get("gem_color", "#1f6f8b"),
        "leather": darken_hex(wardrobe.get("leather_color", "#5a3a22"), wet, 0.18),
        "fabric": wardrobe["fabric"],
        "metal": wardrobe.get("metal", "gold"),
    }


def _repo_root():
    from pathlib import Path

    return Path(__file__).resolve().parents[2]
