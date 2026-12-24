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
NEWW=candidate_module("wardrobe","4ec473eb0c61630851b1d1bda494c5f56059cf7d")
NEWC=candidate_module("character","4fd257657c2bbec9386949840af365f188630e11")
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

# Authored target itself, not the formerly double-applied pose blend.
from PIL import Image,ImageDraw
from io import BytesIO
import base64
NEWC._WIND_STATE={};plant._STATE={}
candidate=NEWC.evaluate_character(scene_data,0.,fixed_fold_material_chart=True)
assert np.array_equal(r["body"],candidate["body"]) and np.array_equal(r["rest"],candidate["rest"])
old,new=named(r["layers"]),named(candidate["layers"])
af,bf=old["chiton_fold"],new["chiton_fold"];qa,aa=source_faces(af);qb,bb=source_faces(bf)
lost=sorted(aa-bb)
_,cover=source_faces(old["chiton"])
assert len(lost)==6 and set(lost)<=cover and not bb-aa
old_map={tuple(v):i for i,v in enumerate(qa.tolist())}
face_indices=af["indices"].reshape(-1,3)
tr=af["positions"][face_indices[[old_map[x] for x in lost]]].astype(float)
area=np.linalg.norm(np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0]),axis=1)*.5
print("ACTUAL_ENDPOINT_AREA",json.dumps(dict(lost_faces=len(lost),total_m2=float(area.sum()),max_face_m2=float(area.max()),all_also_in_underlying_chiton=True),allow_nan=False),flush=True)
# Six actual lost faces, each shown side-by-side in an identical local
# orthographic cutaway coordinate system aligned with that face. No
# fabricated meshes, clipping only for this local diagnostic.
W,H=300,205;canvas=Image.new("RGB",(W*2,H*6),(24,26,32))
def panel(group,which,pts,mark,idx):
 image=Image.new("RGB",(W,H),(24,26,32));draw=ImageDraw.Draw(image)
 c=pts.mean(0);u=pts[1]-pts[0];u/=np.linalg.norm(u);n=np.cross(pts[1]-pts[0],pts[2]-pts[0]);n/=np.linalg.norm(n);v=np.cross(n,u)
 size=max(float(np.linalg.norm(pts-pts[[1,2,0]],axis=1).max())*5,.015)
 # Only local surface neighborhoods; no opposite body-side silhouette.
 sc=(H-38)/size
 arr=[]
 for layer,rgb in ((group["chiton"],(180,180,174)),(group["chiton_fold"],(197,152,91))):
  _,ss=source_faces(layer);qs=source_faces(layer)[0];T=layer["posed"][layer["indices"].reshape(-1,3)].astype(float)-c
  local=T@np.stack([u,v,n],axis=1)
  keep=(abs(local[:,:,0].mean(1))<size*.9)&(abs(local[:,:,1].mean(1))<size*.9)&(abs(local[:,:,2].mean(1))<size*.6)
  for i in np.where(keep)[0]:
   q=local[i];shade=.65+.35*abs(float(np.cross(T[i,1]-T[i,0],T[i,2]-T[i,0])@n)/max(1e-12,float(np.linalg.norm(np.cross(T[i,1]-T[i,0],T[i,2]-T[i,0])))))
   poly=[(W/2+xy[0]*sc,H/2+18-xy[1]*sc) for xy in q]
   arr.append((float(q[:,2].mean()),poly,tuple(int(k*shade) for k in rgb),tuple(qs[i].tolist())==mark and layer["name"]=="chiton_fold"))
 arr.sort(key=lambda x:x[0])
 for _,poly,col,is_mark in arr:draw.polygon(poly,fill=(229,82,67) if is_mark else col)
 markpoly=[(W/2+(p-c)@u*sc,H/2+18-(p-c)@v*sc) for p in pts]
 # Exact source triangle outline in both panels, as a comparison
 # annotation even where a coincident layer hides it.
 draw.line(markpoly+[markpoly[0]],fill=(252,80,80) if which=="old" else (245,225,120),width=2)
 draw.rectangle((0,0,W-1,H-1),outline=(120,124,130),width=1)
 draw.rectangle((2,2,W-2,25),fill=(24,26,32));draw.text((8,7),f"{idx+1}  {which}: "+("old fold triangle" if which=="old" else "underlying source retained"),fill=(235,235,235))
 return image
for idx,mark in enumerate(lost):
 pts=af["posed"][face_indices[old_map[mark]]].astype(float)
 canvas.paste(panel(old,"old",pts,mark,idx),(0,idx*H))
 canvas.paste(panel(new,"fixed",pts,mark,idx),(W,idx*H))
buf=BytesIO();canvas.quantize(colors=64).save(buf,format="PNG",optimize=True)
print("LOCAL_VISUAL_STATUS",json.dumps(dict(width=canvas.width,height=canvas.height,faces=6,projection="actual local orthographic cutaway with annotated triangles",photoreal=False)),flush=True)
print("LOCAL_VISUAL_BASE64 "+base64.b64encode(buf.getvalue()).decode(),flush=True)
