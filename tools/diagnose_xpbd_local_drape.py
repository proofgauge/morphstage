"""Local-only finite-segment sliding drape feasibility on the authentic GNM hem band.

Explicit diagnostic, not a production garment or a passing full-body simulation.
No disk cloth cache or geometry/array output. Optional private local diagnostic PNG.
Run from exact bd97 checkout root with existing verified official GNM pack.
"""
import bpy,numpy as np,sys,json,time,math,hashlib
from pathlib import Path
from mathutils import Vector
import argparse,os,stat
ROOT=Path.cwd().resolve()
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--local-render-dir', type=Path, help='Optional previously authorized private directory outside checkout')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
render_path=None
if args.local_render_dir is not None:
 render_dir=args.local_render_dir.resolve()
 if not render_dir.is_dir() or ROOT==render_dir or ROOT in render_dir.parents or stat.S_IMODE(render_dir.stat().st_mode)&0o077:
  parser.error('Use a pre-created private (0700) local directory outside source checkout')
 render_path=render_dir/'xpbd-local-drape-feasibility.png'
 if render_path.exists() or render_path.is_symlink():parser.error('Never overwrite a diagnostic output')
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
scene_data=load_scene(Path("presets/studio_turntable.json"))
scene_data["character"]["outfit"]="greek_chiton"
scene_data["character"]["wardrobe"]={"modesty_mode":"youtube_safe","fabric":"linen"}
scene_data["animation"]["clip"]="idle"
scene_data["wind"]={"strength":0.,"direction_deg":40.,"gust":0.,"turbulence":0.}
seen={}
def observe(body,normals,skin,layers,joints,names):
 seen["body"]=body.copy();seen["skin"]=np.asarray(skin,bool);seen["normals"]=normals.copy()
 return layers
character.resolve_garment_collisions=observe;character._WIND_STATE={};plant._STATE={}
r=character.evaluate_character(scene_data,.36);A=r["asset"]
assert A["manifest"]["sourceWeightsSha256"]=="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
assert (A['manifest']['vertexCount'],A['manifest']['triangleCount'],A['manifest']['jointCount'])==(37105,74000,64)
assert r["wardrobe"]["modesty_mode"]=="youtube_safe"
np.testing.assert_array_equal(r["body"],seen["body"])
lower=next(x for x in r["layers"] if x["name"]=="chiton_lower")
N=SPEC["segments"];assert N==40 and SPEC["stacks"]==12
# Authentic submesh, not a newly generated synthetic cloth. Original source
# vertex IDs and original topology restricted to complete faces.
first=3*N;source_ids=np.arange(first,len(lower["posed"]),dtype=np.int32)
faces_all=lower["indices"].reshape(-1,3)
kept=faces_all[np.all(faces_all>=first,axis=1)]
F=kept.astype(np.int32)-first
rest=lower["positions"][source_ids].copy();initial=lower["posed"][source_ids].copy()
assert len(initial)==400 and len(F)==720
E=np.unique(np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),axis=1),axis=0)
el=lambda x:np.linalg.norm(x.astype(np.float64)[E[:,0]]-x.astype(np.float64)[E[:,1]],axis=1)
rest_e=el(rest);assert np.all(rest_e>0)
skin_idx=A["parts"].get("skin",A["parts"].get("idx_skin")).reshape(-1,3).astype(np.int32)
assert np.all(seen["skin"][skin_idx])
skin_source=np.unique(skin_idx);skin_map=np.full(len(r["body"]),-1,dtype=np.int32);skin_map[skin_source]=np.arange(len(skin_source))
skin_faces=skin_map[skin_idx]
assert np.array_equal(skin_source[skin_faces],skin_idx)
skin_vertices=r["body"][skin_source].copy()
surface=collide.body_surface(r["body"],seen["normals"],seen["skin"])
source_group=[x for x in r["layers"] if x["name"] in ("chiton","chiton_fold","belt","sandals_l","sandals_r")]
area=float(np.linalg.norm(np.cross(rest[F[:,1]]-rest[F[:,0]],rest[F[:,2]]-rest[F[:,0]]),axis=1).sum()/2)
mass=.18*area/len(rest) # declared experiment assumption 0.18 kg/m2, not measured linen
# Scalar mesh-material audit, independently checked on the same real rest.
r64=rest.astype(np.float64)
ta=np.linalg.norm(np.cross(r64[F[:,1]]-r64[F[:,0]],r64[F[:,2]]-r64[F[:,0]]),axis=1)/2
va=np.zeros(len(rest));np.add.at(va,F.reshape(-1),np.repeat(ta/3,3))
src=E+first;aa,bb=src[:,0],src[:,1]
ring=aa//N==bb//N;longitudinal=aa%N==bb%N;diagonal=~ring & ~longitudinal
quantiles=lambda values:np.quantile(values,[0,.05,.5,.95,1]).tolist()
print("MORPHSTAGE_CLOTH_REST_MESH",json.dumps({"ring_edge_mm":quantiles(rest_e[ring]*1000),"longitudinal_edge_mm":quantiles(rest_e[longitudinal]*1000),"diagonal_edge_mm":quantiles(rest_e[diagonal]*1000),"vertex_tributary_area_mm2":quantiles(va*1e6),"uniform_vs_area_mass_ratio":quantiles(va.mean()/va)},allow_nan=False),flush=True)
def metrics(p):
 ratio=el(p)/rest_e
 return {"pin_max_mm":float(np.linalg.norm(p[:N]-initial[:N],axis=1).max()*1000),"edge_min":float(ratio.min()),"edge_max":float(ratio.max()),"n_over":int((ratio>1.08).sum()),"n_under":int((ratio<.92).sum()),"body_v":collide.penetration_stats(p,surface,.001),"body_e":collide.penetration_stats(p[E].mean(1),surface,0),"body_f":collide.penetration_stats(p[F].mean(1),surface,0),"hem_min_y":float(p[-N:,1].min()),"hem_disp_mean_mm":float(np.linalg.norm(p[-N:]-initial[-N:],axis=1).mean()*1000),"hem_xz_mean_delta_mm":[float(x*1000) for x in (p[-N:]-initial[-N:]).mean(axis=0)[[0,2]]]}
print("MORPHSTAGE_BLENDER_CLOTH_INIT",json.dumps({"blender":bpy.app.version_string,"skin_v":len(skin_vertices),"skin_f":len(skin_faces),"strip_v":len(rest),"strip_f":len(F),"rest_area_m2":area,"vertex_mass_kg":mass,"initial":metrics(initial),"colliders":[x["name"] for x in source_group]}),flush=True)

from mathutils.bvhtree import BVHTree
# Use the exact true material triangles. Areal mass conservation and
# edge dual area derive from the same triangle area/3 accounting.
r64=rest.astype(np.float64);x0=initial.astype(np.float64)
tri_area=np.linalg.norm(np.cross(r64[F[:,1]]-r64[F[:,0]],r64[F[:,2]]-r64[F[:,0]]),axis=1)/2
assert np.all(tri_area>0)
vertex_area=np.zeros(len(rest),dtype=np.float64)
np.add.at(vertex_area,F.reshape(-1),np.repeat(tri_area/3,3))
edge_lookup={tuple(e):i for i,e in enumerate(E)}
edge_area=np.zeros(len(E),dtype=np.float64)
for f,area0 in zip(F,tri_area,strict=True):
 for a,b in ((f[0],f[1]),(f[1],f[2]),(f[2],f[0])):
  edge_area[edge_lookup[tuple(sorted((int(a),int(b))))]]+=area0/3
assert np.all(edge_area>0) and abs(vertex_area.sum()-tri_area.sum())<1e-12 and abs(edge_area.sum()-tri_area.sum())<1e-12
density=.18
m_area=density*vertex_area
m_uniform=np.full(len(rest),m_area.mean())
assert abs(m_area.sum()-m_uniform.sum())<1e-12
# Fixed, provisional physical membrane modulus 500 N/m. For an edge of
# material length L and tributary area A_e, energy 1/2*K*A_e*(dl/L)^2.
# Thus distance compliance L^2/(K*A_e) is the same in BOTH mass variants.
MEMBRANE_MODULUS=500.
edge_compliance=rest_e*rest_e/(MEMBRANE_MODULUS*edge_area)
# One Pa coherent material-area pressure gives acceleration A_i/m_i.
# This independent algebraic probe shows mass loading disparity before solving.
def q(v):return np.quantile(v,[0,.05,.5,.95,1]).tolist()
print("MORPHSTAGE_XPBD_MASS_AUDIT",json.dumps({"total_mass_kg":float(m_area.sum()),"material_area_m2":float(tri_area.sum()),"vertex_mass_area_kg_quantiles":q(m_area),"vertex_mass_uniform_kg":float(m_uniform[0]),"uniform_area_pressure_accel_mps2_quantiles":q((vertex_area/m_uniform)[N:]),"area_pressure_accel_mps2_quantiles":q((vertex_area/m_area)[N:]),"edge_stiffness_n_per_m_quantiles":q(1/edge_compliance)},allow_nan=False),flush=True)
# Actual official triangle geometry, original skin normal orientation and
# source map. No analytic body substitute, no voxel proxy.
actual_normals=seen["normals"][skin_source].astype(np.float64)
skin_p=skin_vertices.astype(np.float64)[skin_faces]
cross=np.cross(skin_p[:,1]-skin_p[:,0],skin_p[:,2]-skin_p[:,0]);norm=np.linalg.norm(cross,axis=1)
assert np.min(norm)>0
face_dir=cross/norm[:,None]
expected_n=actual_normals[skin_faces].mean(axis=1)
expect_len=np.linalg.norm(expected_n,axis=1)
align=np.sum(face_dir*expected_n,axis=1)/np.maximum(expect_len,1e-12)
sign=np.where(align>=0,1.,-1.)
body_tree=BVHTree.FromPolygons(skin_vertices.tolist(),skin_faces.tolist(),all_triangles=True,epsilon=0.)
colliders=[]
for obj in source_group:
 v=obj["posed"].astype(np.float64);f=obj["indices"].reshape(-1,3).astype(np.int32)
 colliders.append((obj["name"],BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True,epsilon=0.),v.min(0),v.max(0)))
print("MORPHSTAGE_XPBD_BODY_BVH",json.dumps({"skin_triangles":len(skin_faces),"skin_face_normal_reverse_count":int((align<0).sum()),"min_dot":float(align.min()),"p01_dot":float(np.quantile(align,.01)),"actual_garment_colliders":[x[0] for x in colliders]}),flush=True)

# Fixed experiment parameters: no resolution search or retuning between arms.
DT=1./120.;ITERATIONS=8;STEPS=120
AIR_DENSITY=1.225;AIR_SPEED_MAX=2.;DRAG=1.;AIR_DAMPING=.6
BEND_ENERGY_J=.002;FRICTION=.25
GRAVITY=np.array([0.,-9.81,0.])
direction=np.array([math.sin(math.radians(40)),0.,math.cos(math.radians(40))])
# Deterministic independent hyperedge groups for sequential XPBD updates.
def color_groups(ids):
 used=np.zeros(len(rest),dtype=np.uint64);group=[]
 for j,row in enumerate(ids):
  bits=int(np.bitwise_or.reduce(used[row]))
  color=0
  while ((bits>>color)&1):color+=1
  assert color<64
  if color==len(group):group.append([])
  group[color].append(j)
  used[np.unique(row)]|=np.uint64(1)<<np.uint64(color)
 groups=[np.asarray(g,np.int32) for g in group]
 for g in groups:
  unique=np.concatenate([np.unique(ids[q]) for q in g])
  assert len(unique)==len(np.unique(unique))
 return groups
edge_groups=color_groups(E)
# Rotation-invariant cosine bend proxy on true ring/longitudinal triplets
# rather than relabeling posed geometry as rest. Not a calibrated dihedral law.
B=[]
rows=len(rest)//N
for i in range(rows):
 for c in range(N):
  B.append((i*N+(c-1)%N,i*N+c,i*N+(c+1)%N))
for i in range(1,rows-1):
 for c in range(N):B.append(((i-1)*N+c,i*N+c,(i+1)*N+c))
B=np.asarray(B,np.int32);bend_groups=color_groups(B)
def bend_data(x,ids):
 a=x[ids[:,0]]-x[ids[:,1]]
 b=x[ids[:,2]]-x[ids[:,1]]
 la=np.linalg.norm(a,axis=1);lb=np.linalg.norm(b,axis=1)
 if min(float(la.min()),float(lb.min()))<1e-9:raise RuntimeError("Degenerate bend material")
 an=a/la[:,None];bn=b/lb[:,None]
 dot=np.clip(np.sum(an*bn,axis=1),-1.,1.)
 ga=(bn-dot[:,None]*an)/la[:,None]
 gb=(an-dot[:,None]*bn)/lb[:,None]
 return dot,np.stack([ga,-ga-gb,gb],axis=1)
bend_rest,_=bend_data(r64,B)
# Check analytical gradient independent finite differences on actual material.
ids=B[[1,35,400,570]]
cd,g=bend_data(r64,ids)
for j,ids0 in enumerate(ids):
 for col,v in enumerate(ids0):
  for axis in range(3):
   delta=1e-7;plus=r64.copy();minus=r64.copy()
   plus[v,axis]+=delta;minus[v,axis]-=delta
   numerical=(bend_data(plus,ids[j:j+1])[0][0]-bend_data(minus,ids[j:j+1])[0][0])/(2*delta)
   assert abs(numerical-g[j,col,axis])<1e-5
print("MORPHSTAGE_XPBD_GRAPH",json.dumps({"edge_constraints":len(E),"edge_colors":len(edge_groups),"bend_triples":len(B),"bend_colors":len(bend_groups),"bend_finite_difference":True}),flush=True)
# Old full sampler independently checks vertices, edge midpoints, triangle centres.
# Use the same sample types for contact projection at every substep iteration.
vert_ids=np.repeat(np.arange(len(rest),dtype=np.int32)[:,None],3,axis=1)
sample_ids=np.concatenate([vert_ids,np.column_stack([E,E[:,1]]),F])
sample_weights=np.concatenate([np.tile([1.,0.,0.],(len(rest),1)),np.tile([.5,.5,0.],(len(E),1)),np.full((len(F),3),1./3)])
sample_groups=color_groups(sample_ids)
adv_area=lambda x: np.linalg.norm(np.cross(x[F[:,1]]-x[F[:,0]],x[F[:,2]]-x[F[:,0]]),axis=1)*.5
def force(x,v,wind,t):
 f=np.zeros_like(x)
 q=np.cross(x[F[:,1]]-x[F[:,0]],x[F[:,2]]-x[F[:,0]])
 norm=np.linalg.norm(q,axis=1)
 if np.min(norm)<1e-10:raise RuntimeError("Degenerate face during force")
 n=q/norm[:,None]
 u=float(np.interp(t,[0.,.25,.5,.75,1.],[0.,0.,AIR_SPEED_MAX,AIR_SPEED_MAX,0.])) if wind else 0.
 rel=u*direction-v[F].mean(axis=1)
 vn=np.sum(rel*n,axis=1)
 # Face reference area (same material across both arms), direction from
 # actual current surface and relative air, pressure sign independent of winding.
 tri_force=(.5*AIR_DENSITY*DRAG*tri_area*vn*np.abs(vn))[:,None]*n
 for k in range(3):np.add.at(f,F[:,k],tri_force/3)
 return f,u
def project_edges(x,w,lam):
 for g in edge_groups:
  ids=E[g];a,b=ids[:,0],ids[:,1];d=x[a]-x[b]
  length=np.linalg.norm(d,axis=1)
  if np.min(length)<1e-9:raise RuntimeError("Degenerate edge")
  n=d/length[:,None];C=length-rest_e[g];comp=edge_compliance[g]/DT**2
  dl=(-C-comp*lam[g])/(w[a]+w[b]+comp)
  lam[g]+=dl
  x[a]+=w[a,None]*dl[:,None]*n;x[b]-=w[b,None]*dl[:,None]*n
def project_bends(x,w,lam):
 comp=(1./BEND_ENERGY_J)/DT**2
 for g in bend_groups:
  ids=B[g];value,gradient=bend_data(x,ids)
  C=value-bend_rest[g]
  denom=(w[ids]*np.sum(gradient*gradient,axis=2)).sum(axis=1)+comp
  dl=(-C-comp*lam[g])/denom;lam[g]+=dl
  for k in range(3):x[ids[:,k]]+=w[ids[:,k],None]*dl[:,None]*gradient[:,k]
def contact_batch(x,w,ids,bary,pos,n,violation,accum):
 active=np.flatnonzero(violation>0)
 if not len(active):return 0
 ids=ids[active];bary=bary[active];n=n[active];violation=violation[active]
 denom=(w[ids]*bary*bary).sum(axis=1);good=denom>0
 if not np.any(good):return 0
 ids,bary,n,violation,denom=ids[good],bary[good],n[good],violation[good],denom[good]
 dl=violation/denom
 for k in range(3):
  delta=(w[ids[:,k]]*bary[:,k]*dl)[:,None]*n
  x[ids[:,k]]+=delta
  accum[ids[:,k]]+=delta
 return len(ids)

# Observer only: source anatomy tags for exact real skin-face contact records.
names=A["manifest"]["jointNames"]
def joint_region(name):
 if name in ("hips","spine_1","spine_2","spine_3"):return "pelvis_torso"
 if name in ("left_leg","right_leg"):return name.split("_")[0]+"_thigh"
 if name in ("left_knee","right_knee"):return name.split("_")[0]+"_knee_shin"
 if name in ("left_foot","right_foot","left_toe_base","right_toe_base"):return name.split("_")[0]+"_foot"
 return "other"
source_dom=A["skin_index"][skin_source,np.argmax(A["skin_weight"][skin_source],axis=1)]
vertex_region=np.asarray([joint_region(names[int(i)]) for i in source_dom])
# Use the actual centre's summed skin-joint influences, not an invented body landmark.
face_skin_idx=A["skin_index"][skin_source[skin_faces]].reshape(-1,12)
face_skin_weight=A["skin_weight"][skin_source[skin_faces]].reshape(-1,12)
face_region=[]
for ii,ww in zip(face_skin_idx,face_skin_weight,strict=True):
 region=np.bincount(ii.astype(np.int64),weights=ww,minlength=len(names)).argmax()
 face_region.append(joint_region(names[int(region)]))
face_region=np.asarray(face_region)
sample_region=np.r_[vertex_region,face_region]
TRACE=None
def fresh_trace():
 return {"count":0,"cloth_material_rows":np.zeros(13,dtype=np.int64),"skin_regions":{},"min_signed_m":1e10,"alignment_sum":0.,"alignment_min":1.}
def record_trace(g,ids,bary,w,viol,body_faces,signed,projection_n,outward_n):
 if TRACE is None:return
 den=(w[ids]*bary*bary).sum(axis=1)
 active=np.flatnonzero((viol>0)&(den>0)&(body_faces>=0))
 if not len(active):return
 # Dominant support in actual contact sample; use first vertex for exact ties.
 rows=(source_ids[ids[active,np.argmax(bary[active],axis=1)]]//N).astype(np.int32)
 np.add.at(TRACE["cloth_material_rows"],rows,1)
 for label,count in zip(*np.unique(face_region[body_faces[active]],return_counts=True)):
  TRACE["skin_regions"][str(label)]=TRACE["skin_regions"].get(str(label),0)+int(count)
 alignment=np.sum(projection_n[active]*outward_n[active],axis=1)
 TRACE["count"]+=len(active);TRACE["min_signed_m"]=min(TRACE["min_signed_m"],float(signed[active].min()))
 TRACE["alignment_sum"]+=float(alignment.sum());TRACE["alignment_min"]=min(TRACE["alignment_min"],float(alignment.min()))
def trace_record():
 return {"contact_projections":TRACE["count"],"cloth_material_rows":TRACE["cloth_material_rows"].tolist(),"skin_regions":dict(TRACE["skin_regions"]),"min_signed_m":None if not TRACE["count"] else TRACE["min_signed_m"],"mean_projection_vs_outward_normal_dot":None if not TRACE["count"] else TRACE["alignment_sum"]/TRACE["count"],"min_projection_vs_outward_normal_dot":None if not TRACE["count"] else TRACE["alignment_min"]}
def fresh_contact_cache():
 return {'point':np.zeros((len(sample_ids),3)), 'distance':np.zeros(len(sample_ids)), 'outside':np.zeros(len(sample_ids),bool), 'exact_queries':0, 'certified_skips':0}

def project_contacts(x,w,accum,cache):
 hits_body=hits_other=0
 for g in sample_groups:
  ids=sample_ids[g];weights=sample_weights[g]
  p=(x[ids]*weights[...,None]).sum(axis=1)
  n=np.zeros_like(p);violation=np.zeros(len(p))
  contact_faces=np.full(len(p),-1,dtype=np.int32);signed_face=np.zeros(len(p));oriented_normal=np.zeros_like(p)
  # Conservative, exact geometric broad-phase: distance to a fixed triangle
  # set is 1-Lipschitz. If the last query was outside and its distance exceeds
  # the margin plus displacement, this sample cannot have reached the skin.
  # No collision candidates near the contact zone are skipped.
  displacement=np.linalg.norm(p-cache['point'][g],axis=1)
  skip=cache['outside'][g] & (cache['distance'][g]>collide.BODY_CLEARANCE+displacement+1e-7)
  cache['certified_skips']+=int(skip.sum());cache['exact_queries']+=int((~skip).sum())
  for i in np.flatnonzero(~skip):
   v=p[i];hit,no,face,dist=body_tree.find_nearest(tuple(v))
   if face is None:raise RuntimeError("Missing actual body triangle")
   outward=np.asarray(no,dtype=np.float64)*sign[face]
   delta=v-np.asarray(hit,dtype=np.float64)
   # Euclidean distance with actual oriented triangle side (not tangential
   # dot distance). Nearest points on edges may have skewed face normals.
   # This makes the above Lipschitz certificate meaningful.
   outside=float(delta@outward)>=0.
   d=float(dist) if outside else -float(dist)
   cache['point'][g[i]]=v;cache['distance'][g[i]]=float(dist);cache['outside'][g[i]]=outside
   if d<collide.BODY_CLEARANCE:
    dl=float(np.linalg.norm(delta))
    if dl>1e-10:
     n[i]=delta/dl if outside else -delta/dl
    else:n[i]=outward
    violation[i]=collide.BODY_CLEARANCE-d
    contact_faces[i]=int(face);signed_face[i]=d;oriented_normal[i]=outward
  record_trace(g,ids,weights,w,violation,contact_faces,signed_face,n,oriented_normal)
  hits_body+=contact_batch(x,w,ids,weights,p,n,violation,accum)
  for name,tree,mn,mx in colliders:
   p=(x[ids]*weights[...,None]).sum(axis=1)
   bounds=np.all((p>=mn-.006)&(p<=mx+.006),axis=1)
   if not np.any(bounds):continue
   n=np.zeros_like(p);violation=np.zeros(len(p))
   for i in np.flatnonzero(bounds):
    hit,no,face,dist=tree.find_nearest(tuple(p[i]),.006)
    if face is None or dist>=.006:continue
    delta=p[i]-np.asarray(hit,dtype=np.float64)
    ss=float(np.linalg.norm(delta))
    if ss<=1e-10:
     # Orientation fallback only at exact zero distance, not a missing geometry substitution.
     normal=np.asarray(no,dtype=np.float64)
     initial_point=(x0[ids[i]]*weights[i,:,None]).sum(axis=0)
     if (initial_point-np.asarray(hit,dtype=np.float64))@normal<0:normal=-normal
    else:normal=delta/ss
    n[i]=normal;violation[i]=.006-ss
   hits_other+=contact_batch(x,w,ids,weights,p,n,violation,accum)
 return hits_body,hits_other
def step(x,v,m,w,wind,time_s,cache):
 f,speed=force(x,v,wind,time_s)
 newv=np.exp(-AIR_DAMPING*DT)*(v+DT*(GRAVITY+f/m[:,None]))
 before=x.copy();x=x+DT*newv;x[:N]=x0[:N]
 lam=np.zeros(len(E));lb=np.zeros(len(B));accum=np.zeros_like(x)
 contact_b=contact_g=0
 for iteration in range(ITERATIONS):
  project_edges(x,w,lam)
  project_bends(x,w,lb)
  cb,cg=project_contacts(x,w,accum,cache);contact_b+=cb;contact_g+=cg
  x[:N]=x0[:N]
 v=(x-before)/DT
 # Bounded velocity-level tangential friction proxy based on net contact
 # correction; same coefficient in both arms, not calibrated material friction.
 mag=np.linalg.norm(accum,axis=1);active=np.flatnonzero(mag>1e-12)
 if len(active):
  n=accum[active]/mag[active,None]
  normal_v=np.sum(v[active]*n,axis=1)
  tangent=v[active]-normal_v[:,None]*n
  tv=np.linalg.norm(tangent,axis=1)
  scale=np.maximum(0.,1.-FRICTION*mag[active]/DT/np.maximum(tv,1e-12))
  v[active]=np.maximum(0.,normal_v)[:,None]*n+scale[:,None]*tangent
 v[:N]=0.
 if not np.isfinite(x).all() or not np.isfinite(v).all() or np.max(np.abs(x))>5.:
  raise RuntimeError("Simulation escaped bounded reference")
 return x,v,(contact_b,contact_g),speed
# Nonadjacent triangle overlap diagnostics on actual authored output frames.
# BVH overlap provides a discrete surface test, not continuous self collision.
def overlaps(x):
 cloth=BVHTree.FromPolygons(x.tolist(),F.tolist(),all_triangles=True,epsilon=0.)
 count=0
 for i,j in cloth.overlap(cloth):
  if i<j and not np.any(F[i,:,None]==F[j,None,:]):count+=1
 others={name:len(cloth.overlap(tree)) for name,tree,_,_ in colliders}
 return count,int(len(cloth.overlap(body_tree))),others


# Only recorded settings are replayed. No trial of changed forces/metrics.
# Actual sample IDs, snapshots and source normals never leave this process.
spine=collide.spine_polyline(r["joints"],A["manifest"]["jointNames"])
all_samples=collide._inner_samples(skin_vertices,skin_faces.reshape(-1))
init_i,init_s,_=collide._covering_contacts(all_samples,initial,F.reshape(-1),spine,surface=surface)
assert len(all_samples)==95246 and int((init_i>=0).sum())==21611
old_mask=init_i>=0
covered_body=all_samples[old_mask]
source_n=np.r_[actual_normals,actual_normals[skin_faces].mean(axis=1)]
nn=np.linalg.norm(source_n,axis=1)
valid_n=np.isfinite(nn)&(nn>1e-9)
source_n[valid_n]/=nn[valid_n,None]
source_n[~valid_n]=0.
source_n=source_n[old_mask]
valid_n=valid_n[old_mask]
print("MORPHSTAGE_COVER_SOURCE_NORMALS",json.dumps({"original_covered":len(covered_body),"invalid_source_normals":int((~valid_n).sum()),"vertex_sources":int(old_mask[:len(skin_vertices)].sum()),"face_center_sources":int(old_mask[len(skin_vertices):].sum())}),flush=True)
source_labels=sample_region[old_mask]
expected=[{"variant":"old","wind":False,"k":90,"edge_min":0.985527205870217,"edge_max":1.0200685528977766,"hem_disp_mean_mm":9.952207565307617,"hem_min_y":0.12613046169281006,"pokes":0,"contact_projections":[0,0]},{"variant":"old","wind":True,"k":90,"edge_min":0.9512093485831021,"edge_max":1.084844433996294,"hem_disp_mean_mm":88.57022094726562,"hem_min_y":0.12811189889907837,"pokes":1004,"contact_projections":[664,0]},{"variant":"old","wind":True,"k":120,"edge_min":0.9721982102188301,"edge_max":1.0371773442621055,"hem_disp_mean_mm":47.28434371948242,"hem_min_y":0.12899978458881378,"pokes":655,"contact_projections":[958,0]},{"variant":"metric","wind":False,"k":90,"edge_min":0.9831444893937799,"edge_max":1.0192825319027143,"hem_disp_mean_mm":15.663434028625488,"hem_min_y":0.12646116316318512,"pokes":30,"contact_projections":[0,0]},{"variant":"metric","wind":True,"k":90,"edge_min":0.951805343415736,"edge_max":1.0736087474264915,"hem_disp_mean_mm":111.85083770751953,"hem_min_y":0.1270972639322281,"pokes":3053,"contact_projections":[1607,0]},{"variant":"metric","wind":True,"k":120,"edge_min":0.9657891886824095,"edge_max":1.0299418943611498,"hem_disp_mean_mm":79.34944915771484,"hem_min_y":0.1271740198135376,"pokes":2763,"contact_projections":[2748,0]}]
# JSON literals contain only numeric values, dictionaries and booleans; source replay
# metrics refer to the two earlier independently recorded runs.
snapshots={}
def replay(variant,wind,end):
 global TRACE
 TRACE=fresh_trace()
 m=m_area;w=1./m;w[:N]=0.
 x=x0.copy();v=np.zeros_like(x);cache=fresh_contact_cache()
 cumulative=np.zeros(2,dtype=np.int64);t=time.perf_counter()
 for k in range(1,end+1):
  x,v,hits,speed=step(x,v,m,w,wind,(k-1)*DT,cache)
  cumulative+=hits
  if k==90 or (wind and k==120):
   p=x.astype(np.float32).copy()
   check=metrics(p)
   exp=next(e for e in expected if e["variant"]==variant and e["wind"]==wind and e["k"]==k)
   for key in ("edge_min","edge_max","hem_disp_mean_mm","hem_min_y"):
    assert abs(check[key]-exp[key])<1e-8,(variant,wind,k,key,check[key],exp[key])
   assert np.array_equal(cumulative,np.asarray(exp["contact_projections"],dtype=np.int64)),(variant,wind,k,cumulative,exp)
   assert TRACE["count"]==cumulative[0]
   snapshots[(variant,wind,k)]=(p,trace_record(),exp)
   print("MORPHSTAGE_COVER_REPLAY",json.dumps({"variant":variant,"wind":wind,"step":k,"elapsed_s":round(time.perf_counter()-t,3),"checkpoint_exact_scalar_match":True,"trace":trace_record()},allow_nan=False),flush=True)
 TRACE=None

# Fixed metric-aware bending candidate. Same triplet topology and rest
# geometry as the previous cosine proxy, but material length and area enter
# one local energy. The rotation-invariant unit-tangent chord approximates
# a small turn angle, remaining conditioned near straight material lines.
B=[]
rows=len(rest)//N
for i in range(rows):
 for c in range(N):
  B.append((i*N+(c-1)%N,i*N+c,i*N+(c+1)%N))
for i in range(1,rows-1):
 for c in range(N):B.append(((i-1)*N+c,i*N+c,(i+1)*N+c))
B=np.asarray(B,np.int32);bend_groups=color_groups(B)
CHORD_EPS=1e-6
def bend_data(x,ids):
 a=x[ids[:,1]]-x[ids[:,0]]
 b=x[ids[:,2]]-x[ids[:,1]]
 la=np.linalg.norm(a,axis=1);lb=np.linalg.norm(b,axis=1)
 if min(float(la.min()),float(lb.min()))<1e-9:raise RuntimeError("Degenerate bend material")
 u=a/la[:,None];v=b/lb[:,None]
 delta=v-u;value=np.sqrt(np.sum(delta*delta,axis=1)+CHORD_EPS**2)
 q=delta/value[:,None]
 ga=(q-np.sum(q*u,axis=1)[:,None]*u)/la[:,None]
 gb=(q-np.sum(q*v,axis=1)[:,None]*v)/lb[:,None]
 return value,np.stack([ga,-ga-gb,gb],axis=1)
bend_rest,_=bend_data(r64,B)
l0=np.linalg.norm(r64[B[:,1]]-r64[B[:,0]],axis=1)
l1=np.linalg.norm(r64[B[:,2]]-r64[B[:,1]],axis=1)
h=(l0+l1)*.5
# Same material center shares half of its tributary area per bending direction.
A_b=vertex_area[B[:,1]]*.5
weight=A_b/(h*h)
# Old cosine C_old=cos(interior)-cos(rest). cos(interior) = (c^2-eps^2)/2-1.
# Its local small-chord stiffness is BEND_ENERGY_J*c0^2; match aggregate
# old small-perturbation energy, with no increase in total nominal stiffness.
old_k=BEND_ENERGY_J*bend_rest*bend_rest
D=float(old_k.sum()/weight.sum())
new_k=D*weight
bend_compliance=1./new_k
assert np.all(np.isfinite(bend_compliance)) and np.min(bend_compliance)>0
np.testing.assert_allclose(new_k.sum(),old_k.sum(),rtol=1e-12,atol=1e-15)
# Independent actual-rest gradient and rigid-invariance check, including
# the previous short-ring failure neighborhood (source edge 198--199).
near=np.flatnonzero(np.isin(B[:,1]+first,[197,198,199,200]))
ids=B[np.unique(np.r_[1,35,400,570,near])]
cd,g=bend_data(r64,ids)
max_gradient_error=0.
for j,ids0 in enumerate(ids):
 for col,v0 in enumerate(ids0):
  for axis in range(3):
   delta=1e-9;plus=r64.copy();minus=r64.copy()
   plus[v0,axis]+=delta;minus[v0,axis]-=delta
   numerical=(bend_data(plus,ids[j:j+1])[0][0]-bend_data(minus,ids[j:j+1])[0][0])/(2*delta)
   error=abs(numerical-g[j,col,axis]);max_gradient_error=max(max_gradient_error,float(error))
   assert error<1e-5,(j,col,axis,numerical,g[j,col,axis])
turn=.371
R=np.array([[np.cos(turn),-np.sin(turn),0.],[np.sin(turn),np.cos(turn),0.],[0.,0.,1.]])
rotated=r64@R.T+np.array([.25,-.7,.51])
np.testing.assert_allclose(bend_data(rotated,B)[0],bend_rest,rtol=0,atol=1e-12)
audit=[]
for k in near:
 audit.append({"source_triplet":(B[k]+first).tolist(),"kind":"ring" if B[k,0]//N==B[k,2]//N else "longitudinal","rest_h_mm":float(h[k]*1000),"area_mm2":float(A_b[k]*1e6),"rest_chord":float(bend_rest[k]),"old_effective_J":float(old_k[k]),"new_effective_J":float(new_k[k])})
print("MORPHSTAGE_XPBD_BEND_AUDIT",json.dumps({"triplets":len(B),"old_aggregate_effective_J":float(old_k.sum()),"new_aggregate_effective_J":float(new_k.sum()),"bending_proxy_rigidity_J":D,"material_h_mm_quantiles":q(h*1000),"area_mm2_quantiles":q(A_b*1e6),"old_effective_J_quantiles":q(old_k),"new_effective_J_quantiles":q(new_k),"previous_short_ring_neighborhood":audit,"finite_difference_actual_triplets":len(ids),"finite_difference_step_m":1e-9,"finite_difference_max_error":max_gradient_error,"rigid_invariant":True},allow_nan=False),flush=True)
print("MORPHSTAGE_XPBD_GRAPH",json.dumps({"edge_constraints":len(E),"edge_colors":len(edge_groups),"bend_triples":len(B),"bend_colors":len(bend_groups),"bend_finite_difference":True}),flush=True)
def project_bends(x,w,lam):
 for g in bend_groups:
  comp=bend_compliance[g]/DT**2
  ids=B[g];value,gradient=bend_data(x,ids)
  C=value-bend_rest[g]
  denom=(w[ids]*np.sum(gradient*gradient,axis=2)).sum(axis=1)+comp
  dl=(-C-comp*lam[g])/denom;lam[g]+=dl
  for k in range(3):x[ids[:,k]]+=w[ids[:,k],None]*dl[:,None]*gradient[:,k]

replay("metric",True,90)

# Certify source coverage with true ray/triangle intersection independently
# of the old spine-facing nearest-triangle proxy. Same 0.42 m reach for
# source rays, no added reach/threshold relaxation. Body and other garment
# blockers are genuinely closer surfaces, not part of target cloth.
REACH=float(collide.LAYER_REACH);RAY_EPS=1e-5
def raydist(tree,p,d,maxdist):
 hit,no,face,dist=tree.ray_cast(tuple(p),tuple(d),float(maxdist))
 return (float(dist),int(face)) if face is not None and dist is not None else (math.inf,-1)
def aabb_ray_possible(o,d,mn,mx,limit):
 lo,hi=0.,limit
 for k in range(3):
  if abs(d[k])<1e-12:
   if o[k]<mn[k] or o[k]>mx[k]:return False
  else:
   a=(mn[k]-o[k])/d[k];b=(mx[k]-o[k])/d[k]
   lo=max(lo,min(a,b));hi=min(hi,max(a,b))
   if hi<lo:return False
 return True
def static_blockers(points,directions,valid):
 out=np.full(len(points),np.inf);kind=np.zeros(len(points),dtype=np.int8)
 # Codes: 0 no blocker, 1 body self-occluded, 2 other real garment,
 # 3 invalid normal / no direction. Body or other blocker closer than
 # the target cloth means this ray is not an exposed-skin proof.
 kind[~valid]=3
 for i in np.flatnonzero(valid):
  d=directions[i];o=points[i]+RAY_EPS*d
  dist,_=raydist(body_tree,o,d,REACH-RAY_EPS)
  if np.isfinite(dist):out[i]=dist;kind[i]=1
  for name,tree,mn,mx in colliders:
   limit=min(REACH-RAY_EPS,out[i])
   if not aabb_ray_possible(o,d,mn,mx,limit):continue
   dist,_=raydist(tree,o,d,limit)
   if dist<out[i]:out[i]=dist;kind[i]=2
 return out,kind
# Normal direction is from actual official skin data. Radial direction is
# the actual spine-away at the *source* (old proxy uses winner face centre).
radial=np.stack([collide._spine_away(point,spine,surface) for point in covered_body]).astype(np.float64)
valid_radial=np.isfinite(radial).all(axis=1)&(np.linalg.norm(radial,axis=1)>.99)
rays={"normal":(source_n,valid_n),"source_radial":(radial,valid_radial)}
blockers={key:static_blockers(covered_body,dirs,valid) for key,(dirs,valid) in rays.items()}
COVER_STATES=("uncovered_within_reach","target_cloth","body_blocked","other_garment_blocked","indeterminate")
def ray_cover(tree,key):
 dirs,valid=rays[key];stop,kind=blockers[key]
 state=np.zeros(len(covered_body),dtype=np.int8);face_ids=np.full(len(covered_body),-1,dtype=np.int32)
 state[kind==1]=2;state[kind==2]=3;state[kind==3]=4
 for i in np.flatnonzero(valid):
  d=dirs[i];o=covered_body[i].astype(np.float64)+RAY_EPS*d
  dist,face=raydist(tree,o,d,REACH-RAY_EPS)
  if face>=0:
   # Near-coincident hits are indeterminate; never silently score them as coverage.
   if dist<RAY_EPS or (np.isfinite(stop[i]) and abs(dist-stop[i])<RAY_EPS):
    state[i]=4
   elif dist<stop[i]-RAY_EPS:
    state[i]=1;face_ids[i]=face
 return state,face_ids
def count_states(x):
 return {key:int((x==i).sum()) for i,key in enumerate(COVER_STATES)}
init_tree=BVHTree.FromPolygons(initial.tolist(),F.tolist(),all_triangles=True,epsilon=0.)
init_ray={key:ray_cover(init_tree,key) for key in rays}
print("MORPHSTAGE_COVER_BASELINE_RAY",json.dumps({key:count_states(state) for key,(state,_) in init_ray.items()},allow_nan=False),flush=True)
def quant(v):
 v=np.asarray(v)
 return np.quantile(v,[0,.05,.5,.95,1]).tolist() if len(v) else []
def region_counts(labels):
 return {str(a):int(b) for a,b in zip(*np.unique(labels,return_counts=True))}
# True per-view depth ordering using same fixed orthographic camera as old CPU
# diagnostic. Only pixels where *actual body would be visible without the target
# strip* are eligible. Actual remaining garment colliders are separately cast.
# This reports newly visible body pixels in the old target's actual visible cover.
W,H=176,200
VIEWS=(0,90,-90,180,-35)
def camera_rays(yaw):
 rad=math.radians(yaw);d=np.array([math.sin(rad),0.,math.cos(rad)])
 right=np.array([math.cos(rad),0.,-math.sin(rad)])
 yy,xx=np.mgrid[0:H,0:W];scale=(H-16)/2.
 coords=(xx+.5-W/2)/scale
 ys=(H-8-(yy+.5))/scale
 p=coords[...,None]*right+ys[...,None]*np.array([0.,1.,0.])+3.*d
 return p.reshape(-1,3),-d
def static_view(yaw):
 origins,d=camera_rays(yaw)
 bd=np.full(len(origins),np.inf);other=np.full(len(origins),np.inf)
 for i,o in enumerate(origins):
  bd[i],_=raydist(body_tree,o,d,6.)
  if not np.isfinite(bd[i]):continue
  for name,tree,mn,mx in colliders:
   limit=min(bd[i],other[i])-RAY_EPS
   if limit<=0 or not aabb_ray_possible(o,d,mn,mx,limit):continue
   z,_=raydist(tree,o,d,limit)
   other[i]=min(other[i],z)
 visible=np.isfinite(bd)&(bd<other-RAY_EPS)
 return origins,d,bd,visible
def cloth_view(tree,static):
 origins,d,bd,visible=static
 cover=np.zeros(len(origins),bool)
 for i in np.flatnonzero(visible):
  hit,face=raydist(tree,origins[i],d,max(0.,bd[i]-RAY_EPS))
  cover[i]=face>=0 and hit<bd[i]-RAY_EPS
 return cover
static_views={yaw:static_view(yaw) for yaw in VIEWS}
init_views={yaw:cloth_view(init_tree,static_views[yaw]) for yaw in VIEWS}
print("MORPHSTAGE_COVER_BASELINE_PIXELS",json.dumps({str(yaw):{"body_visible_without_target":int(static_views[yaw][3].sum()),"target_body_pixels":int(init_views[yaw].sum())} for yaw in VIEWS}),flush=True)

# One finite, static feasibility candidate on the previously exact
# metric-bend, wind-on .75 s state. It is NOT a new trajectory.
# The selection is lost baseline-confirmed right-knee/shin rays only;
# the scoring population is ALL prior-confirmed normal rays and ALL old
# proxy sources. No source is removed from either independent gate.
p0,trace,exp=snapshots[("metric",True,90)]
base_normal,base_face=init_ray["normal"]
prior=base_normal==1
candidate_tree=BVHTree.FromPolygons(p0.tolist(),F.tolist(),all_triangles=True,epsilon=0.)
baseline_state,_=ray_cover(candidate_tree,"normal")
loss=prior&(baseline_state!=1)
selection=np.flatnonzero(loss&(source_labels=="right_knee_shin"))
assert len(selection)==282 and int(prior.sum())==8388 and int(loss.sum())==660
# Neighborhood of original hit material triangles; original IDs do not
# change. Each selected source slides on its original face OR one-ring
# neighboring face (shares a vertex). No vertex is attached to skin.
selected_faces=base_face[selection]
face_sets=[np.flatnonzero(np.any(np.isin(F,F[f]),axis=1)) for f in selected_faces]
assert all(f in near for f,near in zip(selected_faces,face_sets,strict=True))
pair_count=np.array([len(a) for a in face_sets],dtype=np.int32)
pair_offsets=np.r_[0,np.cumsum(pair_count)]
pair_source=np.repeat(np.arange(len(selection)),pair_count)
pair_faces=np.concatenate(face_sets)
patch=np.unique(F[pair_faces]);movable=np.zeros(len(rest),bool);movable[patch]=True;movable[:N]=False
w=np.zeros(len(rest),np.float64);w[movable]=1./m_area[movable]
origin=covered_body[selection].astype(np.float64)+RAY_EPS*source_n[selection]
dirs=source_n[selection]
# Finite forward segments end BEFORE any genuine body/layer blocker.
stop=blockers["normal"][0][selection]
lo=2*RAY_EPS
hi=np.minimum(REACH-RAY_EPS,stop-2*RAY_EPS)
assert np.all(hi>lo)
segment_o=origin+lo*dirs
segment_length=hi-lo
# Exact finite segment / triangle constrained closest points. The minimum
# can be an interior crossing, segment endpoint projected inside the
# triangle, or a segment/triangle-edge closest pair. These exhaust all
# boundary/interior cases for two convex sets. Barycentric coordinates and
# axial segment parameter are recomputed at EACH iteration, not fixed.
def segment_triangle(o,d,length,tri):
 count=len(tri)
 a,b,c=tri[:,0],tri[:,1],tri[:,2]
 ab=b-a;ac=c-a
 ee=np.sum(ab*ab,axis=1);ff=np.sum(ac*ac,axis=1);ef=np.sum(ab*ac,axis=1)
 det=ee*ff-ef*ef
 assert np.all(det>1e-18)
 best=np.full(count,np.inf);best_b=np.zeros((count,3));best_t=np.zeros(count)
 def bary(q):
  oa=q-a;u=np.sum(oa*ab,axis=1);v=np.sum(oa*ac,axis=1)
  x=(u*ff-v*ef)/det;y=(v*ee-u*ef)/det
  return np.stack([1.-x-y,x,y],axis=1)
 def update(bc,t,valid):
  valid=valid&np.isfinite(t)&np.isfinite(bc).all(axis=1)&(t>=-1e-12)&(t<=length+1e-12)&np.all(bc>=-1e-12,axis=1)
  bc=np.clip(bc,0.,1.)
  bc/=np.maximum(bc.sum(axis=1,keepdims=True),1e-15)
  t=np.clip(t,0.,length)
  q=np.sum(tri*bc[...,None],axis=1)
  v=o+t[:,None]*d-q
  sq=np.sum(v*v,axis=1)
  take=valid&(sq<best)
  best[take]=sq[take];best_b[take]=bc[take];best_t[take]=t[take]
 normal=np.cross(ab,ac)
 den=np.sum(normal*d,axis=1)
 t=np.divide(np.sum(normal*(a-o),axis=1),den,out=np.zeros_like(den),where=np.abs(den)>1e-15)
 update(bary(o+t[:,None]*d),t,np.abs(den)>1e-15)
 # Orthogonal projection onto face plane: Gram coordinates compute the
 # barycentric representation of the projected point without moving it.
 for t in (np.zeros(count),length):
  update(bary(o+t[:,None]*d),t,np.ones(count,bool))
 for i,j in ((0,1),(1,2),(2,0)):
  e=tri[:,j]-tri[:,i];delta=tri[:,i]-o
  ed=np.sum(e*d,axis=1);dd=np.sum(delta*d,axis=1)
  e2=np.sum(e*e,axis=1);ee0=np.sum(e*delta,axis=1)
  de=e2-ed*ed
  def edge_candidate(t,u,valid):
   bc=np.zeros((count,3));bc[:,i]=1.-u;bc[:,j]=u
   update(bc,t,valid)
  u=np.divide(ed*dd-ee0,de,out=np.zeros_like(de),where=de>1e-16)
  edge_candidate(dd+ed*u,u,(de>1e-16)&(u>=0.)&(u<=1.))
  for t in (np.zeros(count),length):
   u=np.clip((t*ed-ee0)/e2,0.,1.)
   edge_candidate(t,u,np.ones(count,bool))
  for u0 in (0.,1.):
   u=np.full(count,u0);t=np.clip(dd+ed*u,0.,length)
   edge_candidate(t,u,np.ones(count,bool))
 assert np.all(np.isfinite(best))
 return best,best_b,best_t
# Independent elementary geometric oracle: interior crossing, edge, face
# endpoint, parallel/vertex, finite clipping and rigid shift invariance.
T=np.tile(np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])[None,:,:],(5,1,1))
O=np.array([[.2,.3,-1.],[.6,.6,-1.],[.2,.3,1.],[-.4,-.3,1.],[.2,.3,-1.]])
D0=np.array([[0.,0.,1.],[0.,0.,1.],[0.,0.,1.],[1.,0.,0.],[0.,0.,1.]])
L0=np.array([2.,2.,.5,.1,.25])
dist,bary,t=segment_triangle(O,D0,L0,T)
np.testing.assert_allclose(dist,[0.,.02,1.,1.18,.5625],atol=1e-12,rtol=0)
np.testing.assert_allclose(bary,[[.5,.2,.3],[0.,.5,.5],[.5,.2,.3],[1.,0.,0.],[.5,.2,.3]],atol=1e-12,rtol=0)
np.testing.assert_allclose(t,[1.,1.,0.,.1,.25],atol=1e-12,rtol=0)
shift=np.array([1.3,-2.1,.8])
dd,bb,tt=segment_triangle(O+shift,D0,L0,T+shift)
np.testing.assert_allclose(dd,dist,atol=1e-12,rtol=0);np.testing.assert_allclose(bb,bary,atol=1e-12,rtol=0);np.testing.assert_allclose(tt,t,atol=1e-12,rtol=0)
# Exhaustive dense sampling is an independent upper bound, not the solver.
rng=np.random.default_rng(17);m=8
tri_test=rng.uniform(-.5,.5,(m,3,3));oo=rng.uniform(-.5,.5,(m,3));dr=rng.normal(size=(m,3));dr/=np.linalg.norm(dr,axis=1)[:,None];ll=rng.uniform(.1,.8,m)
dd,bb,tt=segment_triangle(oo,dr,ll,tri_test)
grid=np.asarray([[i/32,j/32,1.-(i+j)/32] for i in range(33) for j in range(33-i)])
tt_grid=np.linspace(0.,1.,33)
for i in range(m):
 q=grid@tri_test[i];z=oo[i]+(tt_grid*ll[i])[:,None]*dr[i]
 sampled=float(np.min(np.sum((q[:,None,:]-z[None,:,:])**2,axis=2)))
 assert dd[i]<=sampled+1e-12
 assert abs(np.sum((bb[i]@tri_test[i]-(oo[i]+tt[i]*dr[i]))**2)-dd[i])<1e-12
print("MORPHSTAGE_DRAPE_SEGMENT_ORACLE",json.dumps({"elementary_exact_cases":5,"translation":True,"dense_independent_upper_bound_cases":m}),flush=True)
def selected_coverage(tree):
 hits=np.zeros(len(selection),bool)
 for i in range(len(selection)):
  distance,face=raydist(tree,origin[i],dirs[i],REACH-RAY_EPS)
  hits[i]=face>=0 and distance>=RAY_EPS and distance<stop[i]-RAY_EPS
 return hits
def closest_patch_points(x):
 tri=x[F[pair_faces]]
 d2,bc,t=segment_triangle(segment_o[pair_source],dirs[pair_source],segment_length[pair_source],tri)
 winners=np.asarray([a+int(np.argmin(d2[a:b])) for a,b in zip(pair_offsets[:-1],pair_offsets[1:],strict=True)])
 return d2[winners],bc[winners],t[winners],pair_faces[winners]
# Bounded local geometry correction. A full local step is no more than
# one quarter of the shortest incident REAL rest edge, capped at 5mm.
# Total travel is no more than one incident rest edge and 20mm. These
# limits are declared before solving, are not adjusted on results,
# and prevent this diagnostic from pulling cloth across unrelated body
# regions. Outside the chosen neighborhood is frozen for the static
# feasibility experiment only, not as new simulation pins.
incident_min=np.full(len(rest),np.inf)
for k in (0,1):np.minimum.at(incident_min,E[:,k],rest_e)
step_bound=np.minimum(.005,.25*incident_min);total_bound=np.minimum(.020,incident_min)
step_bound[~movable]=0;total_bound[~movable]=0
area0=adv_area(p0.astype(np.float64))/tri_area
area_min,area_max=float(area0.min()),float(area0.max())
area_total0=float(adv_area(p0.astype(np.float64)).sum()/tri_area.sum())
area_groups=color_groups(F)
def clamp_displacement(x,reference,cap):
 d=x-reference;ln=np.linalg.norm(d,axis=1)
 return reference+d*np.minimum(1.,cap/np.maximum(ln,1e-30))[:,None]
def project_edge_bounds(x):
 for g in edge_groups:
  ids=E[g];a,b=ids[:,0],ids[:,1];v=x[a]-x[b]
  length=np.linalg.norm(v,axis=1)
  target=np.clip(length,.92*rest_e[g],1.08*rest_e[g])
  den=w[a]+w[b];good=(den>0)&(length>1e-10)
  dl=np.divide(target-length,den,out=np.zeros_like(den),where=good)
  n=v/np.maximum(length[:,None],1e-10)
  x[a]+=w[a,None]*dl[:,None]*n;x[b]-=w[b,None]*dl[:,None]*n
def project_area_bounds(x):
 # True rest area gradient (not a fitted deformed area). The bound is
 # non-regression of the existing metric snapshot's worst face ratios:
 # no new arbitrary relaxed maximum/minimum is introduced.
 for g in area_groups:
  ids=F[g];a,b,c=x[ids[:,0]],x[ids[:,1]],x[ids[:,2]]
  cross=np.cross(b-a,c-a);ln=np.linalg.norm(cross,axis=1)
  n=cross/np.maximum(ln[:,None],1e-12);value=ln*.5
  gb=.5*np.cross(c-a,n);gc=.5*np.cross(n,b-a);ga=-gb-gc
  grad=np.stack([ga,gb,gc],axis=1)
  target=np.clip(value,area_min*tri_area[g],area_max*tri_area[g])
  den=np.sum(w[ids]*np.sum(grad*grad,axis=2),axis=1)
  dl=np.divide(target-value,den,out=np.zeros_like(den),where=den>1e-20)
  for k in range(3):x[ids[:,k]]+=w[ids[:,k],None]*dl[:,None]*grad[:,k]
# All missing selected rays take one simultaneous inverse-area mass
# distributed projection. Multiple constraints sharing a vertex are
# averaged (Jacobi), not added as unbounded pin forces.
def project_missing_rays(x):
 tree=BVHTree.FromPolygons(x.tolist(),F.tolist(),all_triangles=True,epsilon=0.)
 active=~selected_coverage(tree)
 d2,bc,t,face=closest_patch_points(x)
 ix=np.flatnonzero(active)
 ids=F[face[ix]];b=bc[ix]
 q=(x[ids]*b[...,None]).sum(axis=1)
 ray=segment_o[ix]+t[ix,None]*dirs[ix]
 delta=ray-q;distance=np.linalg.norm(delta,axis=1)
 # Exact tangency is not a confirmed visible cover. One numerical depth
 # epsilon overshoot along the same closest direction, not a fixed point
 # offset. A degenerate coincidence supplies no misleading correction.
 den=(w[ids]*b*b).sum(axis=1)
 good=(den>0)&(distance>1e-10)
 safe=np.divide(1.+RAY_EPS/np.maximum(distance,1e-10),den,out=np.zeros_like(den),where=good)
 correction=delta*safe[:,None]
 accum=np.zeros_like(x);count=np.zeros(len(x))
 for k in range(3):
  weights=w[ids[:,k]]*b[:,k]
  np.add.at(accum,ids[:,k],weights[:,None]*correction)
  np.add.at(count,ids[:,k],((weights>0)&good).astype(float))
 x+=accum/np.maximum(count[:,None],1.)
 return {"selected_hits_before":int((~active).sum()),"missing_patch_distance_mm_quantiles":quant(np.sqrt(d2[active])*1000),"closest_face_differs_from_original":int((face!=selected_faces).sum()),"selected_zero_denom":int((den<=0).sum())}
d2,bc,t,face=closest_patch_points(p0.astype(np.float64))
print("MORPHSTAGE_DRAPE_PATCH",json.dumps({"selected_lost_right_knee_rays":len(selection),"all_prior_confirmed_target_rays":int(prior.sum()),"all_prior_losses":int(loss.sum()),"unique_original_faces":int(len(np.unique(selected_faces))),"one_ring_faces":int(len(np.unique(pair_faces))),"movable_vertices":int(movable.sum()),"material_rows":region_counts(source_ids[patch]//N),"closest_patch_residual_mm_quantiles":quant(np.sqrt(d2)*1000),"different_winning_material_face":int((face!=selected_faces).sum()),"movable_step_cap_mm":quant(step_bound[movable]*1000),"movable_total_cap_mm":quant(total_bound[movable]*1000),"triangle_area_ratio_interval": [area_min,area_max],"area_total_ratio":area_total0}),flush=True)
# Fixed one run: twice the existing 8 iterations, no tuning on results.
# Apply identical metric-bend/edge energy and actual contact projector in
# the local solve; additionally project hard existing edge limits and
# non-worsening true area bounds. Physical inputs/time/material and
# original snapshot are unchanged. This does not advance simulated time.
x=p0.astype(np.float64).copy();original=x.copy();cache=fresh_contact_cache()
sweeps=[];K=2*ITERATIONS
for iteration in range(K):
 before=x.copy()
 info=project_missing_rays(x)
 project_edges(x,w,np.zeros(len(E)));project_bends(x,w,np.zeros(len(B)))
 project_edge_bounds(x);project_area_bounds(x)
 cb,cg=project_contacts(x,w,np.zeros_like(x),cache)
 x=clamp_displacement(x,before,step_bound)
 x=clamp_displacement(x,original,total_bound)
 x[~movable]=original[~movable]
 assert np.isfinite(x).all()
 ratio=el(x)/rest_e
 info.update({"sweep":iteration+1,"contact_body":cb,"contact_other":cg,"true_edge_min":float(ratio.min()),"true_edge_max":float(ratio.max()),"max_total_displacement_mm":float(np.linalg.norm(x-original,axis=1).max()*1000)})
 sweeps.append(info)
 print("MORPHSTAGE_DRAPE_SWEEP",json.dumps(info,allow_nan=False,separators=(",",":")),flush=True)
p1=x.astype(np.float32)
assert np.array_equal(p0[~movable],p1[~movable])
assert np.array_equal(p1[:N],initial[:N])
def assess(p,tag):
 tree=BVHTree.FromPolygons(p.tolist(),F.tolist(),all_triangles=True,epsilon=0.)
 winner,signed,_=collide._covering_contacts(covered_body,p,F.reshape(-1),spine,surface=surface)
 flags=(winner>=0)&(signed>.0005)
 normal,_=ray_cover(tree,"normal");radial,_=ray_cover(tree,"source_radial")
 retained=int((prior&(normal==1)).sum())
 strict_normal=retained/int(prior.sum())
 radial_prior=init_ray["source_radial"][0]==1
 source_report={"normal_retention":strict_normal,"normal_losses":int(prior.sum())-retained,"lost_confirmed_normal_regions":region_counts(source_labels[prior&(normal!=1)]),"selected_knee_recovered":int((normal[selection]==1).sum()),"other_original_normal_retention":int((prior&(normal==1)&~np.isin(np.arange(len(prior)),selection)).sum())/int(prior.sum()-len(selection)),"source_radial_retention":float((radial_prior&(radial==1)).sum()/radial_prior.sum())}
 old_coverage=float((winner>=0).mean());actual_self,actual_body,actual_layers=overlaps(p);M=metrics(p)
 ar=adv_area(p.astype(np.float64))/tri_area
 total_area=float(adv_area(p.astype(np.float64)).sum()/tri_area.sum())
 ar_error=abs(total_area-1.)
 views={};panels=[]
 for yaw in VIEWS:
  old=init_views[yaw];new=cloth_view(tree,static_views[yaw]);lost=old&~new;keep=old&new;gained=~old&new
  views[str(yaw)]={"prior":int(old.sum()),"retained":int(keep.sum()),"newly_visible":int(lost.sum()),"retention":float(keep.sum()/old.sum())}
  pixels=np.full((W*H,3),[31,36,45],np.uint8);pixels[static_views[yaw][3]]=[63,67,76]
  pixels[keep]=[42,155,115];pixels[gained]=[51,109,179];pixels[lost]=[220,80,83]
  panels.append(pixels.reshape(H,W,3))
 gates={"old_proxy_zero":int(flags.sum())==0,"old_proxy_retention":old_coverage>=.95,"true_edges":M["n_under"]==0 and M["n_over"]==0,"true_area_worst_nonregression":float(ar.min())>=area_min-1e-7 and float(ar.max())<=area_max+1e-7,"true_total_area_error_nonregression":ar_error<=abs(area_total0-1.)+1e-7,"true_body_and_other_layer_contact":actual_self==actual_body==0 and not any(actual_layers.values()) and all(M[k][0]==0 for k in ("body_v","body_e","body_f")),"fixed_reference_support":M["pin_max_mm"]==0.,"normal_ray_coverage":strict_normal>=.95,"five_view_cover":all(v["retention"]>=.95 for v in views.values())}
 result={"label":tag,"old_proxy_pokes":int(flags.sum()),"old_proxy_coverage":old_coverage,"old_proxy_flag_regions":region_counts(source_labels[flags]),"metric":M,"true_area_ratio_quantiles":quant(ar),"true_total_area_ratio":total_area,"actual_triangle_body_overlap":actual_body,"actual_triangle_nonadjacent_self_overlap":actual_self,"actual_triangle_other_layer_overlap":actual_layers,"source_rays":source_report,"five_exact_views":views,"gates":gates,"all_gates_pass":all(gates.values())}
 print("MORPHSTAGE_DRAPE_RESULT",json.dumps(result,allow_nan=False,separators=(",",":")),flush=True)
 return result,np.concatenate(panels,axis=1),normal
baseline,view0,n0=assess(p0,"metric_baseline")
candidate,view1,n1=assess(p1,"local_finite_sliding_candidate")
assert baseline["old_proxy_pokes"]==3053 and baseline["source_rays"]["normal_losses"]==660
disp=np.linalg.norm(p1-p0,axis=1)
print("MORPHSTAGE_DRAPE_FINAL",json.dumps({"sweeps":K,"candidate_fixed_reference_outside_patch":True,"changed_vertices":int((disp>1e-9).sum()),"moved_max_mm":float(disp.max()*1000),"moved_rms_mm":float(np.sqrt(np.mean(disp**2))*1000),"newly_recovered_all_confirmed_rays":int((prior&(n0!=1)&(n1==1)).sum()),"newly_lost_baseline_retained_rays":int((prior&(n0==1)&(n1!=1)).sum()),"strict_all_gate_pass":candidate["all_gates_pass"],"failed_gates":[k for k,v in candidate["gates"].items() if not v],"static_only":True}),flush=True)
from test_gnm_visual_diagnostic import _png
montage=np.concatenate([view0,view1],axis=0);png=_png(montage)
print("MORPHSTAGE_DRAPE_RASTER",json.dumps({"shape":list(montage.shape),"local_coverage_montage_sha256":hashlib.sha256(png).hexdigest(),"views":VIEWS,"rows":["baseline","finite_sliding_static_candidate"]}),flush=True)
if render_path is not None:
 fd=os.open(render_path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,"wb") as f:f.write(png)
