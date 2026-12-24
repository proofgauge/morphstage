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
NEWW=candidate_module("wardrobe","4ec473eb0c61630851b1d1bda494c5f56059cf7d")
NEWC=candidate_module("character","56b6a4a1db979d1d4eb53f76f7e6b6205d05b3fb")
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

# Verify actual candidate execution, not just the direct builder. The
# rejected candidate is run for endpoint identity/static controls only;
# no further chord runs after the already measured coverage-gate fail.
def eval_identity(old,ne,tag,expect_fold_exact):
 checks={k:bool(np.array_equal(old[k],ne[k])) for k in ("body","rest","normals","joints","rotations","hair","hair_indices","beard","beard_indices","wind_force")}
 x,y=named(old["layers"]),named(ne["layers"])
 af,bf=x["chiton_fold"],y["chiton_fold"]
 cs=common_shape(af,bf)
 _,ia,ib=np.intersect1d(af["sources"],bf["sources"],assume_unique=True,return_indices=True)
 cs.update(posed_exact=bool(np.array_equal(af["posed"][ia],bf["posed"][ib])))
 skinned_field_present="skinned" in af
 assert skinned_field_present==("skinned" in bf)
 if skinned_field_present:cs["skinned_exact"]=bool(np.array_equal(af["skinned"][ia],bf["skinned"][ib]))
 allident=all(checks.values()) and layers_eq(old["layers"],ne["layers"],True) and all(v for k,v in cs.items() if k!="common_vertex_count")
 fident=layer_eq(af,bf)
 assert allident and (fident==expect_fold_exact)
 print("ACTUAL_IDENTITY",json.dumps(dict(tag=tag,all_body_pose_buffers_exact=all(checks.values()),buffers=checks,other_layers_all_exact=layers_eq(old["layers"],ne["layers"],True),fold_entire_exact=fident,skinned_field_present=skinned_field_present,**cs),allow_nan=False),flush=True)
NEWC._WIND_STATE={};plant._STATE={}
q=NEWC.evaluate_character(idle_scene,.36)
eval_identity(idle,q,"idle_setup",True)
res=static_check(P,q,"candidate_same_walk_material_idle_setup")
assert res["external_and_material_gate"] and np.array_equal(next(x for x in idle["layers"] if x["name"]=="chiton_lower")["posed"],next(x for x in q["layers"] if x["name"]=="chiton_lower")["posed"])
print("INITIAL_REUSED_CERTIFICATE",json.dumps(dict(exact_entire_connected_lower_source=True,same_material_candidate=True,previous_exact_self_and_material_certificate_applicable=True,all_obstacles_and_body_unchanged=True)),flush=True)
NEWC._WIND_STATE={};plant._STATE={}
z=NEWC.evaluate_character(scene_data,0.)
eval_identity(r,z,"walk_t0",False)
# Exact source-set contradiction and area of missing original source
# faces, not a fabricated physical or visual coverage judgment.
canonical=named(NEWW.build_wardrobe(A,REF,w,fold_reference_positions=REF))["chiton_fold"]
_,base_set=source_faces(canonical)
union=set();counts=[]
for k in range(9):
 pose=copy.deepcopy(idle["pose"]) if k==0 else (copy.deepcopy(walk_pose) if k==8 else motion.blend_poses(idle["pose"],walk_pose,k/8))
 _,_,_,corr=motion.solve_pose(A,copy.deepcopy(pose));con=apply_morphs(A,MORPH,corr)
 old_layers=named(OLDW.build_wardrobe(A,con,w));af=old_layers["chiton_fold"]
 qq,ss=source_faces(af);union.update(ss);lost=ss-base_set
 _,under=source_faces(old_layers["chiton"])
 ids=np.array([i for i,face in enumerate(qq.tolist()) if tuple(face) in lost],dtype=int)
 tri=af["positions"][af["indices"].reshape(-1,3)[ids]].astype(float)
 area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)*.5
 # Only aggregate areas, no raw body/model coordinate IDs or positions.
 counts.append(dict(knot=k,lost_count=len(lost),removed_fold_surface_area_m2=float(area.sum()),largest_removed_face_m2=float(area.max(initial=0.)),lost_also_in_underlying_chiton_source_faces=len(lost&under),lost_not_in_underlying_chiton_source_faces=len(lost-under)))
assert any(x["lost_count"] for x in counts)
print("COVERAGE_AREA",json.dumps(dict(neutral_faces=len(base_set),old_union_faces=len(union),unique_old_faces_absent_in_neutral=len(union-base_set),neutral_faces_not_in_old_union=len(base_set-union),rows=counts,coherent_neutral_exact_fixed_full_previous_coverage_impossible=True),allow_nan=False),flush=True)
print("RESULT",json.dumps(dict(status="HOLD_coverage",changed_fold_shapes_common_vertices_exact=True,initial_static_preserved=True,accepted_linear_chords=0,requested_chords=8,wind_arms_executed=0,physical_continuous_path_certified=False,elapsed_s=time.monotonic()-T0),allow_nan=False),flush=True)
