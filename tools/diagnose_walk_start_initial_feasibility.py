"""Actual GNM walking initial placement feasibility; no dynamic simulation.

Fixed authored t=0, same authentic d5b hem-band source and fixed material
rest, unchanged sampled/finite physical gates. No model arrays, asset
downloads, render outputs, network, or changes to the production solver.
Run with Blender 4.3.2 offline from an exact authorized bd97 runtime/pack.
The result is a bounded rigid/graph initial feasibility diagnostic only.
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
checks=[]
def audit(name,v,f,threshold,p=initial):
 t=time.monotonic();rows,summary=FAST.audit(p,F,v,f,threshold)
 # Retain threshold-band / unresolved as non-pass. Summaries only.
 bad=[(i,j,x["contact"],x["clearance"]) for (i,j),x in rows.items() if x["contact"]!="separated" or x["clearance"]!="diagnostic_separated"]
 summary=dict(name=name,clearance_m=threshold,seconds=time.monotonic()-t,**summary,bad_pairs=len(bad),first_5_cloth_contact_only=[(i,contact,status) for i,_j,contact,status in bad[:5]])
 print("CHECK",json.dumps(summary),flush=True);checks.append(summary)
 return rows,summary
skin_rows,skin_summary=audit("actual_skin",skin_vertices,skin_faces,.008)
for x in r["layers"]:
 if x["name"] in ("chiton","chiton_fold","belt","sandals_l","sandals_r"):
  audit(x["name"],x["posed"],x["indices"].reshape(-1,3),.006)
print("PRECHECK",json.dumps({"finite_clear":not any(x["bad_pairs"] for x in checks),"material_clear":bool(np.all((ratio>=.92)&(ratio<=1.08)) and np.all((ar>=.92)&(ar<=1.08)) and abs(areas(initial).sum()/rest_a.sum()-1)<=.001)},allow_nan=False),flush=True)

# Freeze the original posed source and all walk colliders in memory before
# evaluating the genuine previous idle reference. No asset arrays leave.
walk_initial=initial.copy()
walk_surface=surface
walk_normals=seen["normals"].copy()
walk_other=[(x["name"],x["posed"].copy(),x["indices"].reshape(-1,3).copy()) for x in r["layers"] if x["name"] in ("chiton","chiton_fold","belt","sandals_l","sandals_r")]
idle_scene=copy.deepcopy(scene_data);idle_scene["animation"]["clip"]="idle"
character._WIND_STATE={};plant._STATE={}
idle=character.evaluate_character(idle_scene,.36)
assert idle["asset"]["manifest"]["sourceWeightsSha256"]==A["manifest"]["sourceWeightsSha256"]
assert np.linalg.norm(idle["wind_force"])==0
idle_lower=next(x for x in idle["layers"] if x["name"]=="chiton_lower")
assert np.array_equal(idle_lower["indices"].reshape(-1,3),faces_all)
idle_rest=idle_lower["positions"][source_ids].copy()
idle_p=idle_lower["posed"][source_ids].copy()
idle_surface=collide.body_surface(idle["body"],seen["normals"],seen["skin"])
idle_e=edge(idle_rest);idle_a=areas(idle_rest)
idle_ratio=edge(idle_p)/idle_e;idle_ar=areas(idle_p)/idle_a
print("IDLE_SOURCE",json.dumps({"edge_min":float(idle_ratio.min()),"edge_max":float(idle_ratio.max()),"area_min":float(idle_ar.min()),"area_max":float(idle_ar.max()),"total_area_ratio":float(areas(idle_p).sum()/idle_a.sum()),"body_v":collide.penetration_stats(idle_p,idle_surface,.001),"body_e":collide.penetration_stats(idle_p[E].mean(1),idle_surface,0),"body_f":collide.penetration_stats(idle_p[F].mean(1),idle_surface,0),"idle_walk_rest_exact":bool(np.array_equal(idle_rest,rest)),"max_idle_walk_material_position_difference_m":float(np.linalg.norm(idle_rest-rest,axis=1).max()),"max_idle_walk_edge_difference_m":float(np.abs(idle_e-rest_e).max()),"walk_material_area_m2":float(rest_a.sum()),"idle_material_area_m2":float(idle_a.sum()),"idle_to_walk_material_area_ratio":float(idle_a.sum()/rest_a.sum())}),flush=True)
_,idle_skin=audit("idle_reference_skin",idle["body"][skin_source],skin_faces,.008,p=idle_p)
for x in idle["layers"]:
 if x["name"] in ("chiton","chiton_fold","belt","sandals_l","sandals_r"):
  audit("idle_reference_"+x["name"],x["posed"],x["indices"].reshape(-1,3),.006,p=idle_p)

# The idle and walk cut references are not assumed identical; pose
# correctives may change the procedural cut. Do NOT transfer the idle
# cloth. A rigid placement of the SAME fixed walk t0 material reference
# is determined by all 40 actual cut supports, not a fit to knee or wind.
X=rest[:N].astype(np.float64);Y=walk_initial[:N].astype(np.float64)
xc=X.mean(0);yc=Y.mean(0);u,s,vt=np.linalg.svd((X-xc).T@(Y-yc))
if np.linalg.det(u@vt)<0:u[:,-1]*=-1
R=u@vt;shift=yc-xc@R
assert np.linalg.det(R)>0.999999
P64=rest.astype(np.float64)@R+shift
P=P64.astype(np.float32)
pair_i,pair_j=np.triu_indices(N,1)
xd=np.linalg.norm(X[pair_i]-X[pair_j],axis=1);yd=np.linalg.norm(Y[pair_i]-Y[pair_j],axis=1)
pi=int(np.argmax(np.abs(xd-yd)))
pins=np.linalg.norm(P64[:N]-Y,axis=1)
r2=edge(P)/rest_e;ar2=areas(P)/rest_a
print("RIGID",json.dumps({"anchors":N,"anchor_span_singular_values_m2":s.tolist(),"proper_transform_det":float(np.linalg.det(R)),"max_pin_residual_m":float(pins.max()),"rms_pin_residual_m":float(np.sqrt(np.mean(pins*pins))),"max_pairwise_anchor_length_delta_m":float(abs(xd[pi]-yd[pi])),"pair_source_ids":[int(source_ids[pair_i[pi]]),int(source_ids[pair_j[pi]])],"edge_min":float(r2.min()),"edge_max":float(r2.max()),"face_area_min":float(ar2.min()),"face_area_max":float(ar2.max()),"total_area_ratio":float(areas(P).sum()/rest_a.sum()),"max_rest_to_rigid_edge_length_difference_m":float(np.max(abs(rest_e-edge(P)))),"max_rigid_to_original_walk_position_difference_m":float(np.linalg.norm(P-walk_initial,axis=1).max()),"body_v":collide.penetration_stats(P,walk_surface,.001),"body_e":collide.penetration_stats(P[E].mean(1),walk_surface,0),"body_f":collide.penetration_stats(P[F].mean(1),walk_surface,0)}),flush=True)
rigid_contact,rigid_skin=audit("rigid_rest_walk_skin",skin_vertices,skin_faces,.008,p=P)
for name,v,tri in walk_other:audit("rigid_rest_"+name,v,tri,.006,p=P)

# A second view of the SAME initial feasibility problem: all movable
# vertices, original 1120 true edges with <=1.08 extension, and actual
# fixed anchors. A Dijkstra upper length along any anchor-to-vertex path
# bounds Euclidean displacement and outward projection for every vertex.
# This is only a necessary condition for the specified local separating
# support planes, not proof of global cloth infeasibility.
graph=[[] for _ in range(len(rest))]
for (i,j),ell in zip(E,rest_e):
 i=int(i);j=int(j);L=1.08*float(ell);graph[i].append((j,L));graph[j].append((i,L))
D=np.full((N,len(rest)),np.inf);pred=np.full((N,len(rest)),-1,dtype=int)
for r0 in range(N):
 D[r0,r0]=0.;heap=[(0.,r0)]
 while heap:
  d,u0=heapq.heappop(heap)
  if d!=D[r0,u0]:continue
  for v0,L in graph[u0]:
   trial=d+L
   if trial<D[r0,v0]:D[r0,v0]=trial;pred[r0,v0]=u0;heapq.heappush(heap,(trial,v0))
assert np.isfinite(D).all()
anchor_dist=np.linalg.norm(Y[:,None]-Y[None,:],axis=2)
anchor_deficit=anchor_dist-D[:,:N]
byface={}
for i,j in skin_rows:
 if skin_rows[i,j]["contact"]=="strict_interior_cross":
  byface.setdefault(i,[]).append(j)
assert sum(len(js) for js in byface.values())==skin_summary["contact_counts"]["strict_interior_cross"]
witnesses=[];margins=[];cancelled=0
for ci,js in byface.items():
 tr=skin_vertices[skin_faces[js]].astype(np.float64)
 n=walk_normals[skin_idx[js]].astype(np.float64).mean(1)
 area=np.linalg.norm(np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0]),axis=1)
 direction=np.sum(n*area[:,None],axis=0);nn=float(np.linalg.norm(direction))
 if nn<1e-12:
  cancelled+=1;continue
 direction/=nn
 h=float(np.max(tr@direction))+.008
 for vi in F[ci]:
  vi=int(vi)
  upper=Y@direction+D[:,vi]
  anch=int(np.argmin(upper));deficit=h-float(upper[anch])
  margins.append(float(deficit))
  if deficit>1e-5:
   path=[vi]
   while path[-1]!=anch:
    path.append(int(pred[anch,path[-1]]))
    assert len(path)<=len(rest) and path[-1]>=0
   witnesses.append(dict(cloth_face=int(ci),cloth_source_id=int(source_ids[vi]),anchor_source_id=int(source_ids[anch]),support_skin_face_count=len(js),path_source_ids=[int(source_ids[x]) for x in path[::-1]],required_projection_m=float(h-Y[anch]@direction),path_upper_m=float(D[anch,vi]),deficit_m=float(deficit)))
print("GRAPH",json.dumps({"v":len(rest),"edges":len(E),"fixed_anchors":N,"strict_hit_cloth_faces":len(byface),"cancelled_plane_normal":cancelled,"conditional_plane_vertex_tests":len(margins),"max_fixed_anchor_graph_deficit_m":float(anchor_deficit.max()),"positive_witnesses":len(witnesses),"max_conditional_support_deficit_m":max(margins) if margins else None,"worst_witness":max(witnesses,key=lambda x:x["deficit_m"]) if witnesses else None}),flush=True)
# Check one actual strict crossing against independent unfused scalar classifier.
key=next(k for k,v in skin_rows.items() if v["contact"]=="strict_interior_cross")
i,j=key
scalar=FBASE.classify(walk_initial[F[i]],skin_vertices[skin_faces[j]],.008,0)
assert scalar["contact"]=="strict_interior_cross" and scalar["distance_m"]==0
assert all(scalar[k]==skin_rows[key][k] for k in ("contact","clearance","strict_witnesses","boundary_witnesses","topology"))
print("SCALAR_WITNESS",json.dumps({"cloth_face":i,"classification":scalar}),flush=True)
rigid_clear=all(x["bad_pairs"]==0 for x in checks if x["name"].startswith("rigid_rest_"))
rigid_material=bool(np.all((r2>=.92)&(r2<=1.08)) and np.all((ar2>=.92)&(ar2<=1.08)) and abs(areas(P).sum()/rest_a.sum()-1)<=.001)
rigid_signed=(collide.penetration_stats(P,walk_surface,.001)[0]==0 and collide.penetration_stats(P[E].mean(1),walk_surface,0)[0]==0 and collide.penetration_stats(P[F].mean(1),walk_surface,0)[0]==0)
eligible=bool(rigid_clear and rigid_material and rigid_signed and pins.max()<=1e-6)
print("VERDICT",json.dumps({"adopt":False,"rigid_initial_dynamic_eligible":eligible,"wind_arms_executed":0,"rigid_contact_clear":rigid_clear,"rigid_material_clear":rigid_material,"rigid_signed_clear":rigid_signed,"rigid_pin_1um":bool(pins.max()<=1e-6),"reason":"actual initial placement feasibility only; further dynamic comparison not authorized by a failed start"}),flush=True)
