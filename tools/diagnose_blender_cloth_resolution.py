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
 render_path=render_dir/'blender-chiton-resolution-comparison.png'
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
 vg=o.vertex_groups.new(name="ActualCutBoundary");vg.add(list(range(N)),1.,"REPLACE")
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

def eval_run(wind_on,steps,iterations,label):
 frames=25
 s,o,m,field=setup(wind_on,frames,steps,iterations)
 out=[];checks=[];strengths=[];worst=None;started=time.perf_counter()
 for frame in range(1,frames+1):
  s.frame_set(frame);dg=bpy.context.evaluated_depsgraph_get();ob=o.evaluated_get(dg);mesh=ob.to_mesh()
  try:
   assert len(mesh.vertices)==len(initial)
   v=np.empty(len(initial)*3,dtype=np.float32);mesh.vertices.foreach_get("co",v);p=back(v.reshape(-1,3))
  finally:ob.to_mesh_clear()
  assert np.isfinite(p).all()
  out.append(p);metrics_frame=metrics(p);checks.append(metrics_frame);strengths.append(float(field.field.strength))
  ratio=el(p)/rest_e;ix=int(np.argmax(ratio));candidate=float(ratio[ix])
  if worst is None or candidate>worst["ratio"]:
   a,b=E[ix];ra,ca=divmod(int(source_ids[a]),N);rb,cb=divmod(int(source_ids[b]),N)
   worst={"ratio":candidate,"frame":frame,"time_s":(frame-1)/24,"source_edge":[int(source_ids[a]),int(source_ids[b])],"source_rows":[ra,rb],"edge_kind":"ring" if ra==rb else ("longitudinal" if ca==cb else "triangle-diagonal"),"rest_mm":float(rest_e[ix]*1000),"absolute_stretch_mm":float((candidate-1)*rest_e[ix]*1000),"endpoint_tributary_area_mm2":(va[[a,b]]*1e6).tolist(),"endpoint_uniform_vs_area_mass_ratio":(va.mean()/va[[a,b]]).tolist()}
  if frame in (1,7,13,19,25):
   print("MORPHSTAGE_CLOTH_RES_FRAME",json.dumps({"arm":label,"steps":steps,"collision_iterations":iterations,"wind":wind_on,"field_strength":strengths[-1],"frame":frame,"time_s":(frame-1)/24,"elapsed_s":round(time.perf_counter()-started,3),**metrics_frame},allow_nan=False),flush=True)
 expected=[float(np.interp(t,[1,7,13,19,25],[0.,0.,5.,5.,0.])) if wind_on else 0. for t in range(1,26)]
 np.testing.assert_allclose(strengths,expected,rtol=0,atol=1e-6)
 trajectory=np.stack(out);np.testing.assert_array_equal(trajectory[0],initial)
 n_over=sum(x["n_over"] for x in checks);n_under=sum(x["n_under"] for x in checks)
 body_max=[max(x[k][0] for x in checks) for k in ("body_v","body_e","body_f")]
 pin_max=max(x["pin_max_mm"] for x in checks)
 hem_min=min(x["hem_min_y"] for x in checks)
 # Pre-existing material/body/pin gates. No exclusion of intermediate authored frames,
 # and no acceptance from one favorable snapshot. Internal substeps are not observable.
 passed=(n_over==n_under==0 and max(body_max)==0 and pin_max<=1e-6 and hem_min>=0)
 summary={"arm":label,"steps_per_frame":steps,"collision_iterations":iterations,"nominal_steps_per_s":steps*24,"nominal_dt_ms":1000/(steps*24),"wind":wind_on,"frames":len(checks),"body_counts_max":body_max,"pin_max_mm":pin_max,"edge_min":min(x["edge_min"] for x in checks),"edge_max":max(x["edge_max"] for x in checks),"edge_over_count":n_over,"edge_under_count":n_under,"hem_min_y":hem_min,"hem_mean_disp_selected_mm":[checks[i]["hem_disp_mean_mm"] for i in (0,6,12,18,24)],"authored_frame_edge_max":[x["edge_max"] for x in checks],"authored_frame_hem_mean_disp_mm":[x["hem_disp_mean_mm"] for x in checks],"worst_material_edge":worst,"bounded_strip_gate_pass":passed,"elapsed_s":round(time.perf_counter()-started,3)}
 print("MORPHSTAGE_CLOTH_RES_SUMMARY",json.dumps(summary,allow_nan=False),flush=True)
 return trajectory,summary
# Fixed 2x2 screen: prior actual q8/c4 pulse at same fps is already recorded.
# Change ONE variable at a time from prior baseline, then both.
# No strength/mass/stiffness/damping/geometry changes, no per-frame rest edits.
configs=((16,4),(8,8),(16,8))
screen=[];render_arms=[]
for steps,iterations in configs:
 data,result=eval_run(True,steps,iterations,f"q{steps}_c{iterations}_pulse")
 screen.append((steps,iterations,data,result))
 render_arms.append((result["arm"],data))
# Confirm only the lowest-cost passing cell for a bounded comparison.
# Selection follows the declared nominal steps*collision iteration cost, then steps.
passing=[item for item in screen if item[3]["bounded_strip_gate_pass"]]
if passing:
 steps,iterations,pulse,summary=min(passing,key=lambda q:(q[0]*q[1],q[0],q[1]))
 zero,zs=eval_run(False,steps,iterations,f"q{steps}_c{iterations}_zero")
 repeat,rs=eval_run(True,steps,iterations,f"q{steps}_c{iterations}_pulse_repeat")
 render_arms.extend([(zs["arm"],zero),(rs["arm"],repeat)])
 delta=pulse-zero;replay=repeat-pulse
 selected=(0,6,12,18,24)
 direction=np.array([math.sin(math.radians(40)),0,math.cos(math.radians(40))])
 rms=lambda q:float(np.sqrt(np.mean(np.sum(q[-N:]**2,axis=1)))*1000)
 compare={"steps":steps,"collision_iterations":iterations,"zero_gate_pass":zs["bounded_strip_gate_pass"],"repeat_gate_pass":rs["bounded_strip_gate_pass"],"pulse_prefix_max_mm":float(np.linalg.norm(delta[:7],axis=2).max()*1000),"exact_replay_all_max_mm":float(np.linalg.norm(replay,axis=2).max()*1000),"hem_rms_delta_selected_mm":[rms(delta[i]) for i in selected],"hem_signed_wind_delta_mm":[float(np.mean(delta[i,-N:]@direction)*1000) for i in selected],"authored_frame_signed_wind_delta_mm":[float(np.mean(delta[i,-N:]@direction)*1000) for i in range(len(delta))]}
 compare["limited_strip_pass"]=bool(zs["bounded_strip_gate_pass"] and rs["bounded_strip_gate_pass"] and compare["pulse_prefix_max_mm"]==0. and compare["exact_replay_all_max_mm"]==0. and compare["hem_signed_wind_delta_mm"][3]>0. and compare["hem_rms_delta_selected_mm"][-1]>0.)
 print("MORPHSTAGE_CLOTH_RES_CAUSAL",json.dumps(compare,allow_nan=False),flush=True)
else:
 print("MORPHSTAGE_CLOTH_RES_CAUSAL",json.dumps({"limited_strip_pass":False,"reason":"No pulse cell passed the unchanged strip material/body/pin gates; no new causal control claimed."}),flush=True)
# Bounded actual simulated-cloth silhouette/fold debug images, not a full garment render.
from test_gnm_visual_diagnostic import _project,_png
panels=[];diagnostics=[]
for label,data in render_arms:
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
print("MORPHSTAGE_CLOTH_RES_RASTER",json.dumps({"shape":list(montage.shape),"png_sha256":hashlib.sha256(png).hexdigest(),"frames":diagnostics},separators=(",",":")),flush=True)
if render_path is not None:
 fd=os.open(render_path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,"wb") as f:f.write(png)
 print("MORPHSTAGE_CLOTH_RES_LOCAL_RASTER_WRITTEN",hashlib.sha256(png).hexdigest(),flush=True)
