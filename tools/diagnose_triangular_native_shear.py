"""One no-tune, offline Blender reference swatch; no GNM, exports, disks or scene mutations outside this process."""
import bpy, json, math, time, hashlib
import numpy as np
from mathutils.bvhtree import BVHTree

def run(shear):
    assert bpy.app.version==(4,3,2) and not bpy.app.online_access
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.gravity=(0,0,-9.81);s.render.fps=24;s.frame_start=1;s.frame_end=49
    R=.15; r=.09; n=20; ndisc=96; density=.1211
    # Concentric square-to-disk mesh; mesh area, not nominal circle area, sets mass.
    base=[];F=[]
    for i in range(n+1):
        for j in range(n+1):
            x=(j-n/2)/(n/2);y=(i-n/2)/(n/2)
            if x==0 and y==0: xx=yy=0.
            elif abs(x)>abs(y):
                angle=np.pi/4*y/x;xx,yy=x*np.cos(angle),x*np.sin(angle)
            else:
                angle=np.pi/2-np.pi/4*x/y;xx,yy=y*np.cos(angle),y*np.sin(angle)
            base.append([xx*R,yy*R,.0021])
    for i in range(n):
        for j in range(n):
            a=i*(n+1)+j;b=a+1;c=a+n+2;d=c-1
            F.extend([(a,b,d),(b,c,d)] if (i+j)%2 else [(a,b,c),(a,c,d)])
    F=np.array(F);base=np.array(base)
    E=np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),axis=1),axis=0)
    edge=lambda p:np.linalg.norm(p[E[:,1]]-p[E[:,0]],axis=1)
    areas=lambda p:np.linalg.norm(np.cross(p[F[:,1]]-p[F[:,0]],p[F[:,2]]-p[F[:,0]]),axis=1)/2
    area0=areas(base);e0=edge(base);A=area0.sum();M=A*density
    va=np.bincount(F.ravel(),np.repeat(area0/3,3));mu=M/len(base)
    # Cylinder top at z=0; only one central pin; all off-center swatch nodes float or contact freely.
    bpy.ops.mesh.primitive_cylinder_add(vertices=ndisc,radius=r,depth=.10,location=(0,0,-.05))
    support=bpy.context.object;support.modifiers.new("Disk","COLLISION")
    support.collision.thickness_outer=.001;support.collision.thickness_inner=.001
    mesh=bpy.data.meshes.new("SampleC");mesh.from_pydata(base.tolist(),[],F.tolist());mesh.update()
    obj=bpy.data.objects.new("SampleC",mesh);s.collection.objects.link(obj)
    vg=obj.vertex_groups.new(name="center");center=(n//2)*(n+1)+n//2;vg.add([center],1.,"REPLACE")
    mod=obj.modifiers.new("Reference","CLOTH");m=mod.settings;m.quality=16
    m.mass=mu;m.tension_stiffness=15.;m.compression_stiffness=15.;m.shear_stiffness=shear;m.bending_stiffness=.5
    m.vertex_group_mass=vg.name;m.pin_stiffness=1.;m.use_dynamic_mesh=False
    c=mod.collision_settings;c.use_collision=True;c.collision_quality=4;c.distance_min=.001
    c.use_self_collision=True;c.self_distance_min=.001
    assert m.shear_stiffness == shear and m.bending_model=="ANGULAR"
    assert len(obj.data.polygons)==800 and all(len(f.vertices)==3 for f in obj.data.polygons)
    start={'shear_stiffness':float(m.shear_stiffness),'shear_max':float(m.shear_stiffness_max),'v':len(base),'f':len(F),'sample_diameter_m':2*R,'support_diameter_m':2*r,
           'nominal_area_m2':math.pi*R*R,'mesh_area_m2':A,'mass_kg':M,'vertex_requested_kg':mu,
           'vertex_accepted_kg':m.mass,'tributary_mass_ratio_range':[va.mean()/va.max(),va.mean()/va.min()],
           'native_collision_distance_m':c.distance_min,'no_duplicate_samples':True}
    print('SWATCH_BEGIN '+json.dumps(start),flush=True)
    if not math.isclose(mu,m.mass,rel_tol=1e-6):
        print('SWATCH_END '+json.dumps({'status':'MASS_UNREPRESENTABLE','frames':0,'drape_coefficient':None}),flush=True)
        return None
    def silhouette(p,res):
        # OR-filled triangles sampled at pixel centers. Do not add overlapping projected triangles twice.
        span=.36;cell=span/res; covered=np.zeros((res,res),dtype=bool)
        for tri in p[F,:2]:
            xy=(tri+span/2)/cell-.5
            lo=np.maximum(0,np.ceil(xy.min(0)).astype(int));hi=np.minimum(res-1,np.floor(xy.max(0)).astype(int))
            if np.any(hi<lo):continue
            yy,xx=np.ogrid[lo[1]:hi[1]+1,lo[0]:hi[0]+1];q=[]
            for a,b in zip(xy,np.roll(xy,-1,axis=0)):
                q.append((b[0]-a[0])*(yy-a[1])-(b[1]-a[1])*(xx-a[0]))
            mask=np.logical_or(np.logical_and.reduce([k>=-1e-10 for k in q]),np.logical_and.reduce([k<=1e-10 for k in q]))
            covered[lo[1]:hi[1]+1,lo[0]:hi[0]+1]|=mask
        return float((covered.sum()*cell**2-math.pi*r*r)/(math.pi*(R*R-r*r))*100)
    t0=time.monotonic();prev=None;seq=[];record=[]
    for frame in range(1,50):
        s.frame_set(frame)
        ob=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ob.to_mesh()
        v=np.empty(len(mesh.vertices)*3,dtype=np.float32)
        mesh.vertices.foreach_get('co',v);p=v.reshape(-1,3).astype(float);ob.to_mesh_clear()
        q=edge(p)/e0;a=areas(p);a_q=a/area0
        speed=None if prev is None else np.sqrt(np.mean(np.sum((p-prev)**2,axis=1)))*24
        qtotal=a.sum()/A; pin=float(np.linalg.norm(p[center]-base[center]))
        # Signed vertex and centroid guards supplement actual cloth/solid and nonadjacent cloth intersection counts.
        sp=np.concatenate([p,p[F].mean(1)]);inside=(np.linalg.norm(sp[:,:2],axis=1)<r*np.cos(np.pi/ndisc)) & (sp[:,2]<-1e-6)
        cloth=BVHTree.FromPolygons(p.tolist(),F.tolist(),all_triangles=True)
        worlds=[support.matrix_world@v.co for v in support.data.vertices]
        support.data.calc_loop_triangles();S=[list(tri.vertices) for tri in support.data.loop_triangles]
        disk=BVHTree.FromPolygons(worlds,S,all_triangles=True)
        overlap=len(cloth.overlap(disk));selfoverlap=sum(i<j and set(F[i]).isdisjoint(F[j]) for i,j in cloth.overlap(cloth))
        material=bool(q.min()>=.92 and q.max()<=1.08 and a_q.min()>=.92 and a_q.max()<=1.08 and abs(qtotal-1)<=.001)
        clear=not (inside.any() or overlap or selfoverlap) and pin<.0001
        seq.append(speed)
        metric={'evaluated_position_sha256':hashlib.sha256(v.astype("<f4",copy=False).tobytes()).hexdigest(),'frame':frame,'elapsed_s':time.monotonic()-t0,'edges':[q.min(),q.max()],'face_areas':[a_q.min(),a_q.max()],
                'total_area_ratio':qtotal,'center_drift_mm':pin*1000,'fixture_vertex_centroid_violations':int(inside.sum()),
                'fixture_triangle_overlaps':overlap,'self_nonadjacent_overlaps':selfoverlap,'rms_speed_mps':speed}
        if frame==1 or frame==49 or not (material and clear):
            metric['instantaneous_dc_512_pct']=silhouette(p,512)
            metric['instantaneous_dc_256_pct']=silhouette(p,256)
            record.append(metric)
        if not(material and clear):
            result='MATERIAL_OR_CONTACT_FAIL';break
        if frame==49:
            result='STATIC_COMPARATOR_ONLY' if max(seq[-6:])<=.002 else 'NOT_EQUILIBRATED';break
        prev=p
    result_record={'status':result,'frames':frame,'records':record,
              'measured_target_dc_pct':39.8,'accepted_drape_coefficient':None if result!='STATIC_COMPARATOR_ONLY' else record[-1]['instantaneous_dc_512_pct']}
    print('SWATCH_END '+json.dumps(result_record),flush=True)
    return result_record

# One preregistered matched contrast only. Changing shear alone is predicted
# to be inert on a triangle-only mesh. Retain exactly the old fail-stop gates.
if __name__=='__main__':
    a=run(15.)
    b=run(1000.)
    keys=lambda k:[x['evaluated_position_sha256'] for x in k['records']]
    check=bool(a and b and a['frames']==b['frames'] and keys(a)==keys(b))
    print('MATCHED_SHEAR_END '+json.dumps({'recorded_frames_equal':check,'accepted_material':False,'reason':'source-semantic negative control; no material fit'}),flush=True)
