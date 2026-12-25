"""Same-walk-material dressing seed in an actual idle preparation pose.

One deterministic geometric candidate; no physical forces or dynamic
claim. The prior idle cloth's own rest geometry is never used as material.
"""
import bpy,numpy as np,sys,json,time,math,hashlib,types,copy,heapq
from pathlib import Path
ROOT=Path.cwd().resolve()
assert bpy.app.version==(4,3,2), 'Reference version is fixed; revalidate other versions'
assert not bpy.app.online_access, 'Use Blender --offline-mode for the local reference'
source_blobs={'blender/lib/character.py':'35ef6fa71758f012360b2e99cb320f9c0192d237','blender/lib/wardrobe.py':'c13a4ce8f62fc15b206b704964479a827eb38c11','blender/lib/chiton_lower.py':'122693799ad2d4be37a5d2130357c18dd628cc5a','blender/lib/collide.py':'a1c9151a96b971aeec696e9f2db0e5c4d2a3dc0c','blender/lib/scene.py':'488b8540c72877a52f74be02f7482c4f379c21f6','blender/lib/wind.py':'a0dd1bb58aba1d1cca036325036728ef10b9565d','blender/lib/plant.py':'22704fb76efd239f50638e6113d1b7f603d96d29','presets/studio_turntable.json':'8f8ef3c0483d0df728f47b41c922a9dba106edbb','schema/chiton-lower-experiment.json':'e65e68016d99137e26cce39cc118d0c6ffbcfe75','tests/test_gnm_visual_diagnostic.py':'fd10ef9f159c8fdcc341782e9c6ef519e338ea7f'}
source_blobs.update({"blender/lib/motion.py":"486238afd07a3807cb420040c82500217c7a44b7","blender/lib/lbs.py":"43e508675bd640c1645156ac80e3928d3a02ea44","blender/lib/orient.py":"e321d467ed69b65f028c8f8c7bfc0477cebe0775","blender/lib/gnm_io.py":"6fa52bcc3c03ef945218371d1923e5942b95acd0"})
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

from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu
from lib import motion
T0=time.monotonic()
# Freeze the authored walking rest and fixed support target before
# querying a different body pose. The new wardrobe's rest is not material.
walk_rest=rest.copy();walk_pin=initial[:N].copy()
walk_pose=copy.deepcopy(r["pose"])
walk_body=r["body"].copy()
walk_other={x["name"]:(x["posed"].copy(),x["indices"].reshape(-1,3).copy()) for x in r["layers"] if x["name"] in ("chiton","chiton_fold","belt","sandals_l","sandals_r")}
# Weighted graph Dirichlet extension: minimizes sum(||d_i-d_j||^2/L_ij^2)
# for residual anchor translations after a proper rigid fit. Numerical
# geometry only, no material modulus, unknown physical elasticity or force.
n=len(rest);cc=[];rr=[];vv=[]
for (i,j),L in zip(E,rest_e):
 w=1./(L*L)
 rr.extend((i,i,j,j));cc.extend((i,j,i,j));vv.extend((w,-w,-w,w))
lap=coo_matrix((vv,(rr,cc)),shape=(n,n)).tocsc()
lu=splu(lap[N:,N:]);bound=lap[N:,:N]
def seed_to_pins(target):
 X=walk_rest[:N].astype(float);Y=np.asarray(target,float)
 xc=X.mean(0);yc=Y.mean(0);U,S,Vt=np.linalg.svd((X-xc).T@(Y-yc))
 if np.linalg.det(U@Vt)<0:U[:,-1]*=-1
 R=U@Vt;assert np.linalg.det(R)>.999999
 base=walk_rest.astype(float)@R+(yc-xc@R)
 residual=Y-base[:N]
 correction=np.vstack([residual,lu.solve(-bound@residual)])
 assert np.isfinite(correction).all()
 solution=base+correction
 solution[:N]=Y
 # Fixed runtime storage, verified exactly against the actual targets.
 p=solution.astype(np.float32)
 assert np.array_equal(p[:N],target)
 return p,dict(proper_det=float(np.linalg.det(R)),rigid_pin_max_error_m=float(np.linalg.norm(residual,axis=1).max()),harmonic_max_correction_m=float(np.linalg.norm(correction,axis=1).max()),harmonic_equation_residual=float(np.max(abs(lap[N:,:]@correction))))
idle_scene=copy.deepcopy(scene_data);idle_scene["animation"]["clip"]="idle"
character._WIND_STATE={};plant._STATE={}
idle=character.evaluate_character(idle_scene,.36)
assert idle["asset"]["manifest"]["sourceWeightsSha256"]==A["manifest"]["sourceWeightsSha256"]
assert np.linalg.norm(idle["wind_force"])==0
idle_lower=next(x for x in idle["layers"] if x["name"]=="chiton_lower")
assert np.array_equal(idle_lower["indices"].reshape(-1,3),faces_all)
# Only posed support targets and retained connected upper rows are used.
# Do NOT copy idle lower positions for the 400 free material vertices.
target=idle_lower["posed"][source_ids[:N]]
P,fit=seed_to_pins(target)
def static_check(q,eval_result,tag):
 ll=next(x for x in eval_result["layers"] if x["name"]=="chiton_lower")
 assert np.array_equal(ll["indices"].reshape(-1,3),faces_all)
 surf=collide.body_surface(eval_result["body"],seen["normals"],seen["skin"])
 er=edge(q)/rest_e;ar=areas(q)/rest_a;ta=float(areas(q).sum()/rest_a.sum())
 signed=[collide.penetration_stats(q,surf,.001),collide.penetration_stats(q[E].mean(1),surf,0),collide.penetration_stats(q[F].mean(1),surf,0)]
 mat=dict(edge_min=float(er.min()),edge_max=float(er.max()),edge_bad=int(np.sum((er<.92)|(er>1.08))),
          area_min=float(ar.min()),area_max=float(ar.max()),area_bad=int(np.sum((ar<.92)|(ar>1.08))),
          total_area_ratio=ta,pin_exact=bool(np.array_equal(q[:N],ll["posed"][source_ids[:N]])),
          signed_v_e_f=signed,
          material_pass=bool(np.all((er>=.92)&(er<=1.08)) and np.all((ar>=.92)&(ar<=1.08)) and abs(ta-1)<=.001))
 obs=[("skin",eval_result["body"][skin_source],skin_faces,.008)]
 for x in eval_result["layers"]:
  if x["name"] in ("chiton","chiton_fold","belt","sandals_l","sandals_r"):
   obs.append((x["name"],x["posed"],x["indices"].reshape(-1,3),.006))
 report=[]
 for name,v,f,gap in obs:
  rows,s=FAST.audit(q,F,v,f,gap)
  bad=sum(row["contact"]!="separated" or row["clearance"]!="diagnostic_separated" for row in rows.values())
  report.append(dict(name=name,pairs=s["checked_pairs"],bad=bad,strict=s["contact_counts"].get("strict_interior_cross",0),
         threshold_band=s["clearance_counts"].get("threshold_band",0),clearance_m=gap))
 g=mat["material_pass"] and mat["pin_exact"] and not any(x[0] for x in signed) and not any(x["bad"] for x in report)
 out=dict(tag=tag,material=mat,finite=report,external_and_material_gate=g)
 print("STATIC",json.dumps(out,allow_nan=False),flush=True)
 return out
initial_report=static_check(P,idle,"same_walk_material_idle_setup")
# The fit uses no idle material. Record only the source mismatch already
# known from the actual two evaluations (a scalar diagnostic).
print("SEED",json.dumps(dict(**fit,ko=0,runtime_material_from_walk=True,walk_material_area_m2=float(rest_a.sum()),same_idle_own_rest=bool(np.array_equal(idle_lower["positions"][source_ids],walk_rest)),same_idle_own_pos=bool(np.array_equal(P,idle_lower["posed"][source_ids])),max_difference_to_idle_authored_shape_m=float(np.linalg.norm(P-idle_lower["posed"][source_ids],axis=1).max()),seed_support_pose="idle @ .36",target_support_pose="walk_cycle @ 0",elapsed_s=time.monotonic()-T0),allow_nan=False),flush=True)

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

NEWG=candidate_module("gnm_scene","6daed48016e09d016a7c0b7f04ac1466190a87d4")
NEWG.evaluate_character=NEWC.evaluate_character
def unsolved(doc,t):
 ch=doc["character"];anim=dict(doc.get("animation") or {})
 anim["posture"]=ch.get("posture");anim["gait"]=ch.get("gait");anim["pose"]=ch.get("pose")
 return motion.evaluate_animation(anim,t,motion_root=ROOT)
raw_idle=unsolved(idle_scene,.36);raw_walk=unsolved(scene_data,0.)
def union_sources(layers):
 ans=set()
 for x in layers:
  if x.get("sources") is not None:ans.update(source_faces(x)[1])
 return ans
def without_chart(x):
 return {k:v for k,v in x.items() if k not in ("face_material_ids","face_material_keys")}
def compare_chart_layers(old,new,tag):
 oo,nn=named(old),named(new)
 assert set(nn)==set(oo)-{"chiton_fold"} and "chiton_fold" not in nn
 assert all(layer_eq(oo[k],nn[k]) for k in nn if k!="chiton")
 c=nn["chiton"];a=oo["chiton"];f=oo["chiton_fold"]
 assert layer_eq(a,without_chart(c))
 src,ss=source_faces(c);oldq,oldset=source_faces(f)
 ids=c["face_material_ids"];assert ids.dtype==np.uint8 and c["face_material_keys"]==("primary","secondary")
 chart=src[ids==1];ss2=set(map(tuple,chart.tolist()))
 assert len(chart)==len(ss2) and ss2.issubset(ss) and len(src)==len(ss)
 o,u=union_sources(old),union_sources(new)
 result=dict(tag=tag,union_old_count=len(o),union_new_count=len(u),union_exact=o==u,union_lost=len(o-u),union_new=len(u-o),old_fold_faces=len(oldset),chart_secondary_faces=len(ss2),chart_primary_faces=int(np.sum(ids==0)),single_physical_chiton_faces=len(src),source_face_ids_unique=True,chart_old_fold_removed_faces=len(oldset-ss2),chart_new_faces=len(ss2-oldset),other_layers_exact=True,chiton_geometry_exact=True,duplicated_layer_removed=True)
 assert result["union_exact"]
 return result,chart.copy()
# Correct actual pre-solve 9-knot chart coverage test, geometry old/new
# per source shape. No render/animation of dynamic chart implied.
chart0=None;prev_indexes=None
for k in range(9):
 pose=copy.deepcopy(raw_idle) if k==0 else copy.deepcopy(raw_walk) if k==8 else motion.blend_poses(raw_idle,raw_walk,k/8)
 _,_,_,corr=motion.solve_pose(A,copy.deepcopy(pose));con=apply_morphs(A,MORPH,corr)
 old=OLDW.build_wardrobe(A,con,w)
 ne=NEWW.build_wardrobe(A,con,w,fold_reference_positions=REF,single_chiton_material_chart=True)
 result,chart=compare_chart_layers(old,ne,"source_knot_"+str(k))
 if chart0 is None:chart0=chart.copy()
 result["fixed_material_chart_source_faces_exact"]=bool(np.array_equal(chart,chart0))
 ix=named(ne)["chiton"]["indices"]
 result["physical_mesh_compact_indices_same_as_previous"]=None if prev_indexes is None else bool(np.array_equal(ix,prev_indexes))
 prev_indexes=ix.copy();print("CHART",json.dumps(result,allow_nan=False),flush=True)
# Direct builder legacy defaults all presets/modes must remain exact.
legacy=[]
for p in OLDW.PRESETS:
 for mode in OLDW.MODESTY_MODES:
  ch=copy.deepcopy(scene_data["character"]);ch["outfit"]=p;ch["wardrobe"]={"modesty_mode":mode}
  wr=OLDW.resolve_wardrobe(ch)
  legacy.append(layers_eq(OLDW.build_wardrobe(A,r["rest"],wr),NEWW.build_wardrobe(A,r["rest"],wr)))
assert all(legacy)
print("LEGACY",json.dumps(dict(exact=sum(legacy),count=len(legacy),no_optin=True)),flush=True)
# Exact actual prepared state and authored target source/pose buffers.
def actual(single,time,doc):
 NEWC._WIND_STATE={};plant._STATE={}
 return NEWC.evaluate_character(doc,time,single_chiton_material_chart=single)
def same_body(old,ne):
 return all(np.array_equal(old[k],ne[k]) for k in ("body","rest","normals","joints","rotations","hair","hair_indices","beard","beard_indices","wind_force"))
for tag,time0,doc,orig in (("idle",.36,idle_scene,idle),("walk",0.,scene_data,r)):
 default=actual(False,time0,doc)
 assert same_body(orig,default) and layers_eq(orig["layers"],default["layers"])
 ne=actual(True,time0,doc)
 assert same_body(orig,ne)
 report,_=compare_chart_layers(orig["layers"],ne["layers"],"actual_"+tag)
 print("ACTUAL",json.dumps(dict(old_default_entire_exact=True,body_exact=True,**report),allow_nan=False),flush=True)
 if tag=="idle":
  setup=ne;setup_normals=seen["normals"].copy()
  assert np.array_equal(P[:N],named(setup["layers"])["chiton_lower"]["posed"][source_ids[:N]])
  st=static_check(P,setup,"single_chart_same_material_prep")
  assert st["external_and_material_gate"]
# No actual render/pose continuity claim. Full lower source geometry
# remains identical to the previous e112 exact self certificate.
assert np.array_equal(named(setup["layers"])["chiton_lower"]["posed"],named(idle["layers"])["chiton_lower"]["posed"])
print("PREP",json.dumps(dict(connected_lower_geometry_exact=True,material_rest_exact=True,pins_exact=True,previous_exact_lower_self_certificate_applicable=True,all_other_physical_obstacles_exact_except_removed_duplicate_fold=True)),flush=True)
# Full initial raw geometry finite contact across all real garments,
# and the existing exact source shell resolver stage. All actual pair
# categories tested, with 8mm skin and 6mm unrelated garment distances.
# No claim that same-rank old fold had a binding 14mm constraint.
T_FINITE=time.monotonic()
from fractions import Fraction as Q
from collections import Counter
EXACT=load_verified_idle_tool("probe_triangle_linear_clearance","f4c1e472ea62aaf558a54f3b6f82bb769ac2397a")
sub,dot,cross=EXACT.sub,EXACT.dot,EXACT.cross
norm2=EXACT.norm2
def grid(*arrays):
 # Represent stored binary coordinates exactly on one int64 grid. A
 # common power-of-two scale is exact for all finite float32/64 values.
 vals=[np.asarray(x,dtype=np.float64) for x in arrays]
 if not all(np.isfinite(x).all() for x in vals):raise ValueError("nonfinite geometry")
 scale=max(float(z).as_integer_ratio()[1] for x in vals for z in x.flat)
 if any(float(abs(x).max(initial=0))*scale>2**60 for x in vals):raise ValueError("exact grid range exceeded")
 arr=[np.asarray(x*scale,dtype=np.int64) for x in vals]
 if not all(np.array_equal(a.astype(np.float64)/scale,x) for a,x in zip(arr,vals)):raise ValueError("lossy grid")
 return scale,arr
def box(a,b,faces):
 return np.minimum(a[faces].min(1),b[faces].min(1)),np.maximum(a[faces].max(1),b[faces].max(1))
def sweep_int(A,B,margin,same=False):
 a0,a1=A[0]-margin,A[1]+margin;b0,b1=B
 axis=int(np.argmax(b1.max(0)-b0.min(0)))
 ao=np.argsort(a0[:,axis],kind="stable");bo=np.argsort(b0[:,axis],kind="stable");ho=np.argsort(b1[:,axis],kind="stable")
 enter=leave=0;active=set();out=set()
 for i0 in ao:
  i=int(i0);mn,mx=a0[i],a1[i]
  while leave<len(b0) and b1[ho[leave],axis]<mn[axis]:
   active.discard(int(ho[leave]));leave+=1
  while enter<len(b0) and b0[bo[enter],axis]<=mx[axis]:
   j=int(bo[enter]);enter+=1
   if b1[j,axis]>=mn[axis]:active.add(j)
  z=np.fromiter(active,dtype=np.int64,count=len(active))
  if len(z):
   keep=((b0[z]<=mx)&(b1[z]>=mn)).all(1)
   for j0 in z[keep]:
    j=int(j0)
    if same:
     if j!=i:out.add((min(i,j),max(i,j)))
    else:out.add((i,j))
 return sorted(out)

def cp(a,b):
 # exact integer vectors, including polynomial control points
 return cross(a,b)
def tlist(p,ids):
 return [tuple(x) for x in p[ids].tolist()]
def shared_static(p,Aids,Bids):
 shared=sorted(set(Aids)&set(Bids))
 if len(shared)==3:return False
 pa=tuple(p[shared[0]].tolist())
 if len(shared)==2:
  e=sub(tuple(p[shared[1]].tolist()),pa)
  a=sub(tuple(p[next(i for i in Aids if i not in shared)].tolist()),pa)
  b=sub(tuple(p[next(i for i in Bids if i not in shared)].tolist()),pa)
  n=cp(e,a);m=cp(e,b)
  return bool(norm2(n) and norm2(m) and (norm2(cp(n,m)) or dot(n,m)<0))
 if len(shared)!=1:raise ValueError("expected shared vertex")
 a,b=[sub(tuple(p[i].tolist()),pa) for i in Aids if i not in shared]
 c,d=[sub(tuple(p[i].tolist()),pa) for i in Bids if i not in shared]
 n,m=cp(a,b),cp(c,d)
 if not norm2(n) or not norm2(m):return False
 def inside(v,x,y,N):
  # v lies in the plane. Coefficients numerator of v=alpha*x+beta*y.
  return dot(cp(v,y),N)>=0 and dot(cp(x,v),N)>=0
 line=cp(n,m)
 if norm2(line):
  minus=tuple(-x for x in line)
  return not any(inside(v,a,b,n) and inside(v,c,d,m) for v in (line,minus))
 return not (any(inside(v,c,d,m) for v in (a,b)) or any(inside(v,a,b,n) for v in (c,d)))


def single_self(layer,tag):
 p=layer["posed"];f=layer["indices"].reshape(-1,3)
 scale,(ip,)=grid(p)
 margin=(scale+99999)//100000
 boxes=box(ip,ip,f);keys=sweep_int(boxes,boxes,margin,True)
 count=Counter()
 geom={tuple(sorted(map(tuple,ip[ids].tolist()))) for ids in f}
 duplicate_geom=len(f)-len(geom)
 for ids in f:
  v0,v1,v2=tlist(ip,ids)
  if not norm2(cross(sub(v1,v0),sub(v2,v0))):count["degenerate"]+=1
 if len(keys)>120000:
  count["all_pairs_unchecked"]=len(keys)
 else:
  unrelated=[]
  for i,j in keys:
   if time.monotonic()-T_FINITE>135.:
    count["unexamined"]+=1;continue
   Aids=f[i].tolist();Bids=f[j].tolist()
   if set(Aids)&set(Bids):
    count["shared_exact_certificate" if shared_static(ip,Aids,Bids) else "shared_HOLD"]+=1
   else:unrelated.append((i,j))
  for start in range(0,len(unrelated),256):
   pairs=unrelated[start:start+256]
   if time.monotonic()-T_FINITE>135.:
    count["unrelated_unchecked"]+=len(pairs);continue
   i,j=np.asarray(pairs,dtype=np.int64).T
   rows,fall=FAST.batched(p[f[i]],p[f[j]],0.,np.zeros(len(i),int))
   for v in rows:count["unrelated_clear" if v["contact"]=="separated" and v["clearance"]=="diagnostic_separated" else "unrelated_HOLD"]+=1
 res=dict(tag=tag,vertices=len(p),faces=len(f),exact_duplicate_coordinate_faces=duplicate_geom,near_pairs=len(keys),class_counts=dict(count),
          full_pass=duplicate_geom==0 and not any(v for k,v in count.items() if k not in ("shared_exact_certificate","unrelated_clear")))
 print("SINGLE_SELF",json.dumps(res,allow_nan=False),flush=True);return res

def finite_audit(label,ev,ls,scope):
 skinv=ev["body"][skin_source]
 out=[]
 for i,x in enumerate(ls):
  v=x["posed"];f=x["indices"].reshape(-1,3)
  pairs=[("skin",skinv,skin_faces,.008)]+[(y["name"],y["posed"],y["indices"].reshape(-1,3),.006) for y in ls[:i]]
  for name,b,g,clear in pairs:
   if time.monotonic()-T_FINITE>100.:
    out.append(dict(a=x["name"],b=name,status="HOLD_budget"));continue
   # Whole exact AABB pair set before narrow; a large set is an explicit
   # uncomputed HOLD. Existing archived finite predicates unchanged.
   A0=v[f].astype(float);B0=b[g].astype(float)
   keys=FAST.sweep(A0,B0,clear+FBASE.DISTANCE_BAND+FBASE.GEOM_EPS)
   if len(keys)>60000:
    out.append(dict(a=x["name"],b=name,candidates=len(keys),status="HOLD_pair_budget"));continue
   rr,sm=FAST.audit(v,f,b,g,clear)
   assert len(rr)==len(keys)
   out.append(dict(a=x["name"],b=name,candidates=len(keys),strict=sm["contact_counts"].get("strict_interior_cross",0),
      bad=sum(row["contact"]!="separated" or row["clearance"]!="diagnostic_separated" for row in rr.values()),
      contacts=sm["contact_counts"],clearance=sm["clearance_counts"]))
  print("FINITE_PART",json.dumps(dict(label=label,layer=x["name"],rows=out[-len(pairs):]),allow_nan=False),flush=True)
 result=dict(label=label,scope=scope,pair_categories=len(out),checked=sum("bad" in z for z in out),full_pass=all("bad" in z and z["bad"]==0 for z in out))
 print("FINITE_RESULT",json.dumps(result,allow_nan=False),flush=True)
 return out,result
# Initial complete physical source lower rows plus unchanged pinned
# prepared band; this is one connected source lower layer.
full=[]
for layer in setup["layers"]:
 item=dict(layer)
 if item["name"]=="chiton_lower":
  q=item["posed"].copy();q[source_ids]=P;item["posed"]=q
 full.append(item)
names=[x["name"] for x in full]
assert len(names)==len(set(names)) and "chiton_fold" not in names
# The single physical upper source shell must contain no duplicated
# geometry or unrelated finite contact; known shared simplices tested.
raw_self=single_self(named(full)["chiton"],"raw_chiton")
# All distinct garments and skin in raw geometric research state.
raw,rr=finite_audit("complete_raw_prepared",setup,full,"all candidate clothing and actual skin/different-garment pairs")
# Existing source-shell rank stage for the one chiton, with no lower
# ranked garment that stays under it. This does not claim a complete
# legacy full-system repair or change the lower fitted material.
q=named(full)["chiton"];rank=collide.garment_rank("chiton")
lower=[x["name"] for x in full if collide.garment_rank(x["name"]) is not None and collide.garment_rank(x["name"])<rank and collide.stays_under_outer(x["name"])]
assert not lower
single=collide.resolve_garment_collisions(setup["body"],setup_normals,A["masks"]["skin"],[q],setup["joints"],A["manifest"]["jointNames"])[0]
assert np.array_equal(single["face_material_ids"],q["face_material_ids"]) and np.array_equal(single["indices"],q["indices"])
resolved_self=single_self(single,"resolved_chiton")
# Whole source shell after relevant original source stage vs all other
# actual clothing and body; not claiming other garments are repaired.
scope=[dict(x) for x in full if x["name"]!="chiton"]+[single]
# Due to the first full raw pass, only additional changed-shell pairs
# need reassessment; archived raw unchanged pairs keep their evidence.
rels=[]
for name,v,f,gap in [("skin",setup["body"][skin_source],skin_faces,.008)]+[(x["name"],x["posed"],x["indices"].reshape(-1,3),.006) for x in scope[:-1]]:
 if time.monotonic()-T_FINITE>135.:
  rels.append(dict(b=name,status="HOLD_budget"));continue
 a=single["posed"];t=single["indices"].reshape(-1,3)
 keys=FAST.sweep(a[t].astype(float),v[f].astype(float),gap+FBASE.DISTANCE_BAND+FBASE.GEOM_EPS)
 if len(keys)>60000:
  rels.append(dict(b=name,candidates=len(keys),status="HOLD_pair_budget"));continue
 z,sm=FAST.audit(a,t,v,f,gap)
 assert len(keys)==len(z)
 rels.append(dict(b=name,candidates=len(keys),strict=sm["contact_counts"].get("strict_interior_cross",0),bad=sum(row["contact"]!="separated" or row["clearance"]!="diagnostic_separated" for row in z.values()),contacts=sm["contact_counts"]))
print("RESOLVED_CHART_SHELL",json.dumps(dict(all_relevant_source_stage_exact=True, chart_metadata_unchanged=True,rows=rels,all_pass=all("bad" in x and x["bad"]==0 for x in rels)),allow_nan=False),flush=True)
# The old relevant 14mm rule has no ranked source shell pair in this
# one-shell outfit (same rank fold removed). Do not label it a measured
# independent textile separation.
print("LAYER_RANK",json.dumps(dict(applicable_ranked_source_shell_pairs=0,independent_fold_layer_removed=True,no_separate_fold_gap_claim=True)),flush=True)
print("CONTACT_RESULT",json.dumps(dict(status="HOLD_until_self_and_all_finite_verified",all_raw_full_pair_checks_pass=rr["full_pass"],all_relevant_resolved_chiton_pairs_pass=all("bad" in x and x["bad"]==0 for x in rels),raw_chiton_self_pass=raw_self["full_pass"],resolved_chiton_self_pass=resolved_self["full_pass"],lower_initial_static_pass=True,wind_arms_executed=0,elapsed_s=time.monotonic()-T0)),flush=True)
