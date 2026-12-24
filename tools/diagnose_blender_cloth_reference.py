"""Local-only Blender 4.3.2 CPU cloth reference on an authentic GNM free hem band.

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
 render_path=render_dir/'blender-chiton-reference.png'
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
def metrics(p):
 ratio=el(p)/rest_e
 return {"pin_max_mm":float(np.linalg.norm(p[:N]-initial[:N],axis=1).max()*1000),"edge_min":float(ratio.min()),"edge_max":float(ratio.max()),"n_over":int((ratio>1.08).sum()),"n_under":int((ratio<.92).sum()),"body_v":collide.penetration_stats(p,surface,.001),"body_e":collide.penetration_stats(p[E].mean(1),surface,0),"body_f":collide.penetration_stats(p[F].mean(1),surface,0),"hem_min_y":float(p[-N:,1].min()),"hem_disp_mean_mm":float(np.linalg.norm(p[-N:]-initial[-N:],axis=1).mean()*1000),"hem_xz_mean_delta_mm":[float(x*1000) for x in (p[-N:]-initial[-N:]).mean(axis=0)[[0,2]]]}
print("MORPHSTAGE_BLENDER_CLOTH_INIT",json.dumps({"blender":bpy.app.version_string,"skin_v":len(skin_vertices),"skin_f":len(skin_faces),"strip_v":len(rest),"strip_f":len(F),"rest_area_m2":area,"vertex_mass_kg":mass,"initial":metrics(initial),"colliders":[x["name"] for x in source_group]}),flush=True)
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
def setup(wind_on,frames):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 assert not bpy.app.online_access
 s=bpy.context.scene;s.render.fps=24;s.render.fps_base=1.;s.frame_start=1;s.frame_end=frames;s.gravity=(0,0,-9.81)
 make_collider("ActualOfficialSkin",skin_vertices,skin_faces)
 for x in source_group:make_collider("Actual_"+x["name"],x["posed"],x["indices"])
 o=meshobj("ActualChitonFreeHemBand",initial,F)
 basis=o.shape_key_add(name="Basis")
 key=o.shape_key_add(name="OriginalMaterialRest")
 key.data.foreach_set("co",yup(rest).ravel());key.value=0.
 vg=o.vertex_groups.new(name="ActualCutBoundary");vg.add(list(range(N)),1.,"REPLACE")
 m=o.modifiers.new("CPUReferenceCloth","CLOTH")
 sm=m.settings;sm.quality=8
 sm.mass=mass;sm.tension_stiffness=15.;sm.compression_stiffness=15.;sm.shear_stiffness=15.;sm.bending_stiffness=.5
 sm.tension_damping=5.;sm.compression_damping=5.;sm.shear_damping=5.;sm.air_damping=1.
 sm.vertex_group_mass=vg.name;sm.pin_stiffness=1.;sm.use_dynamic_mesh=False;sm.rest_shape_key=key
 assert sm.rest_shape_key==key and not sm.use_dynamic_mesh
 c=m.collision_settings;c.use_collision=True;c.distance_min=.006;c.use_self_collision=True;c.self_distance_min=.004;c.collision_quality=4;c.self_friction=5.
 m.point_cache.frame_start=1;m.point_cache.frame_end=frames;m.point_cache.use_disk_cache=False
 assert not m.point_cache.use_disk_cache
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
def eval_run(wind_on,frames,label):
 s,o,m,field=setup(wind_on,frames);out=[];checks=[];strengths=[];t=time.perf_counter()
 for frame in range(1,frames+1):
  s.frame_set(frame);dg=bpy.context.evaluated_depsgraph_get();ob=o.evaluated_get(dg);mesh=ob.to_mesh()
  try:
   assert len(mesh.vertices)==len(initial)
   v=np.empty(len(initial)*3,dtype=np.float32);mesh.vertices.foreach_get("co",v);p=back(v.reshape(-1,3))
  finally:ob.to_mesh_clear()
  assert np.isfinite(p).all()
  out.append(p)
  checks.append(metrics(p));strengths.append(float(field.field.strength))
  if frame in (1,7,13,19,25,frames):
   print("MORPHSTAGE_BLENDER_CLOTH_FRAME",json.dumps({"arm":label,"wind":wind_on,"field_strength":strengths[-1],"frame":frame,"time_s":(frame-1)/24,"elapsed_s":round(time.perf_counter()-t,3),**checks[-1]}),flush=True)

 print("MORPHSTAGE_BLENDER_CLOTH_ALLFRAMES",json.dumps({"arm":label,"checked_frames":len(checks),"body_v_max":max(x["body_v"][0] for x in checks),"body_e_max":max(x["body_e"][0] for x in checks),"body_f_max":max(x["body_f"][0] for x in checks),"pin_max_mm":max(x["pin_max_mm"] for x in checks),"edge_min":min(x["edge_min"] for x in checks),"edge_max":max(x["edge_max"] for x in checks),"edge_over_count":sum(x["n_over"] for x in checks),"edge_under_count":sum(x["n_under"] for x in checks),"hem_min_y":min(x["hem_min_y"] for x in checks),"strengths":strengths},allow_nan=False),flush=True)
 return np.stack(out)
# No disk mesh cache or geometry output. Fixed independent scenes.
frames=25

control=eval_run(False,frames,"zero_A");repeat=eval_run(False,frames,"zero_B");wind=eval_run(True,frames,"pulse")
for arm in (control,repeat,wind):assert np.array_equal(arm[0],initial)
direction=np.array([math.sin(math.radians(40)),0,math.cos(math.radians(40))])
rms=lambda q:float(np.sqrt(np.mean(np.sum(q[-N:]**2,axis=1)))*1000)
drift=repeat-control
impact=wind-(control+repeat)*.5
selected=(0,6,12,18,24)
print("MORPHSTAGE_BLENDER_CLOTH_FAIR_COMPARE",json.dumps({"zero_repeat_all_max_mm":float(np.linalg.norm(drift,axis=2).max()*1000),"zero_repeat_prefix_max_mm":float(np.linalg.norm(drift[:7],axis=2).max()*1000),"pulse_prefix_max_mm":float(np.linalg.norm(impact[:7],axis=2).max()*1000),"zero_hem_rms_delta_mm":[rms(drift[i]) for i in selected],"pulse_vs_zero_mean_hem_rms_delta_mm":[rms(impact[i]) for i in selected],"pulse_signed_hem_direction_mm":[float(np.mean(impact[i,-N:]@direction)*1000) for i in selected],"zero_signed_hem_direction_repeat_mm":[float(np.mean(drift[i,-N:]@direction)*1000) for i in selected],"wind_motion_max_mm":float(np.linalg.norm(wind-initial,axis=2).max()*1000),"control_motion_max_mm":float(np.linalg.norm(control-initial,axis=2).max()*1000)},allow_nan=False),flush=True)
# Actual simulated cloth debug render, not a full garment/body/photo.
# Existing deterministic CPU projection; no model image or raw arrays leave
# the process. Only scalar hashes, pixel counts and local optional PNG.
from test_gnm_visual_diagnostic import _project,_png
panels=[];diagnostics=[]
for label,data in [("zero_A",control),("zero_B",repeat),("pulse",wind)]:
 row=[]
 for i in (0,12,24):
  view=[]
  for yaw in (0,90):
   pic=_project([(2,data[i],F.reshape(-1),(111,143,171))],yaw)
   diagnostics.append({"arm":label,"frame":i+1,"yaw":yaw,"foreground":int(np.any(pic!=np.array([31,36,45]),axis=-1).sum()),"png_sha256":hashlib.sha256(_png(pic)).hexdigest()})
   view.append(pic)
  row.append(np.concatenate(view,axis=1))
 panels.append(np.concatenate(row,axis=1))
montage=np.concatenate(panels,axis=0);png=_png(montage)
print("MORPHSTAGE_BLENDER_CLOTH_RASTER",json.dumps({"shape":list(montage.shape),"png_sha256":hashlib.sha256(png).hexdigest(),"frames":diagnostics},separators=(",",":")),flush=True)

if render_path is not None:
 # Diagnostic pixels only; no mesh coordinates. Authorized local private
 # file, exclusive creation, not a deliverable to any remote service.
 fd=os.open(render_path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,"wb") as f:f.write(png)
 print("MORPHSTAGE_BLENDER_CLOTH_LOCAL_RASTER_WRITTEN",hashlib.sha256(png).hexdigest(),flush=True)
