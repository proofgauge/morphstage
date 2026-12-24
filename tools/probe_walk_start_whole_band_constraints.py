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

# One predeclared candidate, no parameter search. All non-pins can move.
# Linearization is a proposal only. The independent exact finite/material
# post-check never reads the optimizer slack as a pass.
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree
T0=time.monotonic()
ROUNDS=12
STEP_MM=20.
LP_TIME_LIMIT=4.
SEARCH_BUDGET_SECONDS=120.
EDGE_LO,EDGE_HI=.92,1.08
FACE_LO,FACE_HI=.92,1.08
TOTAL_TOL=.001
GAP_BODY=.008
GAP_LAYER=.006
PIN=initial[:N].astype(np.float64)
P=initial.astype(np.float64)
VAR=3*(len(P)-N)
# Same archived source and original material lengths, no redraw/morph.
obs=[("skin",skin_vertices,skin_faces,GAP_BODY,seen["normals"][skin_idx].astype(float).mean(1))]
for x in r["layers"]:
 if x["name"] in ("chiton","chiton_fold","belt","sandals_l","sandals_r"):
  vv=x["posed"].astype(np.float64);ff=x["indices"].reshape(-1,3)
  tri=vv[ff];norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
  ll=np.linalg.norm(norm,axis=1)
  norm=np.divide(norm,ll[:,None],out=np.zeros_like(norm),where=ll[:,None]>0)
  obs.append((x["name"],vv,ff,GAP_LAYER,norm))
tree=cKDTree(surface.points.astype(float))
# Full V/E/F proxy sample constraints. Preserve the original signed proxy
# acceptance (checked independently below); finite 8mm is additional.
samp_ids=np.concatenate([np.repeat(np.arange(len(P))[:,None],3,axis=1),
     np.concatenate([E,E[:,1:2]],axis=1),F])
samp_w=np.concatenate([np.tile([1.,0.,0.],(len(P),1)),
     np.tile([.5,.5,0.],(len(E),1)),np.tile([1/3]*3,(len(F),1))])
assert samp_ids.shape==(len(P)+len(E)+len(F),3)

# LP dimensionless slack s equals one material tolerance width or one
# clearance threshold. The first stage minimizes s; the second minimizes
# the sum of absolute displacements for that residual, in millimetres.
# Pin variables do not exist in the optimization.
class Rows:
 def __init__(self):
  self.row=[];self.col=[];self.val=[];self.b=[]
 def add(self,ids,vec,rhs,relax=True):
  idx=len(self.b);self.b.append(float(rhs))
  for i,g in zip(ids,vec):
   if i<N:continue
   assert np.isfinite(g).all()
   for k,z in enumerate(g):
    if z!=0:self.row.append(idx);self.col.append(3*(int(i)-N)+k);self.val.append(float(z))
  if relax:self.row.append(idx);self.col.append(VAR);self.val.append(-1.)
 def raw(self,cols,vals,rhs):
  idx=len(self.b);self.b.append(float(rhs))
  for k,v in zip(cols,vals): self.row.append(idx);self.col.append(k);self.val.append(v)
 def matrix(self,cols):
  return coo_matrix((self.val,(self.row,self.col)),shape=(len(self.b),cols)).tocsr()

def stats(p):
 q=p.astype(np.float32)
 er=edge(q)/rest_e;ar=areas(q)/rest_a
 body=[collide.penetration_stats(q,surface,.001),
       collide.penetration_stats(q[E].mean(1),surface,0),
       collide.penetration_stats(q[F].mean(1),surface,0)]
 ta=float(areas(q).sum()/rest_a.sum())
 return dict(edge_min=float(er.min()),edge_max=float(er.max()),
   edge_outside=int(np.sum((er<EDGE_LO)|(er>EDGE_HI))),
   face_area_min=float(ar.min()),face_area_max=float(ar.max()),
   area_outside=int(np.sum((ar<FACE_LO)|(ar>FACE_HI))),
   total_area_ratio=ta,pin_exact=bool(np.array_equal(q[:N],initial[:N])),
   max_displacement_m=float(np.linalg.norm(q-initial,axis=1).max()),
   signed_v_e_f=body,material_pass=bool(np.all((er>=EDGE_LO)&(er<=EDGE_HI)) and np.all((ar>=FACE_LO)&(ar<=FACE_HI)) and abs(ta-1)<=TOTAL_TOL),
   signed_pass=not any(x[0] for x in body))
def query(p):
 q=p.astype(np.float32)
 active=[];report=[]
 for name,v,f,gap,ns in obs:
  rr,summary=FAST.audit(q,F,v,f,gap)
  byface={}
  for (i,j),row in rr.items():
   if row["contact"]!="separated" or row["clearance"]!="diagnostic_separated":
    byface.setdefault(i,[]).append(j)
  pair_count=sum(map(len,byface.values()))
  report.append(dict(name=name,clearance_m=gap,pairs=summary["checked_pairs"],bad_pairs=pair_count,strict=summary["contact_counts"].get("strict_interior_cross",0),band=summary["clearance_counts"].get("threshold_band",0),faces=len(byface),unresolved_contact=summary["clearance_counts"].get("unresolved_contact",0)))
  active.append((name,v,f,gap,ns,byface))
 return active,report
def geometry_rows(p,active):
 rr=Rows()
 # Every true edge: exact Euclidean length ratio linearized in current
 # direction. Upper AND lower bounds, all material edges, not springs.
 delta=p[E[:,1]]-p[E[:,0]]
 length=np.linalg.norm(delta,axis=1)
 if np.any(length<1e-12):raise ValueError("degenerate edge")
 for ids,d,L,L0 in zip(E,delta,length,rest_e):
  g=d/L*.001/(L0*.08)
  v=L/L0
  rr.add(ids,[-g,g],(EDGE_HI-v)/.08)
  rr.add(ids,[g,-g],(v-EDGE_LO)/.08)
 # Per-triangle area: analytic gradient of |cross|/2; total material
 # area is an additional separate constraint, not average face error.
 q=p[F];na=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);mag=np.linalg.norm(na,axis=1)
 if np.any(mag<1e-12):raise ValueError("degenerate face")
 n=na/mag[:,None];gb=.5*np.cross(q[:,2]-q[:,0],n);gc=.5*np.cross(n,q[:,1]-q[:,0]);ga=-gb-gc
 grad=np.stack([ga,gb,gc],axis=1);aa=.5*mag;total_grad=np.zeros_like(p)
 for ids,g,a,a0 in zip(F,grad,aa,rest_a):
  z=g*.001/(a0*.08);v=a/a0
  rr.add(ids,z,(FACE_HI-v)/.08)
  rr.add(ids,-z,(v-FACE_LO)/.08)
  np.add.at(total_grad,ids,g)
 v=aa.sum()/rest_a.sum();z=total_grad*.001/(rest_a.sum()*TOTAL_TOL)
 rr.add(np.arange(len(p)),z,(1+TOTAL_TOL-v)/TOTAL_TOL)
 rr.add(np.arange(len(p)),-z,(v-(1-TOTAL_TOL))/TOTAL_TOL)
 # For each cloth face with actual finite contact or unresolved clearance:
 # one coherent support normal, requiring every corner beyond the
 # associated obstacle triangles. A sufficient local plane test but
 # not a necessary test for arbitrary curved/concave contact. The skin
 # normals preserve the actual outward orientation. Other garment
 # normals use the side nearest the current cloth centroid.
 constraint_planes=0;cancelled=0
 for name,v,f,gap,ns,byface in active:
  for i,js in byface.items():
   B=v[f[js]].astype(float);bn=np.asarray(ns[js],float)
   w=np.linalg.norm(np.cross(B[:,1]-B[:,0],B[:,2]-B[:,0]),axis=1)
   if name!="skin":
    side=np.einsum("ij,ij->i",bn,p[F[i]].mean(0)-B.mean(1))
    bn=bn*np.where(side>=0,1.,-1.)[:,None]
   direction=np.sum(bn*w[:,None],axis=0);nn=np.linalg.norm(direction)
   if nn<1e-12:cancelled+=1;continue
   direction/=nn;h=float(np.max(B@direction))+gap+2*FBASE.DISTANCE_BAND
   for vi in F[i]:
    rr.add([vi],[-direction*.001/gap],(p[vi]@direction-h)/gap)
   constraint_planes+=1
 # Also constrain signed-inside proxy samples, including any deep
 # interior point that does not itself yield a finite crossing.
 samples=np.sum(p[samp_ids]*samp_w[:,:,None],axis=1)
 d,index=tree.query(samples,distance_upper_bound=collide.SEARCH_RADIUS)
 inside_count=0
 for ids,weights,x,dist,idx in zip(samp_ids,samp_w,samples,d,index):
  if not np.isfinite(dist):continue
  n=surface.normals[idx].astype(float);ll=np.linalg.norm(n)
  if ll<1e-12:raise ValueError("undefined actual skin normal")
  n/=ll
  # This is an additional guide only, not a replacement of any original
  # finite or signed clinical gate. Activate on signed negative/inside.
  signed=(x-surface.points[idx])@n
  if signed>=0:continue
  rr.add(ids,-weights[:,None]*n*.001/GAP_BODY,(signed-GAP_BODY)/GAP_BODY)
  inside_count+=1
 return rr,dict(planes=constraint_planes,cancelled=cancelled,signed_inside_guides=inside_count,rows=len(rr.b))
def pass_all(material,rep):
 return material["material_pass"] and material["signed_pass"] and material["pin_exact"] and all(x["bad_pairs"]==0 for x in rep)
def report(k,p,material,rep,lp):
 print("ITER",json.dumps(dict(k=k,elapsed_s=time.monotonic()-T0,material=material,finite=rep,lp=lp,old_gates_pass=pass_all(material,rep)),allow_nan=False),flush=True)
mat=stats(P);active,rep=query(P);report(0,P,mat,rep,None)
history=[(mat,rep)]
stop="iterations"
for k in range(1,ROUNDS+1):
 if pass_all(mat,rep):stop="all_original_static_gates";break
 if time.monotonic()-T0>SEARCH_BUDGET_SECONDS:stop="time_budget";break
 rr,rc=geometry_rows(P,active)
 c=np.zeros(VAR+1);c[VAR]=1.
 bounds=[(-STEP_MM,STEP_MM)]*VAR+[(0,None)]
 # Explicit CPU/time bounds. No physical coefficients/unknown forces.
 # HiGHS threads=1 is forwarded by SciPy, not a new dependency.
 import warnings
 with warnings.catch_warnings():
  warnings.filterwarnings("ignore",message="Unrecognized options detected.*")
  sol=linprog(c,A_ub=rr.matrix(VAR+1),b_ub=np.array(rr.b),bounds=bounds,method="highs",options={"time_limit":LP_TIME_LIMIT,"threads":1})
 if not sol.success:
  print("LP_STOP",json.dumps(dict(k=k,phase=1,status=int(sol.status),message=str(sol.message),rows=rc)),flush=True)
  stop="primary_lp_not_solved";break
 sopt=float(sol.x[VAR]);assert np.isfinite(sopt)
 # Lexicographic tie-break: minimum L1 step at fixed primary optimum.
 # The 1e-6 tolerance is only LP slack comparison, never a test tolerance.
 for i in range(VAR):
  rr.raw([i,VAR+1+i],[1.,-1.],0.)
  rr.raw([i,VAR+1+i],[-1.,-1.],0.)
 bounds2=bounds[:VAR]+[(0,sopt+1e-6)]+[(0,STEP_MM)]*VAR
 c2=np.zeros(2*VAR+1);c2[VAR+1:]=1.
 with warnings.catch_warnings():
  warnings.filterwarnings("ignore",message="Unrecognized options detected.*")
  tie=linprog(c2,A_ub=rr.matrix(2*VAR+1),b_ub=np.array(rr.b),bounds=bounds2,method="highs",options={"time_limit":LP_TIME_LIMIT,"threads":1})
 if not tie.success:
  print("LP_STOP",json.dumps(dict(k=k,phase=2,status=int(tie.status),message=str(tie.message),sopt=sopt,rows=rc)),flush=True)
  stop="tie_lp_not_solved";break
 dp=tie.x[:VAR].reshape(-1,3)*.001
 assert np.isfinite(dp).all() and float(np.abs(dp).max())<=STEP_MM*.001+1e-7
 P[N:]+=dp;assert np.array_equal(P[:N],PIN)
 # Stored float32 output, as in the actual source. Material and finite
 # checks are rerun on exactly this storage, not the linearized design.
 P=P.astype(np.float32).astype(np.float64)
 mat=stats(P);active,rep=query(P)
 history.append((mat,rep))
 report(k,P,mat,rep,dict(**rc,min_slack=sopt,tie_slack=float(tie.x[VAR]),max_axis_step_m=float(np.abs(dp).max()),l1_step_m=float(np.abs(dp).sum())))
# Whole original lower garment (520 coordinates): the retained upper
# rows and pinned boundary stay exact. Do not impose a fake 6mm gap
# between intentionally connected triangles, nor invent fabric thickness.
def self_contact(p):
 full=lower["posed"].copy()
 full[source_ids]=p.astype(np.float32)
 assert np.array_equal(full[:first+N],lower["posed"][:first+N])
 rr,summary=FAST.audit(full,faces_all,full,faces_all,0.,same_mesh=True)
 unrel=[row for row in rr.values() if row["shared"]==0 and (row["contact"]!="separated" or row["clearance"]!="diagnostic_separated")]
 extra=[row for row in rr.values() if row["shared"] and row["topology"] in ("duplicate","shared_edge_extra_overlap","shared_vertex_extra_overlap")]
 from collections import Counter
 return dict(pair_count=len(rr),unrelated_unresolved_or_contact=len(unrel),unrelated_classes=dict(Counter(x["contact"] for x in unrel)),shared_extra=len(extra),shared_extra_classes=dict(Counter(x["topology"] for x in extra)),shared_vertex_or_edge_unresolved=sum(x["topology"] in ("shared_vertex_unresolved","shared_edge_unresolved") for x in rr.values()))
pre_self=self_contact(initial);post_self=self_contact(P)
all_orig=pass_all(mat,rep)
self_gate=(post_self["unrelated_unresolved_or_contact"]==0 and post_self["shared_extra"]==0)
# Shared-vertex boundary continuation is a separate unresolved numerical
# class; retain the count and do not certify complete fabric thickness.
print("SELF",json.dumps(dict(original=pre_self,candidate=post_self),allow_nan=False),flush=True)
print("RESULT",json.dumps(dict(stop=stop,completed_steps=len(history)-1,initial_old_gates_pass=pass_all(*history[0]),final_old_gates_pass=all_orig,additional_self_gate=self_gate,eligible_for_dynamic_research=bool(all_orig and self_gate),wind_arms_executed=0,main_modified=False,adopt=False,total_elapsed_s=time.monotonic()-T0),allow_nan=False),flush=True)
