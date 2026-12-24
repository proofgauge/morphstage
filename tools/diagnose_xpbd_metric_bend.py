"""Local-only true-metric bending XPBD comparison on an authentic GNM hem band.

Custom isolated XPBD with material-metric bending, using installed Blender only for exact triangle BVH. Not the native Blender cloth solver, a production garment or a passing full-body simulation.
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
 render_path=render_dir/'xpbd-chiton-metric-bend-comparison.png'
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
 for g in bend_groups:
  comp=bend_compliance[g]/DT**2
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
def fresh_contact_cache():
 return {'point':np.zeros((len(sample_ids),3)), 'distance':np.zeros(len(sample_ids)), 'outside':np.zeros(len(sample_ids),bool), 'exact_queries':0, 'certified_skips':0}

def project_contacts(x,w,accum,cache):
 hits_body=hits_other=0
 for g in sample_groups:
  ids=sample_ids[g];weights=sample_weights[g]
  p=(x[ids]*weights[...,None]).sum(axis=1)
  n=np.zeros_like(p);violation=np.zeros(len(p))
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

# Initial reference-surface coverage proxy uses actual lower-body skin
# vertices + original triangle centres, not newly fabricated samples.
# This is a bounded strip/body proxy, not the full garment inner-layer gate.
spine=collide.spine_polyline(r["joints"],A["manifest"]["jointNames"])
body_samples=collide._inner_samples(skin_vertices,skin_faces.reshape(-1))
old_i,old_s,_=collide._covering_contacts(body_samples,initial,F.reshape(-1),spine,surface=surface)
covered_body=body_samples[old_i>=0]
assert len(covered_body)>0
print("MORPHSTAGE_XPBD_BODY_COVER_PROXY",json.dumps({"full_skin_samples":len(body_samples),"original_covered_samples":len(covered_body),"initial_poke_count":int(((old_i>=0)&(old_s>.0005)).sum()),"self_body_other_initial":overlaps(x0)}),flush=True)
def body_coverage(p):
 ii,ss,_=collide._covering_contacts(covered_body,p,F.reshape(-1),spine,surface=surface)
 return {"retained":float((ii>=0).mean()),"pokes":int(((ii>=0)&(ss>.0005)).sum())}
def run(m,label,wind):
 w=1./m;w[:N]=0.
 x=x0.copy();v=np.zeros_like(x);cache=fresh_contact_cache()
 frames=[];checks=[];coverage=[];internal_max=0.;internal_min=math.inf;internal_over=internal_under=0
 worst=None;contact_counts=np.zeros(2,dtype=np.int64);timer=time.perf_counter()
 for k in range(STEPS+1):
  if k:
   x,v,hits,speed=step(x,v,m,w,wind,(k-1)*DT,cache)
   contact_counts+=hits
  ratio64=el(x)/rest_e
  internal_max=max(internal_max,float(ratio64.max()));internal_min=min(internal_min,float(ratio64.min()))
  internal_over+=int((ratio64>1.08).sum());internal_under+=int((ratio64<.92).sum())
  ix=int(np.argmax(ratio64))
  if worst is None or float(ratio64[ix])>worst["ratio"]:
   i,j=E[ix];ra,ca=divmod(int(source_ids[i]),N);rb,cb=divmod(int(source_ids[j]),N)
   worst={"ratio":float(ratio64[ix]),"step":k,"time_s":k*DT,"edge":[int(source_ids[i]),int(source_ids[j])],"kind":"ring" if ra==rb else ("longitudinal" if ca==cb else "diagonal"),"source_rows":[ra,rb],"rest_length_mm":float(rest_e[ix]*1000),"endpoint_mass_kg":m[[i,j]].tolist(),"dual_area_mm2":float(edge_area[ix]*1e6),"edge_stiffness_n_per_m":float(1/edge_compliance[ix]),"absolute_stretch_mm":float((float(ratio64[ix])-1)*rest_e[ix]*1000)}
  if k%5==0:
   p=x.astype(np.float32);frames.append(p.copy())
   check=metrics(p);self_hits,body_hits,layer_hits=overlaps(x)
   check.update(self_overlap=self_hits,body_triangle_overlap=body_hits,layer_overlaps=layer_hits)
   checks.append(check)
   if k in (0,30,60,90,120):
    cov=body_coverage(p);coverage.append(cov)
    print("MORPHSTAGE_XPBD_FRAME",json.dumps({"mass":label,"wind":wind,"frame":k//5+1,"time_s":k*DT,"elapsed_s":round(time.perf_counter()-timer,3),"contact_projections":contact_counts.tolist(),"body_source_cover_proxy":cov,**check},allow_nan=False),flush=True)
 trajectory=np.stack(frames);np.testing.assert_array_equal(trajectory[0],initial)
 assert cache['exact_queries']+cache['certified_skips']==len(sample_ids)*ITERATIONS*STEPS
 body_max=[max(c[key][0] for c in checks) for key in ("body_v","body_e","body_f")]
 bodyover=max(c["body_triangle_overlap"] for c in checks)
 selfover=max(c["self_overlap"] for c in checks)
 otherover={name:max(c["layer_overlaps"][name] for c in checks) for name,_,_,_ in colliders}
 edge_over=sum(c["n_over"] for c in checks);edge_under=sum(c["n_under"] for c in checks)
 hem_min=min(c["hem_min_y"] for c in checks);pin_max=max(c["pin_max_mm"] for c in checks)
 cover_min=min(c["retained"] for c in coverage)
 cov_pokes=max(c["pokes"] for c in coverage)
 passed=(max(body_max)==0 and bodyover==0 and selfover==0 and max(otherover.values())==0
   and edge_over==edge_under==internal_over==internal_under==0
   and pin_max<=1e-6 and hem_min>=0 and cover_min>=.95 and cov_pokes==0)
 summary={"mass":label,"wind":wind,"authored_frames":len(checks),"internal_states":STEPS+1,"body_counts_max":body_max,"body_triangle_overlap_max":bodyover,"nonadjacent_self_overlap_max":selfover,"other_layer_overlap_max":otherover,"pin_max_mm":pin_max,"hem_min_y":hem_min,"authored_edge_min":min(c["edge_min"] for c in checks),"authored_edge_max":max(c["edge_max"] for c in checks),"authored_over_count":edge_over,"authored_under_count":edge_under,"internal_edge_min":internal_min,"internal_edge_max":internal_max,"internal_over_count":internal_over,"internal_under_count":internal_under,"worst_internal_edge":worst,"body_proxy_retained_min_at_5_checkpoints":cover_min,"body_proxy_pokes_max_at_5_checkpoints":cov_pokes,"real_triangle_contact_projection_counts":contact_counts.tolist(),"BVH_exact_queries":cache["exact_queries"],"BVH_certified_skips":cache["certified_skips"],"authored_frame_edge_max":[c["edge_max"] for c in checks],"authored_frame_hem_disp_mm":[c["hem_disp_mean_mm"] for c in checks],"bounded_gate_pass":bool(passed),"elapsed_s":round(time.perf_counter()-timer,3)}
 print("MORPHSTAGE_XPBD_SUMMARY",json.dumps(summary,allow_nan=False),flush=True)
 return trajectory,summary
# Exactly one bending candidate, with prior area-mass zero/pulse as fixed baseline.
# No new uniform mass arm or parameter search.
results={}
name="area_metric_bend"
for wind in (False,True):
 data,summary=run(m_area,name,wind);results[(name,wind)]=(data,summary)
selected=(0,6,12,18,24)
rms=lambda q:float(np.sqrt(np.mean(np.sum(q[-N:]**2,axis=1)))*1000)
zero,zs=results[(name,False)];pulse,ps=results[(name,True)]
delta=pulse-zero
r0=[rms(delta[i]) for i in selected]
signed=[float(np.mean(delta[i,-N:]@direction)*1000) for i in selected]
prefix=float(np.linalg.norm(delta[:7],axis=2).max()*1000)
print("MORPHSTAGE_XPBD_CAUSAL",json.dumps({"mass":name,"zero_gate_pass":zs["bounded_gate_pass"],"pulse_gate_pass":ps["bounded_gate_pass"],"prefix_max_mm":prefix,"hem_rms_delta_mm":r0,"hem_signed_wind_delta_mm":signed,"wind_gate_pass":bool(zs["bounded_gate_pass"] and ps["bounded_gate_pass"] and prefix==0. and signed[3]>0. and r0[-1]>0.)},allow_nan=False),flush=True)
# Actual bounded strip projections only; no official body imagery exported.
from test_gnm_visual_diagnostic import _project,_png
panels=[];diagnostics=[]
for (name,wind),(data,summary) in results.items():
 row=[]
 for i in (0,12,24):
  view=[]
  for yaw in (0,90):
   pic=_project([(2,data[i],F.reshape(-1),(111,143,171))],yaw)
   diagnostics.append({"mass":name,"wind":wind,"frame":i+1,"yaw":yaw,"foreground":int(np.any(pic!=np.array([31,36,45]),axis=-1).sum()),"png_sha256":hashlib.sha256(_png(pic)).hexdigest()})
   view.append(pic)
  row.append(np.concatenate(view,axis=1))
 panels.append(np.concatenate(row,axis=1))
montage=np.concatenate(panels,axis=0);png=_png(montage)
print("MORPHSTAGE_XPBD_RASTER",json.dumps({"shape":list(montage.shape),"png_sha256":hashlib.sha256(png).hexdigest(),"frames":diagnostics},separators=(",",":")),flush=True)
if render_path is not None:
 fd=os.open(render_path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,"wb") as f:f.write(png)
 print("MORPHSTAGE_XPBD_LOCAL_RASTER_WRITTEN",hashlib.sha256(png).hexdigest(),flush=True)
