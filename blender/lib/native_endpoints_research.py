"""Read actual Blender evaluated curve endpoint samples via COUNT=2.
For open native curves, both endpoint samples are checked against
the real stored controls; this does not read any intermediate point.
"""
import numpy as np

def read_endpoints(obj,count):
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
    cp=nodes.new("GeometryNodeCurveToPoints");cp.mode="COUNT";cp.inputs["Count"].default_value=2
    vv=nodes.new("GeometryNodePointsToVertices");dst=nodes.new("NodeGroupOutput")
    link(store.outputs["Geometry"],cp.inputs["Curve"]);link(cp.outputs["Points"],vv.inputs["Points"]);link(vv.outputs["Mesh"],dst.inputs["Geometry"])
    me=bpy.data.meshes.new("measure");mo=bpy.data.objects.new("measure",me);bpy.context.collection.objects.link(mo)
    m=mo.modifiers.new("Read geometry","NODES");m.node_group=g
    ev=mo.evaluated_get(bpy.context.evaluated_depsgraph_get())
    eval_mesh=ev.to_mesh()
    try:
        total=len(eval_mesh.vertices)
        if total!=2*count:raise ValueError("Native endpoint count mismatch; HOLD")
        attr=eval_mesh.attributes.get("groom_proof_radius")
        if attr is None or len(attr.data)!=total:raise ValueError("Native evaluated radius attribute not propagated")
        flat=np.empty(total*3,np.float32);eval_mesh.vertices.foreach_get("co",flat)
        radii=np.empty(total,np.float32);attr.data.foreach_get("value",radii)
        p=flat.reshape(count,-1,3)
        return np.stack((p[:,:,0],p[:,:,2],-p[:,:,1]),axis=-1),radii.reshape(count,-1)
    finally:
        ev.to_mesh_clear();bpy.data.objects.remove(mo,do_unlink=True);bpy.data.meshes.remove(me);bpy.data.node_groups.remove(g)
