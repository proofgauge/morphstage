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

def hull_perimeter(pts):
    pts = sorted(set(map(tuple, np.asarray(pts, dtype=float))))
    if len(pts) < 3:
        raise ValueError("incomplete section")
    def half(seq):
        out = []
        for p in seq:
            while len(out) >= 2:
                a,b=out[-2:]
                if (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])>0:
                    break
                out.pop()
            out.append(p)
        return out
    hull=np.array(half(pts)[:-1]+half(pts[::-1])[:-1])
    return float(np.linalg.norm(hull-np.roll(hull,1,axis=0),axis=1).sum())

def transverse(points,faces,normal,origin,ex,ey):
    # Exact linear interpolation on sampled triangle cuts; hull conservative for that cut.
    tris=points[faces]; d=((tris-origin)*normal).sum(axis=2)
    hit=(d.min(1)<0) & (d.max(1)>0)
    p,d=tris[hit],d[hit]; cross=[]
    for i,j in ((0,1),(1,2),(2,0)):
        ok=(d[:,i]>=0)!=(d[:,j]>=0)
        t=d[ok,i]/(d[ok,i]-d[ok,j])
        cross.append(p[ok,i]+t[:,None]*(p[ok,j]-p[ok,i]))
    q=np.concatenate(cross)
    return hull_perimeter(np.column_stack((q@ex,q@ey)))


T_MEASURE=time.monotonic()
joint_names=A["manifest"]["jointNames"]
dom=np.array(joint_names)[A["skin_index"][np.arange(len(r["body"])),np.argmax(A["skin_weight"],axis=1)]]
f=skin_idx
def measure(v,joints,label):
 v=np.asarray(v,float);j=dict(zip(joint_names,np.asarray(joints,float)))
 headv=v[skin_source[np.isin(dom[skin_source],["head","left_eye","right_eye"])]]
 headper=hull_perimeter(headv[:,[0,2]])
 arms=[];armcut={}
 for side in ["left","right"]:
  arm,elbow=j[side+"_arm"],j[side+"_elbow"];ax=elbow-arm;length=np.linalg.norm(ax);ax/=length
  ex=np.cross(ax,[0,0,1]);ex/=np.linalg.norm(ex);ey=np.cross(ax,ex)
  keep=np.isin(dom,[side+"_arm",side+"_elbow"]);af=f[np.all(keep[f],axis=1)]
  per=[transverse(v,af,ax,arm+(elbow-arm)*t,ex,ey) for t in np.linspace(.3,.85,8)]
  arms.append(max(per));armcut[side]=dict(upper_arm_bone_m=float(length),max_sampled_girth_m=float(max(per)),cut_count=len(per))
 trunk=np.isin(dom,["hips","spine_1","spine_2","spine_3","neck","left_leg","right_leg","left_shoulder","right_shoulder"])
 tf=f[np.all(trunk[f],axis=1)]
 p=[transverse(v,tf,np.array([0,1,0]),np.array([0,y,0]),np.array([1,0,0]),np.array([0,0,1])) for y in np.linspace(j["hips"][1]-.08,j["spine_3"][1]+.065,27)]
 shoulder=np.linalg.norm(j["left_arm"]-j["right_arm"])
 width=shoulder+sum(np.linalg.norm(j[s+"_elbow"]-j[s+"_arm"]) for s in ("left","right"))
 return dict(label=label,panel_width_m=float(width),shoulder_joint_span_m=float(shoulder),upper_arm_girth_m=arms,upper_arm_cuts=armcut,head_projected_hull_perimeter_m=float(headper),head_projected_extent_m=np.ptp(headv[:,[0,2]],axis=0).tolist(),sampled_trunk_max_perimeter_m=float(max(p)),neck_height_m=float(j["neck"][1]),hip_height_m=float(j["hips"][1]),shoulder_height_range_m=sorted(float(j[s+"_arm"][1]) for s in ("left","right")))
d0=measure(A["positions"],A["joint_bind"],"original_neutral")
d=measure(idle["body"],idle["joints"],"actual_idle_morph_pose")
full=idle_lower["posed"].copy();full[source_ids]=P
j=dict(zip(joint_names,idle["joints"].astype(float)))
# Exact lower top and retained source upper region in this candidate;
# separate upper-vs-lower garment initial study, no seam assertion.
neck=j["neck"];width=d["panel_width_m"]
N=d["head_projected_hull_perimeter_m"]+2*math.pi*.008+.04
b=.025;arm=width-.5*N-2*b
# Proposed geometric top target level natural around neck height;
# lower split plane above the complete retained lower envelope.
bottom=float(full[:,1].max())+.00602
print("DIMENSIONS",json.dumps(dict(neutral=d0,idle=d,prepared_lower_max_y_m=float(full[:,1].max()),prepared_lower_band_max_y_m=float(P[:,1].max()),split_bottom_y_m=bottom,upper_height_budget_m=float(neck[1]-bottom+.085),old_full_panel_height_formula_m=float(neck[1]-float(P[:,1].min())+.085),neck_material_opening_m=N,arm_material_opening_m=arm,shoulder_join_length_m=b,neck_perimeter_margin_m=N-d["head_projected_hull_perimeter_m"],arm_perimeter_margin_m=arm-max(d["upper_arm_girth_m"]),waist_trunk_margin_m=float(2*width-d["sampled_trunk_max_perimeter_m"])),allow_nan=False),flush=True)

# One geometrically determined two-panel dressing seed. This is the
# upper cut of a historical-construction-inspired material pattern,
# NOT a two-piece historical claim. The prior separate lower cloth
# stays unchanged and is included as an actual obstacle.
from collections import Counter,defaultdict
from fractions import Fraction as Q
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


T_DRESS=time.monotonic()
gap=.008+2*FBASE.DISTANCE_BAND
def section_points(points,faces,normal,origin):
 tri=points[faces];dist=((tri-origin)*normal).sum(axis=2)
 hit=(dist.min(1)<0)&(dist.max(1)>0)
 tri,dist=tri[hit],dist[hit]
 out=[]
 for i,k in ((0,1),(1,2),(2,0)):
  z=(dist[:,i]>=0)!=(dist[:,k]>=0)
  val=dist[z,i]/(dist[z,i]-dist[z,k])
  out.append(tri[z,i]+val[:,None]*(tri[z,k]-tri[z,i]))
 p=np.concatenate(out)
 if len(p)<3:raise ValueError("incomplete body cut")
 return p
# Symmetric circumscribed polygon. Every supporting halfplane is
# max(|body projection onto n|)+clearance, so it contains the convex
# hull of all sampled points plus a disk of that geometric radius.
# 16 directions, a single declared polygonal discretization.
DIR=np.column_stack([np.cos(np.arange(16)*math.tau/16),np.sin(np.arange(16)*math.tau/16)])
DIR[8:]=-DIR[:8]
def poly_from_samples(q):
 q=np.asarray(q,float);h=np.max(abs(q@DIR.T),axis=0)+gap
 first=[np.linalg.solve(np.stack([DIR[k],DIR[k+1]]),[h[k],h[k+1]]) for k in range(7)]
 first.append(np.linalg.solve(np.stack([DIR[7],DIR[8]]),[h[7],h[8]]))
 poly=np.vstack([first,-np.asarray(first)])
 assert np.max(poly@DIR.T-h)<1e-10
 assert np.max(abs(q@DIR.T)+gap-h)<1e-12
 return poly
def path_length(p):
 return float(np.linalg.norm(np.diff(p,axis=0),axis=1).sum())
def curve_len(p):
 return path_length(np.vstack([p,p[0]]))
def halves(loop,start):
 # Symmetric opposite vertices; equal exact material path lengths.
 idx0=[(start+k)%16 for k in range(9)];idx1=[(start-k)%16 for k in range(9)]
 a=loop[idx0];b=loop[idx1]
 assert abs(path_length(a)-path_length(b))<1e-10
 return (a,b) if float(a[1:-1,2].mean())>float(b[1:-1,2].mean()) else (b,a)
v=idle["body"].astype(float)
# Same actual morph, posed body and matched posed joints.
head=v[skin_source[np.isin(dom[skin_source],["head","left_eye","right_eye"])]]
neck_center=j["neck"].copy()
neck2=poly_from_samples(head[:,[0,2]]-neck_center[[0,2]])
neckloop=neck_center[None,:]+np.column_stack([neck2[:,0],np.zeros(16),neck2[:,1]])
nstart=int(np.argmin(neckloop[:,0]));nfront,nback=halves(neckloop,nstart)
nleft=nfront[0];nright=nfront[-1]
arm_open={}
for side in ("left","right"):
 a,e=j[side+"_arm"],j[side+"_elbow"];ax=e-a;ax/=np.linalg.norm(ax)
 ex=np.cross(ax,[0,0,1]);ex/=np.linalg.norm(ex);ey=np.cross(ax,ex)
 keep=np.isin(dom,[side+"_arm",side+"_elbow"]);af=f[np.all(keep[f],axis=1)]
 c=a+(e-a)*.3
 projections=[]
 for t0 in np.linspace(.3,.85,8):
  o=a+(e-a)*t0;p0=section_points(v,af,ax,o)-o
  projections.append(np.column_stack([p0@ex,p0@ey]))
 q=np.concatenate(projections)
 poly=poly_from_samples(q)
 loop=c[None,:]+poly[:,0,None]*ex+poly[:,1,None]*ey
 # Arm medial end towards neck centre; opposite is the top side seam.
 inner=int(np.argmax((loop-c)@(neck_center-c)))
 outer=(inner+8)%16
 front,back=halves(loop,outer)
 assert np.array_equal(front[-1],loop[inner]) and np.array_equal(front[0],loop[outer])
 arm_open[side]=dict(loop=loop,front=front,back=back,centre=c,medial=loop[inner],outer=loop[outer],cut_polygon_perimeter=curve_len(loop),cut_sample_count=len(projections))
# Order arm loops by actual world x, so this is valid for the GNM axis
# convention without guessing the semantic left-side sign.
ordered=sorted(arm_open,key=lambda side:arm_open[side]["centre"][0])
L,R=[arm_open[s] for s in ordered]
def seam(a,b,side):
 # A shared cloth-to-cloth shoulder join polyline over the local actual
 # shoulder/upper-arm surface height. No attachment to bones.
 shoulder=v[skin_source[np.isin(dom[skin_source],[side+"_shoulder",side+"_arm"])]]
 assert len(shoulder)>0
 mid=(a+b)*.5
 mid[1]=max(float(shoulder[:,1].max())+gap,float(a[1]),float(b[1]))
 return np.vstack([a,mid,b])
sl=seam(L["medial"],nleft,ordered[0]);sr=seam(nright,R["medial"],ordered[1])
sf=[L["front"],sl,nfront,sr,R["front"][::-1]]
sb=[L["back"],sl,nback,sr,R["back"][::-1]]
lens=[path_length(x) for x in sf];lensb=[path_length(x) for x in sb]
assert np.max(abs(np.array(lens)-lensb))<1e-10
W=sum(lens);breaks=np.cumsum([0.]+lens);seams=[(breaks[1],breaks[2]),(breaks[3],breaks[4])]
def join(parts):
 for a,b in zip(parts,parts[1:]):
  assert np.array_equal(a[-1],b[0])
 return np.concatenate([parts[0]]+[x[1:] for x in parts[1:]])
topf=join(sf);topb=join(sb)
# A distinct measured lower cut at top of the independently retained
# lower garment plus the unchanged 6mm layer numerical band. No claim
# that the resulting upper and old lower are one sewn dress.
tfilter=np.isin(dom,["hips","spine_1","spine_2","spine_3","neck","left_leg","right_leg","left_shoulder","right_shoulder"])
section=section_points(v,f[np.all(tfilter[f],axis=1)],np.array([0.,1.,0.]),np.array([0.,bottom,0.]))
basecenter=np.array([j["hips"][0],bottom,j["hips"][2]])
base2=poly_from_samples(section[:,[0,2]]-basecenter[[0,2]])
minper=curve_len(base2);scale_bottom=(2*W)/minper
print("OPENINGS",json.dumps(dict(top_material_panel_width_m=W,old_bone_width_m=width,neck_loop_m=curve_len(neckloop),prior_neck_loop_m=N,actual_arm_loops_m=[L["cut_polygon_perimeter"],R["cut_polygon_perimeter"]],prior_arm_loop_m=arm,actual_shoulder_seams_m=[lens[1],lens[3]],prior_shoulder_seam_m=b,upper_cut_bottom_y_m=bottom,minimum_bottom_envelope_m=minper,bottom_loop_material_m=2*W,bottom_envelope_scale=scale_bottom,geometric_clearance_m=gap,means="reference envelope only; no full dressing path or material property"),allow_nan=False),flush=True)
if scale_bottom<1:
 print("DRESS_RESULT",json.dumps(dict(status="HOLD_bottom_material_length_too_short",images=0,dynamic=0)),flush=True)
else:
 base2*=scale_bottom
 bottomloop=basecenter[None,:]+np.column_stack([base2[:,0],np.zeros(16),base2[:,1]])
 bstart=int(np.argmin(bottomloop[:,0]));botf,botb=halves(bottomloop,bstart)
 assert abs(path_length(botf)-W)<1e-10 and abs(path_length(botb)-W)<1e-10
 def cum(p):return np.concatenate([[0.],np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))])
 # Include ALL corners of top and bottom paths in a shared material x
 # grid, so edge lengths along these boundaries are exact arclengths.
 rawx=sorted(list(np.linspace(0,W,math.ceil(W/.035)+1))+list(breaks)+list(cum(topf))+list(cum(topb))+list(cum(botf))+list(cum(botb)))
 xx=[]
 for y in rawx:
  if not xx or y-xx[-1]>1e-9:xx.append(float(y))
 xx=np.array(xx);xx[0]=0.;xx[-1]=W
 def sample(path):
  ss=cum(path);return np.column_stack([np.interp(xx,ss,path[:,k]) for k in range(3)])
 Tf,Tb,Bf,Bb=map(sample,[topf,topb,botf,botb])
 dmax=max(float(np.linalg.norm(T-B,axis=1).max()) for T,B in ((Tf,Bf),(Tb,Bb)))
 H=max(float(d["neck_height_m"]-bottom+.085),dmax)
 # Explicit one crease construction: for each material column use a
 # two-segment path of length H through an outward midpoint. No spring
 # forces, no skin weights and no position projection. Each column's
 # vertical material arc is preserved, horizontal and diagonals are
 # still independently checked. Fixed single geometric seed.
 ny=max(2,2*math.ceil(H/.07));yy=np.linspace(0,H,ny+1);fr=yy/H
 nr=len(xx);uf=[];uvs=[];ps=[];faces=[];grids=[]
 for k,(T,B) in enumerate(((Tf,Bf),(Tb,Bb))):
  vec=T-B;length=np.linalg.norm(vec,axis=1)
  if length.min()<1e-9:raise ValueError("collapsed top/bottom column")
  tangent=vec/length[:,None];s=xx/W
  direction=np.column_stack([-np.cos(math.pi*s),np.zeros(nr),(1 if k==0 else -1)*np.sin(math.pi*s)])
  direction[0]=(-1,0,0);direction[-1]=(1,0,0)
  direction-=np.sum(direction*tangent,axis=1)[:,None]*tangent
  dd=np.linalg.norm(direction,axis=1)
  if dd.min()<1e-9:raise ValueError("undefined crease normal")
  direction/=dd[:,None]
  rise=np.sqrt(np.maximum(0,(H/2)**2-(length/2)**2))
  M=(T+B)*.5+direction*rise[:,None]
  P3=np.stack([(1-2*q)*B+2*q*M if q<=.5 else (2-2*q)*M+(2*q-1)*T for q in fr],axis=0)
  off=len(ps);g=np.arange(off,off+(ny+1)*nr).reshape(ny+1,nr);grids.append(g)
  ps.extend(P3.reshape(-1,3).tolist());xy,yy0=np.meshgrid(xx,yy);uvs.extend(np.column_stack([xy.ravel(),yy0.ravel()]).tolist())
  for ii in range(ny):
   for jj in range(nr-1):
    a0,b0,c0,e0=g[ii,jj],g[ii,jj+1],g[ii+1,jj+1],g[ii+1,jj]
    two=[(a0,b0,e0),(b0,c0,e0)] if (ii+jj)%2 else [(a0,b0,c0),(a0,c0,e0)]
    faces.extend([z[::-1] if k else z for z in two])
 # Exact material-coordinate sewing correspondence on identical
 # side/arclength joins; no hidden fixed shoulder world pins.
 uv=np.asarray(uvs,float);pos=np.asarray(ps,float);Fmat=np.asarray(faces,int)
 uf=list(range(len(pos)))
 def root(i):
  while uf[i]!=i:uf[i]=uf[uf[i]];i=uf[i]
  return i
 pairs=list(zip(grids[0][:,0],grids[1][:,0]))+list(zip(grids[0][:,-1],grids[1][:,-1]))
 side_pair_count=len(pairs)
 for lo,hi in seams:
  ix=np.where((xx>=lo-1e-9)&(xx<=hi+1e-9))[0]
  assert len(ix)>=2
  pairs+=list(zip(grids[0][-1,ix],grids[1][-1,ix]))
 gaps=[float(np.linalg.norm(pos[a0]-pos[b0])) for a0,b0 in pairs]
 seam_gap=max(gaps);assert seam_gap<1e-8,("noncoincident seam",seam_gap)
 for a0,b0 in pairs:uf[root(int(b0))]=root(int(a0))
 phys=np.array([root(k) for k in range(len(uf))])
 used,inv=np.unique(phys,return_inverse=True)
 Q3=pos[used].astype(np.float32);Fp=inv[Fmat]
 assert not np.any((Fp[:,0]==Fp[:,1])|(Fp[:,1]==Fp[:,2])|(Fp[:,0]==Fp[:,2]))
 incidence=Counter();orientation=Counter();boundary=defaultdict(set);adj0=defaultdict(set);keylen=defaultdict(list)
 for (a0,b0,c0),(ma,mb,mc) in zip(Fp,Fmat):
  for ia,ib,ja,jb in [(a0,b0,ma,mb),(b0,c0,mb,mc),(c0,a0,mc,ma)]:
   key=tuple(sorted((int(ia),int(ib))));incidence[key]+=1;orientation[key]+=1 if ia<ib else -1
   adj0[int(ia)].add(int(ib));adj0[int(ib)].add(int(ia))
   keylen[key].append(float(np.linalg.norm(uv[ja]-uv[jb])))
 assert set(incidence.values())=={1,2} and all(orientation[e]==0 for e,n in incidence.items() if n==2)
 for (a0,b0),q in incidence.items():
  if q==1:boundary[a0].add(b0);boundary[b0].add(a0)
 def groups(g):
  rem=set(g);out=[]
  while rem:
   a=rem.pop();todo=[a];grp=[a]
   while todo:
    for b0 in g[todo.pop()]:
     if b0 in rem:rem.remove(b0);todo.append(b0);grp.append(b0)
   out.append(grp)
  return out
 assert len(groups(adj0))==1 and all(len(x)==2 for x in boundary.values())
 loops=groups(boundary);chi=len(Q3)-len(incidence)+len(Fp)
 assert len(loops)==4 and chi==-2
 shared_material_edge_max=max(max(a)-min(a) for a in keylen.values())
 assert shared_material_edge_max<1e-8
 loop_lengths=sorted(sum(keylen[tuple(sorted((a0,b0)))][0] for a0 in loop for b0 in boundary[a0] if a0<b0) for loop in loops)
 opening_expected=sorted([curve_len(neckloop),L["cut_polygon_perimeter"],R["cut_polygon_perimeter"],2*W])
 np.testing.assert_allclose(loop_lengths,opening_expected,rtol=1e-9,atol=1e-9)
 print("PATTERN",json.dumps(dict(panel_width_m=W,panel_height_m=H,prior_upper_height_budget_m=d["neck_height_m"]-bottom+.085,
       maximum_column_end_distance_m=dmax,material_area_m2=2*W*H,vertical_rows=ny+1,horizontal_columns=nr,
       unsewn_vertices=len(uv),sewn_vertices=len(Q3),faces=len(Fp),euler=chi,boundary_loop_count=len(loops),loop_lengths_m=loop_lengths,
       side_seam_pairs=side_pair_count,shoulder_seam_pairs=len(pairs)-side_pair_count,maximum_pre_weld_seam_gap_m=seam_gap,
       material_shared_edge_difference_m=shared_material_edge_max,minimum_material_edge_m=min(a[0] for a in keylen.values()),shoulder_world_pins=0,lower_seam_joined=False),allow_nan=False),flush=True)
 # True material edges, diagonals and area based ONLY on planar metres
 # before welding. No reset to the 3D seed. Check all physical edges
 # without mixing duplicate seam IDs.
 ea=np.asarray(list(keylen.keys()),int);L0=np.asarray([a[0] for a in keylen.values()])
 LL=np.linalg.norm(Q3[ea[:,1]].astype(float)-Q3[ea[:,0]].astype(float),axis=1)
 a2=uv[Fmat[:,1]]-uv[Fmat[:,0]];b2=uv[Fmat[:,2]]-uv[Fmat[:,0]]
 ar0=abs(a2[:,0]*b2[:,1]-a2[:,1]*b2[:,0])/2
 tri=Q3[Fp].astype(float);ar=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)*.5
 assert L0.min()>0 and ar0.min()>0 and abs(ar0.sum()-2*W*H)<1e-8
 er=LL/L0;ratio=ar/ar0;mt=dict(edge_min=float(er.min()),edge_max=float(er.max()),edge_bad=int(np.sum((er<.92)|(er>1.08))),face_min=float(ratio.min()),face_max=float(ratio.max()),face_bad=int(np.sum((ratio<.92)|(ratio>1.08))),total_area_ratio=float(ar.sum()/ar0.sum()),degenerate_faces=int(np.sum(ar<1e-14)))
 mt["pass"]=bool(mt["edge_bad"]==0 and mt["face_bad"]==0 and mt["degenerate_faces"]==0 and abs(mt["total_area_ratio"]-1)<=.001)
 print("MATERIAL",json.dumps(mt,allow_nan=False),flush=True)
 # Check complete upper garment against actual full skin and actual
 # independently retained lower source surface + belt/footwear.
 # Old chiton/fold are the replaced invalid comparator, not obstacles
 # to a new upper cloth. No claim of garment union or modesty coverage
 # until this geometric seed passes.
 obs=[("skin",idle["body"][skin_source],skin_faces,.008),("separate_prior_lower",full,faces_all,.006)]
 for x in idle["layers"]:
  if x["name"] in ("belt","sandals_l","sandals_r"):obs.append((x["name"],x["posed"],x["indices"].reshape(-1,3),.006))
 reports=[]
 for name,v0,f0,gap0 in obs:
  # Existing finite full broadphase; fail closed on resource budget.
  cand=FAST.sweep(Q3[Fp].astype(float),v0[f0].astype(float),gap0+FBASE.DISTANCE_BAND+FBASE.GEOM_EPS)
  if len(cand)>50000 or time.monotonic()-T_DRESS>100.:
   reports.append(dict(name=name,candidates=len(cand),status="HOLD_budget"));continue
  rr,sm=FAST.audit(Q3,Fp,v0,f0,gap0)
  reports.append(dict(name=name,candidates=len(rr),strict=sm["contact_counts"].get("strict_interior_cross",0),bad=sum(z["contact"]!="separated" or z["clearance"]!="diagnostic_separated" for z in rr.values()),contacts=sm["contact_counts"],clearance=sm["clearance_counts"]))
 print("FINITE",json.dumps(reports,allow_nan=False),flush=True)
 # Full actual upper mesh self-contact numeric oracle, including all
 # sewn edges/vertices and nonadjacent pairs. No positive material
 # thickness invented. Shared unresolved not counted as pass.
 sskey=FAST.sweep(Q3[Fp].astype(float),Q3[Fp].astype(float),FBASE.DISTANCE_BAND+FBASE.GEOM_EPS,same_mesh=True)
 if len(sskey)>50000 or time.monotonic()-T_DRESS>120.:
  selfr=dict(status="HOLD_budget",candidate_pairs=len(sskey),pass_all=False)
 else:
  # Use exact shared-edge/vertex topology and unrelated numerical
  # finite oracle as in previously audited single-shell research.
  scale,(ip,)=grid(Q3);boxes=box(ip,ip,Fp);intkeys=sweep_int(boxes,boxes,(scale*10001+999999999)//1000000000+1,True)
  assert set(sskey).issubset(set(intkeys))
  counts=Counter();unrelated=[]
  for a0,b0 in intkeys:
   if time.monotonic()-T_DRESS>120.:counts["unchecked"]+=1;continue
   x,y=Fp[a0].tolist(),Fp[b0].tolist()
   if set(x)&set(y):counts["shared_exact_clear" if shared_static(ip,x,y) else "shared_HOLD"]+=1
   else:unrelated.append((a0,b0))
  for k in range(0,len(unrelated),256):
   batch=unrelated[k:k+256]
   if time.monotonic()-T_DRESS>120.:counts["unrelated_unchecked"]+=len(batch);continue
   i0,j0=np.asarray(batch,int).T
   z,_=FAST.batched(Q3[Fp[i0]],Q3[Fp[j0]],0.,np.zeros(len(i0),int))
   for vv in z:counts["unrelated_clear" if vv["contact"]=="separated" and vv["clearance"]=="diagnostic_separated" else "unrelated_HOLD"]+=1
  selfr=dict(candidate_pairs=len(intkeys),classes=dict(counts),pass_all=not any(v for k,v in counts.items() if k not in ("shared_exact_clear","unrelated_clear")))
 print("SELF",json.dumps(selfr,allow_nan=False),flush=True)
 # Old signed samples are a supplemental inside check, not a substitute
 # for finite triangles; compute only when bounded static gate allows.
 static_geometry=mt["pass"] and selfr["pass_all"] and all("bad" in x and x["bad"]==0 for x in reports)
 signed=None
 if static_geometry:
  surface=collide.body_surface(idle["body"],seen["normals"],seen["skin"])
  signed=[collide.penetration_stats(Q3,surface,.001),collide.penetration_stats(Q3[ea].mean(1),surface,0),collide.penetration_stats(Q3[Fp].mean(1),surface,0)]
  static_geometry=not any(x[0] for x in signed)
 print("DRESS_RESULT",json.dumps(dict(status="HOLD" if not static_geometry else "STATIC_GEOMETRY_ONLY",static_geometry_pass=static_geometry,signed_check=signed,full_garment_joined=False,lower_prior_geometry_exact=True,material_coverage_verified=False,images=0,dynamic=0,wind=0,adopt=False,elapsed_s=time.monotonic()-T_DRESS),allow_nan=False),flush=True)
