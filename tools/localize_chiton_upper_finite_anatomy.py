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
walk_collision_normals=seen["normals"].copy()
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

from collections import Counter,defaultdict
from fractions import Fraction as Q
EXACT=load_verified_idle_tool("probe_triangle_linear_clearance","f4c1e472ea62aaf558a54f3b6f82bb769ac2397a")
# This exact old physical chiton shell is byte-identical to the
# previous single-chart candidate's underlying geometry; chart metadata
# has no bearing on these anatomical distance diagnostics.
T_LOCAL=time.monotonic()
skin_weight=A["skin_weight"];skin_index=A["skin_index"]
joint_names=A["manifest"]["jointNames"]
def dominant_joint(ids):
 w=np.zeros(len(joint_names),dtype=float)
 np.add.at(w,skin_index[ids].ravel(),skin_weight[ids].astype(float).ravel())
 return str(joint_names[int(np.argmax(w))])
def region(name):
 n=name.lower()
 side="left" if n.startswith("left") else "right" if n.startswith("right") else ""
 if "shoulder" in n or "clav" in n:return side+"_shoulder"
 if "elbow" in n or "forearm" in n:return side+"_forearm"
 if "arm" in n and side:return side+"_upper_arm"
 if any(k in n for k in ("hand","wrist","finger","thumb","index","middle","ring","pinky")) and side:return side+"_hand"
 if any(k in n for k in ("leg","knee","foot","toe","ankle")) and side:return side+"_leg"
 if "spine" in n or "chest" in n:return "torso"
 if "hip" in n or "pelvis" in n:return "pelvis"
 if "neck" in n:return "neck"
 if any(k in n for k in ("head","jaw","eye")):return "head"
 return "other"
# Actual body-skin source graph. No raw source coordinates/IDs exported.
adj=defaultdict(set)
for tri in skin_idx.tolist():
 for i,j in ((tri[0],tri[1]),(tri[1],tri[2]),(tri[2],tri[0])):
  adj[i].add(j);adj[j].add(i)
def qstats(v):
 v=np.asarray(v,float)
 return dict(min=float(v.min()),median=float(np.median(v)),p95=float(np.quantile(v,.95)),max=float(v.max())) if len(v) else None
def area(p,t):
 q=p[t].astype(float)
 return np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)*.5
def mesh_graph(layer,raw,res):
 f=layer["indices"].reshape(-1,3)
 e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1);E0,count=np.unique(e,axis=0,return_counts=True)
 n=len(layer["positions"]);g=[set() for _ in range(n)]
 for i,j in E0.tolist():g[i].add(j);g[j].add(i)
 remaining=set(range(n));components=[]
 while remaining:
  u=remaining.pop();todo=[u];s=1
  while todo:
   for v in g[todo.pop()]:
    if v in remaining:remaining.remove(v);todo.append(v);s+=1
  components.append(s)
 b=E0[count==1];deg=np.bincount(b.ravel(),minlength=n);bd=Counter(deg[deg>0].tolist())
 # A degree-two boundary component is a loop; other components are
 # irregular/higher-valence and cannot be called an authored sewn hem.
 bg=defaultdict(set)
 for i,j in b.tolist():bg[i].add(j);bg[j].add(i)
 rem=set(bg);loops=[];irregular=[]
 p=layer["positions"].astype(float)
 while rem:
  u=rem.pop();todo=[u];nodes=[u]
  while todo:
   for v in bg[todo.pop()]:
    if v in rem:rem.remove(v);todo.append(v);nodes.append(v)
  ls=sum(np.linalg.norm(p[i]-p[j]) for i in nodes for j in bg[i])/2
  (loops if all(len(bg[i])==2 for i in nodes) else irregular).append((len(nodes),float(ls)))
 def el(x):return np.linalg.norm(x[E0[:,1]].astype(float)-x[E0[:,0]].astype(float),axis=1)
 L=el(p);Ar=area(p,f);assert L.min()>0 and Ar.min()>0
 def ratios(x):
  er=el(x)/L;ar=area(x,f)/Ar
  return dict(edge_ratio=qstats(er),edge_outside=int(np.sum((er<.92)|(er>1.08))),face_area_ratio=qstats(ar),face_area_outside=int(np.sum((ar<.92)|(ar>1.08))),total_area_ratio=float(area(x,f).sum()/Ar.sum()))
 return dict(vertices=n,faces=len(f),edges=len(E0),components=sorted(components,reverse=True),
     euler=n-len(E0)+len(f),boundary_edges=len(b),nonmanifold_edges=int(np.sum(count>2)),boundary_degree=dict(bd),
     boundary_loops=sorted(loops,reverse=True),irregular_boundary_components=sorted(irregular,reverse=True),
     rest_area_m2=float(Ar.sum()),rest_edge_m=qstats(L),raw=ratios(raw),resolved=ratios(res))
def as_exact(t):
 return tuple(tuple(Q.from_float(float(x))*1000 for x in v) for v in t)
def inspect(ev,normals,tag):
 lay=next(x for x in ev["layers"] if x["name"]=="chiton")
 lower_rank=[x["name"] for x in ev["layers"] if collide.garment_rank(x["name"]) is not None and collide.garment_rank(x["name"])<collide.garment_rank("chiton") and collide.stays_under_outer(x["name"])]
 assert not lower_rank
 res=collide.resolve_garment_collisions(ev["body"],normals,A["masks"]["skin"],[lay],ev["joints"],joint_names)[0]
 pp=res["posed"];f=res["indices"].reshape(-1,3);src=res["sources"];body=ev["body"];bs=body[skin_source]
 g=collide.source_gaps(pp,body,normals,src)
 rows,summary=FAST.audit(pp,f,bs,skin_faces,.008)
 bad={key:value for key,value in rows.items() if value["contact"]!="separated" or value["clearance"]!="diagnostic_separated"}
 keys=sorted(bad)
 assert keys
 face_sources=src[f];f_joint=[dominant_joint(ids) for ids in face_sources]
 b_joint={j:dominant_joint(skin_idx[j]) for j in set(j for i,j in keys)}
 near={}
 def relation(i,j):
  x=set(face_sources[i].tolist());y=set(skin_idx[j].tolist());n=len(x&y)
  if n:return "same_source_face" if n==3 else "shared_source_edge" if n==2 else "shared_source_vertex"
  if i not in near:
   h1=set().union(*(adj[v] for v in x));h2=set().union(*(adj[v] for v in h1))
   near[i]=(h1,h2)
  h1,h2=near[i]
  return "one_hop_source_neighbor" if y&h1 else "two_hop_source_neighbor" if y&h2 else "nonlocal_source_graph"
 # Complete VF/EE family comparison on these actual finite diagnostic
 # bad pairs in float64, independently spot check exact rational.
 II,JJ=np.asarray(keys,dtype=int).T
 AA=pp[f[II]].astype(float);BB=bs[skin_faces[JJ]].astype(float)
 na=np.cross(AA[:,1]-AA[:,0],AA[:,2]-AA[:,0]);nb=np.cross(BB[:,1]-BB[:,0],BB[:,2]-BB[:,0]);a2=FAST.dot(na,na);b2=FAST.dot(nb,nb)
 vf=np.full(len(keys),np.inf);ee=vf.copy()
 for k in range(3):
  vf=np.minimum(vf,FAST.point_triangle2(AA[:,k],BB,nb,b2))
  vf=np.minimum(vf,FAST.point_triangle2(BB[:,k],AA,na,a2))
 for i,j in FBASE.EDGES:
  for k,l in FBASE.EDGES:
   d,_=FAST.segment_segment2(AA[:,i],AA[:,j],BB[:,k],BB[:,l]);ee=np.minimum(ee,d)
 # Same computed squared distance must explain each disjoint bad pair.
 dis=np.array([bad[x]["contact"]=="separated" for x in keys])
 computed=np.sqrt(np.maximum(0,np.minimum(vf,ee)))
 rd=np.asarray([bad[x]["distance_m"] if bad[x]["distance_m"] is not None else np.nan for x in keys])
 assert np.isfinite(rd).all(),"unresolved non-distance classification"
 diff=float(np.max(abs(computed[dis]-rd[dis]),initial=0.));assert diff<1e-10,diff
 def fam(k):
  if not dis[k]:return "edge_face_intersection" if bad[keys[k]]["contact"]=="strict_interior_cross" else "contact_or_unresolved"
  return "tie" if abs(vf[k]-ee[k])<=1e-13 else ("VF" if vf[k]<ee[k] else "EE")
 classes=Counter();by_region={};by_relation=defaultdict(list);all_source_gap_ok=0
 for k,(i,j) in enumerate(keys):
  fc=region(f_joint[i]);bc=region(b_joint[j]);rr=relation(i,j)
  # Near-equal features are an explicitly ambiguous diagnostic family,
  # not forced VF/EE winner. Independent exact witnesses below.
  feature=fam(k)
  classes[feature]+=1;by_relation[rr].append(rd[k])
  gg=bool(np.all(g[f[i]]>=.008-1e-4));all_source_gap_ok+=int(gg)
  label=fc+" -> "+bc
  z=by_region.setdefault(label,dict(pairs=0,cloth_faces=set(),skin_faces=set(),d=[],relations=Counter(),features=Counter(),source_gap_ok=0,joints=Counter()))
  z["pairs"]+=1;z["cloth_faces"].add(i);z["skin_faces"].add(j);z["d"].append(rd[k]);z["relations"][rr]+=1;z["features"][feature]+=1;z["source_gap_ok"]+=int(gg);z["joints"][f_joint[i]+" -> "+b_joint[j]]+=1
 # Exact full-triangle independent witnesses: worst pair per dominant
 # relation/region, up to twelve, plus actual feature families. IDs
 # remain in local computation; publish only aggregate geometry.
 select=[]
 for label,z in sorted(by_region.items(),key=lambda kv:-kv[1]["pairs"])[:6]:
  kk=min((k for k,(i,j) in enumerate(keys) if region(f_joint[i])+" -> "+region(b_joint[j])==label),key=lambda k:rd[k]);select.append(kk)
 for rel in sorted(by_relation):
  kk=min((k for k,(i,j) in enumerate(keys) if relation(i,j)==rel),key=lambda k:rd[k]);select.append(kk)
 for typ in ("VF","EE","tie","edge_face_intersection","contact_or_unresolved"):
  z=[k for k in range(len(keys)) if fam(k)==typ]
  if z:select.append(min(z,key=lambda k:rd[k]))
 witness=[]
 for k in list(dict.fromkeys(select))[:16]:
  i,j=keys[k]
  q=EXACT.distance2(as_exact(AA[k]),as_exact(BB[k]))
  d2,feat,vfs,ees=q
  d=math.sqrt(float(d2))*.001
  assert abs(d-rd[k])<1e-10,(d,rd[k],feat)
  witness.append(dict(cloth_region=region(f_joint[i]),body_region=region(b_joint[j]),relation=relation(i,j),exact_feature=feat,distance_m=d,vf_m=math.sqrt(float(vfs))*.001,ee_m=math.sqrt(float(ees))*.001,source_gap_min_m=float(g[f[i]].min())))
 groups=[]
 for label,z in sorted(by_region.items(),key=lambda kv:-kv[1]["pairs"]):
  groups.append(dict(region_pair=label,pairs=z["pairs"],cloth_faces=len(z["cloth_faces"]),skin_faces=len(z["skin_faces"]),distance_m=qstats(z["d"]),relation=dict(z["relations"]),feature=dict(z["features"]),source_gap_ok=z["source_gap_ok"],dominant_joints=dict(z["joints"].most_common(4))))
 result=dict(tag=tag,summary=summary,bad_pairs=len(keys),unique_cloth_faces=len(set(i for i,j in keys)),unique_skin_faces=len(set(j for i,j in keys)),
      skin_distance_m=qstats(rd),source_gap_m=qstats(g),source_gaps_below_8mm=int(np.sum(g<.008)),source_gaps_below_7_9mm=int(np.sum(g<.0079)),bad_pairs_all_three_vertices_source_gap_ok=all_source_gap_ok,
      relation={k:dict(count=len(v),distance_m=qstats(v)) for k,v in by_relation.items()},vf_ee_family=dict(classes),float_feature_distance_max_delta_m=diff,regions=groups,exact_witnesses=witness,
      material=mesh_graph(lay,lay["posed"],pp))
 print("LOCALIZATION",json.dumps(result,allow_nan=False),flush=True)
 return dict(ev=ev,normals=normals,layer=res,raw=lay,bad=bad,f_joint=f_joint,source_gaps=g,regions=groups)
idle_loc=inspect(idle,seen["normals"].copy(),"idle_setup_resolved_source_shell")
walk_loc=inspect(r,walk_collision_normals,"walk_t0_resolved_source_shell")
a=idle_loc["layer"];b=walk_loc["layer"];v,ia,ib=np.intersect1d(a["sources"],b["sources"],assume_unique=True,return_indices=True)
da=a["posed"][ia]-idle["body"][v];db=b["posed"][ib]-r["body"][v];drel=np.linalg.norm(db-da,axis=1)
groups=defaultdict(list)
for i,s in enumerate(v.tolist()):groups[region(dominant_joint(np.array([s],dtype=int)))].append(float(drel[i]))
print("RELATIVE",json.dumps(dict(common_source_vertex_count=len(v),old_setup_vertices=len(a["sources"]),walk_vertices=len(b["sources"]),same_material_source_vertex_endpoint_motion_only=True,relative_world_offset_change_m=qstats(drel),regions={k:qstats(x) for k,x in groups.items()},note="endpoint differences, not linear or causally time-aligned motion"),allow_nan=False),flush=True)
print("LOCALIZATION_DONE",json.dumps(dict(wind=0, elapsed_s=time.monotonic()-T_LOCAL)),flush=True)
