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

from fractions import Fraction as Q
from math import isqrt
from scipy.optimize import minimize
EXACT=load_verified_idle_tool("probe_triangle_linear_clearance","f4c1e472ea62aaf558a54f3b6f82bb769ac2397a")
T0_LOCAL=time.monotonic()
lay=next(x for x in idle["layers"] if x["name"]=="chiton")
normals=seen["normals"].copy();body=idle["body"]
otherlower=[x["name"] for x in idle["layers"] if collide.garment_rank(x["name"]) is not None and collide.garment_rank(x["name"])<collide.garment_rank("chiton") and collide.stays_under_outer(x["name"])]
assert not otherlower
res=collide.resolve_garment_collisions(body,normals,A["masks"]["skin"],[lay],idle["joints"],A["manifest"]["jointNames"])[0]
old=res["posed"];material=lay["positions"];f=lay["indices"].reshape(-1,3);v=body[skin_source]
rows,ss=FAST.audit(old,f,v,skin_faces,.008)
bad={k:z for k,z in rows.items() if z["contact"]!="separated" or z["clearance"]!="diagnostic_separated"}
assert len(bad)==2457
key=min(bad,key=lambda k:bad[k]["distance_m"]);i,j=key
assert abs(bad[key]["distance_m"]-.0024903482670458974)<1e-10
# Derive true separating direction from the actual finite closest
# edge-edge feature, not from a body vertex's averaged normal.
def asq(raw,scale=1):
 return tuple(tuple(Q.from_float(float(x))*scale for x in a) for a in raw)
ca=asq(old[f[i]],1000);cb=asq(v[skin_faces[j]],1000)
distance2,feat,vf2,ee2=EXACT.distance2(ca,cb)
assert feat=="edge_edge" and distance2==ee2 and vf2>ee2 and distance2>0
sub,dot=EXACT.sub,EXACT.dot
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def times(a,k):return tuple(x*k for x in a)
def n2(a):return dot(a,a)
nearest=None
for a0,a1 in FBASE.EDGES:
 for b0,b1 in FBASE.EDGES:
  u=sub(ca[a1],ca[a0]);w=sub(ca[a0],cb[b0]);y=sub(cb[b1],cb[b0]);uu,yy,uy=n2(u),n2(y),dot(u,y);uw,yw=dot(u,w),dot(y,w)
  det=uu*yy-uy*uy
  if not det:continue
  s=(uy*yw-yy*uw)/det;t=(uu*yw-uy*uw)/det
  if not (0<s<1 and 0<t<1):continue
  x=add(ca[a0],times(u,s));z=add(cb[b0],times(y,t));h=sub(x,z)
  if n2(h)==distance2:
   nearest=(h,s,t);break
 if nearest is not None:break
assert nearest is not None,"no exact strict interior EE witness"
direction,s,t=nearest
body_support=max(dot(direction,bp) for bp in cb)
cloth_support=min(dot(direction,cp) for cp in ca)
assert cloth_support-body_support==distance2,"support plane mismatch"
dist_mm=math.sqrt(float(distance2))
# Candidate is one actual left-upper-arm contact face and its material
# one-ring. This is a finite local geometric feasibility problem, not
# new topology or measured material law. All unselected points fixed.
core=set(map(int,f[i].tolist()))
free=sorted({int(x) for tri in f if core.intersection(tri.tolist()) for x in tri})
free_set=set(free);fmask=np.any(np.isin(f,free),axis=1)
F0=f[fmask];E0=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
emask=np.any(np.isin(E0,free),axis=1)
Ea=E0[emask];boundary=sorted(set(Ea.ravel().tolist())-free_set)
nodes=set(free)|set(boundary)
# Strict exact original material/actual stored coordinates. Distance
# upper edges rounded up in a picometre integer grid; any proven
# required reach deficit stays valid with outward rounding.
S=10**12
restQ=asq(material);oldQ=asq(old)
def sqrt_bounds(q,scale=S):
 z=q*scale*scale;k=isqrt(z.numerator//z.denominator)
 exact=(k*k*z.denominator==z.numerator)
 return Q(k,scale),Q(k+(0 if exact else 1),scale)
def sqdist(arr,a,b):
 return n2(sub(arr[a],arr[b]))
def length_upper(a,b):
 _,u=sqrt_bounds(sqdist(restQ,a,b)*Q(27,25)**2)
 return int(u*S)
graph={x:[] for x in nodes}
for a,b in E0.tolist():
 if a in nodes and b in nodes:
  w=length_upper(a,b);graph[a].append((b,w));graph[b].append((a,w))
def paths(anchor):
 d={anchor:0};pr={};heap=[(0,anchor)]
 while heap:
  dv,x=heapq.heappop(heap)
  if dv!=d[x]:continue
  for y,w in graph[x]:
   z=dv+w
   if z<d.get(y,10**100):
    d[y]=z;pr[y]=x;heapq.heappush(heap,(z,y))
 return d,pr
allD={k:paths(k) for k in boundary}
def trace(pr,a,b):
 out=[b]
 while out[-1]!=a:
  out.append(pr[out[-1]])
  assert len(out)<=len(nodes)
 return out[::-1]
pair_def=[]
for ii,a in enumerate(boundary):
 d,pr=allD[a]
 for b in boundary[ii+1:]:
  if b not in d:continue
  length=Q(d[b],S);want=sqdist(oldQ,a,b)
  if want>length*length:
   # Exact inequality; float only in displayed residual.
   pair_def.append(dict(a_local=boundary.index(a),b_local=boundary.index(b),required_m=math.sqrt(float(want)),path_bound_m=float(length),deficit_m=math.sqrt(float(want))-float(length),path_edges=len(trace(pr,a,b))-1))
# Closest plane uses q (mm) and its exact rational norm enclosure.
# Necessary bound to the same chosen separator; failure does not prove
# all possible global separating directions impossible.
lo,hi=sqrt_bounds(distance2)
assert lo>0
support_def=[];support_tests=0
for a in boundary:
 d,pr=allD[a];coord=times(oldQ[a],1000)
 for b in sorted(core):
  if b not in d:continue
  support_tests+=1
  length=Q(d[b]*1000,S);factor=Q(8)-length
  deficit_lower=body_support-dot(direction,coord)+factor*(lo if factor>=0 else hi)
  if deficit_lower>0:
   support_def.append(dict(anchor_local=boundary.index(a),cloth_corner_local=sorted(core).index(b),reachable_path_m=float(length/1000),separating_projection_deficit_lower_mm=float(deficit_lower/hi),path_edges=len(trace(pr,a,b))-1))
# Unaffected original material failures cannot be fixed by this one-ring.
# Exact squared comparisons, no tolerance weakening and no reset of rest.
def edge_good(q,a,b,ps):
 t=sqdist(q,a,b);r=sqdist(ps,a,b)
 return Q(23,25)**2*r<=t<=Q(27,25)**2*r
def double_area_sq(q,ids):
 a,b,c=[q[int(i)] for i in ids];return n2(EXACT.cross(sub(b,a),sub(c,a)))
fixed_e=int(sum(not edge_good(oldQ,int(a),int(b),restQ) for a,b in E0[~emask]))
fixed_f=int(sum(not (Q(23,25)**2*double_area_sq(restQ,ids)<=double_area_sq(oldQ,ids)<=Q(27,25)**2*double_area_sq(restQ,ids)) for ids in f[~fmask]))
# Exact conservative total-area range if all free patch faces could
# meet their unchanged per-face bound. Fixed-face area is immutable.
def area_interval(q,faces):
 l=Q(0);h=Q(0)
 for ids in faces:
  a,b=sqrt_bounds(double_area_sq(q,ids))
  l+=a/2;h+=b/2
 return l,h
fixedlo,fixedhi=area_interval(oldQ,f[~fmask]);affectedlo,affectedhi=area_interval(restQ,F0);restlo,resthi=area_interval(restQ,f)
possiblelo=fixedlo+Q(23,25)*affectedlo;possiblehi=fixedhi+Q(27,25)*affectedhi
total_impossible=possiblehi<Q(999,1000)*restlo or possiblelo>Q(1001,1000)*resthi
graph_req=dict(free_vertices=len(free),fixed_neighbor_vertices=len(boundary),affected_edges=len(Ea),affected_faces=len(F0),
   target_exact_EE_distance_mm=dist_mm,segment_parameters=[float(s),float(t)],required_additional_sep_mm=8-dist_mm,
   anchor_pair_tests=sum(1 for aa in boundary for bb in boundary if aa<bb and bb in allD[aa][0]),
   anchor_pair_impossibilities=len(pair_def),worst_anchor_pair=max(pair_def,key=lambda z:z["deficit_m"]) if pair_def else None,
   support_reach_tests=support_tests,support_reach_impossibilities=len(support_def),worst_support=max(support_def,key=lambda z:z["separating_projection_deficit_lower_mm"]) if support_def else None,
   unaffected_exact_bad_edges=fixed_e,unaffected_exact_bad_face_areas=fixed_f,
   possible_total_area_ratio_range_outward=[float(possiblelo/resthi),float(possiblehi/restlo)],global_total_area_conflict=bool(total_impossible),
   exact_material_reference_existing_pose_corrected_source=True)
print("NECESSARY",json.dumps(graph_req,allow_nan=False),flush=True)
if pair_def or support_def or total_impossible or fixed_e or fixed_f:
 # If frozen original material is already inadmissible globally, this
 # candidate cannot satisfy the user's combined full-shell gates,
 # regardless of how a local optimizer pushes a contact. In particular
 # don't run an optimizer only to show a local decrease in pair count.
 reason="local_fixed_boundary_reach_conflict" if pair_def else "chosen_separator_reach_conflict" if support_def else "frozen_material_global_conflict"
 print("CANDIDATE_RESULT",json.dumps(dict(status="HOLD",reason=reason,nonlinear_solver_executed=False,wind_arms=0,geometry_modified=False,lower_band_untouched=True,physical_gate_relaxed=False,elapsed_s=time.monotonic()-T0_LOCAL),allow_nan=False),flush=True)
else:
 # This branch is predeclared but can run only if all exact necessary
 # global immutability and local material tests permit it. One bounded
 # SLSQP candidate with original nonlinear edge and face-area limits,
 # no new weight, collision tuning, material force or spring.
 e0=np.linalg.norm(material[Ea[:,1]].astype(float)-material[Ea[:,0]].astype(float),axis=1)**2
 area0=np.linalg.norm(np.cross(material[F0[:,1]].astype(float)-material[F0[:,0]],material[F0[:,2]].astype(float)-material[F0[:,0]]),axis=1)**2
 norm=np.asarray(direction,float)/dist_mm;threshold=float(body_support)/dist_mm*.001+.008+2*FBASE.DISTANCE_BAND
 X=old.astype(float).copy()
 freeidx=np.asarray(free)
 def geom(z):
  a=X.copy();a[freeidx]=z.reshape(-1,3);return a
 def cons(z):
  a=geom(z);d=a[Ea[:,1]]-a[Ea[:,0]];e=np.sum(d*d,axis=1)/e0
  q=np.cross(a[F0[:,1]]-a[F0[:,0]],a[F0[:,2]]-a[F0[:,0]]);varea=np.sum(q*q,axis=1)/area0
  return np.concatenate([e-.92**2,1.08**2-e,varea-.92**2,1.08**2-varea,(a[f[i]]@norm-threshold)/.008])
 start=X[freeidx].ravel();sol=minimize(lambda z:float(np.sum((z-start)**2)),start,method="SLSQP",constraints=[{"type":"ineq","fun":cons}],options=dict(maxiter=80,ftol=1e-12,disp=False))
 if not sol.success:
  print("CANDIDATE_RESULT",json.dumps(dict(status="HOLD",reason="bounded_nonlinear_not_solved",message=str(sol.message),nonlinear_solver_executed=True,wind_arms=0,geometry_modified=False,elapsed_s=time.monotonic()-T0_LOCAL)),flush=True)
 else:
  prop=geom(sol.x).astype(np.float32)
  # No acceptance from SLSQP. A separate full geometric audit and
  # lower-band gate would be necessary; this research candidate never
  # adopts a proposal solely from local constraints.
  rr,sm=FAST.audit(prop,f,v,skin_faces,.008)
  nbad=sum(z["contact"]!="separated" or z["clearance"]!="diagnostic_separated" for z in rr.values())
  print("CANDIDATE_RESULT",json.dumps(dict(status="HOLD_for_full_independent_gates",nonlinear_solver_executed=True,geometry_modified=False,wind_arms=0,full_body_bad_pairs=nbad,lower_band_untouched=True,elapsed_s=time.monotonic()-T0_LOCAL),allow_nan=False),flush=True)
