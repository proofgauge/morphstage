"""Diagnose Blender's evaluated centreline, not the eight authored straight links.

Call in Blender 4.3 with a bounded actual StrandBundle. Radius/capsule,
all curves, the exact Cycles implementation, temporal continuity and visual
acceptance are deliberately outside this diagnostic. No assets are saved.
"""

def evaluated_centerline_counts(asset,posed,given):
    import bpy
    import numpy as np
    from lib.hair_strands import make_native_hair_object
    from lib import hair_triangle_contact as ct
    sub=given
    obj=make_native_hair_object("development_probe",sub,color="#24190f")
    g=bpy.data.node_groups.new("actual_evaluated_pose_curve","GeometryNodeTree")
    g.interface.new_socket(name="Geometry",in_out="INPUT",socket_type="NodeSocketGeometry")
    g.interface.new_socket(name="Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry")
    nodes=g.nodes;link=g.links.new
    read=nodes.new("GeometryNodeObjectInfo");read.inputs["Object"].default_value=obj
    cp=nodes.new("GeometryNodeCurveToPoints");cp.mode="EVALUATED"
    vv=nodes.new("GeometryNodePointsToVertices");dst=nodes.new("NodeGroupOutput")
    link(read.outputs["Geometry"],cp.inputs["Curve"]);link(cp.outputs["Points"],vv.inputs["Points"]);link(vv.outputs["Mesh"],dst.inputs["Geometry"])
    mo=bpy.data.objects.new("audit_mesh",bpy.data.meshes.new("mesh"));bpy.context.collection.objects.link(mo)
    modifier=mo.modifiers.new("Evaluated curve probe","NODES");modifier.node_group=g
    ev=mo.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh()
    if len(mesh.vertices)!=85*len(sub.positions):raise ValueError("Unexpected Blender evaluated resolution; refusing to misindex")
    flat=np.empty(len(mesh.vertices)*3,np.float32);mesh.vertices.foreach_get("co",flat);ev.to_mesh_clear()
    gm=mo.data; curves=obj.data; mat=curves.materials[0]
    bpy.data.objects.remove(mo,do_unlink=True); bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.meshes.remove(gm); bpy.data.hair_curves.remove(curves); bpy.data.node_groups.remove(g)
    if mat.users==0: bpy.data.materials.remove(mat)
    xp=flat.reshape(len(sub.positions),85,3)
    pos=np.stack((xp[:,:,0],xp[:,:,2],-xp[:,:,1]),axis=-1).astype(float)
    anchor_error=float(np.linalg.norm(pos[:,::12]-sub.positions.astype(float),axis=2).max())
    if anchor_error>1.e-6:raise ValueError("Unexpected evaluated centreline knot mapping")
    surf=ct.TriangleSurface(asset,posed)
    count_negative=ray_count=0; touched=set();least=float('inf')
    for row,path in enumerate(pos):
        for j in range(1,85):
            _n,gap,_dist=surf.gap(path[j])
            least=min(least,gap)
            if gap< -1e-7:
                count_negative+=1;touched.add(row)
            n,hit,_length=surf.segment(path[j-1],path[j],j==1)
            if n is not None:
                ray_count+=1;touched.add(row)
    return dict(curves=len(sub.positions),native_points=len(sub.positions)*85,points_per_curve=85,max_knot_error_m=anchor_error,negative_samples=count_negative,finite_ray_hits=ray_count,unique_rows=len(touched),min_gap_m=least)
