from __future__ import annotations

import math
from pathlib import Path

# Azimuth 0 faces the character front (studio +Z, Blender -Y) and increases toward +X.
# Elevation 0 is the horizon; 90 is the zenith.
PRESET_LIGHTING = {
    "three_point": {
        "sun": {"azimuth_deg": 42.0, "elevation_deg": 48.0, "intensity": 1.0, "temperature_k": 5400.0},
        "exposure": 0.0,
        "shadow_lift": 0.10,
        "contrast_ratio": 4.0,
        "world": (0.035, 0.038, 0.046),
        "world_strength": 0.18,
    },
    "dramatic_rim": {
        "sun": {"azimuth_deg": 198.0, "elevation_deg": 22.0, "intensity": 1.35, "temperature_k": 4300.0},
        "exposure": -0.25,
        "shadow_lift": 0.05,
        "contrast_ratio": 8.0,
        "world": (0.02, 0.024, 0.04),
        "world_strength": 0.08,
    },
    "soft_daylight": {
        "sun": {"azimuth_deg": 48.0, "elevation_deg": 52.0, "intensity": 1.15, "temperature_k": 5800.0},
        "exposure": 0.08,
        "shadow_lift": 0.14,
        "contrast_ratio": 3.0,
        "world": (0.42, 0.50, 0.62),
        "world_strength": 0.55,
    },
    "studio_highkey": {
        "sun": {"azimuth_deg": 28.0, "elevation_deg": 40.0, "intensity": 1.2, "temperature_k": 5600.0},
        "exposure": 0.35,
        "shadow_lift": 0.38,
        "contrast_ratio": 2.0,
        "world": (0.55, 0.56, 0.58),
        "world_strength": 0.7,
    },
    "clean_studio": {
        "sun": {"azimuth_deg": 32.0, "elevation_deg": 44.0, "intensity": 1.1, "temperature_k": 5600.0},
        "exposure": 0.12,
        "shadow_lift": 0.22,
        "contrast_ratio": 2.6,
        "world": (0.18, 0.19, 0.21),
        "world_strength": 0.42,
    },
    "cathedral_glass": {
        "sun": {"azimuth_deg": 180.0, "elevation_deg": 36.0, "intensity": 1.25, "temperature_k": 6800.0},
        "exposure": 0.04,
        "shadow_lift": 0.12,
        "contrast_ratio": 5.0,
        "world": (0.05, 0.06, 0.10),
        "world_strength": 0.16,
    },
    "caravaggio_candle": {
        "sun": {"azimuth_deg": 58.0, "elevation_deg": 38.0, "intensity": 1.55, "temperature_k": 2100.0},
        "exposure": -0.35,
        "shadow_lift": 0.07,
        "contrast_ratio": 10.0,
        "world": (0.03, 0.018, 0.012),
        "world_strength": 0.06,
    },
    "golden_hour": {
        "sun": {"azimuth_deg": 112.0, "elevation_deg": 12.0, "intensity": 1.45, "temperature_k": 3200.0},
        "exposure": 0.12,
        "shadow_lift": 0.11,
        "contrast_ratio": 5.5,
        "world": (0.28, 0.16, 0.10),
        "world_strength": 0.28,
    },
    "rainy_dusk": {
        "sun": {"azimuth_deg": 248.0, "elevation_deg": 9.0, "intensity": 0.72, "temperature_k": 7600.0},
        "exposure": -0.18,
        "shadow_lift": 0.20,
        "contrast_ratio": 4.2,
        "world": (0.08, 0.10, 0.14),
        "world_strength": 0.22,
    },
    "moonlit_night": {
        "sun": {"azimuth_deg": 142.0, "elevation_deg": 34.0, "intensity": 0.92, "temperature_k": 8200.0},
        "exposure": 0.28,
        "shadow_lift": 0.30,
        "contrast_ratio": 6.5,
        "world": (0.008, 0.014, 0.032),
        "world_strength": 0.07,
    },
}


def kelvin_rgb(kelvin: float) -> tuple[float, float, float]:
    """Tanner Helland black-body approximation, returned in 0..1."""
    temp = max(1000.0, min(12000.0, float(kelvin))) / 100.0
    if temp <= 66.0:
        red = 255.0
        green = 99.4708025861 * math.log(temp) - 161.1195681661
        blue = 0.0 if temp <= 19.0 else 138.5177312231 * math.log(temp - 10.0) - 305.0447927307
    else:
        red = 329.698727446 * ((temp - 60.0) ** -0.1332047592)
        green = 288.1221695283 * ((temp - 60.0) ** -0.0755148492)
        blue = 255.0
    clamp = lambda v: max(0.0, min(255.0, v)) / 255.0
    return clamp(red), clamp(green), clamp(blue)


def studio_sun_vector(azimuth_deg: float, elevation_deg: float) -> tuple[float, float, float]:
    az = math.radians(azimuth_deg)
    el = math.radians(max(0.0, min(90.0, elevation_deg)))
    return (
        math.sin(az) * math.cos(el),
        math.sin(el),
        math.cos(az) * math.cos(el),
    )


def blender_from_studio(x: float, y: float, z: float) -> tuple[float, float, float]:
    return (x, -z, y)


def sun_angular_diameter_deg(lighting: dict | None, *, look: str | None = None) -> float | None:
    """Validate the optional Blender-only, soft_daylight sun diameter in degrees."""
    lighting = lighting or {}
    sun = lighting.get("sun") or {}
    if "angular_diameter_deg" not in sun:
        return None
    value = sun["angular_diameter_deg"]
    if type(value) not in (int, float) or not 0 <= value <= 180 or not math.isfinite(value):
        raise ValueError("lighting.sun.angular_diameter_deg must be a finite number in [0, 180]")
    if lighting.get("preset") != "soft_daylight" or (look is not None and look != "photoreal"):
        raise ValueError("lighting.sun.angular_diameter_deg requires photoreal soft_daylight")
    return float(value)


def resolve_lighting(lighting: dict | None) -> dict:
    lighting = dict(lighting or {})
    diameter = sun_angular_diameter_deg(lighting)
    preset = lighting.get("preset") or "three_point"
    base = PRESET_LIGHTING.get(preset, PRESET_LIGHTING["three_point"])
    sun = dict(base["sun"])
    sun.update({k: v for k, v in (lighting.get("sun") or {}).items() if v is not None})
    return {
        "preset": preset,
        "hdri": lighting.get("hdri"),
        "hdri_strength": float(lighting.get("hdri_strength", 0.6)),
        "sun": {
            "azimuth_deg": float(sun.get("azimuth_deg", 42.0)),
            "elevation_deg": float(sun.get("elevation_deg", 48.0)),
            "intensity": float(sun.get("intensity", 1.0)),
            "temperature_k": float(sun.get("temperature_k", 5600.0)),
            **({"angular_diameter_deg": diameter} if diameter is not None else {}),
        },
        "exposure": float(lighting.get("exposure", base["exposure"])),
        "shadow_lift": float(lighting.get("shadow_lift", base["shadow_lift"])),
        "contrast_ratio": float(lighting.get("contrast_ratio", base["contrast_ratio"])),
        "world": base["world"],
        "world_strength": base["world_strength"],
    }


def _add_light(name: str, kind: str, location, energy: float, color=(1, 1, 1), size: float = 0.4):
    import bpy

    data = bpy.data.lights.new(name, kind)
    data.energy = energy
    data.color = color
    if kind == "AREA":
        data.size = size
    if kind == "SUN":
        data.angle = 0.018 if "Moon" in name or name.endswith("Moon") else 0.009
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    bpy.context.collection.objects.link(obj)
    return obj


def _aim(obj, target=(0.0, 0.0, 1.0)) -> None:
    import mathutils

    direction = mathutils.Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def setup_world(hdri: str | None, strength: float, color=(0.04, 0.045, 0.055)) -> None:
    import bpy

    world = bpy.data.worlds.new("MS_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputWorld")
    background = nodes.new("ShaderNodeBackground")
    background.inputs["Strength"].default_value = max(0.02, strength)
    if hdri and Path(hdri).exists():
        env = nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(hdri)
        links.new(env.outputs["Color"], background.inputs["Color"])
    else:
        background.inputs["Color"].default_value = (color[0], color[1], color[2], 1.0)
    links.new(background.outputs["Background"], output.inputs["Surface"])


def _place_sun(name: str, lighting: dict, energy: float, kind: str = "SUN"):
    sun = lighting["sun"]
    sx, sy, sz = studio_sun_vector(sun["azimuth_deg"], sun["elevation_deg"])
    bx, by, bz = blender_from_studio(sx * 6.0, sy * 6.0 + 0.4, sz * 6.0)
    color = kelvin_rgb(sun["temperature_k"])
    obj = _add_light(name, kind, (bx, by, bz), energy, color, 0.35)
    _aim(obj)
    return obj


def setup_lighting(lighting: dict | str, hdri: str | None = None, strength: float = 0.6, look: str = "photoreal") -> dict:
    if isinstance(lighting, str):
        lighting = {"preset": lighting, "hdri": hdri, "hdri_strength": strength}
    # Fail before creating or replacing any Blender lights/world.
    diameter = sun_angular_diameter_deg(lighting, look=look)
    resolved = resolve_lighting(lighting)
    hdri = hdri if hdri is not None else resolved.get("hdri")
    world_strength = resolved["world_strength"] + resolved["shadow_lift"] * 0.22
    if hdri:
        world_strength = max(world_strength, float(resolved["hdri_strength"]))
    setup_world(hdri, world_strength, resolved["world"])

    key_scale = 620.0 * resolved["sun"]["intensity"]
    fill_scale = key_scale / max(1.0, resolved["contrast_ratio"])
    lift = resolved["shadow_lift"]
    color = kelvin_rgb(resolved["sun"]["temperature_k"])

    # Church and painting looks keep the workshop light of that medium.
    if look in {"byzantine_icon", "byzantine_mosaic"}:
        _add_light("MS_Key", "AREA", (0.2, -3.2, 2.4), 300, (1.0, 0.96, 0.88), 3.2)
        _add_light("MS_Fill", "AREA", (-1.6, -2.4, 1.8), 180 + lift * 80, (0.96, 0.94, 0.88), 3.0)
        return resolved
    if look == "fresco":
        _add_light("MS_Key", "AREA", (1.8, -3.4, 3.4), 340, (1.0, 0.95, 0.86), 3.4)
        _add_light("MS_Fill", "AREA", (-2.2, -2.6, 2.2), 260 + lift * 70, (0.92, 0.90, 0.82), 3.6)
        return resolved
    if look == "stained_glass":
        back = _add_light("MS_Back", "AREA", (0.0, 2.8, 2.2), 900, (0.72, 0.82, 1.0), 2.4)
        back.rotation_euler = (1.2, 0.0, 0.0)
        _add_light("MS_Fill", "AREA", (0.4, -2.2, 2.0), 80 + lift * 90, (1.0, 0.92, 0.75), 2.0)
        return resolved
    if look == "baroque":
        key = _place_sun("MS_Key", resolved, 980 * resolved["sun"]["intensity"], "AREA")
        key.data.size = 0.55
        key.data.color = (1.0, 0.82, 0.62)
        _add_light("MS_Fill", "AREA", (-2.4, -1.6, 1.6), 160 + lift * 90, (0.62, 0.46, 0.34), 2.4)
        _add_light("MS_Rim", "AREA", (0.4, -2.8, 2.2), 90 + lift * 40, (0.72, 0.56, 0.40), 2.8)
        return resolved
    if look in {"sculpture_marble", "sculpture_bronze", "ecorche"}:
        key = _place_sun("MS_Key", resolved, 620 * resolved["sun"]["intensity"], "AREA")
        key.data.size = 1.0
        _add_light("MS_Fill", "AREA", (-2.2, -2.0, 2.0), fill_scale * 0.35 + lift * 90, (0.82, 0.86, 0.92), 2.2)
        rim = _add_light("MS_Rim", "AREA", (-0.4, 2.6, 2.6), 280, (1, 1, 1), 0.8)
        rim.rotation_euler = (1.15, 0.0, 0.0)
        return resolved

    preset = resolved["preset"]
    if preset == "moonlit_night":
        moon = _place_sun("MS_Moon", resolved, 3.1 * resolved["sun"]["intensity"], "SUN")
        moon.data.color = kelvin_rgb(resolved["sun"]["temperature_k"])
        moon.data.angle = 0.022
        rim = _place_sun("MS_Rim", resolved, 280 * resolved["sun"]["intensity"], "AREA")
        rim.data.size = 1.2
        rim.data.color = (0.58, 0.72, 1.0)
        sky = _add_light("MS_Sky", "AREA", (-2.4, -1.8, 3.4), 28 + lift * 70, (0.36, 0.48, 0.78), 4.2)
        sky.rotation_euler = (0.9, 0.0, 0.4)
        _add_light("MS_Fill", "AREA", (1.8, -2.6, 1.6), fill_scale * 0.16 + lift * 55, (0.32, 0.42, 0.66), 2.8)
        face = _add_light("MS_Face", "AREA", (0.3, -3.0, 1.65), 48 + fill_scale * 0.08 + lift * 56, (0.52, 0.62, 0.86), 1.8)
        face.rotation_euler = (1.15, 0.0, 0.0)
        return resolved
    if preset == "caravaggio_candle":
        key = _place_sun("MS_Key", resolved, 1100 * resolved["sun"]["intensity"], "AREA")
        key.data.size = 0.28
        key.data.color = color
        _add_light("MS_Fill", "AREA", (-2.2, -1.4, 1.4), fill_scale * 0.12 + lift * 40, (0.42, 0.26, 0.16), 1.2)
        return resolved
    if preset == "cathedral_glass":
        back = _place_sun("MS_Back", resolved, 860 * resolved["sun"]["intensity"], "AREA")
        back.data.size = 2.2
        back.data.color = (0.62, 0.74, 1.0)
        _add_light("MS_Fill", "AREA", (0.3, -2.4, 1.8), fill_scale * 0.28 + lift * 80, (1.0, 0.86, 0.62), 2.4)
        ruby = _add_light("MS_Ruby", "AREA", (-1.8, 2.2, 2.4), 240, (1.0, 0.28, 0.22), 1.6)
        ruby.rotation_euler = (1.1, 0.0, 0.4)
        return resolved
    if preset == "golden_hour":
        sun = _place_sun("MS_Sun", resolved, 3.6 * resolved["sun"]["intensity"], "SUN")
        sun.data.color = color
        _add_light("MS_Fill", "AREA", (-2.6, -1.4, 1.8), fill_scale * 0.3 + lift * 70, (0.55, 0.42, 0.62), 2.6)
        rim = _add_light("MS_Rim", "AREA", (0.2, 2.8, 2.2), 360 * resolved["sun"]["intensity"], color, 1.1)
        rim.rotation_euler = (1.15, 0.0, 0.0)
        return resolved
    if preset == "rainy_dusk":
        sun = _place_sun("MS_Sun", resolved, 1.6 * resolved["sun"]["intensity"], "SUN")
        sun.data.color = color
        _add_light("MS_Sky", "AREA", (-2.8, 1.6, 2.8), 90 + lift * 80, (0.55, 0.64, 0.82), 3.4)
        _add_light("MS_Fill", "AREA", (2.0, -2.2, 1.5), fill_scale * 0.28 + lift * 60, (0.48, 0.54, 0.66), 2.4)
        return resolved
    if preset == "dramatic_rim":
        rim = _place_sun("MS_Rim", resolved, 780 * resolved["sun"]["intensity"], "AREA")
        rim.data.size = 1.2
        rim.data.color = (0.62, 0.78, 1.0)
        key = _add_light("MS_Key", "AREA", (2.4, -2.2, 1.6), 180 * resolved["sun"]["intensity"], color, 0.8)
        _aim(key)
        _add_light("MS_Fill", "AREA", (0.0, -2.8, 1.2), fill_scale * 0.2 + lift * 50, (0.7, 0.75, 0.9), 2.0)
        return resolved
    if preset == "soft_daylight":
        sun = _place_sun("MS_Sun", resolved, 3.2 * resolved["sun"]["intensity"], "SUN")
        sun.data.color = color
        if diameter is not None:
            sun.data.angle = math.radians(diameter)
        _add_light("MS_Sky", "AREA", (-3.0, 2.0, 3.0), 120 + lift * 60, (0.75, 0.84, 1.0), 3.0)
        return resolved
    if preset in {"studio_highkey", "clean_studio"}:
        key = _place_sun("MS_Key", resolved, 500 * resolved["sun"]["intensity"], "AREA")
        key.data.size = 2.4
        key.data.color = color
        _add_light("MS_Fill", "AREA", (-2.4, -2.6, 2.4), fill_scale * 0.7 + lift * 120, (0.95, 0.97, 1.0), 2.6)
        _add_light("MS_Back", "AREA", (0.0, 3.0, 2.6), 260, (1, 1, 1), 2.0)
        return resolved

    key = _place_sun("MS_Key", resolved, key_scale, "AREA")
    key.data.size = 1.1
    key.data.color = color
    fill = _add_light("MS_Fill", "AREA", (-2.6, -1.8, 2.1), fill_scale * 0.55 + lift * 80, (0.75, 0.84, 1.0), 1.6)
    fill.rotation_euler = (1.0, 0.0, 0.8)
    rim = _add_light("MS_Rim", "AREA", (0.2, 2.7, 2.7), 420, (1, 1, 1), 0.9)
    rim.rotation_euler = (1.2, 0.0, 0.0)
    return resolved


def apply_view_grade(lighting: dict) -> None:
    import bpy

    resolved = resolve_lighting(lighting)
    scene = bpy.context.scene
    try:
        scene.view_settings.view_transform = "AgX"
    except TypeError:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = resolved["exposure"]
    scene.view_settings.gamma = 1.0
    # Filmic / AgX already rolls the toe; a small look keeps night contrast without clipping.
    try:
        scene.view_settings.look = "AgX - Base Contrast" if resolved["contrast_ratio"] >= 5.5 else "None"
    except TypeError:
        pass
