from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .meshgen import MORPH_DEFAULTS, MORPH_NAMES, OUTFITS, SPEC, normalize_morphs
from .paths import SCHEMA_PATH
from .wardrobe_colors import check_wardrobe_colors
from .groom_controls import SCALP_FIELDS, resolve_hair_controls, validate_hair_render
from .facial_controls import FIELDS as FACIAL_FIELDS, resolve_facial_controls, validate_facial_render

LIGHTING = set(SPEC["lighting_presets"])
CLIPS = set(SPEC["clips"])
FORMATS = set(SPEC["formats"])
ENGINES = set(SPEC["engines"])
SKINS = set(SPEC["skins"])
SKIN_HEX = dict(SPEC["skin_hex"])


class SceneError(ValueError):
    pass


def _require(data: dict, key: str) -> Any:
    if key not in data:
        raise SceneError(f"Missing field: {key}")
    return data[key]


def resolve_skin_hex(skin: str, custom: str | None = None) -> str:
    if custom and custom.startswith("#"):
        return custom
    if skin in SKIN_HEX:
        return SKIN_HEX[skin]
    if isinstance(skin, str) and skin.startswith("#"):
        return skin
    return SKIN_HEX["medium"]


def validate_cast_members(data: dict) -> list[dict]:
    """Enforce the existing v1 schema's bounded optional cast."""
    if "characters" not in data:
        return []
    items = data["characters"]
    if not isinstance(items, list) or not 1 <= len(items) <= 8 or any(not isinstance(item, dict) for item in items):
        raise SceneError("characters must be an array of 1–8 objects")
    return items


def validate_scene_dict(data: dict) -> dict:
    if data.get("schema") != "morphstage.scene.v1":
        raise SceneError("schema must be morphstage.scene.v1")
    cast_items = validate_cast_members(data)
    character = _require(data, "character")
    camera = _require(data, "camera")
    lighting = _require(data, "lighting")
    animation = _require(data, "animation")
    render = _require(data, "render")

    morphs = normalize_morphs(character.get("morphs"))
    for name in MORPH_NAMES:
        if name not in character.get("morphs", {}):
            raise SceneError(f"Missing morph: {name}")
        value = character["morphs"][name]
        if not isinstance(value, (int, float)) or value < 0 or value > 1:
            raise SceneError(f"Morph {name} must be in [0, 1]")

    outfit = character.get("outfit")
    if outfit not in OUTFITS:
        raise SceneError(f"Unknown outfit: {outfit}")
    _require(character, "outfit_color")
    try:
        check_wardrobe_colors(character, "character")
        for index, item in enumerate(data.get("characters") or []):
            check_wardrobe_colors(item, f"characters[{index}]")
    except ValueError as exc:
        raise SceneError(str(exc)) from exc
    skin = character.get("skin")
    if skin not in SKINS and not (isinstance(skin, str) and skin.startswith("#")):
        raise SceneError("skin must be light|medium|deep or a hex color")

    if lighting.get("preset") not in LIGHTING:
        raise SceneError("Unknown lighting preset")
    sun = lighting.get("sun") or {}
    if sun:
        if "azimuth_deg" in sun and not 0 <= float(sun["azimuth_deg"]) <= 360:
            raise SceneError("sun.azimuth_deg must be in [0, 360]")
        if "elevation_deg" in sun and not 0 <= float(sun["elevation_deg"]) <= 90:
            raise SceneError("sun.elevation_deg must be in [0, 90]")
        if "temperature_k" in sun and not 1000 <= float(sun["temperature_k"]) <= 12000:
            raise SceneError("sun.temperature_k must be in [1000, 12000]")
    if "exposure" in lighting and not -4 <= float(lighting["exposure"]) <= 4:
        raise SceneError("exposure must be in [-4, 4]")
    if "shadow_lift" in lighting and not 0 <= float(lighting["shadow_lift"]) <= 1:
        raise SceneError("shadow_lift must be in [0, 1]")
    if "contrast_ratio" in lighting and not 1 <= float(lighting["contrast_ratio"]) <= 16:
        raise SceneError("contrast_ratio must be in [1, 16]")
    if animation.get("clip") not in CLIPS:
        raise SceneError("Unknown animation clip")
    presentation = (data.get("stage") or {}).get("presentation")
    if presentation is not None and presentation not in {"normal", "shadow_only", "silhouette"}:
        raise SceneError("stage.presentation must be normal|shadow_only|silhouette")
    light_wrap = (data.get("stage") or {}).get("light_wrap")
    if light_wrap is not None and not 0 <= float(light_wrap) <= 1:
        raise SceneError("stage.light_wrap must be in [0, 1]")
    if render.get("engine") not in ENGINES:
        raise SceneError("Unknown render engine")
    if render.get("format") not in FORMATS:
        raise SceneError("Unknown render format")
    if not camera.get("move"):
        raise SceneError("camera.move must contain at least one keyframe")
    try:
        validate_hair_render(resolve_hair_controls(character),render)
        validate_facial_render(resolve_facial_controls(character),render)
    except ValueError as exc:
        raise SceneError(str(exc)) from exc

    data = dict(data)
    data["character"] = dict(character)
    data["character"]["morphs"] = morphs
    data["character"]["resolved_skin"] = resolve_skin_hex(skin, character.get("skin_hex"))
    if cast_items:
        resolved = []
        for item in cast_items:
            member = dict(character)
            member.update(item)
            if item.get("hair_detail") == "legacy" and "hair_length_m" not in item:
                member.pop("hair_length_m", None)
            member["morphs"] = normalize_morphs({**morphs, **(item.get("morphs") or {})})
            member["resolved_skin"] = resolve_skin_hex(member.get("skin", skin), member.get("skin_hex"))
            try:
                validate_hair_render(resolve_hair_controls(member),render)
                validate_facial_render(resolve_facial_controls(member),render)
            except ValueError as exc:
                raise SceneError(str(exc)) from exc
            # Keep authored optional groom overrides; inherited fields are
            # resolved in cast_members at evaluation rather than saved as
            # stale overrides after a primary edit.
            for field in (*FACIAL_FIELDS, *SCALP_FIELDS):
                if field not in item:
                    member.pop(field, None)
            resolved.append(member)
        data["characters"] = resolved
    return data


def load_scene(path: str | Path) -> dict:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    return validate_scene_dict(payload)


def try_jsonschema(path: str | Path) -> None:
    try:
        import jsonschema
    except ImportError:
        return
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    instance = json.loads(Path(path).read_text(encoding="utf-8"))
    jsonschema.validate(instance, schema)


def default_scene() -> dict:
    return {
        "schema": "morphstage.scene.v1",
        "name": "Default",
        "character": {
            "morphs": dict(MORPH_DEFAULTS),
            "outfit": "casual_tee_jeans",
            "outfit_color": "#3d5a80",
            "skin": "medium",
        },
        "camera": {
            "focal_mm": 50,
            "fstop": 2.8,
            "dof": True,
            "focus": 3.2,
            "move": [{"t": 0.0, "orbit_deg": 18, "elevation_deg": 8, "distance": 3.2}],
        },
        "lighting": {"preset": "three_point", "hdri": None, "hdri_strength": 0.6},
        "animation": {"clip": "idle", "fps": 24, "duration": 2.0},
        "render": {
            "engine": "cycles",
            "device": "CPU",
            "samples": 32,
            "width": 1280,
            "height": 720,
            "format": "png_seq",
        },
    }
