"""Local-only planar two-panel chiton material initialization on the authentic GNM hem band.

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
 render_path=render_dir/'xpbd-planar-chiton-initialization.png'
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

# Physical material is a different flat cut, not the old skin-envelope rest.
# Old source IDs are NOT assigned to the new cloth (only the 40 explicitly
# corresponding reference cut supports). Two rectangular panels, side
# seams identified, open hem and top cut. This is a CROPPED lower witness:
# no claim that the chiton is a separate skirt or that this is a real
# historical waist attachment/whole shoulder-fastened garment.
old_faces=F.copy();old_initial=initial.copy();old_rest=rest.copy()
old_ring=old_initial[:N].astype(np.float64)
original_rest_area=float(tri_area.sum())
original_rest_longitudinal_mean=float(np.linalg.norm(np.diff(old_rest.reshape(-1,N,3).astype(np.float64),axis=0),axis=2).sum(axis=0).mean())
# Hold old true panel area and total 0.18 kg/m2 fabric mass exactly, but
# redistribute into rectangular material coordinates. Use mean original
# longitudinal true material length as height rather than the projected
# Y span; no extra material or historical standard-size claim.
H_mat=original_rest_longitudinal_mean
W_mat=original_rest_area/H_mat
chord=np.roll(old_ring,-1,axis=0)-old_ring
length=np.linalg.norm(chord,axis=1);support_perimeter=float(length.sum())
assert np.all(length>0) and W_mat>support_perimeter
gather=W_mat/support_perimeter
# Each original support interval corresponds to two physical material
# subdivisions of equal length. Variable sampling is permitted on one
# rectangle; no body contours enter the 2D rest metric. This preserves
# all 40 exact old cut support coordinates yet allows intervening folded
# cloth: the free midpoint lies on a circle intersection of radii ds/2.
# Pick the outward horizontal perpendicular only for initial placement.
# This is an analytical unstrained gathered placement, not equilibrium.
ncol=2*N;nrow=len(old_initial)//N
du=np.repeat(length*gather*.5,2)
assert abs(du.sum()-W_mat)<1e-12
u=np.r_[0.,np.cumsum(du[:-1])]
v=np.linspace(0.,H_mat,nrow)
U,V=np.meshgrid(u,v)
uv=np.column_stack([U.ravel(),V.ravel()])
qtop=np.empty((ncol,3),np.float64);qtop[::2]=old_ring
center=old_ring.mean(0)
mid=(old_ring+np.roll(old_ring,-1,axis=0))*.5
outward=np.cross(chord,np.array([0.,1.,0.]))
outward/=np.linalg.norm(outward,axis=1)[:,None]
outward*=np.where(np.sum(outward*(mid-center),axis=1)>=0,1.,-1.)[:,None]
amplitude=.5*np.sqrt((length*gather)**2-length**2)
qtop[1::2]=mid+amplitude[:,None]*outward
np.testing.assert_allclose(np.linalg.norm(np.roll(qtop,-1,axis=0)-qtop,axis=1),du,rtol=0,atol=1e-12)
p_new=np.concatenate([qtop-np.array([0.,dy,0.]) for dy in v],axis=0)
faces_new=[]
for row in range(nrow-1):
 for j in range(ncol):
  a=row*ncol+j;b=row*ncol+(j+1)%ncol;c=a+ncol;d=b+ncol
  faces_new.extend([(a,b,c),(b,d,c)])
Fnew=np.asarray(faces_new,np.int32)
Enew=np.unique(np.sort(np.concatenate([Fnew[:,[0,1]],Fnew[:,[1,2]],Fnew[:,[2,0]]]),axis=1),axis=0)
# Unwrap across the sewn seam in material space. Do not compute material
# rest lengths from the 3D initialized folds (or the original shell!).
def uv_delta(aa,bb):
 d=uv[bb]-uv[aa];d[:,0]=(d[:,0]+W_mat*.5)%W_mat-W_mat*.5;return d
rest_len=np.linalg.norm(uv_delta(Enew[:,0],Enew[:,1]),axis=1)
ta1=uv_delta(Fnew[:,0],Fnew[:,1]);ta2=uv_delta(Fnew[:,0],Fnew[:,2])
rest_area=.5*np.abs(ta1[:,0]*ta2[:,1]-ta1[:,1]*ta2[:,0])
assert np.all(rest_len>0) and np.all(rest_area>0)
np.testing.assert_allclose(rest_area.sum(),original_rest_area,rtol=0,atol=1e-12)
# The two side seams are columns 0 and 40, welded along full panel height.
# Each separate rectangle has exact width by cumulative U and the same H;
# no seam springs or artificial closing force are used.
widths=np.array([u[N],W_mat-u[N]])
assert np.all(widths>0)
np.testing.assert_allclose(widths.sum()*H_mat,original_rest_area,rtol=0,atol=1e-12)
vertex_area_new=np.zeros(len(p_new));np.add.at(vertex_area_new,Fnew.ravel(),np.repeat(rest_area/3.,3))
mass_new=.18*vertex_area_new
np.testing.assert_allclose(mass_new.sum(),m_area.sum(),rtol=0,atol=1e-12)
# Count topological boundary edges and connected components. Only top and
# hem are intentionally open; both sewn sides are connected with no extra
# gap or duplicated seam vertices.
all_edges=np.sort(np.concatenate([Fnew[:,[0,1]],Fnew[:,[1,2]],Fnew[:,[2,0]]]),axis=1)
edge_ids,edge_count=np.unique(all_edges,axis=0,return_counts=True)
boundary=edge_ids[edge_count==1]
assert len(boundary)==2*ncol and np.all((boundary//ncol==0)|(boundary//ncol==nrow-1)) and np.max(edge_count)==2
assert len(p_new)==800 and len(Fnew)==1440
np.testing.assert_array_equal(p_new[:ncol:2],old_ring)
# Compare true 2D geometry vs placed folds mathematically, with
# independent exact rectangle seam and area identities.
ring_edge=Enew[:,0]//ncol==Enew[:,1]//ncol
long_edge=Enew[:,0]%ncol==Enew[:,1]%ncol
np.testing.assert_allclose(rest_len[long_edge],H_mat/(nrow-1),rtol=0,atol=1e-12)
ring_ids=Enew[ring_edge]%ncol
starts=np.where((ring_ids[:,0]==0)&(ring_ids[:,1]==ncol-1),ncol-1,ring_ids[:,0])
np.testing.assert_allclose(rest_len[ring_edge],du[starts],rtol=0,atol=1e-12)
# Absolute material area is matched, force coefficient remains exactly
# prior areal mass/normal drag field. This is initialization, so we do not
# yet integrate wind or gravity or pretend it is a solved drape.
def hull2(q):
 points=sorted(set(map(tuple,q)))
 def c(a,b,x):return (b[0]-a[0])*(x[1]-a[1])-(b[1]-a[1])*(x[0]-a[0])
 if len(points)<3:return np.asarray(points)
 lo=[];hi=[]
 for z in points:
  while len(lo)>=2 and c(lo[-2],lo[-1],z)<=0:lo.pop()
  lo.append(z)
 for z in reversed(points):
  while len(hi)>=2 and c(hi[-2],hi[-1],z)<=0:hi.pop()
  hi.append(z)
 return np.asarray(lo[:-1]+hi[:-1])
def slice_hull(p,f,y):
 tri=p[f];arr=[]
 for a,b in ((0,1),(1,2),(2,0)):
  x=tri[:,a];z=tri[:,b];ok=(((x[:,1]<=y)&(z[:,1]>=y))|((z[:,1]<=y)&(x[:,1]>=y)))&(np.abs(z[:,1]-x[:,1])>1e-12)
  xx=x[ok];zz=z[ok];t=(y-xx[:,1])/(zz[:,1]-xx[:,1])
  arr.append((xx+(zz-xx)*t[:,None])[:,[0,2]])
 return hull2(np.concatenate(arr,axis=0))
def perimeter(q):return float(np.linalg.norm(np.roll(q,-1,axis=0)-q,axis=1).sum())
ys=np.linspace(float(p_new[-ncol:,1].min()),float(p_new[:ncol,1].max()),41)
section=[]
for y in ys:
 hull=slice_hull(skin_vertices.astype(np.float64),skin_faces,y)
 if len(hull)>=3:section.append(perimeter(hull)+2.*math.pi*float(collide.BODY_CLEARANCE))
assert section
print("MORPHSTAGE_PLANAR_MATERIAL",json.dumps({"old_true_area_m2":original_rest_area,"old_true_mean_longitudinal_length_m":H_mat,"old_support_perimeter_m":support_perimeter,"old_rest_ring_perimeters_m":[perimeter(q) for q in old_rest.reshape(-1,N,3)],"new_true_rectangle_circumference_m":W_mat,"new_panel_widths_m":widths.tolist(),"new_true_height_m":H_mat,"new_true_area_m2":float(rest_area.sum()),"same_total_material_mass_kg":float(mass_new.sum()),"gather_ratio":gather,"new_free_pleat_amplitude_mm":quant(amplitude*1000),"new_face_count":len(Fnew),"new_vertex_count":len(p_new),"new_edge_count":len(Enew),"new_material_edge_mm":quant(rest_len*1000),"new_material_area_mm2":quant(vertex_area_new*1e6),"original_support_count":N,"new_free_top_midpoints":N,"open_boundary_edges":len(boundary),"body_section_max_sampled_hull_with_8mm_offset_perimeter_m":float(max(section)),"declared_gravity_mps2":9.81,"declared_wind_max_mps":2.,"declared_wind_direction_deg":40.,"declared_density_kg_m2":.18,"declared_normal_drag":1.,"declared_air_density":1.225,"pressure_accel_per_pa_unique":quant(vertex_area_new/mass_new),"motion_integrated":False},allow_nan=False),flush=True)
# Full old compatibility gate plus true source and independently verified
# new FLAT material metric. Existing source population and cameras are
# unchanged, including old prior-confirmed body ray set and proxy.
def area3(p,f):
 t=p[f].astype(np.float64);return np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)*.5
def report(tag,p,f,e,material_l,material_a,pin_error):
 p=p.astype(np.float32)
 tree=BVHTree.FromPolygons(p.tolist(),f.tolist(),all_triangles=True,epsilon=0.)
 ratio=np.linalg.norm(p[e[:,1]].astype(np.float64)-p[e[:,0]].astype(np.float64),axis=1)/material_l
 area_ratio=area3(p,f)/material_a
 sample_types=[p,p[e].mean(1),p[f].mean(1)]
 old_body=[collide.penetration_stats(q,surface,c) for q,c in zip(sample_types,[.001,0.,0.],strict=True)]
 bvh_gap=[];bvh_margins=[]
 for q in sample_types:
  gaps=[]
  for z in q:
   hit,no,face,dist=body_tree.find_nearest(tuple(z))
   assert face is not None
   side=float((z-np.asarray(hit))@(np.asarray(no)*sign[face]))
   gaps.append(float(dist) if side>=0 else -float(dist))
  gaps=np.array(gaps)
  bvh_gap.append(float(gaps.min()))
  bvh_margins.append(int((gaps<collide.BODY_CLEARANCE-1e-7).sum()))
 other_margin={}
 for name,other,bbmin,bbmax in colliders:
  ds=[]
  for q in sample_types:
   for z in q:
    if not np.all((z>=bbmin-.006)&(z<=bbmax+.006)):continue
    hit,no,face,dist=other.find_nearest(tuple(z),.006)
    if face is not None:ds.append(float(dist))
  other_margin[name]=len(ds)
 self0=sum(1 for i,j in tree.overlap(tree) if i<j and not np.any(f[i,:,None]==f[j,None,:]))
 body0=len(tree.overlap(body_tree));other0={name:len(tree.overlap(tr)) for name,tr,_,_ in colliders}
 winner,signed,_=collide._covering_contacts(covered_body,p,f.reshape(-1),spine,surface=surface)
 flags=(winner>=0)&(signed>.0005)
 normal,_=ray_cover(tree,"normal");radial,_=ray_cover(tree,"source_radial")
 prior=init_ray["normal"][0]==1;radial_prior=init_ray["source_radial"][0]==1
 normal_retain=float((prior&(normal==1)).sum()/prior.sum())
 radial_retain=float((radial_prior&(radial==1)).sum()/radial_prior.sum())
 views={};panels=[]
 for yaw in VIEWS:
  old=init_views[yaw];new=cloth_view(tree,static_views[yaw]);keep=old&new;lost=old&~new;gained=~old&new
  views[str(yaw)]={"prior":int(old.sum()),"retained":int(keep.sum()),"newly_visible":int(lost.sum()),"retention":float(keep.sum()/old.sum())}
  pix=np.full((W*H,3),[31,36,45],np.uint8);pix[static_views[yaw][3]]=[63,67,76];pix[keep]=[42,155,115];pix[gained]=[51,109,179];pix[lost]=[220,80,83]
  panels.append(pix.reshape(H,W,3))
 gates={"unchanged_old_proxy_zero":int(flags.sum())==0,"unchanged_old_proxy_retention":float((winner>=0).mean())>=.95,"unchanged_true_edge_limits":bool(np.all((ratio>=.92)&(ratio<=1.08))),"true_area_8percent":bool(np.all((area_ratio>=.92)&(area_ratio<=1.08))),"true_total_area_error_le_point1percent":abs(float(area3(p,f).sum()/material_a.sum())-1.)<=.001,"unchanged_body_sample_and_all_triangle_contact":not any(k[0] for k in old_body) and body0==self0==0 and not any(other0.values()),"true_sampled_body_and_other_margin":not any(bvh_margins) and not any(other_margin.values()),"exact_original_cut_supports":pin_error==0.,"true_baseline_confirmed_normals":normal_retain>=.95,"all_five_exact_views":all(q["retention"]>=.95 for q in views.values())}
 result={"label":tag,"old_proxy_pokes":int(flags.sum()),"old_proxy_retention":float((winner>=0).mean()),"flag_regions":region_counts(source_labels[flags]),"true_material_edge_ratio":quant(ratio),"n_compressed":int((ratio<.92).sum()),"n_extended":int((ratio>1.08).sum()),"true_face_area_ratio":quant(area_ratio),"true_total_area_ratio":float(area3(p,f).sum()/material_a.sum()),"old_body_sample_v_e_f":old_body,"true_body_signed_nearest_min_mm":[x*1000 for x in bvh_gap],"true_body_margin_below_8mm_counts_v_e_f":bvh_margins,"other_layer_sample_gap_below_6mm_counts":other_margin,"true_body_triangle_overlap":body0,"nonadjacent_self_triangle_overlap":self0,"actual_other_layer_triangle_overlap":other0,"old_support_error_mm":pin_error*1000,"hem_min_y":float(p[-(N if tag=="old_authentic_initial" else ncol):,1].min()),"all_normal_source_retention":normal_retain,"all_normal_source_n_retained":int((prior&(normal==1)).sum()),"all_normal_source_loss_regions":region_counts(source_labels[prior&(normal!=1)]),"all_radial_source_retention":radial_retain,"views":views,"gates":gates,"all_initial_gates_pass":all(gates.values())}
 print("MORPHSTAGE_PLANAR_INIT_RESULT",json.dumps(result,allow_nan=False,separators=(",",":")),flush=True)
 return result,np.concatenate(panels,axis=1)
baseline,view0=report("old_authentic_initial",old_initial,old_faces,E,rest_e,tri_area,0.)
candidate,view1=report("new_rectangular_pattern_gathered_placement",p_new,Fnew,Enew,rest_len,rest_area,float(np.max(np.linalg.norm(p_new[:ncol:2]-old_ring,axis=1))))
assert baseline["old_proxy_pokes"]==0 and baseline["all_normal_source_n_retained"]==8388
print("MORPHSTAGE_PLANAR_INIT_FINAL",json.dumps({"candidate_material_is_distinct":True,"strict_initial_feasibility_pass":candidate["all_initial_gates_pass"],"failed_gates":[k for k,v in candidate["gates"].items() if not v],"static_initialization_only":True,"gravity_or_wind_integrated":False,"production_or_full_garment_claim":False}),flush=True)
from test_gnm_visual_diagnostic import _png
montage=np.concatenate([view0,view1],axis=0);png=_png(montage)
print("MORPHSTAGE_PLANAR_INIT_RASTER",json.dumps({"shape":list(montage.shape),"local_coverage_montage_sha256":hashlib.sha256(png).hexdigest(),"views":VIEWS,"rows":["old_authentic_initial","new_planar_pattern_gathered_initialization"]}),flush=True)
if render_path is not None:
 fd=os.open(render_path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,"wb") as f:f.write(png)
