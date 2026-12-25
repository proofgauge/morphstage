"""Whole-band initial placement feasibility; same GNM walk material and pins.

Fixed single sequential linear feasibility candidate. This is a geometric
constraint search, not measured fabric, a dynamic solver, or an art pass.
No production changes, network, model data export or rendering.
"""
import bpy,numpy as np,sys,json,time,math,hashlib,types,copy,heapq
from pathlib import Path
ROOT=Path.cwd().resolve()
assert bpy.app.version==(4,3,2), 'Reference version is fixed; revalidate other versions'
assert not bpy.app.online_access, 'Use Blender --offline-mode for the local reference'
source_blobs={'blender/lib/character.py':'35ef6fa71758f012360b2e99cb320f9c0192d237','blender/lib/wardrobe.py':'c13a4ce8f62fc15b206b704964479a827eb38c11','blender/lib/chiton_lower.py':'122693799ad2d4be37a5d2130357c18dd628cc5a','blender/lib/collide.py':'a1c9151a96b971aeec696e9f2db0e5c4d2a3dc0c','blender/lib/scene.py':'488b8540c72877a52f74be02f7482c4f379c21f6','blender/lib/wind.py':'a0dd1bb58aba1d1cca036325036728ef10b9565d','blender/lib/plant.py':'22704fb76efd239f50638e6113d1b7f603d96d29','presets/studio_turntable.json':'8f8ef3c0483d0df728f47b41c922a9dba106edbb','schema/chiton-lower-experiment.json':'e65e68016d99137e26cce39cc118d0c6ffbcfe75','tests/test_gnm_visual_diagnostic.py':'fd10ef9f159c8fdcc341782e9c6ef519e338ea7f'}
source_blobs["blender/lib/gnm_scene.py"]="39a48500306bd12051bc52b9c57867ef8a537254"
for name,expected in source_blobs.items():
 source=(ROOT/name).read_bytes()
 assert hashlib.sha1(('blob %d'%len(source)).encode()+bytes(1)+source).hexdigest()==expected, name
sys.path[:0]=["blender","tests"]
from lib import character,collide,plant
from lib.scene import load_scene
from lib.chiton_lower import SPEC

# The two offline finite-triangle helpers in this research branch are
# exact archived copies of b055524 and b65614's audited diagnostics.
# In the read-only execution these same Git blobs were injected in memory.
def load_verified_idle_tool(name,expected):
 path=Path(__file__).resolve().parent/(name+".py")
 raw=path.read_bytes()
 assert hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()==expected,name
 module=types.ModuleType(name);sys.modules[name]=module
 exec(compile(raw,str(path),"exec"),module.__dict__)
 return module
FBASE=load_verified_idle_tool("diagnose_finite_triangle_contact","472ebf799e23ee16650483d12b50cc8cc5303e50")
FAST=load_verified_idle_tool("diagnose_finite_triangle_fast","3998b46655407e38d7e5130b9909cee6e20d7c04")
# Actual body/pose and clothing rig targets only. The tested native cloth
# wind effector will be the independent force; avoid applying old procedural
# wind/relative-wind to both the collision meshes and the dynamic fabric.
character.wind_vector=lambda *a,**k: np.zeros(3,dtype=np.float32)
scene_data=load_scene(Path("presets/studio_turntable.json"))
scene_data["character"]["outfit"]="greek_chiton"
scene_data["character"]["wardrobe"]={"modesty_mode":"youtube_safe","fabric":"linen"}
scene_data["animation"]["clip"]="walk_cycle"
scene_data["wind"]={"strength":0.,"direction_deg":40.,"gust":0.,"turbulence":0.}
scene_data["weather"]={"rain_intensity":0.,"wetness":0.}
seen={}
def observe(body,normals,skin,layers,joints,names):
 seen.update(body=body.copy(),skin=np.asarray(skin,bool).copy(),normals=normals.copy())
 return layers
character.resolve_garment_collisions=observe;character._WIND_STATE={};plant._STATE={}
# Predeclared earliest authored frame of this exact walk cycle, never
# choose a more favorable phase after seeing results.
t0=0.;r=character.evaluate_character(scene_data,t0);A=r["asset"]
assert A["manifest"]["sourceWeightsSha256"]=="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
assert (A['manifest']['vertexCount'],A['manifest']['triangleCount'],A['manifest']['jointCount'])==(37105,74000,64)
assert np.array_equal(r["body"],seen["body"]) and np.linalg.norm(r["wind_force"])==0
N=SPEC["segments"];assert N==40 and SPEC["stacks"]==12
lower=next(x for x in r["layers"] if x["name"]=="chiton_lower")
first=3*N;source_ids=np.arange(first,len(lower["posed"]),dtype=np.int32)
faces_all=lower["indices"].reshape(-1,3);F=faces_all[np.all(faces_all>=first,axis=1)].astype(np.int32)-first
rest=lower["positions"][source_ids].copy();initial=lower["posed"][source_ids].copy()
assert len(initial)==400 and len(F)==720
E=np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),axis=1),axis=0)
def edge(x):return np.linalg.norm(x.astype(np.float64)[E[:,0]]-x.astype(np.float64)[E[:,1]],axis=1)
def areas(x):
 q=x.astype(np.float64)[F];return np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)*.5
rest_e=edge(rest);rest_a=areas(rest);assert np.min(rest_e)>0 and np.min(rest_a)>0
ratio=edge(initial)/rest_e;ar=areas(initial)/rest_a
skin_idx=A["parts"].get("skin",A["parts"].get("idx_skin")).reshape(-1,3).astype(np.int32)
assert np.all(seen["skin"][skin_idx])
skin_source=np.unique(skin_idx);skin_map=np.full(len(r["body"]),-1,dtype=np.int32);skin_map[skin_source]=np.arange(len(skin_source));skin_faces=skin_map[skin_idx]
assert np.array_equal(skin_source[skin_faces],skin_idx)
skin_vertices=r["body"][skin_source].copy()
surface=collide.body_surface(r["body"],seen["normals"],seen["skin"])
print("INIT",json.dumps({"t0":t0,"clip":"walk_cycle","asset_counts":[len(r["body"]),len(skin_faces),len(rest),len(F)],"edge_min":float(ratio.min()),"edge_max":float(ratio.max()),"edge_outside":int(np.sum((ratio<.92)|(ratio>1.08))),"face_area_min":float(ar.min()),"face_area_max":float(ar.max()),"face_area_outside":int(np.sum((ar<.92)|(ar>1.08))),"total_area_ratio":float(areas(initial).sum()/rest_a.sum()),"body_v":collide.penetration_stats(initial,surface,.001),"body_e":collide.penetration_stats(initial[E].mean(1),surface,0),"body_f":collide.penetration_stats(initial[F].mean(1),surface,0),"force":np.asarray(r["wind_force"]).tolist()}),flush=True)

# Load this single candidate in a temporary module; the attached runtime
# remains the exact old source checked above. No file written to runtime.
from lib import wardrobe as OLDW
from lib.gnm_io import apply_morphs
def candidate_module(name,expected):
 path=Path(__file__).resolve().parents[1]/"blender"/"lib"/(name+".py")
 raw=path.read_bytes()
 assert hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()==expected, name
 m=types.ModuleType("lib."+name+"_fixed_material_candidate")
 m.__package__="lib";m.__file__=str(ROOT/"blender"/"lib"/(name+".py"))
 exec(compile(raw,str(path),"exec"),m.__dict__)
 return m
NEWW=candidate_module("wardrobe","fc7066df8281fecc74d8106943f904920aef7c5a")
NEWC=candidate_module("character","d7a5a8b657af641d13e2df7674e5c9ea2e0cbdca")
NEWC._ASSET=A;NEWC.build_wardrobe=NEWW.build_wardrobe
NEWC.wind_vector=lambda *a,**k: np.zeros(3,dtype=np.float32)
NEWC.resolve_garment_collisions=observe
MORPH=scene_data["character"]["morphs"]
REF=apply_morphs(A,MORPH)
w=OLDW.resolve_wardrobe(scene_data["character"])
assert w["preset"]=="greek_chiton" and w["modesty_mode"]=="youtube_safe"
def named(layers):
 d={x["name"]:x for x in layers}
 assert len(d)==len(layers)
 return d
def layer_eq(x,y):
 return x.keys()==y.keys() and all(np.array_equal(x[k],y[k]) if isinstance(x[k],np.ndarray) else x[k]==y[k] for k in x)
def layers_eq(old,new,except_fold=False):
 old,nw=named(old),named(new)
 return old.keys()==nw.keys() and all(layer_eq(old[k],nw[k]) for k in old if not except_fold or k!="chiton_fold")
def source_faces(x):
 src=x["sources"];f=x["indices"].reshape(-1,3)
 assert len(src)==len(x["positions"]) and len(np.unique(src))==len(src)
 q=src[f];ss=set(map(tuple,q.tolist()))
 assert len(ss)==len(q)
 return q,ss
def common_shape(old,ne):
 sa,sb=old["sources"],ne["sources"]
 common,ia,ib=np.intersect1d(sa,sb,assume_unique=True,return_indices=True)
 return dict(common_vertex_count=len(common),positions_exact=bool(np.array_equal(old["positions"][ia],ne["positions"][ib])),skin_index_exact=bool(np.array_equal(old["skin_index"][ia],ne["skin_index"][ib])),skin_weight_exact=bool(np.array_equal(old["skin_weight"][ia],ne["skin_weight"][ib])))
def compare_pose(pose,k):
 _,_,_,corr=motion.solve_pose(A,copy.deepcopy(pose))
 corrected=apply_morphs(A,MORPH,corr)
 old=OLDW.build_wardrobe(A,corrected,w)
 ne=NEWW.build_wardrobe(A,corrected,w,fold_reference_positions=REF)
 a,b=named(old)["chiton_fold"],named(ne)["chiton_fold"]
 qa,sa=source_faces(a);qb,sb=source_faces(b)
 common=common_shape(a,b)
 sc=source_faces(named(NEWW.build_wardrobe(A,REF,w,fold_reference_positions=REF))["chiton_fold"])[0]
 result=dict(knot=k,u=k/8,old_vertices=len(a["positions"]),new_vertices=len(b["positions"]),old_faces=len(qa),new_faces=len(qb),lost_old_faces=len(sa-sb),new_faces_not_old=len(sb-sa),fixed_source_face_array_exact=bool(np.array_equal(qb,sc)),all_other_layers_exact=layers_eq(old,ne,True),**common)
 print("COVERAGE",json.dumps(result,allow_nan=False),flush=True)
 return result

from lib import gnm_scene as OLDG
NEWG=candidate_module("gnm_scene","6daed48016e09d016a7c0b7f04ac1466190a87d4")
NEWG.evaluate_character=NEWC.evaluate_character
from PIL import Image,ImageDraw
from io import BytesIO
import base64
from mathutils import Vector
def properties(mat):
 bs=mat.node_tree.nodes.get("Principled BSDF")
 return {k:tuple(bs.inputs[k].default_value) if k=="Base Color" else float(bs.inputs[k].default_value) for k in ("Base Color","Roughness","Metallic","Coat Weight") if bs is not None and k in bs.inputs}
def snapshot(builder):
 result={}
 for key,o in builder.objects.items():
  m=o.data
  co=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get("co",co)
  inds=np.asarray([tuple(x.vertices) for x in m.polygons],dtype=np.int32)
  colors=np.empty(len(m.polygons),dtype=np.int32);m.polygons.foreach_get("material_index",colors)
  result[key]=dict(coords=co.reshape(-1,3),indices=inds,ids=colors,materials=[properties(x) for x in m.materials],slots=len(m.materials))
 return result
def exact(a,b):
 return np.array_equal(a["coords"],b["coords"]) and np.array_equal(a["indices"],b["indices"]) and np.array_equal(a["ids"],b["ids"]) and a["materials"]==b["materials"] and a["slots"]==b["slots"]
def build(builder,mod):
 mod._WIND_STATE={};plant._STATE={}
 _,_,ev=builder.build(scene_data,0.)
 return ev
oldbuilder=OLDG.GnmScene();build(oldbuilder,character);orig=snapshot(oldbuilder)
defaultbuilder=NEWG.GnmScene();default=build(defaultbuilder,NEWC);base=snapshot(defaultbuilder)
default_exact=orig.keys()==base.keys() and all(exact(orig[k],base[k]) for k in orig)
assert default_exact
print("BLENDER_DEFAULT",json.dumps(dict(exact=default_exact,objects=len(base),default_chiton_slots=base["chiton"]["slots"],default_fold_slots=base["chiton_fold"]["slots"]),allow_nan=False),flush=True)
# Actual Blender CPU native rendering, no file output. Only upper clothed
# meshes are visible, no skin or replacement model. Both views share
# original lighting/camera and exact physical geometry.
def native_view(builder):
 for key,o in builder.objects.items():o.hide_render=(key not in ("chiton","chiton_fold"))
 ch=builder.objects["chiton"];co=np.asarray([tuple(v.co) for v in ch.data.vertices])
 target=Vector((float((co[:,0].min()+co[:,0].max())/2),0.,float((co[:,2].min()+co[:,2].max())/2)))
 bpy.ops.object.camera_add(location=target+Vector((.0,-2.7,.04)));cam=bpy.context.object
 cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.type="ORTHO"
 cam.data.ortho_scale=max(float(np.ptp(co[:,0])),float(np.ptp(co[:,2])))*1.10
 scene=bpy.context.scene;scene.camera=cam
 for loc,power,size in ((Vector((-1.2,-1.8,1.95)),240.,1.0),(Vector((1.2,-1.8,1.2)),110.,1.1),(Vector((0,.7,2.1)),110.,.8)):
  bpy.ops.object.light_add(type="AREA",location=loc);light=bpy.context.object;light.data.energy=power;light.data.shape="DISK";light.data.size=size;light.rotation_euler=(target-light.location).to_track_quat("-Z","Y").to_euler()
 scene.world.color=(.12,.12,.12)
 scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=12;scene.cycles.seed=63019
 scene.cycles.use_denoising=False
 scene.render.resolution_x=320;scene.render.resolution_y=320;scene.render.resolution_percentage=100
 scene.render.film_transparent=False;scene.render.threads_mode="FIXED";scene.render.threads=1
 done=bpy.ops.render.render(write_still=False)
 im=bpy.data.images.get("Render Result")
 if im is None or len(im.pixels)!=320*320*4:
  return dict(native_render=str(done),pixel_buffer_readable=False),None
 raw=np.empty(320*320*4,np.float32);im.pixels.foreach_get(raw)
 rgb=raw.reshape(320,320,4)[::-1,:,:3]
 # Simple display-reference sRGB mapping of read result, not claim of
 # identical managed AgX output.
 rgb=np.where(rgb<=.0031308,rgb*12.92,1.055*np.maximum(rgb,0)**(1/2.4)-.055)
 rgb8=np.rint(np.clip(rgb,0,1)*255).astype(np.uint8)
 return dict(native_render=str(done),pixel_buffer_readable=True),Image.fromarray(rgb8)
T=time.monotonic()
try:old_render,old_im=native_view(defaultbuilder)
except Exception as ex:old_render,old_im=dict(native_render="error",pixel_buffer_readable=False,reason=str(ex)[:200]),None
print("NATIVE_OLD",json.dumps(old_render,allow_nan=False),flush=True)
builder=NEWG.GnmScene(single_chiton_material_chart=True);ev=build(builder,NEWC);chart=snapshot(builder)
meta=named(ev["layers"])["chiton"]
assert orig.keys()==set(chart)|{"chiton_fold"} and "chiton_fold" not in chart
for k in chart:
 if k!="chiton":assert exact(orig[k],chart[k])
o=chart["chiton"];q=orig["chiton"]
assert np.array_equal(o["coords"],q["coords"]) and np.array_equal(o["indices"],q["indices"])
assert o["slots"]==2 and o["materials"][0]==q["materials"][0] and o["materials"][1]==orig["chiton_fold"]["materials"][0]
assert np.array_equal(o["ids"],meta["face_material_ids"]) and int(np.sum(o["ids"]==1))==4210
try:builder.update(scene_data,1/24)
except ValueError as ex:blocked=True
else:blocked=False
assert blocked and np.array_equal(snapshot(builder)["chiton"]["coords"],o["coords"])
print("BLENDER_CHART",json.dumps(dict(default_exact=True,one_physical_chiton_object=True,old_chiton_vertices=len(q["coords"]),chart_vertices=len(o["coords"]),old_chiton_faces=len(q["indices"]),chart_faces=len(o["indices"]),chart_primary_faces=int(np.sum(o["ids"]==0)),chart_secondary_faces=int(np.sum(o["ids"]==1)),actual_polygon_ids_exact=True,underlying_coords_indices_exact=True,materials_old_properties_exact=True,other_objects_exact=True,update_fail_closed=True,old_total_upper_faces=len(q["indices"])+len(orig["chiton_fold"]["indices"]),single_upper_faces=len(o["indices"])),allow_nan=False),flush=True)
try:new_render,new_im=native_view(builder)
except Exception as ex:new_render,new_im=dict(native_render="error",pixel_buffer_readable=False,reason=str(ex)[:200]),None
print("NATIVE_OPTIN",json.dumps(new_render,allow_nan=False),flush=True)
# Actual mesh/material-slot fallback if native Render Result is not
# readable in background. This is a diagnostic painter, not PBR.
def actual_mesh_view(snap,old):
 W,H=420,420;img=Image.new("RGB",(W,H),(28,29,34));draw=ImageDraw.Draw(img)
 ch=snap["chiton"];xy=ch["coords"][:,[0,2]];c=(xy.min(0)+xy.max(0))/2
 sc=(W-44)/max(float(np.ptp(xy,axis=0).max()),1e-6)
 polys=[]
 for name in ("chiton","chiton_fold"):
  if name not in snap:continue
  mesh=snap[name];t=mesh["coords"][mesh["indices"]]
  for i,tri in enumerate(t):
   n=np.cross(tri[1]-tri[0],tri[2]-tri[0]);n=n/max(float(np.linalg.norm(n)),1e-9)
   bright=.45+.55*abs(float(n[1]))
   color=mesh["materials"][int(mesh["ids"][i])]["Base Color"][:3]
   # diagnostic palette from actual material slots, display sRGB
   rgb=tuple(int(np.clip(k,0,1)**(1/2.2)*bright*255) for k in color)
   p=[(W/2+(x[0]-c[0])*sc,H/2-(x[2]-c[1])*sc) for x in tri]
   polys.append((-float(tri[:,1].mean()),p,rgb))
 polys.sort(key=lambda x:x[0])
 for _,p,rgb in polys:draw.polygon(p,fill=rgb)
 return img
if old_im is not None and new_im is not None:
 left,right=old_im,new_im;kind="native CPU Cycles Result, approximate sRGB display"
else:
 left,right=actual_mesh_view(orig,True),actual_mesh_view(chart,False);kind="actual Blender mesh and polygon material-slot orthographic diagnostic; native pixel buffer unavailable"
W,H=left.size;canvas=Image.new("RGB",(W*2,H+28),(20,23,28));canvas.paste(left,(0,28));canvas.paste(right,(W,28));D=ImageDraw.Draw(canvas);D.text((8,8),"OLD: coincident physical meshes",fill=(240,240,240));D.text((W+8,8),"OPT-IN: one physical shell / material IDs",fill=(240,240,240))
buf=BytesIO();canvas.quantize(colors=96).save(buf,format="PNG",optimize=True)
print("CHART_VISUAL",json.dumps(dict(method=kind,width=canvas.width,height=canvas.height,elapsed_s=time.monotonic()-T),allow_nan=False),flush=True)
print("CHART_VISUAL_BASE64 "+base64.b64encode(buf.getvalue()).decode(),flush=True)
