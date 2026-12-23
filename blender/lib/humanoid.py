from __future__ import annotations

from pathlib import Path

from .materials import material_for
from .meshgen import MORPH_NAMES, BuiltMesh, apply_morph_state, build_character_meshes, is_body_part_visible


def _clear_scene() -> None:
    import bpy

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights, bpy.data.curves):
        for item in list(block):
            block.remove(item)


def _mesh_from_built(built: BuiltMesh, morphs: dict[str, float], outfit_color: str, skin_hex: str):
    import bpy

    mesh = bpy.data.meshes.new(built.name)
    verts = [
        (built.positions[i], built.positions[i + 2], built.positions[i + 1])
        for i in range(0, len(built.positions), 3)
    ]
    faces = [tuple(built.indices[i : i + 3]) for i in range(0, len(built.indices), 3)]
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(built.name, mesh)
    bpy.context.collection.objects.link(obj)

    obj.shape_key_add(name="Basis")
    for morph_name in MORPH_NAMES:
        key = obj.shape_key_add(name=morph_name)
        delta = built.morphs[morph_name]
        for vi in range(len(mesh.vertices)):
            base = mesh.vertices[vi].co
            key.data[vi].co = (
                base.x + delta[vi * 3],
                base.y + delta[vi * 3 + 2],
                base.z + delta[vi * 3 + 1],
            )
        key.value = float(morphs[morph_name])

    mat = material_for(built.material, outfit_color, skin_hex)
    obj.data.materials.append(mat)
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj["morphstage_part"] = built.name
    return obj


def try_import_glb(path: Path):
    import bpy

    if not path.exists():
        return None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    imported = [obj for obj in bpy.data.objects if obj not in before]
    return imported or None


def try_mpfb_available() -> bool:
    try:
        import addon_utils

        for mod in addon_utils.modules():
            name = getattr(mod, "__name__", "")
            if "mpfb" in name.lower():
                return True
    except Exception:
        return False
    return False


def apply_shape_keys(objects, morphs: dict[str, float]) -> None:
    for obj in objects:
        if obj.type != "MESH" or not obj.data.shape_keys:
            continue
        keys = obj.data.shape_keys.key_blocks
        for name, value in morphs.items():
            if name in keys:
                keys[name].value = float(value)


def build_character(scene: dict, glb_path: Path | None = None, prefer_mpfb: bool = False):
    import bpy

    _clear_scene()
    character = scene["character"]
    morphs = character["morphs"]
    outfit_color = character["outfit_color"]
    skin_hex = character.get("resolved_skin") or "#c68642"

    imported = None
    source = "procedural"
    if glb_path:
        imported = try_import_glb(glb_path)
        if imported:
            source = "glb"
            apply_shape_keys(imported, morphs)
    if imported is None and prefer_mpfb and try_mpfb_available():
        # MPFB2 is optional and GPL as an add-on. morphstage never vendors it.
        # If a user installed it, we still keep the procedural fallback as the
        # commercial-safe default path and only note availability.
        source = "procedural"

    objects = []
    if imported:
        objects = imported
    else:
        for built in build_character_meshes(character["outfit"]):
            obj = _mesh_from_built(built, morphs, outfit_color, skin_hex)
            obj.hide_render = not is_body_part_visible(character["outfit"], built.name)
            obj.hide_viewport = obj.hide_render
            objects.append(obj)

    root = bpy.data.objects.new("morphstage_character", None)
    bpy.context.collection.objects.link(root)
    for obj in objects:
        obj.parent = root
    return root, objects, source


def posed_preview_positions(outfit: str, morphs: dict[str, float]) -> dict[str, list[float]]:
    """CPU helper used by tests; does not require bpy."""
    result = {}
    for mesh in build_character_meshes(outfit):
        result[mesh.name] = apply_morph_state(mesh, morphs)
    return result
