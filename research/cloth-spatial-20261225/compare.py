"""Local-only Blender 4.3.2 CPU cloth resolution comparison on an authentic hem band.

Explicit diagnostic, not a production garment or a passing full-body simulation.
No disk cloth cache or geometry/array output. Optional private local diagnostic PNG.
Run from exact bd97 checkout root with existing verified official GNM pack.
"""
import bpy,numpy as np,sys,json,time,math,hashlib
from pathlib import Path
from mathutils import Vector
import argparse,os,stat
ROOT=Path.cwd().resolve()
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--local-render-dir', type=Path, help='Optional previously authorized private directory outside checkout')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
render_path=None
if args.local_render_dir is not None:
 render_dir=args.local_render_dir.resolve()
 if not render_dir.is_dir() or ROOT==render_dir or ROOT in render_dir.parents or stat.S_IMODE(render_dir.stat().st_mode)&0o077:
  parser.error('Use a pre-created private (0700) local directory outside source checkout')
 render_path=render_dir/'blender-chiton-spatial-comparison.png'
 if render_path.exists() or render_path.is_symlink():parser.error('Never overwrite a diagnostic output')
assert bpy.app.version==(4,3,2), 'Reference version is fixed; revalidate other versions'
assert not bpy.app.online_access, 'Use Blender --offline-mode for the local reference'
source_blobs={'blender/lib/character.py':'35ef6fa71758f012360b2e99cb320f9c0192d237','blender/lib/wardrobe.py':'c13a4ce8f62fc15b206b704964479a827eb38c11','blender/lib/chiton_lower.py':'122693799ad2d4be37a5d2130357c18dd628cc5a','blender/lib/collide.py':'a1c9151a96b971aeec696e9f2db0e5c4d2a3dc0c','blender/lib/scene.py':'488b8540c72877a52f74be02f7482c4f379c21f6','blender/lib/wind.py':'a0dd1bb58aba1d1cca036325036728ef10b9565d','blender/lib/plant.py':'22704fb76efd239f50638e6113d1b7f603d96d29','presets/studio_turntable.json':'8f8ef3c0483d0df728f47b41c922a9dba106edbb','schema/chiton-lower-experiment.json':'e65e68016d99137e26cce39cc118d0c6ffbcfe75','tests/test_gnm_visual_diagnostic.py':'fd10ef9f159c8fdcc341782e9c6ef519e338ea7f'}
for name,expected in source_blobs.items():
 source=(ROOT/name).read_bytes()
 assert hashlib.sha1(('blob %d'%len(source)).encode()+bytes(1)+source).hexdigest()==expected, name
sys.path[:0]=["blender","tests"]
from lib import character,collide,plant
from lib.scene import load_scene
from lib.chiton_lower import SPEC
scene_data=load_scene(Path("presets/studio_turntable.json"))
scene_data["character"]["outfit"]="greek_chiton"
scene_data["character"]["wardrobe"]={"modesty_mode":"youtube_safe","fabric":"linen"}
scene_data["animation"]["clip"]="idle"
scene_data["wind"]={"strength":0.,"direction_deg":40.,"gust":0.,"turbulence":0.}
seen={}
def observe(body,normals,skin,layers,joints,names):
 seen["body"]=body.copy();seen["skin"]=np.asarray(skin,bool);seen["normals"]=normals.copy()
 return layers
character.resolve_garment_collisions=observe;character._WIND_STATE={};plant._STATE={}
r=character.evaluate_character(scene_data,.36);A=r["asset"]
assert A["manifest"]["sourceWeightsSha256"]=="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
assert (A['manifest']['vertexCount'],A['manifest']['triangleCount'],A['manifest']['jointCount'])==(37105,74000,64)
assert r["wardrobe"]["modesty_mode"]=="youtube_safe"
np.testing.assert_array_equal(r["body"],seen["body"])
lower=next(x for x in r["layers"] if x["name"]=="chiton_lower")
N=SPEC["segments"];assert N==40 and SPEC["stacks"]==12
# Authentic submesh, not a newly generated synthetic cloth. Original source
# vertex IDs and original topology restricted to complete faces.
first=3*N;source_ids=np.arange(first,len(lower["posed"]),dtype=np.int32)
faces_all=lower["indices"].reshape(-1,3)
kept=faces_all[np.all(faces_all>=first,axis=1)]
F=kept.astype(np.int32)-first
rest=lower["positions"][source_ids].copy();initial=lower["posed"][source_ids].copy()
assert len(initial)==400 and len(F)==720
E=np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),axis=1),axis=0)
el=lambda x:np.linalg.norm(x.astype(np.float64)[E[:,0]]-x.astype(np.float64)[E[:,1]],axis=1)
rest_e=el(rest);assert np.all(rest_e>0)
skin_idx=A["parts"].get("skin",A["parts"].get("idx_skin")).reshape(-1,3).astype(np.int32)
assert np.all(seen["skin"][skin_idx])
skin_source=np.unique(skin_idx);skin_map=np.full(len(r["body"]),-1,dtype=np.int32);skin_map[skin_source]=np.arange(len(skin_source))
skin_faces=skin_map[skin_idx]
assert np.array_equal(skin_source[skin_faces],skin_idx)
skin_vertices=r["body"][skin_source].copy()
surface=collide.body_surface(r["body"],seen["normals"],seen["skin"])
source_group=[x for x in r["layers"] if x["name"] in ("chiton","chiton_fold","belt","sandals_l","sandals_r")]
area=float(np.linalg.norm(np.cross(rest[F[:,1]]-rest[F[:,0]],rest[F[:,2]]-rest[F[:,0]]),axis=1).sum()/2)
mass=.18*area/len(rest) # declared experiment assumption 0.18 kg/m2, not measured linen
# Scalar mesh-material audit, independently checked on the same real rest.
r64=rest.astype(np.float64)
ta=np.linalg.norm(np.cross(r64[F[:,1]]-r64[F[:,0]],r64[F[:,2]]-r64[F[:,0]]),axis=1)/2
va=np.zeros(len(rest));np.add.at(va,F.reshape(-1),np.repeat(ta/3,3))
src=E+first;aa,bb=src[:,0],src[:,1]
ring=aa//N==bb//N;longitudinal=aa%N==bb%N;diagonal=~ring & ~longitudinal
quantiles=lambda values:np.quantile(values,[0,.05,.5,.95,1]).tolist()
print("MORPHSTAGE_CLOTH_REST_MESH",json.dumps({"ring_edge_mm":quantiles(rest_e[ring]*1000),"longitudinal_edge_mm":quantiles(rest_e[longitudinal]*1000),"diagonal_edge_mm":quantiles(rest_e[diagonal]*1000),"vertex_tributary_area_mm2":quantiles(va*1e6),"uniform_vs_area_mass_ratio":quantiles(va.mean()/va)},allow_nan=False),flush=True)
def yup(v):return np.column_stack([v[:,0],-v[:,2],v[:,1]]).astype(np.float32)
def back(v):return np.column_stack([v[:,0],v[:,2],-v[:,1]]).astype(np.float32)
def meshobj(name,v,f):
 mesh=bpy.data.meshes.new(name+"Mesh")
 mesh.from_pydata(yup(v).tolist(),[],np.asarray(f).reshape(-1,3).tolist());mesh.update()
 o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o)
 return o
def make_collider(name,v,f):
 o=meshobj(name,v,f);o.modifiers.new("ActualCollision","COLLISION")
 o.collision.thickness_outer=.002;o.collision.thickness_inner=.002;o.collision.cloth_friction=5.
 return o
def setup(wind_on,frames,steps,iterations):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 assert not bpy.app.online_access
 s=bpy.context.scene;s.render.fps=24;s.render.fps_base=1.;s.frame_start=1;s.frame_end=frames;s.gravity=(0,0,-9.81)
 make_collider("ActualOfficialSkin",skin_vertices,skin_faces)
 for x in source_group:make_collider("Actual_"+x["name"],x["posed"],x["indices"])
 o=meshobj("ActualChitonFreeHemBand",initial,F)
 basis=o.shape_key_add(name="Basis")
 key=o.shape_key_add(name="OriginalMaterialRest")
 key.data.foreach_set("co",yup(rest).ravel());key.value=0.
 vg=o.vertex_groups.new(name="ActualCutBoundary");vg.add(pin.tolist(),1.,"REPLACE")
 m=o.modifiers.new("CPUReferenceCloth","CLOTH")
 sm=m.settings;sm.quality=steps
 sm.mass=mass;sm.tension_stiffness=15.;sm.compression_stiffness=15.;sm.shear_stiffness=15.;sm.bending_stiffness=.5
 sm.tension_damping=5.;sm.compression_damping=5.;sm.shear_damping=5.;sm.air_damping=1.
 sm.vertex_group_mass=vg.name;sm.pin_stiffness=1.;sm.use_dynamic_mesh=False;sm.rest_shape_key=key
 assert sm.rest_shape_key==key and not sm.use_dynamic_mesh
 c=m.collision_settings;c.use_collision=True;c.distance_min=.006;c.use_self_collision=True;c.self_distance_min=.004;c.collision_quality=iterations;c.self_friction=5.
 m.point_cache.frame_start=1;m.point_cache.frame_end=frames;m.point_cache.use_disk_cache=False
 assert not m.point_cache.use_disk_cache and sm.quality==steps and c.collision_quality==iterations
 # Both control and pulse arms instantiate the identical effector and keyframe times.
 # Blender field strength is in its own simulation units; not asserted equal
 # to Morphstage's normalized wind. Direction matches the authored azimuth.
 bpy.ops.object.effector_add(type="WIND",location=(0,0,.50));wind=bpy.context.object
 angle=math.radians(40);direction=Vector((math.sin(angle),-math.cos(angle),0))
 wind.rotation_mode="QUATERNION";wind.rotation_quaternion=direction.to_track_quat("Z","Y")
 wind.field.strength=0.;wind.field.flow=0.
 for frame,strength in [(1,0.),(7,0.),(13,5.),(19,5.),(25,0.)]:
  wind.field.strength=strength if wind_on else 0.;wind.field.keyframe_insert(data_path="strength",frame=frame)
 action=wind.animation_data.action if wind.animation_data else None
 if action:
  for fc in action.fcurves:
   for k in fc.keyframe_points:k.interpolation="LINEAR"
 return s,o,m,wind

# Spatial comparison: unchanged piecewise-linear rest and initial shape.
# For the adaptive candidate this is STATIC regional refinement, not dynamic remeshing.
base_rest=rest.copy();base_init=initial.copy();base_f=F.copy();base_edges=E.copy()
base_area=area;original_count=len(base_rest)
def tri_area(v,f):
 q=v.astype(np.float64)[f]
 return np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)/2
def refine(mode):
 rr=[p.copy() for p in base_rest];ii=[p.copy() for p in base_init]
 mids={};pins=set(range(N));hems=set(range(original_count-N,original_count))
 for a,b in base_edges:
  a,b=int(a),int(b)
  if mode=='base':continue
  if mode=='hem' and min(a//N,b//N)<7:continue
  k=(a,b);mids[k]=len(rr)
  rr.append((base_rest[a]+base_rest[b])*.5);ii.append((base_init[a]+base_init[b])*.5)
  if a<N and b<N:pins.add(mids[k])
  if a>=original_count-N and b>=original_count-N:hems.add(mids[k])
 def mid(a,b):return mids.get(tuple(sorted((a,b))))
 out=[];parent=[]
 def add(tris,fi):
  out.extend(tris);parent.extend([fi]*len(tris))
 for fi,t in enumerate(base_f):
  a,b,c=map(int,t);ab,bc,ca=mid(a,b),mid(b,c),mid(c,a)
  n=sum(x is not None for x in (ab,bc,ca))
  if n==0:add([(a,b,c)],fi);continue
  if n==3:add([(a,ab,ca),(ab,b,bc),(ca,bc,c),(ab,bc,ca)],fi);continue
  if n==1:
   while ab is None:a,b,c=b,c,a;ab,bc,ca=mid(a,b),mid(b,c),mid(c,a)
   add([(a,ab,c),(ab,b,c)],fi)
  elif n==2:
   while ab is None or bc is None:a,b,c=b,c,a;ab,bc,ca=mid(a,b),mid(b,c),mid(c,a)
   add([(a,ab,bc),(ab,b,bc),(a,bc,c)],fi)
 v=np.array(rr,np.float32);p=np.array(ii,np.float32);f=np.array(out,np.int32);parents=np.array(parent)
 for srcv,newv in ((base_rest,v),(base_init,p)):
  old_a=tri_area(srcv,base_f);new_a=tri_area(newv,f)
  totals=np.bincount(parents,weights=new_a,minlength=len(base_f))
  assert np.all(new_a>0) and np.allclose(totals,old_a,rtol=1e-5,atol=1e-9),(mode,np.max(np.abs(totals-old_a)))
  # Preserve orientation and surface (all edge-midpoint vertices are convex affine combinations).
  q0=srcv.astype(np.float64)[base_f[parents]];q1=newv.astype(np.float64)[f]
  assert np.all(np.sum(np.cross(q0[:,1]-q0[:,0],q0[:,2]-q0[:,0])*np.cross(q1[:,1]-q1[:,0],q1[:,2]-q1[:,0]),axis=1)>0)
 assert np.array_equal(v[:original_count],base_rest) and np.array_equal(p[:original_count],base_init)
 edges=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
 return v,p,f,edges,np.array(sorted(pins)),np.array(sorted(hems)),mids
def edge_lengths(v,e):
 return np.linalg.norm(v.astype(np.float64)[e[:,0]]-v.astype(np.float64)[e[:,1]],axis=1)
def quant(a):return np.quantile(a,[0,.05,.5,.95,1]).tolist()
def configure(mode):
 global rest,initial,F,E,pin,hem,mass,rest_e,va
 rest,initial,F,E,pin,hem,mids=refine(mode)
 area_ref=tri_area(rest,F);va=np.zeros(len(rest));np.add.at(va,F.reshape(-1),np.repeat(area_ref/3,3))
 mass=.18*base_area/len(rest);rest_e=edge_lengths(rest,E)
 # Fixed uniform mass uses Blender native parameter; per-vertex tributary mass
 # imbalance explicitly measured, not claimed area-convergent or calibrated.
 print("SPATIAL_MESH",json.dumps({"mode":mode,"vertices":len(rest),"triangles":len(F),"edges":len(E),"pinned":len(pin),"hem_vertices":len(hem),"new_midpoints":len(mids),"rest_area_m2":float(area_ref.sum()),"total_mass_kg":float(mass*len(rest)),"uniform_vs_area_mass_quantiles":quant(va.mean()/va),"edge_mm_quantiles":quant(rest_e*1000)},allow_nan=False),flush=True)
def metrics_sp(p):
 ratios=edge_lengths(p,E)/rest_e
 common=edge_lengths(p[:original_count],base_edges)/edge_lengths(base_rest,base_edges)
 bv=collide.penetration_stats(p,surface,.001)
 be=collide.penetration_stats(p[E].mean(1),surface,0)
 bf=collide.penetration_stats(p[F].mean(1),surface,0)
 return {"min":float(ratios.min()),"max":float(ratios.max()),"over":int(np.sum(ratios>1.08)),"under":int(np.sum(ratios<.92)),"common_min":float(common.min()),"common_max":float(common.max()),"body":[int(x[0]) for x in (bv,be,bf)],"pin_mm":float(np.max(np.linalg.norm(p[pin]-initial[pin],axis=1))*1000),"hem_min_y":float(p[hem,1].min())}
def simulate(mode,wind_on):
 frames=25
 s,o,m,field=setup(wind_on,frames,8,4)
 traj=[];ms=[];simulation=0.;diagnostic=0.;start=time.perf_counter()
 for frame in range(1,frames+1):
  t=time.perf_counter();s.frame_set(frame);dg=bpy.context.evaluated_depsgraph_get();ob=o.evaluated_get(dg);mesh=ob.to_mesh()
  try:
   assert len(mesh.vertices)==len(initial)
   x=np.empty(len(initial)*3,np.float32);mesh.vertices.foreach_get("co",x);p=back(x.reshape(-1,3))
  finally:ob.to_mesh_clear()
  simulation+=time.perf_counter()-t;assert np.isfinite(p).all()
  t=time.perf_counter();q=metrics_sp(p);diagnostic+=time.perf_counter()-t;ms.append(q);traj.append(p)
  if frame in (1,7,13,19,25):print("SPATIAL_FRAME",json.dumps({"mode":mode,"wind":wind_on,"frame":frame,**q},allow_nan=False),flush=True)
 trajectory=np.stack(traj);np.testing.assert_array_equal(trajectory[0],initial)
 summary={"mode":mode,"wind":wind_on,"vertices":len(rest),"triangles":len(F),"sim_s":simulation,"check_s":diagnostic,"wall_s":time.perf_counter()-start,"material_min":min(x["min"] for x in ms),"material_max":max(x["max"] for x in ms),"over_total":sum(x["over"] for x in ms),"under_total":sum(x["under"] for x in ms),"common_min":min(x["common_min"] for x in ms),"common_max":max(x["common_max"] for x in ms),"max_body_counts":[max(x["body"][j] for x in ms) for j in range(3)],"max_pin_mm":max(x["pin_mm"] for x in ms),"hem_min_y":min(x["hem_min_y"] for x in ms)}
 summary["strip_gate"]=bool(summary["over_total"]==summary["under_total"]==0 and max(summary["max_body_counts"])==0 and summary["max_pin_mm"]<=1e-6 and summary["hem_min_y"]>=0)
 print("SPATIAL_SUMMARY",json.dumps(summary,allow_nan=False),flush=True)
 return trajectory,summary
from test_gnm_visual_diagnostic import _project,_png
panels=[];summaries=[];common_trajectories={}
for mode in ("base","hem","uniform"):
 configure(mode)
 results={}
 for w in (False,True):
  trajectory,summary=simulate(mode,w);summaries.append(summary);results[w]=trajectory
  views=[]
  for fr in (0,12,24):
   views.extend(_project([(2,trajectory[fr],F.reshape(-1),(111,143,171))],yaw) for yaw in (0,90))
  panels.append(np.concatenate(views,axis=1))
 delta=results[True]-results[False];common_trajectories[mode]=results[True][:,:original_count].copy()
 dir=np.array([math.sin(math.radians(40)),0,math.cos(math.radians(40))])
 print("SPATIAL_CAUSAL",json.dumps({"mode":mode,"prefix_max_mm":float(np.linalg.norm(delta[:7],axis=2).max()*1000),"common_hem_rms_mm":[float(np.sqrt(np.mean(np.sum(delta[k,original_count-N:original_count]**2,axis=1)))*1000) for k in (0,6,12,18,24)],"common_hem_signed_mm":[float(np.mean(delta[k,original_count-N:original_count]@dir)*1000) for k in (0,6,12,18,24)]},allow_nan=False),flush=True)
for mode in ("hem","uniform"):
 difference=common_trajectories[mode]-common_trajectories["base"]
 print("SPATIAL_COMMON_DELTA",json.dumps({"mode":mode,"rms_mm_by_frame":[float(np.sqrt(np.mean(np.sum(x*x,axis=1)))*1000) for x in difference]},allow_nan=False),flush=True)
montage=np.concatenate(panels,axis=0);png=_png(montage)
print("SPATIAL_RASTER",json.dumps({"shape":list(montage.shape),"sha256":hashlib.sha256(png).hexdigest()}),flush=True)
if render_path is not None:
 fd=os.open(render_path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,"wb") as f:f.write(png)
