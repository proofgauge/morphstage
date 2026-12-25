"""Material-ID skinning guide and max-distance/drive map (research).

Fixed same-walk rest, 400/720 lower band, immutable cut pins. Geometry
and necessity only: not a Chaos implementation, solver or material law.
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
from collections import defaultdict,Counter
from lib.lbs import linear_blend_skin,euler_xyz_matrix
EXACT=load_verified_idle_tool("probe_triangle_linear_clearance","f4c1e472ea62aaf558a54f3b6f82bb769ac2397a")
T_MAP=time.monotonic()
assert initial_report["external_and_material_gate"]
assert len(source_ids)==400 and len(F)==720 and len(E)==1120
material_before=walk_rest.tobytes()
SI=lower["skin_index"][source_ids].copy();SW=lower["skin_weight"][source_ids].copy()
assert np.allclose(SW.sum(1),1,atol=1e-7)
assert not scene_data["character"].get("placement"),"guide fixture must have no separate placement transform"

def norm_bracket(q):
 if q<0:raise ValueError("negative squared norm")
 S=10**14;k=math.isqrt((q.numerator*S*S)//q.denominator)
 lo=Q(k,S);hi=lo if lo*lo==q else Q(k+1,S)
 assert lo*lo<=q<=hi*hi
 return lo,hi
def qxyz(x):return tuple(Q(float(a)) for a in x)
def qdist2(a,b):return sum((x-y)**2 for x,y in zip(qxyz(a),qxyz(b)))
# Same stable material row and angular ID, never world height. Actual
# rest shell vertical graph arclength per column. This is our material
# coordinate convention, not a measured textile warp direction or a
# change to the given rest lengths.
nrow=len(walk_rest)//N;assert nrow==10
rowidx=np.arange(len(walk_rest)).reshape(nrow,N)
vertical_edges=np.column_stack([rowidx[:-1].ravel(),rowidx[1:].ravel()])
assert set(map(tuple,vertical_edges))<=set(map(tuple,E))
vert=np.linalg.norm(walk_rest[rowidx[1:]].astype(float)-walk_rest[rowidx[:-1]].astype(float),axis=2)
assert np.all(vert>0)
long=np.vstack([np.zeros((1,N)),np.cumsum(vert,axis=0)])
scoord=(long/long[-1]).astype(np.float64).ravel()
freedom=(scoord*scoord*(3-2*scoord)).astype(np.float32)
drive=(1-freedom).astype(np.float32)
assert np.array_equal(freedom[:N],np.zeros(N,np.float32)) and np.array_equal(freedom[-N:],np.ones(N,np.float32))
assert np.all(np.diff(freedom.reshape(nrow,N),axis=0)>0)
assert np.all((freedom>=0)&(freedom<=1)) and np.allclose(freedom+drive,1,atol=1e-7)
FQ=[Q(float(x)) for x in freedom]
rows=[]
for i in range(nrow):
 sl=slice(i*N,(i+1)*N)
 rows.append(dict(material_row=i,source_index_range=[int(source_ids[i*N]),int(source_ids[(i+1)*N-1])],
   material_longitudinal_arc_mm=[float(long[i].min()*1000),float(long[i].max()*1000)],
   freedom_min_mean_max=[float(freedom[sl].min()),float(freedom[sl].mean()),float(freedom[sl].max())],
   anim_drive_weight_min_max=[float(drive[sl].min()),float(drive[sl].max())]))
jn=A["manifest"]["jointNames"]
active_skin_joints=sorted({jn[int(j)] for i in range(len(SI)) for j,w in zip(SI[i],SW[i]) if w>0})
print("WEIGHT_MAP",json.dumps(dict(rows=rows,active_guide_joint_names=active_skin_joints,no_independent_knee_skinning=("left_knee" not in active_skin_joints and "right_knee" not in active_skin_joints),material_vertices=len(rest),material_faces=len(F),material_edges=len(E),
 stable_material_ids=True,strict_vertical_monotone=True,zero_only_fixed_count=int(np.sum(freedom==0)),one_only_hem_count=int(np.sum(freedom==1)),
 maximum_adjacent_weight_difference=float(np.max(abs(freedom[E[:,0]]-freedom[E[:,1]]))),
 piecewise_linear_barycentric_map=True,anim_drive_normalized_weight_not_stiffness_or_damping=True),allow_nan=False),flush=True)

def guide_for(ev,tag):
 ll=next(x for x in ev["layers"] if x["name"]=="chiton_lower")
 assert np.array_equal(ll["indices"].reshape(-1,3),faces_all)
 assert np.array_equal(ll["skin_index"][source_ids],SI) and np.array_equal(ll["skin_weight"][source_ids],SW)
 # evaluate_character provides final oriented/planted joint positions
 # and un-oriented skin rotations. No separate placement in fixture.
 orient=np.asarray(getattr(ev["pose"],"orient",np.zeros(3)),np.float32)
 R=euler_xyz_matrix(*map(float,np.deg2rad(orient.astype(float))))
 rots=np.einsum("ij,njk->nik",R,ev["rotations"]).astype(np.float32)
 own=linear_blend_skin(ll["positions"][source_ids],A["joint_bind"],SI,SW,ev["joints"],rots)
 authored=ll["posed"][source_ids]
 own_error=float(np.linalg.norm(own.astype(float)-authored.astype(float),axis=1).max())
 # Compare same-own-rest pure LBS to actual evaluated zero-force
 # authored shape only as a transform validation, not as material.
 assert own_error<1e-5,(tag,own_error)
 raw=linear_blend_skin(walk_rest,A["joint_bind"],SI,SW,ev["joints"],rots)
 fixed=authored[:N]
 residual=fixed.astype(float)-raw[:N].astype(float)
 correction=np.vstack([residual,lu.solve(-bound@residual)])
 g=(raw.astype(float)+correction).astype(np.float32);g[:N]=fixed
 assert np.array_equal(g[:N],fixed) and np.isfinite(g).all()
 er=edge(g)/rest_e;ar=areas(g)/rest_a
 material=dict(edge_min=float(er.min()),edge_max=float(er.max()),edge_bad=int(np.sum((er<.92)|(er>1.08))),
  area_min=float(ar.min()),area_max=float(ar.max()),area_bad=int(np.sum((ar<.92)|(ar>1.08))),
  total_area_ratio=float(areas(g).sum()/rest_a.sum()))
 return g,dict(own_rest_transform_check_max_error_m=own_error,
  same_pose_own_rest_diff_from_fixed_material_m=float(np.linalg.norm(ll["positions"][source_ids].astype(float)-walk_rest.astype(float),axis=1).max()),
  pure_guide_pin_residual_max_m=float(np.linalg.norm(residual,axis=1).max()),
  harmonic_extension_max_m=float(np.linalg.norm(correction,axis=1).max()),
  harmonic_residual=float(np.max(abs(lap[N:,:]@correction))),pin_exact=True,material=material)

# Certified lengths (upper picometres) along immutable material graph.
# Any physical path satisfying the max edge-stretch constraint is no
# longer than this sum, regardless of solver or remeshing. Used only
# as extra necessary leash lower condition.
PM=10**12
adj=defaultdict(list)
for i,j0 in E:
 q=qdist2(walk_rest[i],walk_rest[j0]);_,hi=norm_bracket(q)
 w=hi*Q(108,100)*PM;w=-((-w.numerator)//w.denominator)
 adj[int(i)].append((int(j0),w));adj[int(j0)].append((int(i),w))
D=np.empty((N,len(rest)),np.int64)
for k in range(N):
 dist={k:0};heap=[(0,k)]
 while heap:
  val,i=heapq.heappop(heap)
  if val!=dist[i]:continue
  for j0,w in adj[i]:
   a=val+w
   if a<dist.get(j0,math.inf):dist[j0]=a;heapq.heappush(heap,(a,j0))
 assert len(dist)==len(rest)
 for i,d in dist.items():D[k,i]=d
def anchor_reach_need(g):
 # If x_i is reachable by all material paths from each fixed pin,
 # the leash sphere about g_i must at least intersect those balls.
 # For efficiency screen distances with a 10nm arithmetic cushion,
 # then validate every near/positive candidate by exact rationals.
 d=np.linalg.norm(g[:N,None,:].astype(float)-g[None,:,:].astype(float),axis=2)
 upper=D.astype(float)/PM
 pairs=np.argwhere(d-upper>=-1e-8)
 largest=Q(0);count=0;zero=0
 for k,i in pairs:
  lo,hi=norm_bracket(qdist2(g[int(k)],g[int(i)]))
  gap=lo-Q(int(D[k,i]),PM)
  if gap<=0:continue
  count+=1
  if FQ[i]==0:zero+=1
  else:largest=max(largest,gap/FQ[i])
 return dict(positive_exact_material_anchor_necessary_pairs=count,zero_weight_contradictions=zero,
             required_scale_lower_mm=float(largest*1000)),largest

# Exact finite contact witness helper. Coordinates passed to EXACT
# in millimetres. Existing numerical full-surface gate still runs;
# these additional exact witnesses are *lower* bounds on leash radius,
# not a global feasibility or a replacement for collision response.
def xyzmm(a):return tuple(Q(float(x))*1000 for x in a)
def seg_hit(a,b,T):
 if not EXACT.edge_face_hit(a,b,T):return None
 n=EXACT.area_vector(T)
 s=EXACT.dot(EXACT.sub(a,T[0]),n);t=EXACT.dot(EXACT.sub(b,T[0]),n)
 assert s!=t
 u=s/(s-t);return u,EXACT.lerp(a,b,u)
def bary(p,T):
 x=EXACT.sub(T[1],T[0]);y=EXACT.sub(T[2],T[0]);z=EXACT.sub(p,T[0])
 a,b,c=EXACT.dot(x,x),EXACT.dot(x,y),EXACT.dot(y,y)
 den=a*c-b*b
 if den==0:return None
 d,e=EXACT.dot(x,z),EXACT.dot(y,z)
 t=(c*d-b*e)/den;u=(a*e-b*d)/den
 q=(1-t-u,t,u)
 assert all(Q(0)<=v<=Q(1) for v in q)
 return q
def exact_witnesses(g,ev,body_pairs):
 skin=ev["body"][skin_source]
 gv=[xyzmm(p) for p in g]
 sv={int(i):xyzmm(skin[i]) for i in set(int(v) for _,j0 in body_pairs for v in skin_faces[j0])}
 best=Q(0);best_info=None;zero=0;vcount=0;cross_count=0;seen_v=set()
 def take(ids,weights,gap,kind,ci,bi):
  nonlocal best,best_info,zero
  if gap<=0:return
  f0=sum((FQ[int(i)]*w for i,w in zip(ids,weights)),Q(0))
  if f0==0:
   zero+=1;return
  scale=gap/f0 # mm, required global scale
  if scale>best:
   best=scale;best_info=dict(kind=kind,cloth_face=int(ci),body_face=int(bi),weighted_freedom=float(f0),
     displacement_lower_mm=float(gap),material_source_ids=[int(source_ids[i]) for i in ids],
     barycentric=[float(w) for w in weights])
 for ci,bi in body_pairs:
  ids=F[ci];T=tuple(gv[i] for i in ids);B=tuple(sv[int(i)] for i in skin_faces[bi])
  if not EXACT.norm2(EXACT.area_vector(T)) or not EXACT.norm2(EXACT.area_vector(B)):continue
  for i in ids:
   key=(int(i),int(bi))
   if key in seen_v:continue
   seen_v.add(key)
   d2=EXACT.point_triangle2(gv[i],B)
   if d2<Q(8)**2:
    _,hi=norm_bracket(d2);gap=Q(8)-hi
    if gap>0:vcount+=1;take([int(i)],[Q(1)],gap,"vertex_face",ci,bi)
  for a,b in EXACT.EDGES:
   hit=seg_hit(T[a],T[b],B)
   if hit is not None:
    t,p=hit;ws=[Q(0)]*3;ws[a]=1-t;ws[b]=t
    cross_count+=1;take(ids,ws,Q(8),"material_edge_skin_face",ci,bi)
   hit=seg_hit(B[a],B[b],T)
   if hit is not None:
    _,p=hit;ws=bary(p,T)
    if ws is not None:cross_count+=1;take(ids,ws,Q(8),"skin_edge_material_face",ci,bi)
 return dict(exact_vertex_skin_deficit_witnesses=vcount,exact_noncoplanar_intersection_witnesses=cross_count,
   zero_freedom_witnesses=zero,required_global_max_distance_scale_lower_mm=float(best),strongest=best_info,
   not_all_EE_or_coplanar_witnesses=True),best

witness_zero_records=[]
def report_finite(g,ev,tag):
 ll=next(x for x in ev["layers"] if x["name"]=="chiton_lower")
 surf=collide.body_surface(ev["body"],seen["normals"],seen["skin"])
 signed=[collide.penetration_stats(g,surf,.001),collide.penetration_stats(g[E].mean(1),surf,0),collide.penetration_stats(g[F].mean(1),surf,0)]
 obs=[("skin",ev["body"][skin_source],skin_faces,.008)]
 for x in ev["layers"]:
  if x["name"] in ("chiton","chiton_fold","belt","sandals_l","sandals_r"):
   obs.append((x["name"],x["posed"],x["indices"].reshape(-1,3),.006))
 reports=[];bp=None
 for name,v0,f0,gap in obs:
  rows0,sm=FAST.audit(g,F,v0,f0,gap)
  bad=sum(row["contact"]!="separated" or row["clearance"]!="diagnostic_separated" for row in rows0.values())
  reports.append(dict(name=name,pairs=sm["checked_pairs"],bad=bad,strict=sm["contact_counts"].get("strict_interior_cross",0),threshold_band=sm["clearance_counts"].get("threshold_band",0)))
  if name=="skin":bp=list(rows0.keys())
 assert bp is not None
 wit,val=exact_witnesses(g,ev,bp)
 witness_zero_records.append((tag,wit["zero_freedom_witnesses"]))
 print("GUIDE_FINITE",json.dumps(dict(tag=tag,signed_proxy_v_e_f=signed,finite=reports,
    external_gate=not any(x[0] for x in signed) and not any(x["bad"] for x in reports),leash_necessity=wit),allow_nan=False),flush=True)
 return val

# Known valid same-material preparation seed gives a rigorous feasible
# static witness for one state. A necessary lower scale for the
# *proposed* freedom map follows from this measured displacement; it
# is not a prediction of real free cloth motion.
GI,idle_info=guide_for(idle,"idle_preparation")
lower_idle=Q(0);upper_idle=Q(0);which=None
for i,(a,b) in enumerate(zip(P,GI)):
 lo,hi=norm_bracket(qdist2(a,b))
 if FQ[i]==0:assert lo==hi==0;continue
 u=lo/FQ[i];w=hi/FQ[i]
 if u>lower_idle:lower_idle=u;which=i
 upper_idle=max(upper_idle,w)
anchor,reach=anchor_reach_need(GI)
idle_body_need=report_finite(GI,idle,"idle_preparation")
print("IDLE_WITNESS",json.dumps(dict(guide=idle_info,valid_same_material_idle_seed_external_material_pass=initial_report["external_and_material_gate"],
 required_global_scale_for_this_seed_mm=[float(lower_idle*1000),float(upper_idle*1000)],
 limiting_material_source_id=int(source_ids[which]) if which is not None else None,
 seed_guide_max_displacement_m=float(np.linalg.norm(P.astype(float)-GI.astype(float),axis=1).max()),anchor_material_reach=anchor),allow_nan=False),flush=True)
# Ordered 25 authored samples, same fixed rest and ID map; exact
# finite-witness diagnostics at predeclared 0/8/12/19/24.
# This is animated guide motion only, not cloth solving or continuous
# time collision. Zero external/relative wind, no procedural offset.
character._WIND_STATE={};plant._STATE={}
all_guides=[];all_records=[]
witness_max=idle_body_need
reach_max=reach
for k in range(25):
 ev=character.evaluate_character(scene_data,k/24)
 assert np.linalg.norm(ev["wind_force"])==0
 if k==0:
  assert np.array_equal(ev["body"],walk_body)
  assert np.array_equal(next(x for x in ev["layers"] if x["name"]=="chiton_lower")["posed"][source_ids[:N]],walk_pin)
 g,rec=guide_for(ev,"walk_"+str(k))
 reach_record,rr0=anchor_reach_need(g);reach_max=max(reach_max,rr0)
 rec.update(frame=k,seconds=k/24,anchor_material_reach=reach_record)
 # Record old pose-dependent rest mismatch/guided geometry, not
 # substitute the old per-frame garment for the fixed material.
 all_guides.append(g);all_records.append(rec)
 if k in (0,8,12,19,24):
  required=report_finite(g,ev,"walk_"+str(k));witness_max=max(witness_max,required)
print("GUIDE_SERIES",json.dumps(dict(frames=all_records,sample_rate_hz=24,actual_ordered_walk=True,
 finite_checked_frames=[0,8,12,19,24],no_unsampled_or_continuous_time_pass_claim=True),allow_nan=False),flush=True)
# Upper scale to contain the known valid idle witness, combined with
# all observed *lower* bounds (rounded upward in micrometres only).
# It remains a diagnostic trial envelope, NOT sufficient or a
# fabric calibrated MaxDistance.
q0=max(upper_idle,reach_max,witness_max/1000)
scale_m=Q(-((-(q0*10**6).numerator)//(q0*10**6).denominator),10**6)
# ceil exact micrometre: zero gives pins still zero.
assert scale_m>=q0
radii=np.array([float(scale_m*x) for x in FQ])
assert np.all(radii[:N]==0)
# The one known valid seed is inside the proposed necessary-scale
# spheres, using exact distance squared including fixed-pins identity.
idle_out=0
for i,(a,b) in enumerate(zip(P,GI)):
 if qdist2(a,b)>(scale_m*FQ[i])**2:idle_out+=1
assert idle_out==0
# Leash DOES NOT enforce material edge lengths. Independent sphere
# choices permit these min/max possible edge distances; count which
# edges cannot have a merely radius-only guarantee, not actual
# solver-produced strain.
range_records=[]
for k,g in enumerate(all_guides):
 d=edge(g);r0=radii[E[:,0]]+radii[E[:,1]]
 hi=d+r0;lo=np.maximum(0.,d-r0)
 range_records.append(dict(frame=k,radius_only_may_exceed_1_08_edges=int(np.sum(hi>rest_e*1.08)),
 radius_only_may_go_below_point92_edges=int(np.sum(lo<rest_e*.92)),
 max_independent_possible_edge_ratio=float(np.max(hi/rest_e))))
G=np.asarray(all_guides,dtype=np.float64)
speed=np.linalg.norm(np.diff(G,axis=0),axis=2)*24
motion_rows=[]
for i in range(nrow):
 sl=slice(i*N,(i+1)*N);z=speed[:,sl]
 motion_rows.append(dict(material_row=i,guide_speed_p95_m_s=float(np.quantile(z,.95)),guide_speed_max_m_s=float(z.max()),
 max_distance_radius_min_max_mm=[float(radii[sl].min()*1000),float(radii[sl].max()*1000)]))
mapping=dict(source_material_ids=source_ids.tolist(),row_stride=N,material_row_offset=first//N,
 longitudinal_fraction=scoord.tolist(),max_distance_weight=freedom.tolist(),anim_drive_weight=drive.tolist(),trial_radius_m=radii.tolist(),stable_source_index_order=True)
print("GUIDE_ENVELOPE",json.dumps(dict(valid_seed_requires_scale_upper_mm=float(upper_idle*1000),
 exact_observed_skin_witness_scale_lower_mm=float(witness_max),
 exact_anchor_material_reach_scale_lower_mm=float(reach_max*1000),diagnostic_scale_mm=float(scale_m*1000),
 known_idle_valid_seed_outside_count=idle_out,spherical_bounds_not_material_constraints=range_records,
 guide_motion_and_radius_rows=motion_rows,mapping=mapping,
 radius_scale_not_measured_physical_coefficient=True,drive_spring_damping_not_assigned=True,
 zero_freedom_exact_contact_witnesses=witness_zero_records,no_physics_solver_run=True,continuous_time_contact_unproven=True),allow_nan=False),flush=True)
assert walk_rest.tobytes()==material_before
print("MAP_RESULT",json.dumps(dict(status="MATERIAL_GUIDE_AND_NECESSARY_ENVELOPE_ONLY; PHYSICS_HOLD",zero_weight_contact_contradictions=any(n>0 for t,n in witness_zero_records),
 material_rest_byteexact=True,material_ids_fixed=True,always_exact_40_kinematic_pin_targets=True,
 existing_valid_idle_seed_inside_envelope=True,actual_walk_contact_not_solved=True,
 max_distance_and_anim_drive_distinct=True,images=0,dynamics=0,wind=0,elapsed_s=time.monotonic()-T_MAP),allow_nan=False),flush=True)
