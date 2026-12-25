"""Continuous sections of the actual fixed 8mm skin-distance set.

Research only: fixed anatomy, exact connected convex pieces, interval
support, one no-tuning projected outer loop per certified component.
No upper mesh, dressing, dynamics, wind, image, or default change.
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
EXACT=load_verified_idle_tool("probe_triangle_linear_clearance","f4c1e472ea62aaf558a54f3b6f82bb769ac2397a")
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

T_ROUTE=time.monotonic()
v=idle["body"].astype(float);j=dict(zip(A["manifest"]["jointNames"],idle["joints"].astype(float)))
f=skin_idx;jn=np.asarray(A["manifest"]["jointNames"])
dom=jn[A["skin_index"][np.arange(len(v)),np.argmax(A["skin_weight"],axis=1)]]
normals=seen["normals"].astype(float)
GAP=.008+2*FBASE.DISTANCE_BAND
MAX_NARROW=6000;BUDGET_S=150.
def basis(axis):
 ax=np.asarray(axis,float);ax/=np.linalg.norm(ax)
 z=np.cross(ax,[0,0,1])
 if np.linalg.norm(z)<1e-8:z=np.cross(ax,[1,0,0])
 ex=z/np.linalg.norm(z);ey=np.cross(ax,ex)
 return ax,ex,ey
def dominant(ids):
 w=np.zeros(len(jn));np.add.at(w,A["skin_index"][ids].ravel(),A["skin_weight"][ids].astype(float).ravel())
 return str(jn[int(np.argmax(w))])
def contains_origin(poly):
 # Ray crossing in the exact topology-ordered transverse polyline;
 # boundary ambiguity is a HOLD, not a claimed inside component.
 inside=False
 for a,b in zip(poly,np.roll(poly,-1,axis=0)):
  e=b-a;den=float(e@e)
  if den==0:return None
  t=np.clip(-float(a@e)/den,0.,1.)
  if np.linalg.norm(a+t*e)<1e-9:return None
  if (a[1]>0)!=(b[1]>0):
   x=a[0]+(b[0]-a[0])*(-a[1])/(b[1]-a[1])
   if x>0:inside=not inside
 return inside
def centroid(poly):
 a=poly;b=np.roll(a,-1,axis=0);cross=a[:,0]*b[:,1]-a[:,1]*b[:,0]
 z=float(cross.sum())
 if abs(z)<1e-12:raise ValueError("section polygon zero area")
 return np.sum((a+b)*cross[:,None],axis=0)/(3*z)
def proper_simple(poly):
 # Conservative 2D nonadjacent segment-intersection check on ordered
 # actual contour, including boundary overlaps. No auto-closing curves.
 n=len(poly)
 for i in range(n):
  a,b=poly[i],poly[(i+1)%n];u=b-a
  if np.linalg.norm(u)<1e-10:return False
  for k in range(i+2,n):
   if i==0 and k==n-1:continue
   c,d=poly[k],poly[(k+1)%n];w=d-c
   def orient(x,y,z):
    r=y-x;s=z-x;return r[0]*s[1]-r[1]*s[0]
   if max(a[0],b[0])+1e-10<min(c[0],d[0]) or max(c[0],d[0])+1e-10<min(a[0],b[0]) or max(a[1],b[1])+1e-10<min(c[1],d[1]) or max(c[1],d[1])+1e-10<min(a[1],b[1]):continue
   p,q=orient(a,b,c),orient(a,b,d);r,s=orient(c,d,a),orient(c,d,b)
   if p*q<=1e-20 and r*s<=1e-20:return False
 return True
def cut(origin,axis,ex,ey):
 # Intersect the FULL actual skin. Nodes are original source-edge
 # intersection identities, not spatial nearest neighbors or guessed
 # joins. Only genuine degree-2 connected loops can be used.
 d=(v-origin)@axis
 cf=d[f];use=np.flatnonzero((cf.min(1)<0)&(cf.max(1)>0))
 if len(use)==0:return dict(status="no_crossing",closed=0,open=0),None
 if np.any(abs(cf[use])<1e-10):
  return dict(status="vertex_plane_numerical_HOLD",closed=0,open=0),None
 nodes={};adj=defaultdict(set);face_edges=defaultdict(list)
 for fi in use:
  tri=f[fi].tolist();keys=[]
  for a,b in ((tri[0],tri[1]),(tri[1],tri[2]),(tri[2],tri[0])):
   if (d[a]>0)==(d[b]>0):continue
   aa,bb=sorted((a,b));key=(aa,bb)
   if key not in nodes:
    t=d[aa]/(d[aa]-d[bb]);nodes[key]=v[aa]+t*(v[bb]-v[aa])
   keys.append(key)
  if len(keys)!=2:return dict(status="non_two_edge_cross_HOLD",closed=0,open=0),None
  a,b=keys;adj[a].add(b);adj[b].add(a);face_edges[tuple(sorted((a,b)))].append(int(fi))
 rem=set(adj);closed=[];opens=0
 while rem:
  a=rem.pop();todo=[a];component={a}
  while todo:
   for b in adj[todo.pop()]:
    if b in rem:rem.remove(b);component.add(b);todo.append(b)
  if len(component)<3 or any(len(adj[x])!=2 for x in component):
   opens+=1;continue
  start=min(component);seq=[start];prev=None;here=start
  while True:
   nxt=next(k for k in sorted(adj[here]) if k!=prev)
   if nxt==start:break
   seq.append(nxt);prev,here=here,nxt
   if len(seq)>len(component):raise ValueError("cut graph loop error")
  if len(seq)!=len(component):opens+=1;continue
  pts=np.array([nodes[x] for x in seq]);rel=pts-origin
  poly=np.column_stack([rel@ex,rel@ey])
  inside=contains_origin(poly)
  ids=set(x for a,b in zip(seq,seq[1:]+seq[:1]) for x in face_edges[tuple(sorted((a,b)))])
  labels=Counter(dominant(f[x]) for x in ids)
  length=float(np.linalg.norm(pts-np.roll(pts,1,axis=0),axis=1).sum())
  closed.append((inside,poly,labels,length,sorted(ids)))
 hit=[z for z in closed if z[0] is True]
 out=dict(status="unique_closed_axis_contour" if len(hit)==1 else "axis_contour_HOLD",closed=len(closed),open=opens,axis_loops=len(hit),axis_boundary_ambiguous=sum(z[0] is None for z in closed))
 if len(hit)!=1:return out,None
 _,poly,labels,length,face_ids=hit[0]
 if not proper_simple(poly):
  out["status"]="non_simple_axis_contour_HOLD";return out,None
 c=centroid(poly);out.update(perimeter_m=length,convex_perimeter_m=hull_perimeter(poly),section_center_from_bone_axis_m=float(np.linalg.norm(c)),dominant_joints=dict(labels),component_faces=sum(labels.values()))
 return out,dict(origin=origin.copy(),axis=axis.copy(),ex=ex.copy(),ey=ey.copy(),poly=poly,center2=c,labels=labels,face_ids=face_ids)
# 16 circumscribed support lines of exact sampled contour, no forced
# symmetry about a body joint and no inflated union over moving cuts.
DIR=np.column_stack([np.cos(np.arange(16)*math.tau/16),np.sin(np.arange(16)*math.tau/16)])
def envelope(poly,center):
 q=poly-center
 h=np.max(q@DIR.T,axis=0)+GAP
 xy=np.array([np.linalg.solve(np.stack([DIR[k],DIR[(k+1)%16]]),[h[k],h[(k+1)%16]]) for k in range(16)])
 assert float((xy@DIR.T-h).max())<1e-10
 assert float((q@DIR.T+GAP-h).max())<1e-12
 return xy+center
def curve(loop):return float(np.linalg.norm(loop-np.roll(loop,1,axis=0),axis=1).sum())
def asq(row,scale):
 return tuple(Q(int(q)*1000,scale) for q in row)
def seg_dist2(a,b,tri):
 if EXACT.edge_face_hit(a,b,tri):return Q(0)
 vf=min(EXACT.point_triangle2(a,tri),EXACT.point_triangle2(b,tri),*(EXACT.point_segment2(p,a,b) for p in tri))
 ee=min(EXACT.segment_segment2(a,b,tri[i],tri[j]) for i,j in EXACT.EDGES)
 return min(vf,ee)
def audit_segments(points,closed,name,plane=None):
 # Exact segment vs actual complete body triangles, not point samples.
 # Stored float32 represented on a common exact integer grid, 8mm and
 # prior .01mm numeric band. All pairs outside exact swept/static boxes
 # are separated in a coordinate by more than the required bound.
 p=np.asarray(points,np.float32)
 if len(p)<2:raise ValueError("insufficient opening/route")
 inds=[(i,i+1) for i in range(len(p)-1)]+([(len(p)-1,0)] if closed else [])
 scale,(pa,b)=grid(p,idle["body"][skin_source])
 margin=(scale*801+99999)//100000
 bb0=b[skin_faces].min(1);bb1=b[skin_faces].max(1)
 keys=[]
 for i,(a,z) in enumerate(inds):
  mn=np.minimum(pa[a],pa[z])-margin;mx=np.maximum(pa[a],pa[z])+margin
  jj=np.flatnonzero(np.all((bb0<=mx)&(bb1>=mn),axis=1))
  keys.extend((i,int(k)) for k in jj)
 fail=hold=checked=degenerate=0;minimum=None;worst=None;off_plane=Counter();fail_labels=Counter()
 for i,j0 in keys:
  if checked>=MAX_NARROW or time.monotonic()-T_ROUTE>BUDGET_S:break
  aa,zz=inds[i];a0,z0=asq(pa[aa],scale),asq(pa[zz],scale);tri=tuple(asq(t,scale) for t in b[skin_faces[j0]])
  dd=seg_dist2(a0,z0,tri);checked+=1
  if not EXACT.norm2(EXACT.area_vector(tri)):degenerate+=1
  if minimum is None or dd<minimum:
   minimum=dd
   worst=dict(segment=int(i),skin_face_local=int(j0),skin_dominant_joint=dominant(f[j0]))
   if plane is not None:
    po,ax0=plane;ds=(v[f[j0]]-po)@ax0
    worst["skin_face_axial_range_from_plane_mm"]=[float(ds.min()*1000),float(ds.max()*1000)]
  if dd<Q(8)**2:
   fail+=1;fail_labels[dominant(f[j0])]+=1
   if plane is not None:
    po,ax0=plane;ds=(v[f[j0]]-po)@ax0
    k="above" if ds.min()>1e-10 else "below" if ds.max()<-1e-10 else "straddles_or_touches"
    off_plane[k]+=1
  elif dd<=Q(801,100)**2:hold+=1
 return dict(name=name,segments=len(inds),candidates=len(keys),checked=checked,below_8mm=fail,threshold_band=hold,degenerate_body_face_pairs=degenerate,unchecked=len(keys)-checked,min_exact_sampled_mm=None if minimum is None else math.sqrt(float(minimum)),worst=worst,below_8mm_dominant_joint_pairs=dict(fail_labels),below_8mm_plane_side_pairs=dict(off_plane),clear=checked==len(keys) and fail==0 and hold==0 and degenerate==0)


# Exact 3D unsigned distance-to-skin section. Each triangle plus the
# closed radius-r ball is convex. Its plane intersection is compact and
# equals the union of disks around points p of the triangle, each radius
# sqrt(r^2 - dist(p, plane)^2). We never sample an approximate raster.
R=Q(8,1000)
RO=Q(802,100000)  # exact existing 8.02 mm construction, no tuning
SQRT_SCALE=10**14
def qvec(x):return tuple(Q(float(a)) for a in x)
def qdot(a,b):return sum((x*y for x,y in zip(a,b)),Q(0))
def qsub(a,b):return tuple(x-y for x,y in zip(a,b))
def qcross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def qscale(a,c):return tuple(x*c for x in a)
def qsum(a,b):return tuple(x+y for x,y in zip(a,b))
def sqrt_bracket(x):
 if x<0:raise ValueError("sqrt negative")
 k=math.isqrt((x.numerator*SQRT_SCALE**2)//x.denominator)
 lo=Q(k,SQRT_SCALE)
 hi=lo if lo*lo==x else Q(k+1,SQRT_SCALE)
 assert lo*lo<=x<=hi*hi
 return lo,hi
def root_cmp(sign,sq,x):
 # Compare sign*sqrt(sq) with rational x without floating arithmetic.
 if sign==0:return (0>x)-(0<x)
 if sign>0:
  if x<0:return 1
  z=x*x;return (sq>z)-(sq<z)
 if x>=0:return -1
 z=x*x;return (z>sq)-(z<sq)
def slab_sign(z,rad2):
 return (-1 if z<0 else 1) if z*z>rad2 else 0
def edge_support(z0,z1,p0,p1,n2,w2,r):
 # z = unnormalized signed plane numerator; p = unnormalized in-plane
 # direction dot. At fixed z a triangle face slice is a segment; its
 # maximum linear p occurs on a source edge. Maximizing on all edges
 # therefore gives the exact continuous support of an inflated face.
 t=r*r*n2;s0=slab_sign(z0,t);s1=slab_sign(z1,t)
 if s0!=0 and s0==s1:return None
 if z1<z0:z0,z1,p0,p1=z1,z0,p1,p0
 if z1==z0:
  lo,hi=sqrt_bracket(w2*(r*r-z0*z0/n2))
  p=max(p0,p1);return p+lo,p+hi
 m=(p1-p0)/(z1-z0);c=p0-m*z0
 k=n2*m*m+w2
 sign=(m>0)-(m<0)
 star2=r*r*n2*n2*m*m/k
 # Unconstrained optimum c + r sqrt(n² m² + w²). It is strictly
 # inside the slab when w!=0. If outside the edge z interval the
 # nearest endpoint is valid (the edge was tested for slab contact).
 if root_cmp(sign,star2,z0)<0:
  z,p=z0,p0
 elif root_cmp(sign,star2,z1)>0:
  z,p=z1,p1
 else:
  lo,hi=sqrt_bracket(k)
  return c+r*lo,c+r*hi
 assert z*z<=r*r*n2
 lo,hi=sqrt_bracket(w2*(r*r-z*z/n2))
 return p+lo,p+hi

def controls():
 tests=[]
 def expect(label,got,val):
  assert got is not None and got[0]<=val<=got[1],(label,got,val)
  assert got[1]-got[0]<=Q(2,10**13)
  tests.append(label)
 def es(z0,z1,p0,p1,n2=1,w2=1,r=1):
  return edge_support(*map(Q,(z0,z1,p0,p1,n2,w2,r)))
 expect("in_plane_edge",es(0,0,1,3),Q(4))
 expect("tangent_closed_slab",es(1,1,1,3),Q(3))
 expect("constant_offset_disk",es(Q(3,5),Q(3,5),0,1),Q(9,5))
 assert es(2,3,0,5) is None;tests.append("outside_slab")
 # rational slope giving rational optimum: m=3/4, sqrt(1+m*m)=5/4
 expect("interior_stationary",es(-2,2,Q(1,2),Q(7,2)),Q(13,4))
 expect("reversed_edge",es(2,-2,Q(7,2),Q(1,2)),Q(13,4))
 expect("nonunit_plane_and_direction",es(-4,4,1,7,4,4),Q(13,2))
 expect("positive_optimum_clipped_to_endpoint",es(0,Q(3,5),2,Q(19,5)),Q(23,5))
 expect("negative_optimum_clipped_to_endpoint",es(Q(-3,5),0,Q(19,5),2),Q(23,5))
 lo,hi=es(-2,2,0,4)
 assert (lo-2)**2<=2<=(hi-2)**2 and hi-lo<=Q(1,10**13)
 tests.append("irrational_optimum_bracket")
 return tests
print("SUPPORT_CONTROLS",json.dumps(controls()),flush=True)

# Build exact dyadic world-coordinate vectors once, no body data output.
VQ={int(k):qvec(v[k]) for k in skin_source}
DIR16=((1,0),(2,1),(1,1),(1,2),(0,1),(-1,2),(-1,1),(-2,1),(-1,0),(-2,-1),(-1,-1),(-1,-2),(0,-1),(1,-2),(1,-1),(2,-1))
def plane_data(q):
 o=qvec(q["origin"]);n=qvec(q["axis"])
 u=qcross(n,(Q(0),Q(0),Q(1)))
 if qdot(u,u)==0:u=qcross(n,(Q(1),Q(0),Q(0)))
 w=qcross(n,u)
 n2,u2,w2=qdot(n,n),qdot(u,u),qdot(w,w)
 assert n2>0 and u2>0 and w2>0 and qdot(n,u)==qdot(n,w)==qdot(u,w)==0
 us=sqrt_bracket(u2)[1];ws=sqrt_bracket(w2)[1]
 # u/us and w/ws are exactly tangent but not asserted unit. Their
 # exact norms are used in every support calculation.
 U=qscale(u,1/us);W=qscale(w,1/ws)
 n0=qdot(n,o);u0=qdot(U,o);w0=qdot(W,o)
 z={k:qdot(n,p)-n0 for k,p in VQ.items()}
 return dict(o=o,n=n,n2=n2,U=U,W=W,u2=qdot(U,U),w2=qdot(W,W),z=z,u0=u0,w0=w0)
def slab_components(P,r,cut_ids):
 z=P["z"];rad2=r*r*P["n2"]
 signs={k:slab_sign(t,rad2) for k,t in z.items()}
 sv=np.zeros(len(v),dtype=np.int8)
 for k,t in signs.items():sv[k]=t
 zz=sv[f]
 active=np.flatnonzero(~(np.all(zz==1,axis=1)|np.all(zz==-1,axis=1))).tolist()
 if len(active)>7000:raise ValueError("active slab budget exceeded")
 assert set(cut_ids)<=set(active)
 parent={i:i for i in active}
 def find(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 def join(a,b):
  a,b=find(a),find(b)
  if a!=b:parent[max(a,b)]=min(a,b)
 prev={}
 def share(key,i):
  if key in prev:join(i,prev[key])
  else:prev[key]=i
 for i in active:
  a,b,c=map(int,f[i])
  for k in (a,b,c):
   if signs[k]==0:share(("v",k),i)
  for x,y in ((a,b),(b,c),(c,a)):
   # Active edge contains an actual body point at <= r from plane;
   # both expanded incident triangles contain its orthogonal projection.
   if signs[x]==0 or signs[y]==0 or signs[x]!=signs[y]:
    share(("e",min(x,y),max(x,y)),i)
 comp=defaultdict(list)
 for i in active:comp[find(i)].append(i)
 target={find(int(i)) for i in cut_ids}
 if len(target)!=1:raise ValueError("cut not connected by slab witnesses")
 key=next(iter(target))
 return dict(comp),key

def component_edges(ids):
 tri=f[ids]
 e=np.unique(np.sort(np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1),axis=0)
 return [tuple(map(int,x)) for x in e]
def support(P,edges,alpha,beta,r):
 U,W=P["U"],P["W"]
 direction=qsum(qscale(U,alpha),qscale(W,beta))
 d2=qdot(direction,direction)
 assert d2>0 and qdot(direction,P["n"])==0
 z=P["z"]
 oproj=qdot(direction,P["o"])
 xv={k:qdot(direction,VQ[k])-oproj for k in set(x for e in edges for x in e)}
 lo=hi=None;eligible=0
 for a,b in edges:
  q=edge_support(z[a],z[b],xv[a],xv[b],P["n2"],d2,r)
  if q is None:continue
  eligible+=1
  lo=q[0] if lo is None else max(lo,q[0]);hi=q[1] if hi is None else max(hi,q[1])
 if lo is None:raise ValueError("empty active component")
 assert lo<=hi
 return lo,hi,eligible

def component_boxes(P,groups,r):
 # Tight cardinal support intervals of each witnessed group. A group
 # is a connected union of compact convex sections; if its outer
 # cardinal bounds strictly separate it from all other groups it is a
 # distinct connected component of the entire unsigned forbidden set.
 out={}
 for k,ids in groups.items():
  E=component_edges(ids)
  px=support(P,E,1,0,r);nx=support(P,E,-1,0,r)
  py=support(P,E,0,1,r);ny=support(P,E,0,-1,r)
  out[k]=(px,nx,py,ny,E)
 return out
def width_mm(pos,neg,norm2):
 lo,hi=sqrt_bracket(norm2)
 assert lo>0
 return [float((pos[0]+neg[0])/hi*1000),float((pos[1]+neg[1])/lo*1000)]
def box_record(P,k,groups,boxes):
 px,nx,py,ny,E=boxes[k]
 labels=Counter(dominant(f[i]) for i in groups[k])
 return dict(id=int(k),faces=len(groups[k]),edges=len(E),dominant_joints=dict(labels),
  exact_interval_width_mm=width_mm(px,nx,P["u2"]),exact_interval_height_mm=width_mm(py,ny,P["w2"]),
  support_interval_max_width_m=max(float(z[1]-z[0]) for z in (px,nx,py,ny)),
  # Do not export coordinates of original vertices or raw skin arrays.
  )
def isolation(P,key,groups,boxes):
 def limits(b):
  px,nx,py,ny,_=b
  return -nx[1],px[1],-ny[1],py[1]
 a,b,c,d=limits(boxes[key]);rows=[]
 for other in sorted(groups):
  if other==key:continue
  e,g,h,i=limits(boxes[other])
  gaps=(e-b,a-g,h-d,c-i)
  M=max(gaps);ax="horizontal" if int(np.argmax([float(x) for x in gaps]))<2 else "vertical"
  norm=P["u2"] if ax=="horizontal" else P["w2"]
  # The sign of M is exact; the displayed positive gap is a conservative
  # lower bound in metres, dividing by an upper bracket on norm.
  rows.append(dict(other=int(other),axis=ax,separated=M>0,
    certified_lower_gap_mm=float(M/sqrt_bracket(norm)[1]*1000) if M>0 else None))
 return bool(all(q["separated"] for q in rows)),rows

def support_polygon(P,E,r):
 # Solve in p=o+aU+bW using exact rational line intersections. The
 # direction is alpha U+beta W; all 16 support bounds are outward.
 # No arbitrary offset after inspection; prior fixed radius RO only.
 lines=[];errors=[]
 for x,y in DIR16:
  lo,hi,cnt=support(P,E,x,y,r)
  lines.append((Q(x)*P["u2"],Q(y)*P["w2"],hi))
  errors.append(float(hi-lo))
 points=[]
 for i,(a,b,c) in enumerate(lines):
  d,e,g=lines[(i+1)%len(lines)]
  det=a*e-b*d
  assert det>0
  p=((c*e-b*g)/det,(a*g-c*d)/det)
  if any(h*p[0]+j*p[1]>z for h,j,z in lines):
   return None,dict(status="HOLD_redundant_direction_intersection",max_support_bound_gap_m=max(errors))
  points.append(p)
 if len(set(points))!=len(points):return None,dict(status="HOLD_collapsed_support_polygon")
 assert all(a*d-b*c>0 for a,b,c,d in [(
   points[(i+1)%len(points)][0]-points[i][0],points[(i+1)%len(points)][1]-points[i][1],
   points[(i+2)%len(points)][0]-points[(i+1)%len(points)][0],points[(i+2)%len(points)][1]-points[(i+1)%len(points)][1]) for i in range(len(points))])
 world=np.asarray([[float(z) for z in qsum(P["o"],qsum(qscale(P["U"],a),qscale(P["W"],b)))] for a,b in points])
 return world,dict(status="candidate",max_support_bound_gap_m=max(errors),directions=len(lines),perimeter_m=curve(world))
def section(name,q):
 start=time.monotonic();P=plane_data(q)
 groups,key=slab_components(P,R,q["face_ids"])
 boxes=component_boxes(P,groups,R)
 independent,sep=isolation(P,key,groups,boxes)
 r0=dict(name=name,exact_radius_mm=float(R*1000),source_cut_faces=len(q["face_ids"]),slab_faces=sum(map(len,groups.values())),witnessed_groups=len(groups),target_connected_component_certified=independent,
     target=box_record(P,key,groups,boxes),other_groups=[box_record(P,k,groups,boxes) for k in sorted(groups) if k!=key],target_separations=sep)
 print("FORBIDDEN_SECTION",json.dumps(r0,allow_nan=False),flush=True)
 if not independent:
  print("OPENING",json.dumps(dict(name=name,status="HOLD_unresolved_component_isolation")),flush=True);return None
 groups2,key2=slab_components(P,RO,q["face_ids"])
 boxes2=component_boxes(P,groups2,RO)
 independent2,sep2=isolation(P,key2,groups2,boxes2)
 r1=dict(name=name,existing_construction_radius_mm=float(RO*1000),target_connected_component_certified=independent2,target=box_record(P,key2,groups2,boxes2),witnessed_groups=len(groups2),target_separations=sep2,
    additional_target_faces=len(set(groups2[key2])-set(groups[key])),
    target_contains_exact_r_group=set(groups[key])<=set(groups2[key2]))
 print("CONSTRUCTION_SECTION",json.dumps(r1,allow_nan=False),flush=True)
 if not independent2:
  print("OPENING",json.dumps(dict(name=name,status="HOLD_construction_component_isolation")),flush=True);return None
 loop,rec=support_polygon(P,boxes2[key2][-1],RO)
 if loop is None:
  print("OPENING",json.dumps(dict(name=name,**rec)),flush=True);return None
 # Exact audit of the actual stored binary32 candidate geometry
 # against *all* body skin, not just the active slice faces. This
 # independently checks the ordering, intersection rounding, and
 # distance requirement; all ambiguous/thin-gap pairs fail closed.
 checked=audit_segments(loop,True,name+"_3D_section_opening",(q["origin"],q["axis"]))
 print("OPENING",json.dumps(dict(name=name,**rec,audit=checked,elapsed_s=time.monotonic()-start,physical_garment=False),allow_nan=False),flush=True)
 centre=q["origin"]+q["ex"]*q["center2"][0]+q["ey"]*q["center2"][1]
 return dict(loop=loop,center=centre,audit=checked)
assert initial_report["external_and_material_gate"]
# Exactly the prior anatomy, not a new placement search. The strict
# all-neck component at previously lowest sampled t=.5 is reconstructed.
ax,ex,ey=basis(j["head"]-j["neck"])
neck_ids=skin_source[dom[skin_source]=="neck"]
axial=(v[neck_ids]-j["neck"])@ax;z0=float(axial.min()+.5*(axial.max()-axial.min()))
ns,nq=cut(j["neck"]+ax*z0,ax,ex,ey)
assert nq is not None and set(nq["labels"])=={"neck"} and len(nq["face_ids"])==231
print("ANATOMICAL_ANCHOR",json.dumps(dict(name="neck",station=.5,offset_m=z0,**ns),allow_nan=False),flush=True)
results={}
results["neck"]=section("neck",nq)
for side in ("left","right"):
 arm,elbow=j[side+"_arm"],j[side+"_elbow"]
 a,u,w=basis(elbow-arm);o=arm+(elbow-arm)*.25
 s,q=cut(o,a,u,w)
 assert q is not None and set(q["labels"])=={side+"_arm"} and len(q["face_ids"])==81
 print("ANATOMICAL_ANCHOR",json.dumps(dict(name=side,station=.25,**s),allow_nan=False),flush=True)
 results[side]=section(side,q)
for side in ("left","right"):
 n,a=results["neck"],results[side]
 if n is None or a is None:continue
 # Same maximum-up armhole anchor then neck lateral anchor as prior.
 pp=a["loop"][int(np.argmax(a["loop"][:,1]))]
 nn=n["loop"][int(np.argmax((n["loop"]-n["center"])@(pp-n["center"])))]
 dist=float(np.linalg.norm(nn-pp))
 record=dict(side=side,required_endpoint_path_length_lower_bound_m=dist,old_25mm_join_fails=dist>.025,
    endpoints_clear=n["audit"]["clear"] and a["audit"]["clear"],straight_not_actual_seam=True,
    direct_chord_audit=audit_segments(np.array([nn,pp]),False,side+"_direct_connection_lower_bound"))
 print("CONNECT_NECESSARY",json.dumps(record,allow_nan=False),flush=True)
print("RESULT",json.dumps(dict(status="STATIC_OPENINGS_ONLY_NO_GARMENT_CLAIM" if all(q is not None and q["audit"]["clear"] for q in results.values()) else "HOLD",all_three_finite_openings_pass=all(q is not None and q["audit"]["clear"] for q in results.values()),lower_material_and_external_unchanged=True,loft=False,images=0,wind=0,dynamics=0,elapsed_s=time.monotonic()-T_ROUTE),allow_nan=False),flush=True)
