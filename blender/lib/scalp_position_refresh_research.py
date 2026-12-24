"""Scalp-only Blender 4.3.2 evaluated-position refresh research.
No topology, source, radius or shader edits. One persistent graph per object.
"""
def attach_position_refresh(obj):
    import bpy
    if tuple(bpy.app.version)!=(4,3,2):
        raise ValueError("Position refresh research is pinned to Blender 4.3.2")
    if obj.type!="CURVES" or len(obj.modifiers):
        raise ValueError("Require an unmodified native scalp Curves object")
    g=bpy.data.node_groups.new("MS_ScalpPositionRefresh","GeometryNodeTree")
    m=None
    try:
        g["morphstage_scalp_position_refresh_research"]=True
        for io in ("INPUT","OUTPUT"):
            g.interface.new_socket(name="Geometry",in_out=io,socket_type="NodeSocketGeometry")
        src=g.nodes.new("NodeGroupInput");dst=g.nodes.new("NodeGroupOutput")
        pos=g.nodes.new("GeometryNodeInputPosition");set_pos=g.nodes.new("GeometryNodeSetPosition")
        set_pos.inputs["Selection"].default_value=True
        set_pos.inputs["Offset"].default_value=(0.,0.,0.)
        g.links.new(src.outputs["Geometry"],set_pos.inputs["Geometry"])
        g.links.new(pos.outputs["Position"],set_pos.inputs["Position"])
        g.links.new(set_pos.outputs["Geometry"],dst.inputs["Geometry"])
        m=obj.modifiers.new("MS_ScalpPositionRefresh","NODES");m.node_group=g
        if not m.show_render or not m.show_viewport:
            raise ValueError("Position refresh must run in both render and viewport")
        return g
    except Exception:
        if m is not None:obj.modifiers.remove(m)
        if g.users==0:bpy.data.node_groups.remove(g)
        raise
