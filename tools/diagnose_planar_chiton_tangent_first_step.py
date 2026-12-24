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

# This candidate changes ONLY the bending update. The previous raw
# physical XPBD correction is proposed using exactly the prior D, flat
# rest, edge/compliance, and mass, then made inextensible in the local
# full structural tangent. It is an operator-split experiment, not a
# claim that raw dual multipliers solve the full nonlinear cloth KKT.
raw_project_bends=project_bends
TANGENT_REL_TOL=1e-5  # relative residual against true material lengths
RETRACT_REL_TOL=1e-4  # numerical, 0.01% max per bend sweep, NOT a material gate
PCG_MAX=512
MAX_RETRACT=3
MAX_BACKTRACK=7
PROJECT_STATS=[]
def jacobian(x,edges):
 a,b=edges[:,0],edges[:,1];d=x[a]-x[b]
 length=np.linalg.norm(d,axis=1)
 if np.min(length)<1e-10:raise RuntimeError("Degenerate material edge")
 return d/length[:,None],length
def jmul(v,edges,n):
 return np.sum((v[edges[:,0]]-v[edges[:,1]])*n,axis=1)
def weighted_jt(lam,edges,n,W):
 a,b=edges[:,0],edges[:,1];q=n*lam[:,None];v=np.empty((len(W),3))
 for k in range(3):
  v[:,k]=np.bincount(a,weights=q[:,k],minlength=len(W))-np.bincount(b,weights=q[:,k],minlength=len(W))
 return v*W[:,None]
def normrel(res,scale):return float(np.max(np.abs(res)/scale))
def normal_solve(rhs,edges,n,W,scale,tol,limit):
 # J W J^T is PSD, possibly rank deficient. RHS is in its range
 # for the tangent projection. Newton retraction can include incompatible
 # nonlinear residuals: nonconvergence is explicitly recorded, never
 # reported as exact. Diagonal PCG, no artificial stiffness/damping term.
 diag=W[edges[:,0]]+W[edges[:,1]]
 active=diag>0.
 if np.any((~active)&(np.abs(rhs)>tol*scale)):
  return np.zeros_like(rhs),{"iterations":0,"relative_residual":normrel(rhs,scale),"converged":False}
 inv=np.divide(1.,diag,out=np.zeros_like(diag),where=active)
 lam=np.zeros_like(rhs);r=rhs.copy();z=r*inv;p=z.copy();rz=float(r@z)
 steps=0;err=normrel(r,scale)
 if err<=tol:return lam,{"iterations":steps,"relative_residual":err,"converged":True}
 for k in range(limit):
  ap=jmul(weighted_jt(p,edges,n,W),edges,n)
  denom=float(p@ap)
  if not np.isfinite(denom) or denom<=0. or not np.isfinite(rz) or rz<=0.:break
  alpha=rz/denom;lam+=alpha*p;r-=alpha*ap;steps=k+1
  err=normrel(r,scale)
  if err<=tol:break
  z=r*inv;next_rz=float(r@z)
  if next_rz<=0. or not np.isfinite(next_rz):break
  p=z+(next_rz/rz)*p;rz=next_rz
  # Recheck the actual linear residual occasionally rather than rely on
  # recursive cancellation in the rank-deficient operator.
  if steps%64==0:
   r=rhs-jmul(weighted_jt(lam,edges,n,W),edges,n)
   err=normrel(r,scale)
   if err<=tol:break
   z=r*inv;p=z.copy();rz=float(r@z)
 actual=rhs-jmul(weighted_jt(lam,edges,n,W),edges,n)
 err=normrel(actual,scale)
 return lam,{"iterations":steps,"relative_residual":err,"converged":err<=tol}
def tangent_project(x,raw,edges,inv_mass,scale,tol=TANGENT_REL_TOL,limit=PCG_MAX):
 # Global mass scaling does not alter the exact projection, but keeps
 # the normal operator in well-scaled numerical units. W=0 are pins.
 W=inv_mass/float(np.mean(inv_mass[inv_mass>0]))
 n,_=jacobian(x,edges)
 rhs=jmul(raw,edges,n)
 lam,info=normal_solve(rhs,edges,n,W,scale,tol,limit)
 out=raw-weighted_jt(lam,edges,n,W)
 out[inv_mass==0]=0.
 info["true_tangent_relative_residual"]=normrel(jmul(out,edges,n),scale)
 return out,info
# Independent explicit mass-weighted SVD oracle (nonuniform masses,
# fixed vertices, redundant constraints) and a rigid translation check.
def tangent_oracle():
 z=np.array([[0.,0.,0.],[.32,.04,.01],[.6,.13,-.03],[.28,.61,.2]])
 ed=np.array([[0,1],[1,2],[2,3],[3,0],[1,3],[0,2],[0,1]],np.int32)
 ww=np.array([0.,.5,2.,1.3])
 dr=np.array([[0.,0.,0.],[.01,-.02,.03],[-.04,.02,.01],[.02,.03,-.01]])
 n,L=jacobian(z,ed)
 J=np.zeros((len(ed),3*len(z)))
 for i,(a,b) in enumerate(ed):
  J[i,a*3:a*3+3]=n[i];J[i,b*3:b*3+3]=-n[i]
 WW=np.repeat(ww,3)
 A=(J*WW)@J.T
 rhs=J@dr.ravel()
 direct=dr.ravel()-WW*(J.T@np.linalg.pinv(A,rcond=1e-12)@rhs)
 got,inf=tangent_project(z,dr,ed,ww,L,tol=1e-10,limit=PCG_MAX)
 np.testing.assert_allclose(got.ravel(),direct,rtol=0,atol=2e-10)
 np.testing.assert_allclose(J@got.ravel(),0,rtol=0,atol=1e-10)
 again,_=tangent_project(z,got,ed,ww,L,tol=1e-10,limit=PCG_MAX)
 np.testing.assert_allclose(again,got,rtol=0,atol=2e-10)
 shift=np.tile([.02,-.03,.01],(len(z),1))
 free,_=tangent_project(z,shift,ed,np.ones(len(z)),L,tol=1e-10,limit=PCG_MAX)
 np.testing.assert_allclose(free,shift,rtol=0,atol=1e-12)
 assert np.all(got[0]==0.)
 print("MORPHSTAGE_TANGENT_ORACLE",json.dumps({"redundant_edge_constraints":len(ed),"fixed_nonuniform_mass":True,"independent_svd_max_error_m":float(np.max(np.abs(got.ravel()-direct))),"idempotent":True,"rigid_translation_invariant":True,"pcg":inf}),flush=True)
tangent_oracle()
def bending_energy(x):
 value,_=bend_data(x,B);c=value-bend_rest
 return .5*float(np.sum(c*c/bend_compliance))
def area_ratios(x):
 ff=x[F]
 return .5*np.linalg.norm(np.cross(ff[:,1]-ff[:,0],ff[:,2]-ff[:,0]),axis=1)/tri_area
def total_area_ratio(x):return float(np.sum(area_ratios(x)*tri_area)/tri_area.sum())
# Nonlinear retraction of finite projected displacement onto the CURRENT
# edge-length surface. The current lengths are not declared material
# rest; original rest_e separately remains binding. Numerical tolerance
# is 0.01% of each true material edge, much stricter than physical gates.
def retract(y,target,W):
 history=[];previous=math.inf
 for j in range(MAX_RETRACT+1):
  n,l=jacobian(y,E);err=l-target
  rel=normrel(err,rest_e)
  if rel<=RETRACT_REL_TOL:return y,rel,history
  if j==MAX_RETRACT or rel>=previous*(1.+1e-8):break
  previous=rel
  lam,inf=normal_solve(err,E,n,W,rest_e,TANGENT_REL_TOL,PCG_MAX)
  history.append(inf)
  correction=weighted_jt(lam,E,n,W)
  trial=y-correction;trial[fixed]=x0[fixed]
  if not np.isfinite(trial).all():break
  y=trial
 return y,rel,history
def project_bends(x,w,lam):
 start=time.perf_counter()
 before=x.copy();prior_lam=lam.copy()
 raw=before.copy();raw_lam=lam.copy();raw_project_bends(raw,w,raw_lam)
 proposal=raw-before
 projected,info=tangent_project(before,proposal,E,w,rest_e)
 _,lref=jacobian(before,E)
 W=w/float(np.mean(w[w>0]))
 base_area=area_ratios(before)
 base_total=abs(total_area_ratio(before)-1.)
 energy0=bending_energy(before);energy_raw=bending_energy(raw)
 accepted=False;alpha_selected=0.;new_energy=energy0;length_error=0.
 attempts=[];solves=info["iterations"]
 # Do not introduce any new gate violation or worsen an existing actual
 # material edge/face failure in the bending stage. The standalone
 # membrane phase still has its own unchanged physical compliance.
 edge_low=np.minimum(lref,.92*rest_e);edge_high=np.maximum(lref,1.08*rest_e)
 area_low=np.minimum(base_area,.92);area_high=np.maximum(base_area,1.08)
 for b in range(MAX_BACKTRACK+1):
  alpha=2.**(-b);y=before+alpha*projected;y[fixed]=x0[fixed]
  try:
   y,err,history=retract(y,lref,W)
  except RuntimeError:
   attempts.append({"alpha":alpha,"retraction_degenerate":True});continue
  solves+=sum(k["iterations"] for k in history)
  _,ll=jacobian(y,E);ar=area_ratios(y);en=bending_energy(y)
  bounds=bool(np.all(ll>=edge_low-1e-10) and np.all(ll<=edge_high+1e-10) and np.all(ar>=area_low-1e-10) and np.all(ar<=area_high+1e-10))
  total_ok=abs(total_area_ratio(y)-1.)<=max(base_total,.001)+1e-10
  en_ok=en<=energy0+1e-12
  attempts.append({"alpha":alpha,"relative_edge_retraction_error":err,"retraction_solves":history,"bounds_nonregression":bounds,"total_area_nonregression":total_ok,"energy_descent":en_ok})
  if err<=RETRACT_REL_TOL and bounds and total_ok and en_ok:
   x[:]=y;lam[:]=prior_lam+alpha*(raw_lam-prior_lam)
   accepted=True;alpha_selected=alpha;length_error=err;new_energy=en;break
 # Rejected update leaves both cloth and multipliers unchanged.
 assert np.array_equal(x[fixed],x0[fixed])
 PROJECT_STATS.append({"accepted":accepted,"alpha":alpha_selected,"tangent":info,"pcg_iterations_total":solves,"raw_bend_proposal_max_mm":float(np.linalg.norm(proposal,axis=1).max()*1000),"projected_tangent_max_mm":float(np.linalg.norm(projected,axis=1).max()*1000),"actual_accepted_max_mm":float(np.linalg.norm(x-before,axis=1).max()*1000),"energy_before_j":energy0,"energy_raw_proposal_j":energy_raw,"energy_after_j":new_energy,"relative_existing_edge_length_error":length_error,"attempts":attempts,"elapsed_s":time.perf_counter()-start})

def material_summary(x):
 _,ll=jacobian(x,E);rat=ll/rest_e;ar=area_ratios(x);a=int(np.argmin(rat));b=int(np.argmax(rat))
 return {"edge_min":float(rat.min()),"edge_max":float(rat.max()),"compressed":int((rat<.92).sum()),"extended":int((rat>1.08).sum()),"area_min":float(ar.min()),"area_max":float(ar.max()),"area_outside":int(((ar<.92)|(ar>1.08)).sum()),"total_area_ratio":total_area_ratio(x),"fixed_support_mm":float(np.linalg.norm(x[fixed]-x0[fixed],axis=1).max()*1000),"bend_energy_j":bending_energy(x),"worst_low_rest_mm":float(rest_e[a]*1000),"worst_high_rest_mm":float(rest_e[b]*1000)}
x=x0.copy();v=np.zeros_like(x);cache=fresh_contact_cache()
initial_energy=bending_energy(x)
steps=[]
for k in range(1,6):
 start=time.perf_counter();initial_count=len(PROJECT_STATS)
 x,v,hits,speed=step(x,v,m_area,w,False,(k-1)*DT,cache)
 M=material_summary(x);M.update({"step":k,"contact_projections":list(hits),"wind_speed":speed,"elapsed_s":time.perf_counter()-start})
 # All actual sample/triangle contact gates in this early validity screen,
 # as well as original physical edge and extra area gate.
 pp=x.astype(np.float32);old_body=[collide.penetration_stats(q,surface,c) for q,c in zip([pp,pp[E].mean(1),pp[F].mean(1)],[.001,0.,0.],strict=True)]
 tree=BVHTree.FromPolygons(pp.tolist(),F.tolist(),all_triangles=True,epsilon=0.)
 self0=sum(1 for i,j in tree.overlap(tree) if i<j and not np.any(F[i,:,None]==F[j,None,:]))
 body0=len(tree.overlap(body_tree));other0={name:len(tree.overlap(tr)) for name,tr,_,_ in colliders}
 M.update({"old_body_sample_v_e_f":old_body,"self_overlap":self0,"body_overlap":body0,"other_overlaps":other0})
 M["early_material_and_contact_gate"]=not (M["compressed"] or M["extended"] or M["area_outside"] or abs(M["total_area_ratio"]-1.)>.001 or M["fixed_support_mm"]>0 or self0 or body0 or any(other0.values()) or any(b[0] for b in old_body))
 steps.append(M)
 qq=PROJECT_STATS[initial_count:]
 for j,q in enumerate(qq):
  print("MORPHSTAGE_TANGENT_BEND",json.dumps({"step":k,"iteration":j+1,**q},allow_nan=False,separators=(",",":")),flush=True)
 print("MORPHSTAGE_TANGENT_STEP",json.dumps(M,allow_nan=False,separators=(",",":")),flush=True)
 if not M["early_material_and_contact_gate"]:break
print("MORPHSTAGE_TANGENT_PREFLIGHT_FINAL",json.dumps({"steps":len(steps),"all_early_gates_pass":all(q["early_material_and_contact_gate"] for q in steps),"initial_bend_energy_j":initial_energy,"last_bend_energy_j":bending_energy(x),"accepted_bend_sweeps":sum(q["accepted"] for q in PROJECT_STATS),"rejected_bend_sweeps":sum(not q["accepted"] for q in PROJECT_STATS),"alpha_accepted":quant([q["alpha"] for q in PROJECT_STATS if q["accepted"]]),"pcg_iterations_total":sum(q["pcg_iterations_total"] for q in PROJECT_STATS),"max_actual_accepted_bend_displacement_mm":max(q["actual_accepted_max_mm"] for q in PROJECT_STATS),"force_wind_not_yet_integrated":True,"full_source_and_view_check_not_yet_run":True},allow_nan=False),flush=True)
