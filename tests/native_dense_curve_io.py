"""Native Blender evaluated positions and real radius attributes, read-only probe."""
import numpy as np

def read_evaluated(obj,count):
    import bpy
    g=bpy.data.node_groups.new("ReadExistingCurveEvaluation","GeometryNodeTree")
    for io in ("INPUT","OUTPUT"):
        g.interface.new_socket(name="Geometry",in_out=io,socket_type="NodeSocketGeometry")
    nodes=g.nodes;link=g.links.new
    read=nodes.new("GeometryNodeObjectInfo");read.inputs["Object"].default_value=obj
    rad=nodes.new("GeometryNodeInputRadius")
    store=nodes.new("GeometryNodeStoreNamedAttribute");store.data_type="FLOAT";store.domain="POINT"
    store.inputs["Name"].default_value="groom_proof_radius"
    link(read.outputs["Geometry"],store.inputs["Geometry"]);link(rad.outputs["Radius"],store.inputs["Value"])
    cp=nodes.new("GeometryNodeCurveToPoints");cp.mode="EVALUATED"
    vv=nodes.new("GeometryNodePointsToVertices");dst=nodes.new("NodeGroupOutput")
    link(store.outputs["Geometry"],cp.inputs["Curve"]);link(cp.outputs["Points"],vv.inputs["Points"]);link(vv.outputs["Mesh"],dst.inputs["Geometry"])
    me=bpy.data.meshes.new("measure");mo=bpy.data.objects.new("measure",me);bpy.context.collection.objects.link(mo)
    m=mo.modifiers.new("Read geometry","NODES");m.node_group=g
    ev=mo.evaluated_get(bpy.context.evaluated_depsgraph_get())
    eval_mesh=ev.to_mesh()
    try:
        total=len(eval_mesh.vertices)
        if total<=0 or total%count:raise ValueError("Unequal or empty native rows")
        attr=eval_mesh.attributes.get("groom_proof_radius")
        if attr is None or len(attr.data)!=total:raise ValueError("Native evaluated radius attribute not propagated")
        flat=np.empty(total*3,np.float32);eval_mesh.vertices.foreach_get("co",flat)
        radii=np.empty(total,np.float32);attr.data.foreach_get("value",radii)
        p=flat.reshape(count,-1,3)
        return np.stack((p[:,:,0],p[:,:,2],-p[:,:,1]),axis=-1),radii.reshape(count,-1)
    finally:
        ev.to_mesh_clear();bpy.data.objects.remove(mo,do_unlink=True);bpy.data.meshes.remove(me);bpy.data.node_groups.remove(g)

def make_poly(name,gpos,radii):
    """Dense explicit poly through a documented node enum, not an integer guessed for curve_type."""
    import bpy
    p=np.asarray(gpos,np.float32);r=np.asarray(radii,np.float32)
    if p.ndim!=3 or p.shape[:2]!=r.shape or p.shape[-1]!=3 or np.any(r<=0.) or not np.isfinite(p).all() or not np.isfinite(r).all():
        raise ValueError("Invalid dense native curve geometry")
    d=bpy.data.hair_curves.new(name);d.add_curves([p.shape[1]]*len(p))
    co=np.stack((p[:,:,0],-p[:,:,2],p[:,:,1]),axis=-1)
    d.attributes["position"].data.foreach_set("vector",np.ascontiguousarray(co).ravel())
    attr=d.attributes.new("radius","FLOAT","POINT");attr.data.foreach_set("value",np.ascontiguousarray(r).ravel())
    obj=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(obj)
    g=bpy.data.node_groups.new("SetDensePolylineExplicitly","GeometryNodeTree")
    for io in ("INPUT","OUTPUT"):
        g.interface.new_socket(name="Geometry",in_out=io,socket_type="NodeSocketGeometry")
    src=g.nodes.new("NodeGroupInput");dst=g.nodes.new("NodeGroupOutput")
    poly=g.nodes.new("GeometryNodeCurveSplineType");poly.spline_type="POLY"
    g.links.new(src.outputs["Geometry"],poly.inputs["Curve"]);g.links.new(poly.outputs["Curve"],dst.inputs["Geometry"])
    m=obj.modifiers.new("Exact dense polyline","NODES");m.node_group=g
    return obj
