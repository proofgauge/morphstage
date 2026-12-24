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
 render_path=render_dir/'xpbd-planar-phase-trace.png'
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


def quant(v):return np.quantile(v,[0,.05,.5,.95,1]).tolist() if len(v) else []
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
E=Enew;F=Fnew;rest_e=rest_len;tri_area=rest_area;vertex_area=vertex_area_new;m_area=mass_new
x0=p_new.astype(np.float64).copy();nverts=len(x0)
fixed=np.arange(0,ncol,2,dtype=np.int32)
assert len(fixed)==40 and len(x0)==800 and len(F)==1440
w=1./m_area;w[fixed]=0.
assert np.count_nonzero(w==0)==40
np.testing.assert_allclose(m_area.sum(),.20531643630270108,rtol=0,atol=1e-12)
edge_lookup={tuple(e):i for i,e in enumerate(E)}
edge_area=np.zeros(len(E),dtype=np.float64)
for f,area0 in zip(F,tri_area,strict=True):
 for a,b in ((f[0],f[1]),(f[1],f[2]),(f[2],f[0])):
  edge_area[edge_lookup[tuple(sorted((int(a),int(b))))]]+=area0/3.
assert np.all(edge_area>0) and abs(edge_area.sum()-tri_area.sum())<1e-12
MEMBRANE_MODULUS=500.
edge_compliance=rest_e*rest_e/(MEMBRANE_MODULUS*edge_area)
# Fixed experiment parameters: no resolution search or retuning between arms.
DT=1./120.;ITERATIONS=8;STEPS=60
AIR_DENSITY=1.225;AIR_SPEED_MAX=2.;DRAG=1.;AIR_DAMPING=.6
BEND_ENERGY_J=.002;FRICTION=.25
GRAVITY=np.array([0.,-9.81,0.])
direction=np.array([math.sin(math.radians(40)),0.,math.cos(math.radians(40))])
# Deterministic independent hyperedge groups for sequential XPBD updates.
def color_groups(ids):
 used=np.zeros(nverts,dtype=np.uint64);group=[]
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

# Actual periodic flat rectangle: material ring and longitudinal
# directions are straight in the unwrapped rest plane, including seams.
# No initial pleat curvature is declared to be rest curvature.
B=[]
for i in range(nrow):
 for c in range(ncol):
  B.append((i*ncol+(c-1)%ncol,i*ncol+c,i*ncol+(c+1)%ncol))
for i in range(1,nrow-1):
 for c in range(ncol):B.append(((i-1)*ncol+c,i*ncol+c,(i+1)*ncol+c))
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

a=uv_delta(B[:,0],B[:,1]);bb=uv_delta(B[:,1],B[:,2])
l0=np.linalg.norm(a,axis=1);l1=np.linalg.norm(bb,axis=1)
assert np.all(l0>0) and np.all(l1>0)
np.testing.assert_allclose(a/l0[:,None],bb/l1[:,None],atol=1e-12,rtol=0)
bend_rest=np.full(len(B),CHORD_EPS)
h=(l0+l1)*.5
A_b=vertex_area[B[:,1]]*.5
# Preserve the previous metric-bend experimental rigidity, NOT a new
# calibration against old-shaped or current 3D rest.
D=.00011968549358315485
bend_compliance=1./(D*A_b/(h*h))
assert np.all(np.isfinite(bend_compliance)) and np.min(bend_compliance)>0.
# Verify gradient on genuine new initial folds, including seam points.
ids=B[[0,1,ncol-1,ncol,399,800,1000,1300]]
cd,grad=bend_data(x0,ids)
maxerr=0.
for j,ii in enumerate(ids):
 for k,v in enumerate(ii):
  for axis in range(3):
   eps=1e-9;plus=x0.copy();minus=x0.copy();plus[v,axis]+=eps;minus[v,axis]-=eps
   num=(bend_data(plus,ids[j:j+1])[0][0]-bend_data(minus,ids[j:j+1])[0][0])/(2*eps)
   maxerr=max(maxerr,float(abs(num-grad[j,k,axis])))
   assert abs(num-grad[j,k,axis])<2e-5
print("MORPHSTAGE_PLANAR_DYNAMICS_PARAMETERS",json.dumps({"dt_s":DT,"steps":STEPS,"iterations":ITERATIONS,"authored_fps":24,"same_membrane_modulus_n_m":MEMBRANE_MODULUS,"same_metric_bend_rigidity_j":D,"flat_bend_rest_chord":CHORD_EPS,"free_vertices":int(np.count_nonzero(w)),"fixed_original_cut_supports":len(fixed),"material_area_m2":float(tri_area.sum()),"total_material_mass_kg":float(m_area.sum()),"edge_constraints":len(E),"bend_constraints":len(B),"initial_fold_gradient_max_error":maxerr,"same_air_density":AIR_DENSITY,"same_normal_drag":DRAG,"same_damping":AIR_DAMPING,"same_friction_proxy":FRICTION,"wind_max_mps":AIR_SPEED_MAX,"wind_direction_deg":40.,"wind_prefix_zero_through_s":.25,"tested_through_s":.5}),flush=True)
vert_ids=np.repeat(np.arange(nverts,dtype=np.int32)[:,None],3,axis=1)
sample_ids=np.concatenate([vert_ids,np.column_stack([E,E[:,1]]),F])
sample_weights=np.concatenate([np.tile([1.,0.,0.],(nverts,1)),np.tile([.5,.5,0.],(len(E),1)),np.full((len(F),3),1./3)])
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
 before=x.copy();x=x+DT*newv;x[fixed]=x0[fixed]
 lam=np.zeros(len(E));lb=np.zeros(len(B));accum=np.zeros_like(x)
 contact_b=contact_g=0
 for iteration in range(ITERATIONS):
  project_edges(x,w,lam)
  project_bends(x,w,lb)
  cb,cg=project_contacts(x,w,accum,cache);contact_b+=cb;contact_g+=cg
  x[fixed]=x0[fixed]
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
 v[fixed]=0.
 if not np.isfinite(x).all() or not np.isfinite(v).all() or np.max(np.abs(x))>5.:
  raise RuntimeError("Simulation escaped bounded reference")
 return x,v,(contact_b,contact_g),speed

# Exact no-retuning numerical observer of the first 5 already-defined
# gravity steps, separate from the full .5s experiment. Every instrumented
# final state/velocity/contact count is compared against uninstrumented
# step() from the same source. No alternate physical parameter is used.
INIT_VAL,_=bend_data(x0,B)
angles=lambda z: np.degrees(2.*np.arcsin(np.clip(np.sqrt(np.maximum(0.,z*z-CHORD_EPS**2))*.5,0.,1.)))
initial_angles=angles(INIT_VAL)
is_ring=B[:,0]//ncol==B[:,2]//ncol
def vid(i):return [int(i//ncol),int(i%ncol)]
def edge_info(e,ratio):
 row=E[e];kind="ring" if row[0]//ncol==row[1]//ncol else ("longitudinal" if row[0]%ncol==row[1]%ncol else "diagonal")
 near=np.flatnonzero(np.any(np.isin(B,row),axis=1))
 return {"material_vertices":[vid(v) for v in row],"kind":kind,"rest_mm":float(rest_e[e]*1000),"ratio":float(ratio[e]),"touches_fixed_support":bool(np.any(np.isin(row,fixed))),"adjacent_initial_turn_deg_max":float(initial_angles[near].max())}
def edge_ratios(x):
 return np.linalg.norm(x[E[:,0]]-x[E[:,1]],axis=1)/rest_e
def phase_info(x,phase,step_nr,it,before=None):
 rat=edge_ratios(x);out=(rat<.92)|(rat>1.08);good=~out
 m={"step":step_nr,"iteration":it,"phase":phase,"edge_min":float(rat.min()),"edge_max":float(rat.max()),"compressed":int((rat<.92).sum()),"extended":int((rat>1.08).sum()),"worst_low":edge_info(int(np.argmin(rat)),rat),"worst_high":edge_info(int(np.argmax(rat)),rat)}
 if before is not None:
  pre=edge_ratios(before);prebad=(pre<.92)|(pre>1.08)
  m.update({"newly_failed":int((~prebad&out).sum()),"newly_repaired":int((prebad&good).sum()),"max_vertex_delta_mm":float(np.linalg.norm(x-before,axis=1).max()*1000)})
 return m
def bend_observer(x,w,lam):
 records=[]
 for gg in bend_groups:
  comp=bend_compliance[gg]/DT**2
  ids=B[gg];value,gradient=bend_data(x,ids)
  C=value-bend_rest[gg]
  denom=(w[ids]*np.sum(gradient*gradient,axis=2)).sum(axis=1)+comp
  dl=(-C-comp*lam[gg])/denom;lam[gg]+=dl
  amount=np.zeros(len(gg))
  for kk in range(3):
   delta=w[ids[:,kk],None]*dl[:,None]*gradient[:,kk]
   x[ids[:,kk]]+=delta
   amount=np.maximum(amount,np.linalg.norm(delta,axis=1))
  ix=int(np.argmax(amount));j=gg[ix]
  records.append({"triplet":[vid(v) for v in B[j]],"kind":"ring" if is_ring[j] else "longitudinal","initial_turn_deg":float(initial_angles[j]),"pre_projection_turn_deg":float(angles(value)[ix]),"rest_h_mm":float(h[j]*1000),"max_vertex_correction_mm":float(amount[ix]*1000),"stiffness_j":float(1./bend_compliance[j])})
 return max(records,key=lambda q:q["max_vertex_correction_mm"])
traces=[]
def instrumented_step(x,v,time_s,cache,step_nr):
 f,speed=force(x,v,False,time_s)
 newv=np.exp(-AIR_DAMPING*DT)*(v+DT*(GRAVITY+f/m_area[:,None]))
 before=x.copy();x=x+DT*newv;x[fixed]=x0[fixed]
 traces.append(phase_info(x,"gravity_prediction",step_nr,0,before))
 lam=np.zeros(len(E));lb=np.zeros(len(B));accum=np.zeros_like(x)
 contact_b=contact_g=0
 for iteration in range(ITERATIONS):
  snap=x.copy();project_edges(x,w,lam)
  traces.append(phase_info(x,"edge",step_nr,iteration+1,snap))
  snap=x.copy();bendmax=bend_observer(x,w,lb)
  tr=phase_info(x,"bend",step_nr,iteration+1,snap);tr["largest_single_bend_projection"]=bendmax;traces.append(tr)
  snap=x.copy();cb,cg=project_contacts(x,w,accum,cache);contact_b+=cb;contact_g+=cg
  x[fixed]=x0[fixed]
  tr=phase_info(x,"contact_support",step_nr,iteration+1,snap);tr["contact_projections"]=[cb,cg];traces.append(tr)
 v=(x-before)/DT
 mag=np.linalg.norm(accum,axis=1);active=np.flatnonzero(mag>1e-12)
 if len(active):
  n=accum[active]/mag[active,None]
  normal_v=np.sum(v[active]*n,axis=1)
  tangent=v[active]-normal_v[:,None]*n
  tv=np.linalg.norm(tangent,axis=1)
  scale=np.maximum(0.,1.-FRICTION*mag[active]/DT/np.maximum(tv,1e-12))
  v[active]=np.maximum(0.,normal_v)[:,None]*n+scale[:,None]*tangent
 v[fixed]=0.
 assert np.isfinite(x).all() and np.isfinite(v).all()
 return x,v,(contact_b,contact_g),speed
x=x0.copy();v=np.zeros_like(x);cache=fresh_contact_cache()
xx=x0.copy();vv=np.zeros_like(x);cache2=fresh_contact_cache()
step_final=[]
for step_nr in range(1,6):
 x,v,hits,speed=instrumented_step(x,v,(step_nr-1)*DT,cache,step_nr)
 xx,vv,hh,ss=step(xx,vv,m_area,w,False,(step_nr-1)*DT,cache2)
 np.testing.assert_array_equal(x,xx);np.testing.assert_array_equal(v,vv)
 assert hits==hh and speed==ss
 step_final.append({"step":step_nr,"same_unobserved_final_state_velocity_contact":True,**phase_info(x,"final",step_nr,ITERATIONS),"contact_projections":list(hits)})
# Quantify newly failed/repaired constraints by actual stage, not merely
# comparing one final strain result; all steps/actions are identical.
stage_summary={}
for name in ("gravity_prediction","edge","bend","contact_support"):
 q0=[r for r in traces if r["phase"]==name]
 stage_summary[name]={"observations":len(q0),"newly_failed_events":sum(r["newly_failed"] for r in q0),"newly_repaired_events":sum(r["newly_repaired"] for r in q0),"lowest_edge_ratio":min(r["edge_min"] for r in q0),"highest_edge_ratio":max(r["edge_max"] for r in q0),"largest_stage_vertex_delta_mm":max(r["max_vertex_delta_mm"] for r in q0)}
first=next((r for r in traces if r["compressed"] or r["extended"]),None)
ring_worst=int(np.argmax(initial_angles*is_ring))
print("MORPHSTAGE_PLANAR_PHASE_CAUSE",json.dumps({"initial_ring_turn_deg_quantiles":quant(initial_angles[is_ring]),"initial_longitudinal_turn_deg_quantiles":quant(initial_angles[~is_ring]),"max_initial_ring_triplet":[vid(i) for i in B[ring_worst]],"flat_rest_curvature_deg":0.,"first_actual_phase_edge_failure":first,"phase_summary":stage_summary,"five_exact_replayed_steps":step_final,"all_contact_projection_counts_zero":not any(any(r.get("contact_projections",[0,0])) for r in traces)},allow_nan=False,separators=(",",":")),flush=True)
for r in traces:
 print("MORPHSTAGE_PLANAR_PHASE_TRACE",json.dumps(r,allow_nan=False,separators=(",",":")),flush=True)
