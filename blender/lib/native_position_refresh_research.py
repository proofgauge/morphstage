"""Pinned native groom evaluated-position refresh, shared by scalp and face.

Blender 4.3.2 research only. The native control data, geometry type, radius and
contact computations remain in existing groom implementations. One persistent
identity-position graph per owned object; no per-update datablock replacement.
"""
from .hair_strands import make_native_hair_object, update_native_hair_object, set_native_hair_color

_NAME = "MS_NativeGroomPositionRefresh"
_MARKER = "morphstage_native_position_refresh_research"


def _version():
    import bpy
    if tuple(bpy.app.version) != (4, 3, 2):
        raise ValueError("Native position refresh research is pinned to Blender 4.3.2")


def _owned(group):
    return (group is not None and group.bl_idname == "GeometryNodeTree"
            and group.name.startswith(_NAME) and bool(group.get(_MARKER, False)))


def release_native_refresh_group(group):
    import bpy
    if _owned(group) and group.users == 0:
        bpy.data.node_groups.remove(group)


def purge_unused_native_refresh_groups():
    import bpy
    for group in list(bpy.data.node_groups):
        release_native_refresh_group(group)


def drop_native_refresh_object(obj, group=None):
    import bpy
    if obj is not None:
        data = obj.data
        materials = list(data.materials)
        bpy.data.objects.remove(obj, do_unlink=True)
        if data.users == 0:
            bpy.data.hair_curves.remove(data)
        for mat in materials:
            if mat is not None and mat.users == 0:
                bpy.data.materials.remove(mat)
    release_native_refresh_group(group)


def _validate(obj, group):
    if (obj.type != "CURVES" or not _owned(group) or len(obj.modifiers) != 1
            or obj.modifiers[0].type != "NODES" or obj.modifiers[0].node_group != group
            or not obj.modifiers[0].show_render or not obj.modifiers[0].show_viewport):
        raise ValueError("Native evaluated-position refresh is missing")
    types = {node.bl_idname: node for node in group.nodes}
    if len(group.nodes) != 4 or set(types) != {
        "NodeGroupInput", "NodeGroupOutput", "GeometryNodeInputPosition", "GeometryNodeSetPosition"
    }:
        raise ValueError("Native evaluated-position refresh was edited")
    setter = types["GeometryNodeSetPosition"]
    actual = {(link.from_node.bl_idname, link.from_socket.name,
               link.to_node.bl_idname, link.to_socket.name) for link in group.links}
    expected = {
        ("NodeGroupInput", "Geometry", "GeometryNodeSetPosition", "Geometry"),
        ("GeometryNodeInputPosition", "Position", "GeometryNodeSetPosition", "Position"),
        ("GeometryNodeSetPosition", "Geometry", "NodeGroupOutput", "Geometry"),
    }
    if (len(group.links) != 3 or actual != expected or any(node.mute for node in group.nodes)
            or not setter.inputs["Selection"].default_value
            or setter.inputs["Selection"].is_linked or setter.inputs["Offset"].is_linked
            or tuple(setter.inputs["Offset"].default_value) != (0., 0., 0.)):
        raise ValueError("Native evaluated-position refresh was edited")


def _attach(obj):
    import bpy
    if obj.type != "CURVES" or len(obj.modifiers):
        raise ValueError("Require an unmodified native groom Curves object")
    group = bpy.data.node_groups.new(_NAME, "GeometryNodeTree")
    modifier = None
    try:
        group[_MARKER] = True
        for io in ("INPUT", "OUTPUT"):
            group.interface.new_socket(name="Geometry", in_out=io, socket_type="NodeSocketGeometry")
        src = group.nodes.new("NodeGroupInput")
        dst = group.nodes.new("NodeGroupOutput")
        pos = group.nodes.new("GeometryNodeInputPosition")
        setter = group.nodes.new("GeometryNodeSetPosition")
        setter.inputs["Selection"].default_value = True
        setter.inputs["Offset"].default_value = (0., 0., 0.)
        group.links.new(src.outputs["Geometry"], setter.inputs["Geometry"])
        group.links.new(pos.outputs["Position"], setter.inputs["Position"])
        group.links.new(setter.outputs["Geometry"], dst.inputs["Geometry"])
        modifier = obj.modifiers.new(_NAME, "NODES")
        modifier.node_group = group
        _validate(obj, group)
        return group
    except Exception:
        if modifier is not None:
            obj.modifiers.remove(modifier)
        if group.users == 0:
            bpy.data.node_groups.remove(group)
        raise


def make_native_refresh_object(name, bundle, color):
    _version()
    obj = make_native_hair_object(name, bundle, color)
    try:
        return obj, _attach(obj)
    except Exception:
        drop_native_refresh_object(obj)
        raise


def update_native_refresh_object(obj, group, bundle, color):
    _version()
    _validate(obj, group)
    update_native_hair_object(obj, bundle)
    # Request evaluated display data; the existing modifier uses Blender's
    # position attribute writer and its evaluated-curve invalidation path.
    obj.update_tag(refresh={"DATA"})
    set_native_hair_color(obj, color)
