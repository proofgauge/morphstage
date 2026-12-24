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

from fractions import Fraction as Q
from itertools import combinations
from collections import Counter
from math import comb,isqrt
# Existing exact triangle probe is an independently audited archive.
EXACT=load_verified_idle_tool("probe_triangle_linear_clearance","f4c1e472ea62aaf558a54f3b6f82bb769ac2397a")
sub,dot,cross=EXACT.sub,EXACT.dot,EXACT.cross
norm2=EXACT.norm2
MAX_KNOTS=8
MAX_NARROW=1024
MAX_NARROW_STATIC=1024
INTERVAL_DEPTH=5
TIME_BUDGET=240.
def finish(reason,step):
 print("RESULT",json.dumps(dict(reason=reason,accepted_linear_chords=step,requested_chords=MAX_KNOTS,physical_continuous_path_certified=False,adopt=False,wind_arms_executed=0,elapsed_s=time.monotonic()-T0)),flush=True)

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
def tri_q(points,ids,scale):
 return tuple(tuple(Q(int(c)*1000,scale) for c in p) for p in points[ids])
def tube(a0,a1,b0,b1,gap):
 # Existing independent exact VF/EE/EF distance and relative-speed
 # bound. Strictly exceed the original numeric unresolved band; never
 # round a threshold tie into clearance. gap in exact mm (0,6,8).
 limit=Q(gap)+Q(1,100);M=EXACT.speed_upper(a0,a1,b0,b1)
 cache={};nodes=0
 def value(t):
  if t not in cache:
   A=EXACT.move_tri(a0,a1,t);B=EXACT.move_tri(b0,b1,t)
   cache[t]=(EXACT.distance2(A,B)[0],EXACT.area_vector(A),EXACT.area_vector(B))
  return cache[t]
 stack=[(Q(0),Q(1),0)]
 while stack:
  l,h,k=stack.pop();nodes+=1
  if nodes>63:return "HOLD"
  m=(l+h)/2;x,y,z=(value(t) for t in (l,m,h))
  if any(v[0]<=limit*limit for v in (x,y,z)):
   return "VIOLATION" if any(v[0]<Q(gap)**2 for v in (x,y,z)) else "HOLD"
  if any(not norm2(v[j]) for v in (x,y,z) for j in (1,2)):return "HOLD"
  need=limit+M*(h-l)/2
  if min(x[0],z[0])>need*need and all(EXACT.area_interval_certified(x[j],y[j],z[j]) for j in (1,2)):continue
  if k>=INTERVAL_DEPTH:return "HOLD"
  stack.extend([(m,h,k+1),(l,m,k+1)])
 return "CLEAR"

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

def de_casteljau(coeff):
 rows=[list(coeff)]
 while len(rows[-1])>1:rows.append([(a+b)/2 for a,b in zip(rows[-1],rows[-1][1:])])
 return [r[0] for r in rows],[r[-1] for r in rows[::-1]]
def dot_poly(a,b):
 # Dot product of two vector-valued Bernstein polynomial lists.
 da,db=len(a)-1,len(b)-1
 return [sum(Q(comb(da,i)*comb(db,k-i),comb(da+db,k))*dot(a[i],b[k-i]) for i in range(max(0,k-db),min(da,k)+1)) for k in range(da+db+1)]
def cross_poly(a,b):
 # Cross of two affine vectors, degree two.
 z=cp(a[0],b[0]);w=cp(a[1],b[1])
 mid=tuple(Q(x+y,2) for x,y in zip(cp(a[0],b[1]),cp(a[1],b[0])))
 return [z,mid,w]
def shared_chord(p0,p1,Aids,Bids):
 shared=sorted(set(Aids)&set(Bids))
 if len(shared)==3:return False
 def arr(ids):
  return [[sub(tuple(p[i].tolist()),tuple(p[shared[0]].tolist())) for p in (p0,p1)] for i in ids]
 aa=arr([i for i in Aids if i not in shared]);bb=arr([i for i in Bids if i not in shared])
 if len(shared)==2:
  e=arr(shared[1:])[0]
  n=cross_poly(e,aa[0]);m=cross_poly(e,bb[0])
  # Any time with coplanarity is safe when cross vectors are in
  # opposite halfspaces. Nonzero signed volume is a second certificate.
  opp=dot_poly(n,m);vol=dot_poly(n,bb[0])
  def proof(o,v,k):
   if max(o)<0 or min(v)>0 or max(v)<0:return True
   if k>=INTERVAL_DEPTH:return False
   ol,or_=de_casteljau(o);vl,vr=de_casteljau(v)
   return proof(ol,vl,k+1) and proof(or_,vr,k+1)
  return proof(opp,vol,0)
 # Strict fixed separating plane through the moving shared vertex.
 # Candidate normal derived from rays at each endpoint and both; convert
 # its represented binary float to an exact rational direction before
 # sign testing the actual integer endpoint rays. This certifies both
 # positive halfspaces across the whole linear chord.
 ar=[v for pair in aa for v in pair];br=[v for pair in bb for v in pair]
 def unit(x):
  q=np.asarray(x,dtype=np.float64);return q/np.linalg.norm(q)
 def test(g):
  if not np.isfinite(g).all():return False
  q=tuple(Q.from_float(float(x)) for x in g)
  return min(dot(q,v) for v in ar)>0 and max(dot(q,v) for v in br)<0
 cand=[sum((unit(v) for v in ar),np.zeros(3))-sum((unit(v) for v in br),np.zeros(3))]
 for k in (0,1):
  cand.append(sum((unit(v[k]) for v in aa),np.zeros(3))-sum((unit(v[k]) for v in bb),np.zeros(3)))
 return any(test(g) for g in cand)

def self_check(full0,full1=None):
 static=full1 is None
 if static:full1=full0
 scale,(p0,p1)=grid(full0,full1)
 margin=(scale+99999)//100000 # 10µm exact numeric band, not cloth thickness
 aa=box(p0,p1,faces_all)
 keys=sweep_int(aa,aa,margin,True)
 count=Counter();narrow=0
 # All connected faces, including the retained upper rows, must be
 # nondegenerate across the checked geometry. Exact squared area bounds.
 def nondeg(cc,depth):
  if min(cc)>0:return True
  if depth>=INTERVAL_DEPTH:return False
  a,b=de_casteljau(cc);return nondeg(a,depth+1) and nondeg(b,depth+1)
 for ids in faces_all:
  q0,q1=[tlist(p,ids) for p in (p0,p1)]
  n=cross_poly([sub(q0[1],q0[0]),sub(q1[1],q1[0])],[sub(q0[2],q0[0]),sub(q1[2],q1[0])])
  if not nondeg(dot_poly(n,n),0):count['face_degenerate_HOLD']+=1
 for i,j in keys:
  af=faces_all[i].tolist();bf=faces_all[j].tolist();common=set(af)&set(bf)
  if common:
   if static:ok=shared_static(p0,af,bf)
   else:ok=shared_chord(p0,p1,af,bf)
   count["shared_certified" if ok else "shared_HOLD"]+=1
  else:
   narrow+=1
   if narrow>(MAX_NARROW_STATIC if static else MAX_NARROW) or time.monotonic()-T0>TIME_BUDGET:
    count["unrelated_unchecked"]+=1;continue
   a=tri_q(p0,af,scale);b=tri_q(p0,bf,scale)
   if static:
    ok=EXACT.distance2(a,b)[0]>Q(1,100)**2 and bool(norm2(EXACT.area_vector(a))) and bool(norm2(EXACT.area_vector(b)))
    count["unrelated_CLEAR" if ok else "unrelated_HOLD"]+=1
   else:
    verdict=tube(a,tri_q(p1,af,scale),b,tri_q(p1,bf,scale),0)
    count["unrelated_"+verdict]+=1
 return dict(static=static,possible=len(keys),classes=dict(count),pass_all=not any(v for k,v in count.items() if k not in ("shared_certified","unrelated_CLEAR")))
def rational_geometry(p0,p1):
 # Whole-band material certificate along a specified linear path. Exact
 # integer grid and Bernstein polynomials, no sample-only assertion.
 scale,(a,b,c)=grid(p0,p1,walk_rest)
 edg=[];face=[];rest_faces=[]
 for i,j in E:
  u=sub(tuple(a[j]),tuple(a[i]));v=sub(tuple(b[j]),tuple(b[i]));r0=sub(tuple(c[j]),tuple(c[i]))
  # Promote NumPy int64 values to Python int before products.
  u,v,r0=tuple(map(int,u)),tuple(map(int,v)),tuple(map(int,r0))
  x=norm2(r0);edg.append(([Q(norm2(u)),Q(dot(u,v)),Q(norm2(v))],Q(23,25)**2*x,Q(27,25)**2*x))
 for ids in F:
  vals=[[tuple(map(int,p[i].tolist())) for i in ids] for p in (a,b,c)]
  e=[sub(v[1],v[0]) for v in vals];f=[sub(v[2],v[0]) for v in vals]
  q=norm2(cp(e[2],f[2]));n=cross_poly(e[:2],f[:2]);face.append((dot_poly(n,n),Q(23,25)**2*q,Q(27,25)**2*q));rest_faces.append(q)
 def bounds(cc,l,h,dep):
  if min(cc)>=l and max(cc)<=h:return True
  if dep>=INTERVAL_DEPTH:return False
  a,b=de_casteljau(cc);return bounds(a,l,h,dep+1) and bounds(b,l,h,dep+1)
 eok=all(bounds(x,l,h,0) for x,l,h in edg)
 aok=all(bounds(x,l,h,0) for x,l,h in face)
 # Enclose sums of actual (not squared) doubled area. Grid unit is
 # tiny; exact integer floor/ceil square roots enclose each coefficient.
 def lo(q):return isqrt(max(0,q.numerator//q.denominator))
 def hi(q):return lo(q)+1
 rlo=sum(lo(Q(q)) for q in rest_faces);rhi=sum(hi(Q(q)) for q in rest_faces)
 def total(cs,dep):
  if 1000*sum(lo(min(x)) for x in cs)>=999*rhi and 1000*sum(hi(max(x)) for x in cs)<=1001*rlo:return True
  if dep>=INTERVAL_DEPTH:return False
  parts=[de_casteljau(x) for x in cs]
  return total([x[0] for x in parts],dep+1) and total([x[1] for x in parts],dep+1)
 tok=total([x[0] for x in face],0)
 return dict(edges_certified=eok,faces_certified=aok,total_area_certified=tok,pass_all=eok and aok and tok)

def actual_obs(ev):
 return {"skin":(ev["body"][skin_source],skin_faces,8),
      **{x["name"]:(x["posed"],x["indices"].reshape(-1,3),6) for x in ev["layers"] if x["name"] in ("chiton","chiton_fold","belt","sandals_l","sandals_r")}}
def full_lower(ev,p):
 ll=next(x for x in ev["layers"] if x["name"]=="chiton_lower")
 result=ll["posed"].copy();result[source_ids]=p
 assert np.array_equal(result[:first+N],ll["posed"][:first+N])
 return result
def external_chord(p0,p1,ev0,ev1):
 before=actual_obs(ev0);after=actual_obs(ev1);out=[]
 # Fail closed before CCD if any source obstacle correspondence changed.
 # A face list count/ordering change is not a continuous trajectory.
 if before.keys()!=after.keys():
  return [dict(name="obstacle_set",pass_all=False,reason="different named obstacle sets")]
 changes=[]
 for name,(v0,f,gap) in before.items():
  v1,f1,gap1=after[name]
  if gap!=gap1 or v0.shape!=v1.shape or not np.array_equal(f,f1):
   changes.append(dict(name=name,reason="unequal obstacle correspondence",vertices=[len(v0),len(v1)],triangles=[len(f),len(f1)],same_index_array=bool(np.array_equal(f,f1)),different_face_rows=int(np.sum(np.any(f!=f1,axis=1))) if f.shape==f1.shape else None,pass_all=False))
 if changes:return changes
 for name,(v0,f,gap) in before.items():
  v1,f1,gap1=after[name]
  scale,(a0,a1,b0,b1)=grid(p0,p1,v0,v1)
  margin=(scale*(100*gap+1)+99999)//100000
  keys=sweep_int(box(a0,a1,F),box(b0,b1,f),margin)
  rs=Counter()
  for k,(i,j) in enumerate(keys):
   if k>=MAX_NARROW or time.monotonic()-T0>TIME_BUDGET:
    rs["unchecked"]+=1;continue
   z=tube(tri_q(a0,F[i],scale),tri_q(a1,F[i],scale),tri_q(b0,f[j],scale),tri_q(b1,f[j],scale),gap)
   rs[z]+=1
  out.append(dict(name=name,aabb_pairs=len(keys),classes=dict(rs),pass_all=sum(rs.values())==rs["CLEAR"]))
 return out
# Different research contract: preserve all old skin-source coverage via
# the layer union; disclose loss of individual fold material surfaces.
# The strict old fold source-face equality is still HOLD.
def union_sources(layers):
 ans=set()
 for x in layers:
  if x.get("sources") is not None:
   ans.update(source_faces(x)[1])
 return ans
def shell_audit(ev,normals,tag):
 layers=named(ev["layers"]);A0=layers["chiton"];B0=layers["chiton_fold"]
 source_layer_names=[]
 active_counts=[]
 for outer in layers.values():
  ro=collide.garment_rank(outer["name"])
  if outer.get("sources") is None or ro is None:continue
  source_layer_names.append(outer["name"])
  for inner in layers.values():
   ri=collide.garment_rank(inner["name"])
   if inner.get("sources") is None or ri is None or ri>=ro or not collide.stays_under_outer(inner["name"]):continue
   def excluded(n):
    return n.startswith(("armband","bracelet","sandal","boot")) or n in ("usekh","necklace","circlet","headband")
   if excluded(outer["name"]) or excluded(inner["name"]):continue
   v,ia,ib=np.intersect1d(inner["sources"],outer["sources"],assume_unique=True,return_indices=True)
   gaps=collide.source_gaps(outer["posed"],ev["body"],normals,outer["sources"])[ib]-collide.source_gaps(inner["posed"],ev["body"],normals,inner["sources"])[ia]
   active_counts.append(dict(inner=inner["name"],outer=outer["name"],shared=len(v),bad_14mm_existing_tolerance=int(np.sum(gaps<collide.SHELL_LAYER_CLEARANCE-1e-4))))
 def exact_overlap(a,b):
  qa,sa=source_faces(a);qb,sb=source_faces(b)
  v,ia,ib=np.intersect1d(a["sources"],b["sources"],assume_unique=True,return_indices=True)
  if len(v)==0:raise ValueError("missing expected source overlap")
  match=np.all(a["posed"][ia]==b["posed"][ib],axis=1)
  gaps=collide.source_gaps(b["posed"],ev["body"],normals,b["sources"])[ib]-collide.source_gaps(a["posed"],ev["body"],normals,a["sources"])[ia]
  fa={tuple(x):i for i,x in enumerate(qa.tolist())};fb={tuple(x):i for i,x in enumerate(qb.tolist())}
  common=sorted(sa&sb);exact=0;nondeg=0;firstpair=None
  for ids in common:
   ta=a["posed"][a["indices"].reshape(-1,3)[fa[ids]]]
   tb=b["posed"][b["indices"].reshape(-1,3)[fb[ids]]]
   if np.array_equal(ta,tb):
    exact+=1
    n=np.cross(ta[1].astype(float)-ta[0],ta[2].astype(float)-ta[0])
    if np.linalg.norm(n)>1e-12:
     nondeg+=1
     if firstpair is None:firstpair=(ta,tb)
  witness=None
  if firstpair is not None:
   q=FBASE.classify(*firstpair,.006,0)
   witness={k:q[k] for k in ("contact","distance_m","clearance","strict_witnesses")}
   assert q["distance_m"]==0 and q["clearance"]=="deficit"
  return dict(shared_source_vertices=len(v),exact_coincident_source_vertices=int(match.sum()),shared_source_faces=len(common),exact_coincident_source_faces=exact,nondegenerate_coincident_source_faces=nondeg,gap_min_m=float(gaps.min()),gap_max_m=float(gaps.max()),independent_fold_14mm_below_with_existing_tolerance=int(np.sum(gaps<collide.SHELL_LAYER_CLEARANCE-1e-4)),finite_witness=witness,independent_layer_research_pass=(nondeg==0 and np.all(gaps>=collide.SHELL_LAYER_CLEARANCE-1e-4)))
 raw=exact_overlap(A0,B0)
 # Current rank contract excludes equal-rank layer pairs. For Greek
 # chiton there is no lower-rank collider that stays under these two
 # rank-2 shells; applying original resolver to the two is therefore
 # the exact relevant source-shell stage of the existing pipeline.
 rank=collide.garment_rank("chiton")
 assert rank==collide.garment_rank("chiton_fold")
 lower=[x["name"] for x in layers.values() if collide.garment_rank(x["name"]) is not None and collide.garment_rank(x["name"])<rank and collide.stays_under_outer(x["name"])]
 assert not lower,lower
 shell=collide.resolve_garment_collisions(ev["body"],normals,seen["skin"],[A0,B0],ev["joints"],A["manifest"]["jointNames"])
 resolved=exact_overlap(shell[0],shell[1])
 print("SHELL",json.dumps(dict(tag=tag,ranks=[rank,rank],old_ranked_source_shell_pairs=active_counts,old_ranked_source_shell_contact_count=sum(x["shared"] for x in active_counts),old_ranked_source_shell_deficits=sum(x["bad_14mm_existing_tolerance"] for x in active_counts),same_rank_14mm_not_an_old_contract=True,raw=raw,resolved=resolved,original_two_shell_resolver_no_lower_rank_obstacles=True),allow_nan=False),flush=True)
 return raw,resolved,shell
def compare_default(prior,actual,tag):
 attrs=("body","rest","normals","joints","rotations","hair","hair_indices","beard","beard_indices","wind_force")
 yes=all(np.array_equal(prior[k],actual[k]) for k in attrs) and layers_eq(prior["layers"],actual["layers"])
 print("DEFAULT",json.dumps(dict(tag=tag,all_body_and_layer_buffers_exact=yes)),flush=True);assert yes
# Exact old default actual endpoint comparison, not merely signature.
NEWC._WIND_STATE={};plant._STATE={}
compare_default(idle,NEWC.evaluate_character(idle_scene,.36),"idle")
NEWC._WIND_STATE={};plant._STATE={}
compare_default(r,NEWC.evaluate_character(scene_data,0.),"walk_t0")

# A diagnostic visualization of actual generated geometry, no model file
# copied or uploaded, no physically based renderer/visual grade claim.
# Orthographic depth painter on actual folds, common fixed framing;
# removed source triangles highlighted in the old target mesh.
def diagnostic_visual(old,ne):
 try:
  import PIL.Image as Img
  import PIL.ImageDraw as Draw
  from io import BytesIO
  import base64
 except ImportError:
  print("VISUAL_STATUS",json.dumps(dict(available=False,reason="Pillow unavailable")),flush=True);return
 oo,nn=named(old["layers"]),named(ne["layers"])
 ov,nv=oo["chiton_fold"],nn["chiton_fold"]
 _,old_faces=source_faces(ov);_,new_faces=source_faces(nv);lost=old_faces-new_faces
 # Use actual meshes and the same orthographic viewing coordinates.
 # No synthetic person or replacement geometry. Draw only clothed layers.
 base=nn["chiton"];ref=np.concatenate([ov["posed"],nv["posed"]])
 bounds=ref[:,[0,1]]
 mi=bounds.min(0);ma=bounds.max(0);center=(mi+ma)/2
 ext=max(float((ma-mi).max()),1e-6)
 W,H=420,420
 canvas=Img.new("RGB",(2*W,2*H),(25,27,33))
 def plot(x0,y0,layers,label,highlight=None,zoom=False):
  panel=Img.new("RGB",(W,H),(25,27,33));D=Draw.Draw(panel)
  D.rectangle((2,2,W-2,H-2),outline=(120,124,130),width=1)
  c=center.copy();e=ext
  if zoom:
   ss,faces=source_faces(ov)
   mids=ov["posed"][ov["indices"].reshape(-1,3)[[i for i,f in enumerate(ss.tolist()) if tuple(f) in lost]]]
   if len(mids):
    u=mids.reshape(-1,3)[:,[0,1]];c=(u.min(0)+u.max(0))/2;e=max(float((u.max(0)-u.min(0)).max())*3,.06)
  sc=(W-50)/e
  tris=[]
  for layer,color in layers:
   vertices=layer["posed"];faces=layer["indices"].reshape(-1,3)
   fsource,_=source_faces(layer)
   for i,f in enumerate(faces):
    t=vertices[f].astype(float)
    if zoom and (np.max(abs(t[:,[0,1]]-c),axis=0)>e).all():continue
    z=float(t[:,2].mean())
    n=np.cross(t[1]-t[0],t[2]-t[0]);n=n/max(float(np.linalg.norm(n)),1e-9)
    bright=.48+.52*abs(float(n[2]))
    rgb=tuple(int(x*bright) for x in color)
    mark=highlight is not None and tuple(fsource[i].tolist()) in highlight and layer["name"]=="chiton_fold"
    xy=[(W/2+(p[0]-c[0])*sc,H/2-(p[1]-c[1])*sc) for p in t]
    tris.append((z,xy,rgb,mark))
  tris.sort(key=lambda x:x[0])
  for z,p,rgb,m in tris:D.polygon(p,fill=rgb if not m else (230,65,65))
  if highlight is not None:
   for z,p,rgb,m in tris:
    if m:D.line(p+[p[0]],fill=(255,90,80),width=2)
  D.rectangle((5,5,W-5,25),fill=(25,27,33));D.text((12,10),label,fill=(235,235,235));canvas.paste(panel,(x0,y0))
 plot(0,0,[(oo["chiton"],(201,199,177)),(ov,(193,152,99))],"OLD: actual source fold")
 plot(W,0,[(nn["chiton"],(201,199,177)),(nv,(193,152,99))],"FIXED: actual source fold")
 plot(0,H,[(oo["chiton"],(145,145,145)),(ov,(193,152,99))],"OLD: red faces omitted by fixed chart",lost,True)
 # Red face overlay in same framing of actual old fold, outline shows
 # which of the old source faces is absent from the canonical chart.
 plot(W,H,[(nn["chiton"],(145,145,145)),(nv,(193,152,99))],"FIXED: corresponding region, chiton retained",lost,True)
 buf=BytesIO();canvas.quantize(colors=64).save(buf,format="PNG",optimize=True);print("VISUAL_STATUS",json.dumps(dict(available=True,method="actual posed cloth orthographic diagnostic painter, no photorealism",width=canvas.width,height=canvas.height)),flush=True)
 print("VISUAL_BASE64 "+base64.b64encode(buf.getvalue()).decode(),flush=True)

# BodyPose returned from evaluate_character has already been changed by
# solve_pose (spine/scapula/ROM). Never feed that solved pose back through
# solve_pose. Use exact original animation inputs *before* solve instead.
def unsolved(doc,t):
 ch=doc["character"];anim=dict(doc.get("animation") or {})
 anim["posture"]=ch.get("posture");anim["gait"]=ch.get("gait");anim["pose"]=ch.get("pose")
 return motion.evaluate_animation(anim,t,motion_root=ROOT)
raw_idle=unsolved(idle_scene,.36);raw_walk=unsolved(scene_data,0.)
# All nine actual samples; the strict previous individual fold-source
# requirement stays HOLD, but the separate layer-union contract can be
# measured. Each diagnostic lower-band knot is not an accepted motion.
records=[];fold_indices=None;fold_sources=None
for k in range(MAX_KNOTS+1):
 if time.monotonic()-T0>TIME_BUDGET:
  print("KNOT_BUDGET",json.dumps(dict(k=k,reason="wall budget")),flush=True);break
 u=k/MAX_KNOTS
 pose=copy.deepcopy(raw_idle) if k==0 else (copy.deepcopy(raw_walk) if k==MAX_KNOTS else motion.blend_poses(raw_idle,raw_walk,u))
 # Evaluate the actual opt-in and the actual old default at identical
 # inputs with fresh fixture state; no assumed skin source interpolation.
 t=.36 if k==0 else 0.
 x=idle_scene if k==0 else scene_data
 old_eval=character.evaluate_animation;candidate_eval=NEWC.evaluate_animation
 if k not in (0,MAX_KNOTS):
  character.evaluate_animation=lambda *a,**kw:copy.deepcopy(pose);NEWC.evaluate_animation=lambda *a,**kw:copy.deepcopy(pose)
 character._WIND_STATE={};plant._STATE={};old=character.evaluate_character(x,t)
 NEWC._WIND_STATE={};plant._STATE={};ev=NEWC.evaluate_character(x,t,fixed_fold_material_chart=True)
 character.evaluate_animation=old_eval;NEWC.evaluate_animation=candidate_eval
 normals=seen["normals"].copy()
 if k in (0,MAX_KNOTS):
  ref=idle if k==0 else r
  assert np.array_equal(ev["body"],ref["body"]) and np.array_equal(named(ev["layers"])["chiton_lower"]["posed"][source_ids[:N]],named(ref["layers"])["chiton_lower"]["posed"][source_ids[:N]])
  print("ENDPOINT_EXACT",json.dumps(dict(k=k,body_exact=True,original_cut_pin_exact=True,pose_solve_once=True)),flush=True)
 assert np.array_equal(old["body"],ev["body"]) and np.array_equal(old["rest"],ev["rest"]) and layers_eq(old["layers"],ev["layers"],True)
 af,bf=named(old["layers"])["chiton_fold"],named(ev["layers"])["chiton_fold"]
 _,a=source_faces(af);_,b=source_faces(bf)
 if fold_indices is None:fold_indices=bf["indices"].copy();fold_sources=bf["sources"].copy()
 chart_same=bool(np.array_equal(fold_indices,bf["indices"]) and np.array_equal(fold_sources,bf["sources"]))
 old_union,new_union=union_sources(old["layers"]),union_sources(ev["layers"])
 report=dict(k=k,u=u,source_union_exact=old_union==new_union,old_union_count=len(old_union),new_union_count=len(new_union),old_union_lost=len(old_union-new_union),candidate_union_new=len(new_union-old_union),fold_old_faces_lost=len(a-b),fold_old_faces_added=len(b-a),fold_source_and_compact_indices_exact=chart_same)
 print("UNION",json.dumps(report,allow_nan=False),flush=True)
 raw,resolved,shell=shell_audit(ev,normals,"candidate_"+str(k))
 # Exact coincident source faces are already a finite violation between
 # physical independent shells. The old raw comparison distinguishes
 # unchanged pre-existing overlap from a topology regression.
 oldraw=old["layers"];xold,yold=named(oldraw)["chiton"],named(oldraw)["chiton_fold"]
 vo,ii,jj=np.intersect1d(xold["sources"],yold["sources"],assume_unique=True,return_indices=True)
 oq,os=source_faces(xold);bq,bs=source_faces(yold)
 print("OLD_SHELL",json.dumps(dict(k=k,shared_source_faces=len(os&bs),exact_source_vertices=int(np.sum(np.all(xold["posed"][ii]==yold["posed"][jj],axis=1))),common_source_vertices=len(vo))),flush=True)
 # Same reference band as parent, all old lower-body gates at each pose.
 low=named(ev["layers"])["chiton_lower"];p,fit=seed_to_pins(low["posed"][source_ids[:N]])
 static=static_check(p,ev,"limited_lower_knot_"+str(k))
 # Also verify the lower against actual source-shell resolver outputs;
 # this does not replace old raw finite upper/lower checks.
 repaired=[]
 for sh in shell:
  rr,sm=FAST.audit(p,F,sh["posed"],sh["indices"].reshape(-1,3),.006)
  repaired.append(dict(name=sh["name"],checked_pairs=sm["checked_pairs"],bad=sum(v["contact"]!="separated" or v["clearance"]!="diagnostic_separated" for v in rr.values())))
 print("RESOLVED_SHELL_TO_LOWER",json.dumps(dict(k=k,layers=repaired),allow_nan=False),flush=True)
 records.append(dict(ev=ev,p=p,report=report,static=static,independent_fold_pass=raw["independent_layer_research_pass"] and resolved["independent_layer_research_pass"],repaired=repaired))
 if k==MAX_KNOTS:diagnostic_visual(old,ev)
# Upper separate-layer research gate remains binding; never turn a same-
# rank omission or exact coplanar overlap into a physical pass. Observe
# lower-band linear chord subset only if respective original lower
# gates are clear at both endpoint samples. This is diagnostic-only.
count=0
for k in range(1,len(records)):
 if time.monotonic()-T0>TIME_BUDGET:
  print("CHORD_STOP",json.dumps(dict(k=k,reason="time budget")),flush=True);break
 a,b=records[k-1],records[k]
 if not all(q["static"]["external_and_material_gate"] and q["report"]["source_union_exact"] and q["report"]["fold_source_and_compact_indices_exact"] and not any(x["bad"] for x in q["repaired"]) for q in (a,b)):
  print("CHORD_STOP",json.dumps(dict(k=k,reason="lower static or topology gate fails")),flush=True);break
 p0,p1=a["p"],b["p"];e0,e1=a["ev"],b["ev"]
 mat=rational_geometry(p0,p1);ex=external_chord(p0,p1,e0,e1)
 allowed=mat["pass_all"] and all(x["pass_all"] for x in ex)
 se=self_check(full_lower(e0,p0),full_lower(e1,p1)) if allowed else None
 print("LOWER_CHORD",json.dumps(dict(k=k,material=mat,external=ex,self_contact=se,linear_surrogate_only=True,global_physical_acceptance=False),allow_nan=False),flush=True)
 if not allowed or not se["pass_all"]:break
 count+=1
print("RESULT",json.dumps(dict(status="HOLD",sampled_knots=len(records),lower_linear_diagnostic_chords=count,global_physical_accepted_chords=0,requested_chords=MAX_KNOTS,strict_previous_fold_coverage_pass=False,independent_layer_research_pass=bool(records and all(x["independent_fold_pass"] for x in records)),wind_arms_executed=0,nonlinear_physical_continuous_certified=False,adopt=False,elapsed_s=time.monotonic()-T0),allow_nan=False),flush=True)
