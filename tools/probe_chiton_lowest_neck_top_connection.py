"""Lowest predeclared independent neck section and superior armhole join.

Static measurement only. Reuses the same current morph, idle dressing
state, material rest, actual skin, 8mm finite gate and prior 8.02mm
section construction. No clearance optimization or fabric loft.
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
MAX_NARROW=3000;BUDGET_S=120.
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
  closed.append((inside,poly,labels,length))
 hit=[z for z in closed if z[0] is True]
 out=dict(status="unique_closed_axis_contour" if len(hit)==1 else "axis_contour_HOLD",closed=len(closed),open=opens,axis_loops=len(hit),axis_boundary_ambiguous=sum(z[0] is None for z in closed))
 if len(hit)!=1:return out,None
 _,poly,labels,length=hit[0]
 if not proper_simple(poly):
  out["status"]="non_simple_axis_contour_HOLD";return out,None
 c=centroid(poly);out.update(perimeter_m=length,convex_perimeter_m=hull_perimeter(poly),section_center_from_bone_axis_m=float(np.linalg.norm(c)),dominant_joints=dict(labels),component_faces=sum(labels.values()))
 return out,dict(origin=origin.copy(),axis=axis.copy(),ex=ex.copy(),ey=ey.copy(),poly=poly,center2=c,labels=labels)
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

# Select the first closed, wholly neck-dominant cut in the existing
# increasing station set. This is a reproducible lowest *sampled*
# independent neck contour, not a continuous anatomical minimum or a
# proof that a garment neckline must occupy this plane.
ax,ex,ey=basis(j["head"]-j["neck"])
neck_options=[];neck_scan=[]
for t0 in np.arange(.1,1.,.1):
 o=j["neck"]+(j["head"]-j["neck"])*float(t0)
 x,q=cut(o,ax,ex,ey);x["t"]=float(t0)
 if q is not None:
  n=sum(q["labels"].values())
  acceptable=set(q["labels"])=={"neck"}
  x["worn_neck_candidate"]=bool(acceptable)
  if acceptable:neck_options.append((x,q))
 neck_scan.append(x)
print("NECK_SCAN",json.dumps(neck_scan,allow_nan=False),flush=True)
# The old GNM neck->head JOINT segment may lie partly in the shoulder
# body. If its measured skin contours contain no worn neck, use the
# longitudinal interval of the actual neck-dominant SKIN itself. This
# corrects the anatomical measurement domain, not the opening geometry
# or a pressure/clearance value. No opening candidate existed above.
if not neck_options:
 neck_ids=skin_source[dom[skin_source]=="neck"]
 assert initial_report["external_and_material_gate"] and len(neck_ids)>20
 axial=(v[neck_ids]-j["neck"])@ax
 lo,hi=float(axial.min()),float(axial.max())
 skin_scan=[]
 for t0 in np.arange(.1,1.,.1):
  z=lo+(hi-lo)*float(t0);o=j["neck"]+z*ax
  st,q=cut(o,ax,ex,ey);st["skin_domain_t"]=float(t0);st["axial_offset_m"]=z
  if q is not None:
   n=sum(q["labels"].values())
   acceptable=set(q["labels"])=={"neck"}
   st["worn_neck_candidate"]=bool(acceptable)
   if acceptable:neck_options.append((st,q))
  skin_scan.append(st)
 print("NECK_SKIN_DOMAIN",json.dumps(dict(neck_vertices=len(neck_ids),axial_min_m=lo,axial_max_m=hi,stations=skin_scan),allow_nan=False),flush=True)
# Head-entry envelope is independent of the *worn* opening. An
# unfastened shoulder can merge openings; no rule demands that a
# fastened neckline itself pass the full head.
headv=v[skin_source[np.isin(dom[skin_source],["head","left_eye","right_eye"])]]
hr=headv-j["neck"];hp=np.column_stack([hr@ex,hr@ey])
hc=(hp.min(0)+hp.max(0))/2
headpoly=envelope(hp,hc);headper=curve(headpoly)
print("HEAD_ENTRY",json.dumps(dict(head_projection_convex_perimeter_m=hull_perimeter(hp),projected_head_extent_m=np.ptp(hp,axis=0).tolist(),projection_center_from_neck_axis_m=float(np.linalg.norm(hc)),head_clearance_envelope_perimeter_m=headper,not_worn_neck_requirement=True),allow_nan=False),flush=True)
if not neck_options:
 print("NECK_RESULT",json.dumps(dict(status="HOLD_no_complete_worn_neck_candidate"),allow_nan=False),flush=True)
 neckloop=None;nc=None
else:
 nstat,nc=neck_options[0] # lowest in the predeclared increasing sample order, not the narrowest
 npoly=envelope(nc["poly"],nc["center2"])
 neckloop=nc["origin"]+npoly[:,0,None]*nc["ex"]+npoly[:,1,None]*nc["ey"]
 neckcenter=nc["origin"]+nc["ex"]*nc["center2"][0]+nc["ey"]*nc["center2"][1]
 print("NECK_RESULT",json.dumps(dict(station=nstat.get("skin_domain_t",nstat.get("t")),station_is_actual_skin_domain="skin_domain_t" in nstat,selection="first_fully_neck_dominant_closed_axis_contour_on_existing_grid",not_continuous_anatomical_infimum=True,axial_offset_m=nstat.get("axial_offset_m"),actual_contour_m=nstat["perimeter_m"],actual_convex_m=nstat["convex_perimeter_m"],worn_padded_loop_m=curve(neckloop),center_from_neck_axis_m=nstat["section_center_from_bone_axis_m"],old_padded_head_centered_opening_m=.9878447996435038,loop_audit=audit_segments(neckloop,True,"worn_neck",(nc["origin"],nc["axis"]))),allow_nan=False),flush=True)
arm_options={}
for side in ("left","right"):
 arm,elbow=j[side+"_arm"],j[side+"_elbow"]
 a,u,w=basis(elbow-arm);scan=[];opts=[]
 for t in (.15,.25,.35,.45,.55,.65,.75,.85):
  o=arm+(elbow-arm)*t
  st,q=cut(o,a,u,w);st["t"]=t
  if q is not None:
   allowed={side+"_arm",side+"_elbow",side+"_shoulder"}
   independent=all(k in allowed for k in q["labels"]) and side+"_arm" in q["labels"]
   st["independent_upper_arm_contour"]=bool(independent)
   if independent:opts.append((st,q))
  scan.append(st)
 print("ARM_SCAN",json.dumps(dict(side=side,stations=scan),allow_nan=False),flush=True)
 if not opts:
  print("ARM_RESULT",json.dumps(dict(side=side,status="HOLD_no_distinct_closed_arm_contour"),allow_nan=False),flush=True);continue
 stat,q=opts[0] # closest valid actual topological+anatomical station
 pp=envelope(q["poly"],q["center2"]);loop=q["origin"]+pp[:,0,None]*q["ex"]+pp[:,1,None]*q["ey"]
 centre=q["origin"]+q["ex"]*q["center2"][0]+q["ey"]*q["center2"][1]
 res=dict(side=side,station=stat["t"],wear_contour_m=stat["perimeter_m"],actual_convex_m=stat["convex_perimeter_m"],padded_loop_m=curve(loop),center_from_bone_axis_m=stat["section_center_from_bone_axis_m"],loop_audit=audit_segments(loop,True,side+"_arm_opening",(q["origin"],q["axis"])))
 print("ARM_RESULT",json.dumps(res,allow_nan=False),flush=True)
 actual_ring=q["origin"]+q["poly"][:,0,None]*q["ex"]+q["poly"][:,1,None]*q["ey"]
 arm_options[side]=dict(loop=loop,center=centre,record=res,actual_ring=actual_ring,axis=q["axis"],origin=q["origin"])
# Single declared candidate path along superior-facing source shoulder
# surface. Offset graph is only a path-construction guide; all finite
# segments are checked against the whole actual skin. No alternative
# path, no upward offset increase, no false claim of cloth seam fit.
skinE=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
skinset=np.zeros(len(v),bool);skinset[skin_source]=True
unit=normals/np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-12)
off=v+unit*GAP
seam_candidates={}
for side,q in arm_options.items():
 if neckloop is None:continue
 ring=q["loop"];centre=q["center"]
 # Choose maximum world-up height of the arm section, without
 # searching for any favorable contact. Then choose the lateral neck
 # point in that actual superior endpoint direction. Raw contour and
 # padded polygon anchors are separate, and reported separately.
 ar=q["actual_ring"];arm_skin_top=ar[int(np.argmax(ar[:,1]))]
 nc_raw=nc["origin"]+nc["poly"][:,0,None]*nc["ex"]+nc["poly"][:,1,None]*nc["ey"]
 neck_skin_lat=nc_raw[int(np.argmax((nc_raw-neckcenter)@(arm_skin_top-neckcenter)))]
 a0=ring[int(np.argmax(ring[:,1]))]
 n0=neckloop[int(np.argmax((neckloop-neckcenter)@(a0-neckcenter)))]
 chord_len=float(np.linalg.norm(n0-a0))
 raw_chord=float(np.linalg.norm(neck_skin_lat-arm_skin_top))
 chord_record=dict(side=side,raw_neck_lateral_to_arm_top_m=raw_chord,padded_anchor_chord_m=chord_len,
     arm_actual_top_height_above_section_center_m=float(arm_skin_top[1]-centre[1]),
     arm_padded_top_height_above_section_center_m=float(a0[1]-centre[1]),
     old_25mm_join_necessary_length_fails=chord_len>.025,
     direct_chord_audit=audit_segments(np.array([n0,a0]),False,side+"_direct_chord_not_seam"))
 print("ARMHOLE_TOP_CONNECTION",json.dumps(chord_record,allow_nan=False),flush=True)
 labels=["neck","spine_3",side+"_shoulder",side+"_arm"]
 valid=skinset & np.isin(dom,labels) & (unit[:,1]>0.)
 vv=np.flatnonzero(valid)
 if len(vv)<2:
  print("SHOULDER",json.dumps(dict(side=side,status="HOLD_no_superior_shoulder_graph")),flush=True);continue
 i0=int(vv[np.argmin(np.linalg.norm(off[vv]-n0,axis=1))]);i1=int(vv[np.argmin(np.linalg.norm(off[vv]-a0,axis=1))])
 g=defaultdict(list)
 for a,b in skinE[np.all(valid[skinE],axis=1)].tolist():
  w=float(np.linalg.norm(off[a]-off[b]));g[a].append((b,w));g[b].append((a,w))
 dist={i0:0.};pr={};heap=[(0.,i0)]
 while heap:
  d0,a=heapq.heappop(heap)
  if d0!=dist[a]:continue
  if a==i1:break
  for b,w in g[a]:
   z=d0+w
   if z<dist.get(b,math.inf):dist[b]=z;pr[b]=a;heapq.heappush(heap,(z,b))
 if i1 not in dist:
  print("SHOULDER",json.dumps(dict(side=side,status="HOLD_disconnected_superior_graph",eligible_vertices=len(vv),direct_anchor_distance_m=float(np.linalg.norm(n0-a0)))),flush=True);continue
 path=[i1]
 while path[-1]!=i0:path.append(pr[path[-1]])
 path=path[::-1]
 P0=np.concatenate([[n0],off[path],[a0]])
 # No duplicate consecutive points; do not reorder or move vertices.
 P0=P0[np.r_[True,np.linalg.norm(np.diff(P0,axis=0),axis=1)>1e-12]]
 route_len=float(np.linalg.norm(np.diff(P0,axis=0),axis=1).sum())
 raw_len=float(np.linalg.norm(np.diff(v[path],axis=0),axis=1).sum())
 record=dict(side=side,selection="maximum_world_up_armhole_anchor_then_neck_lateral",eligible_vertices=len(vv),path_vertices=len(path),direct_anchor_distance_m=float(np.linalg.norm(n0-a0)),body_surface_graph_path_m=raw_len,offset_cloth_line_candidate_m=route_len,connectors_m=[float(np.linalg.norm(n0-off[i0])),float(np.linalg.norm(a0-off[i1]))],
             audit=audit_segments(P0,False,side+"_shoulder_join"),candidate_only=True)
 print("SHOULDER",json.dumps(record,allow_nan=False),flush=True)
 seam_candidates[side]=record
# Necessary top opening lengths for releasable fastening variant only;
# undoing a joined shoulder merges neighboring boundary loops and
# exposes both join edges. Circumference does not establish head passage.
if neckloop is not None and len(arm_options)==2 and len(seam_candidates)==2:
 N0=curve(neckloop);LL={z:curve(q["loop"]) for z,q in arm_options.items()}
 B={z:q["offset_cloth_line_candidate_m"] for z,q in seam_candidates.items()}
 print("DRESS_ENTRY_BUDGET",json.dumps(dict(worn_neck_perimeter_m=N0,head_clearance_envelope_m=headper,worn_neck_requires_head_passage=False,
    conditional_one_open_perimeter_m={z:N0+LL[z]+2*B[z] for z in LL},conditional_both_open_perimeter_m=N0+sum(LL.values())+2*sum(B.values()),
    conditional_panel_width_m=(N0+sum(LL.values()))/2+sum(B.values()),path_placement_certified=False,not_a_cut_pattern=True),allow_nan=False),flush=True)
else:
 print("DRESS_ENTRY_BUDGET",json.dumps(dict(status="HOLD_missing_worn_opening_or_shoulder_route",head_clearance_envelope_m=headper,not_a_cut_pattern=True)),flush=True)
assert initial_report["external_and_material_gate"]
print("RESULT",json.dumps(dict(status="NECESSARY_ONLY_HOLD",lower_initial_state_unchanged=True,neck_selection_not_optimized_for_clearance=True,offset_m=GAP,loft_executed=False,images=0,dynamics=0,wind=0,elapsed_s=time.monotonic()-T_ROUTE),allow_nan=False),flush=True)
