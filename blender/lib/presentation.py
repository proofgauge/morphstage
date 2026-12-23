"""Cinematic staging: cast-shadow-only and backlit silhouette."""

from __future__ import annotations

PRESENTATIONS = ("normal", "shadow_only", "silhouette")


def resolve_presentation(scene: dict | None) -> str:
    mode = ((scene or {}).get("stage") or {}).get("presentation") or "normal"
    return mode if mode in PRESENTATIONS else "normal"


def _character_objects():
    import bpy

    for obj in bpy.data.objects:
        if obj.get("morphstage_part"):
            yield obj


def darken_character_for_silhouette() -> None:
    for obj in _character_objects():
        for slot in obj.material_slots:
            mat = slot.material
            if mat is None or not mat.use_nodes:
                continue
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            if bsdf is None or "Base Color" not in bsdf.inputs:
                continue
            color = bsdf.inputs["Base Color"].default_value
            bsdf.inputs["Base Color"].default_value = (color[0] * 0.18, color[1] * 0.16, color[2] * 0.14, 1.0)
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = 0.0


def hide_character_from_camera() -> None:
    for obj in _character_objects():
        obj.visible_camera = False
        obj.visible_shadow = True
        if hasattr(obj, "visible_diffuse"):
            obj.visible_diffuse = True
        if hasattr(obj, "visible_glossy"):
            obj.visible_glossy = False


def soften_shadow_lights() -> None:
    import bpy

    for obj in bpy.data.objects:
        if obj.type != "LIGHT":
            continue
        data = obj.data
        if data.type == "SUN":
            data.angle = max(float(getattr(data, "angle", 0.009)), 0.055)
        elif data.type == "AREA":
            data.size = max(float(getattr(data, "size", 0.4)), 1.35)


def _clear_lights() -> None:
    import bpy

    for obj in list(bpy.data.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)


def _emissive_wall(strength: float, color=(1.0, 0.94, 0.82)) -> None:
    import bpy

    wall = bpy.data.objects.get("MS_Wall")
    if wall is None or not wall.data.materials:
        return
    mat = wall.data.materials[0]
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (color[0], color[1], color[2], 1.0)
    emission.inputs["Strength"].default_value = strength
    links.new(emission.outputs["Emission"], output.inputs["Surface"])


def setup_silhouette_lighting(lighting: dict) -> None:
    from .lighting import _place_sun, kelvin_rgb, resolve_lighting, setup_world

    resolved = resolve_lighting(lighting)
    _clear_lights()
    # Dark world so the front of the figure falls off; the wall carries the bright field.
    setup_world(None, 0.04, (0.02, 0.018, 0.016))
    back = dict(resolved)
    back["sun"] = dict(resolved["sun"])
    key = _place_sun("MS_Backlight", back, 6.2 * resolved["sun"]["intensity"], "SUN")
    key.data.color = kelvin_rgb(resolved["sun"]["temperature_k"])
    key.data.angle = 0.03
    _emissive_wall(8.5, (1.0, 0.95, 0.86))


def setup_shadow_only_lighting(lighting: dict) -> None:
    from .lighting import _place_sun, kelvin_rgb, resolve_lighting, setup_world

    resolved = resolve_lighting(lighting)
    _clear_lights()
    setup_world(None, 0.28, (0.62, 0.58, 0.52))
    key = _place_sun("MS_Key", resolved, 5.2 * resolved["sun"]["intensity"], "SUN")
    key.data.color = kelvin_rgb(resolved["sun"]["temperature_k"])
    key.data.angle = 0.05
    soften_shadow_lights()


def apply_presentation(scene: dict, lighting: dict) -> str:
    mode = resolve_presentation(scene)
    if mode == "shadow_only":
        setup_shadow_only_lighting(lighting)
        hide_character_from_camera()
    elif mode == "silhouette":
        setup_silhouette_lighting(lighting)
        darken_character_for_silhouette()
    return mode
