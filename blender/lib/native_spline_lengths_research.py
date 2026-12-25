"""Actual Blender Spline Length field on each native spline plus endpoints.
The curve-domain length is propagated to both Count=2 evaluated points.
A separate native 85-point audit verifies the numerical meaning.
"""
import numpy as np

def read_lengths_and_endpoints(obj,count):
    import bpy
    g=bpy.data.node_groups.new("Measure per native spline length","GeometryNodeTree")
    for io in ("INPUT","OUTPUT"):
        g.interface.new_socket(name="Geometry",in_out=io,socket_type="NodeSocketGeometry")
    n=g.nodes;l=g.links.new
    read=n.new("GeometryNodeObjectInfo");read.inputs["Object"].default_value=obj
    length=n.new("GeometryNodeSplineLength")
    store_len=n.new("GeometryNodeStoreNamedAttribute");store_len.data_type="FLOAT";store_len.domain="CURVE"
    store_len.inputs["Name"].default_value="groom_probe_spline_length"
    l(read.outputs["Geometry"],store_len.inputs["Geometry"]);l(length.outputs["Length"],store_len.inputs["Value"])
    rad=n.new("GeometryNodeInputRadius");store_rad=n.new("GeometryNodeStoreNamedAttribute");store_rad.data_type="FLOAT";store_rad.domain="POINT"
    store_rad.inputs["Name"].default_value="groom_probe_radius"
    l(store_len.outputs["Geometry"],store_rad.inputs["Geometry"]);l(rad.outputs["Radius"],store_rad.inputs["Value"])
    cp=n.new("GeometryNodeCurveToPoints");cp.mode="COUNT";cp.inputs["Count"].default_value=2
    vv=n.new("GeometryNodePointsToVertices");dst=n.new("NodeGroupOutput")
    l(store_rad.outputs["Geometry"],cp.inputs["Curve"]);l(cp.outputs["Points"],vv.inputs["Points"]);l(vv.outputs["Mesh"],dst.inputs["Geometry"])
    me=bpy.data.meshes.new("measure native lengths");mo=bpy.data.objects.new("measure native lengths",me);bpy.context.collection.objects.link(mo)
    mod=mo.modifiers.new("Read lengths/ends","NODES");mod.node_group=g
    ev=mo.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh()
    try:
        total=len(mesh.vertices)
        if total!=2*count:raise ValueError("Wrong endpoint count; HOLD")
        p=np.empty(total*3,np.float32);mesh.vertices.foreach_get("co",p);p=p.reshape(count,2,3)
        p=np.stack((p[:,:,0],p[:,:,2],-p[:,:,1]),axis=-1)
        attrs=[]
        for name in ("groom_probe_spline_length","groom_probe_radius"):
            attr=mesh.attributes.get(name)
            if attr is None or len(attr.data)!=total:raise ValueError("Native attribute unavailable; HOLD")
            v=np.empty(total,np.float32);attr.data.foreach_get("value",v);attrs.append(v.reshape(count,2))
        L,R=attrs
        if not np.isfinite(L).all() or np.any(L<=0.) or not np.array_equal(L[:,0].view(np.uint32),L[:,1].view(np.uint32)):
            raise ValueError("Wrong per-spline length propagation; HOLD")
        if not np.isfinite(p).all() or not np.isfinite(R).all() or np.any(R<=0.):raise ValueError("Invalid endpoint or radius; HOLD")
        return L[:,0].copy(),p,R
    finally:
        ev.to_mesh_clear();bpy.data.objects.remove(mo,do_unlink=True);bpy.data.meshes.remove(me);bpy.data.node_groups.remove(g)

def verify_direct_evaluated_length(field,dense):
    """No impact on the physical gate. Establish correct readback semantics
    vs actual 85 evaluated points, not inferred Catmull-Rom formulas."""
    dense=np.asarray(dense)
    if dense.ndim!=3 or dense.shape[1:]!=(85,3) or not np.isfinite(dense).all():
        raise ValueError("Expected native evaluated 85-point geometry; HOLD")
    field=np.asarray(field,float)
    arc=np.linalg.norm(np.diff(dense.astype(float),axis=1),axis=-1).sum(1)
    if field.shape!=arc.shape or not np.isfinite(field).all() or np.max(np.abs(field-arc))>1e-6:
        raise ValueError("Spline length not confirmed by actual evaluation; HOLD")
    return float(np.max(np.abs(field-arc))*1e6)
