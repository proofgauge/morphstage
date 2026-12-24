"""Local-only distributed-fold initialization on the same planar chiton material on the authentic GNM hem band.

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
 render_path=render_dir/'xpbd-local-inextensible-bend-preflight.png'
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
# A distinct topology/initial placement of exactly the two pre-existing
# rectangular panels (same individual widths, height, area and mass).
# Allocate gather only to physical support intervals able to contain at
# least two edges not shorter than the original smallest support interval.
# No material or gate tuning; all 40 reference support coordinates exact.
old_faces=F.copy();old_initial=initial.copy();old_rest=rest.copy()
old_ring=old_initial[:N].astype(np.float64);old_rest_area=float(tri_area.sum())
H_mat=float(np.linalg.norm(np.diff(old_rest.reshape(-1,N,3).astype(np.float64),axis=0),axis=2).sum(axis=0).mean())
W_mat=old_rest_area/H_mat
chord=np.roll(old_ring,-1,axis=0)-old_ring
d=np.linalg.norm(chord,axis=1);dmin=float(d.min());P=float(d.sum())
old_gather=W_mat/P
previous_widths=np.array([d[:N//2].sum(),d[N//2:].sum()])*old_gather
np.testing.assert_allclose(previous_widths,[1.041246358286179,.8364520239689006],rtol=0,atol=1e-12)
assert abs(H_mat-.6074707626783192)<1e-12
eligible=d>=2.*dmin
material=d.copy()
for idx in (np.arange(N//2),np.arange(N//2,N)):
 sel=idx[eligible[idx]]
 assert len(sel)>0
 panel_slack=float(previous_widths[0 if idx[0]==0 else 1]-d[idx].sum())
 assert panel_slack>0
 material[sel]+=panel_slack*d[sel]/d[sel].sum()
np.testing.assert_allclose([material[:N//2].sum(),material[N//2:].sum()],previous_widths,rtol=0,atol=1e-12)
# Geometric-mean target size of smallest original support and the
# unchanged true longitudinal step. It is a shape-independent resolution
# rule; never subdivide into material edges shorter than dmin.
nrow=len(old_initial)//N
dv=H_mat/(nrow-1)
target_spacing=math.sqrt(dmin*dv)
ns=np.ones(N,dtype=np.int32)
ns[eligible]=np.minimum(np.maximum(2,np.ceil(material[eligible]/target_spacing).astype(np.int32)),np.floor(material[eligible]/dmin).astype(np.int32))
assert np.all(ns[eligible]>=2)
support_idx=np.r_[0,np.cumsum(ns[:-1])].astype(np.int32)
ncol=int(ns.sum())
du=np.concatenate([np.full(nn,l/nn) for nn,l in zip(ns,material,strict=True)])
assert np.min(du)>=dmin-1e-12 and abs(du.sum()-W_mat)<1e-12
u=np.r_[0.,np.cumsum(du[:-1])];v=np.linspace(0.,H_mat,nrow)
U,V=np.meshgrid(u,v);uv=np.column_stack([U.ravel(),V.ravel()])
Fnew=[]
for r0 in range(nrow-1):
 for j in range(ncol):
  a=r0*ncol+j;b=r0*ncol+(j+1)%ncol;c=a+ncol;dd=b+ncol
  Fnew.extend([(a,b,c),(b,dd,c)])
Fnew=np.asarray(Fnew,np.int32)
Enew=np.unique(np.sort(np.concatenate([Fnew[:,[0,1]],Fnew[:,[1,2]],Fnew[:,[2,0]]]),axis=1),axis=0)
def uv_delta(aa,bb):
 delta=uv[bb]-uv[aa];delta[:,0]=(delta[:,0]+W_mat*.5)%W_mat-W_mat*.5;return delta
rest_len=np.linalg.norm(uv_delta(Enew[:,0],Enew[:,1]),axis=1)
ta1=uv_delta(Fnew[:,0],Fnew[:,1]);ta2=uv_delta(Fnew[:,0],Fnew[:,2])
rest_area=.5*np.abs(ta1[:,0]*ta2[:,1]-ta1[:,1]*ta2[:,0])
assert np.all(rest_len>=dmin-1e-12) and np.all(rest_area>0)
np.testing.assert_allclose(rest_area.sum(),old_rest_area,rtol=0,atol=1e-12)
vertex_area_new=np.zeros(nrow*ncol);np.add.at(vertex_area_new,Fnew.ravel(),np.repeat(rest_area/3.,3))
mass_new=.18*vertex_area_new
np.testing.assert_allclose(mass_new.sum(),m_area.sum(),rtol=0,atol=1e-12)
assert abs(u[support_idx[N//2]]-previous_widths[0])<1e-12
# Use exact chord-length polygonal circular arcs. n equal material edges,
# same endpoints and length; distribute the bend over intermediate
# vertices instead of one sharp midpoint on every interval.
outward=np.cross(chord,np.array([0.,1.,0.]))
outward/=np.linalg.norm(outward,axis=1)[:,None]
mid=(old_ring+np.roll(old_ring,-1,axis=0))*.5
outward*=np.where(np.sum(outward*(mid-old_ring.mean(0)),axis=1)>=0,1.,-1.)[:,None]
def arc(i,sgn):
 a=old_ring[i];z=old_ring[(i+1)%N];nn=int(ns[i]);l=float(material[i])
 if nn==1:return np.stack([a,z])
 # d/l = sin(theta/2)/(n sin(theta/2n)), monotonic on (0, pi].
 target=float(d[i]/l);lo=1e-9;hi=math.pi
 def ratio(theta):return math.sin(theta*.5)/(nn*math.sin(theta/(2*nn)))
 assert ratio(lo)>=target>=ratio(hi)
 for k in range(64):
  th=(lo+hi)*.5
  if ratio(th)>target:lo=th
  else:hi=th
 theta=(lo+hi)*.5;R=(l/nn)/(2*math.sin(theta/(2*nn)))
 ph=np.linspace(-theta*.5,theta*.5,nn+1)
 tangent=chord[i]/d[i]
 q=(a+z)*.5+(R*np.sin(ph))[:,None]*tangent+(sgn*R*(np.cos(ph)-math.cos(theta*.5)))[:,None]*outward[i]
 q[0]=a;q[-1]=z
 np.testing.assert_allclose(np.linalg.norm(np.diff(q,axis=0),axis=1),l/nn,rtol=0,atol=1e-12)
 return q
# Independent constant-arc identity and old support exactness checked above.
# Each sign is checked once over its whole extruded strip against genuine
# body/layer triangles and sampled margins; no future selected geometry
# is forced through body or hidden beneath the old lower shape.
def local_candidate(i,sgn):
 q=arc(i,sgn);nc=len(q)
 p=np.concatenate([q-np.array([0.,dy,0.]) for dy in v],axis=0)
 f=[]
 for r0 in range(nrow-1):
  for j in range(nc-1):
   a=r0*nc+j;b=a+1;c=a+nc;dd=b+nc;f.extend([(a,b,c),(b,dd,c)])
 f=np.asarray(f,np.int32)
 e=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
 tree=BVHTree.FromPolygons(p.tolist(),f.tolist(),all_triangles=True,epsilon=0.)
 b0=len(tree.overlap(body_tree));other0={name:len(tree.overlap(tr)) for name,tr,_,_ in colliders}
 gap=math.inf;bad_body=0;bad_other=0
 for qs in (p,p[e].mean(1),p[f].mean(1)):
  for z in qs:
   hit,no,face,dist=body_tree.find_nearest(tuple(z))
   assert face is not None
   signed=float((z-np.asarray(hit))@(np.asarray(no)*sign[face]))
   g0=float(dist) if signed>=0 else -float(dist)
   gap=min(gap,g0);bad_body+=int(g0<collide.BODY_CLEARANCE-1e-7)
   for _,other,mn,mx in colliders:
    if not np.all((z>=mn-.006)&(z<=mx+.006)):continue
    hit,no,face,dist=other.find_nearest(tuple(z),.006)
    bad_other+=int(face is not None)
 good=b0==0 and not any(other0.values()) and bad_body==bad_other==0
 return q,{"sign":sgn,"allowed":good,"body_overlap":b0,"other_overlap":other0,"sample_body_margin_failure":bad_body,"sample_other_margin_failure":bad_other,"min_actual_body_gap_mm":gap*1000}
choices=[];local_report=[];options=[]
for i in range(N):
 states=[0] if ns[i]==1 else [-1,1]
 row={};rep=[]
 for sg in states:
  q,rr=local_candidate(i,sg);rep.append(rr)
  if rr["allowed"]:row[sg]=q
 options.append(row)
 local_report.append({"old_support_interval":i,"subdivisions":int(ns[i]),"old_support_distance_mm":float(d[i]*1000),"new_material_interval_mm":float(material[i]*1000),"signs":rep})
 choices.append(sorted(row))
print("MORPHSTAGE_DISTRIBUTED_LOCAL_CONTACT",json.dumps({"all_intervals_have_admissible_sign":all(choices),"number_one_option":sum(len(c)==1 for c in choices),"number_two_options":sum(len(c)==2 for c in choices),"no_options":sum(not c for c in choices),"actual_local_contact_checks":local_report},allow_nan=False,separators=(",",":")),flush=True)
if not all(choices):
 print("MORPHSTAGE_DISTRIBUTED_STATIC_FINAL",json.dumps({"all_initial_gates_pass":False,"reason":"no admissible arc for actual local contact","no_alternate_pattern":True}),flush=True)
 raise SystemExit(0)
# The sign choices are globally non-greedy and include seam closure:
# minimize the SAME flat-reference metric bend energy at shared
# supports, no fitted curvature or body-point target. Interior arc
# energy is sign-independent. For each fixed seam/old support j use
# exact flat triangle tributary areas summed across all rows.
D=.00011968549358315485;eps=1e-6
def transition(i,prev,next0):
 a=options[(i-1)%N][prev];b=options[i][next0]
 p=a[-1]-a[-2];q=b[1]-b[0];lp=np.linalg.norm(p);lq=np.linalg.norm(q)
 uu=p/lp;vv=q/lq
 h=(lp+lq)*.5
 c=math.sqrt(float(np.sum((vv-uu)**2))+eps**2)-eps
 jj=support_idx[i];area_b=.5*float(vertex_area_new[np.arange(nrow)*ncol+jj].sum())
 return .5*D*area_b/(h*h)*c*c
best=None
for first in choices[0]:
 dp={first:(0.,(first,))}
 for i in range(1,N):
  nextdp={}
  for sg in choices[i]:
   nextdp[sg]=min((cost+transition(i,prev,sg),path+(sg,)) for prev,(cost,path) in dp.items())
  dp=nextdp
 for last,(cost,path) in dp.items():
  result=(cost+transition(0,last,first),path)
  if best is None or result<best:best=result
cost,path=best
qtop=np.concatenate([options[i][sg][:-1] for i,sg in enumerate(path)],axis=0)
assert len(qtop)==ncol
np.testing.assert_array_equal(qtop[support_idx],old_ring)
np.testing.assert_allclose(np.linalg.norm(np.roll(qtop,-1,axis=0)-qtop,axis=1),du,rtol=0,atol=1e-12)
p_new=np.concatenate([qtop-np.array([0.,dy,0.]) for dy in v],axis=0)
fixed_indices=support_idx.copy()
np.testing.assert_array_equal(p_new[fixed_indices],old_ring)
# Only top and free hem are boundaries; both sides are welded in true UV.
edges,count=np.unique(np.sort(np.concatenate([Fnew[:,[0,1]],Fnew[:,[1,2]],Fnew[:,[2,0]]]),axis=1),axis=0,return_counts=True)
boundary=edges[count==1]
assert len(boundary)==2*ncol and np.max(count)==2
# Actual initial turning-angle/metric bend energy for full rows.
r0=np.roll(qtop,1,axis=0);r1=np.roll(qtop,-1,axis=0)
aa=qtop-r0;bb=r1-qtop;la=np.linalg.norm(aa,axis=1);lb=np.linalg.norm(bb,axis=1)
cc=np.linalg.norm(bb/lb[:,None]-aa/la[:,None],axis=1)
turn=np.degrees(2*np.arcsin(np.clip(cc*.5,0.,1.)))
ab=.5*vertex_area_new.reshape(nrow,ncol).sum(axis=0)
energy=.5*float(np.sum(D*ab/(((la+lb)*.5)**2)*(np.sqrt(cc*cc+eps*eps)-eps)**2))
allout=all(1 in row or 0 in row for row in choices)
if allout:
 baseline_path=[1 if 1 in row else 0 for row in choices]
 outcost=sum(transition(i,baseline_path[(i-1)%N],baseline_path[i]) for i in range(N))
else:outcost=None
print("MORPHSTAGE_DISTRIBUTED_MATERIAL",json.dumps({"old_support_perimeter_m":P,"same_panel_widths_m":previous_widths.tolist(),"same_true_height_m":H_mat,"same_true_area_m2":float(rest_area.sum()),"same_mass_kg":float(mass_new.sum()),"original_support_count":len(fixed_indices),"new_vertex_count":len(p_new),"new_face_count":len(Fnew),"new_edge_count":len(Enew),"old_sharp_pattern_min_material_ring_mm":5.753704730972142,"new_min_material_ring_mm":float(du.min()*1000),"minimum_original_support_interval_mm":dmin*1000,"target_spacing_mm":target_spacing*1000,"unsubdivided_short_intervals":int((ns==1).sum()),"distributed_arc_intervals":int((ns>1).sum()),"arc_subdivisions":ns.tolist(),"arc_signs":list(path),"inward_arcs":path.count(-1),"outward_arcs":path.count(1),"fixed_support_turn_deg_quantiles":quant(turn[support_idx]),"all_ring_turn_deg_quantiles":quant(turn),"all_ring_metric_bend_energy_j":energy,"chosen_support_transition_energy_j":cost,"all_outward_support_transition_energy_j":outcost,"same_material_valid":True},allow_nan=False),flush=True)
E=Enew;F=Fnew;rest_e=rest_len;tri_area=rest_area;vertex_area=vertex_area_new;m_area=mass_new
x0=p_new.astype(np.float64).copy();nverts=len(x0)
fixed=fixed_indices.copy()
assert len(fixed)==40 and len(x0)==nrow*ncol and len(F)==2*(nrow-1)*ncol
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
ids=B[np.unique([0,1,ncol-1,ncol,len(B)//3,len(B)//2,2*len(B)//3,len(B)-1])]
cd,grad=bend_data(x0,ids)
maxerr=0.
for j,ii in enumerate(ids):
 for k,v in enumerate(ii):
  for axis in range(3):
   eps=1e-9;plus=x0.copy();minus=x0.copy();plus[v,axis]+=eps;minus[v,axis]-=eps
   num=(bend_data(plus,ids[j:j+1])[0][0]-bend_data(minus,ids[j:j+1])[0][0])/(2*eps)
   maxerr=max(maxerr,float(abs(num-grad[j,k,axis])))
   assert abs(num-grad[j,k,axis])<2e-5
print("MORPHSTAGE_DISTRIBUTED_DYNAMICS_PARAMETERS",json.dumps({"dt_s":DT,"steps":STEPS,"iterations":ITERATIONS,"authored_fps":24,"same_membrane_modulus_n_m":MEMBRANE_MODULUS,"same_metric_bend_rigidity_j":D,"flat_bend_rest_chord":CHORD_EPS,"free_vertices":int(np.count_nonzero(w)),"fixed_original_cut_supports":len(fixed),"material_area_m2":float(tri_area.sum()),"total_material_mass_kg":float(m_area.sum()),"edge_constraints":len(E),"bend_constraints":len(B),"initial_fold_gradient_max_error":maxerr,"same_air_density":AIR_DENSITY,"same_normal_drag":DRAG,"same_damping":AIR_DAMPING,"same_friction_proxy":FRICTION,"wind_max_mps":AIR_SPEED_MAX,"wind_direction_deg":40.,"wind_prefix_zero_through_s":.25,"tested_through_s":.5}),flush=True)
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

# Local exact mass-weighted two-leg tangent, with global nonlinear
# material-edge/area acceptance after each disjoint bend group. Unlike
# the rejected global PCG, only a 2x2 system per triplet. Same flat bend
# energy and material compliance; no extra body targets, no retuning.
LOCAL_STATS=[]
PAIR_TOL=1e-4
MAX_PAIR_RETRACT=3
MAX_GROUP_BACKTRACK=7
def solve2(a,b,c,r,s):
 # PSD [[a,b],[b,c]], exact inverse for full rank; Moore-Penrose
 # rank-one limit when one constraint is redundant. No damping term.
 tr=a+c;det=a*c-b*b
 full=det>1e-12*tr*tr
 u=np.divide(c*r-b*s,det,out=np.zeros_like(r),where=full)
 v=np.divide(a*s-b*r,det,out=np.zeros_like(r),where=full)
 rank=(~full)&(tr>1e-20)
 u[rank]=(a[rank]*r[rank]+b[rank]*s[rank])/(tr[rank]**2)
 v[rank]=(b[rank]*r[rank]+c[rank]*s[rank])/(tr[rank]**2)
 return u,v
def legs(p):
 a=p[:,0]-p[:,1];b=p[:,1]-p[:,2]
 l=np.linalg.norm(a,axis=1);m=np.linalg.norm(b,axis=1)
 if np.any((l<=1e-10)|(m<=1e-10)):raise RuntimeError("Degenerate bend pair")
 return a/l[:,None],b/m[:,None],l,m
def jmat(p,weights):
 n,m,l,r=legs(p)
 a=weights[:,0]+weights[:,1];c=weights[:,1]+weights[:,2]
 b=-weights[:,1]*np.sum(n*m,axis=1)
 return n,m,l,r,a,b,c
def projected_gradient(p,weights,grad):
 n,m,l,r,a,b,c=jmat(p,weights)
 move=weights[...,None]*grad
 rhs1=np.sum(n*(move[:,0]-move[:,1]),axis=1)
 rhs2=np.sum(m*(move[:,1]-move[:,2]),axis=1)
 u,v=solve2(a,b,c,rhs1,rhs2)
 g=grad.copy();g[:,0]-=u[:,None]*n;g[:,1]+=u[:,None]*n-v[:,None]*m;g[:,2]+=v[:,None]*m
 g[weights==0]=0
 actual=weights[...,None]*g
 linear_res=np.stack([np.sum(n*(actual[:,0]-actual[:,1]),axis=1),np.sum(m*(actual[:,1]-actual[:,2]),axis=1)],axis=1)
 return g,linear_res
def retract_pairs(trial,weights,target1,target2,reference1,reference2):
 for j in range(MAX_PAIR_RETRACT+1):
  n,m,l,r,a,b,c=jmat(trial,weights)
  e1=l-target1;e2=r-target2
  error=max(float(np.max(np.abs(e1)/reference1)),float(np.max(np.abs(e2)/reference2)))
  if error<=PAIR_TOL or j==MAX_PAIR_RETRACT:return trial,error,j
  u,v=solve2(a,b,c,e1,e2)
  trial[:,0]-=weights[:,0,None]*u[:,None]*n
  trial[:,1]+=weights[:,1,None]*(u[:,None]*n-v[:,None]*m)
  trial[:,2]+=weights[:,2,None]*v[:,None]*m
def oracle():
 # Independent explicit 2x9 SVD, unequal inverse masses, pins,
 # and two collinear redundant leg rows. Compare displacement,
 # not unconstrained gradient at fixed coordinates.
 p=np.array([[[0.,0.,0.],[.5,.2,.1],[.9,.6,.3]],[[0.,0.,0.],[.5,0.,0.],[1.,0.,0.]],[[0.,0.,0.],[.5,.2,.1],[.9,.6,.3]]])
 weights=np.array([[.5,2.,1.3],[0.,1.,0.],[0.,1.,2.]])
 raw=np.array([[[.3,-.2,.1],[.4,.2,-.3],[.1,.4,.2]],[[.1,.2,.1],[.2,-.4,.1],[.3,.2,.4]],[[.1,.2,.1],[.2,-.4,.1],[.3,.2,.4]]])
 got,res=projected_gradient(p,weights,raw)
 maxerr=0.
 for i in range(len(p)):
  n,m,_,_=legs(p[i:i+1]);J=np.zeros((2,9))
  J[0,:3]=n[0];J[0,3:6]=-n[0];J[1,3:6]=m[0];J[1,6:]= -m[0]
  W=np.repeat(weights[i],3);rr=W*raw[i].ravel()
  ref=rr-W*(J.T@np.linalg.pinv((J*W)@J.T,rcond=1e-12)@(J@rr))
  maxerr=max(maxerr,float(np.max(np.abs(ref-(weights[i,:,None]*got[i]).ravel()))))
  np.testing.assert_allclose(ref,(weights[i,:,None]*got[i]).ravel(),rtol=0,atol=1e-12)
 np.testing.assert_allclose(res,0,rtol=0,atol=1e-12)
 # Finite two-edge retraction preserves pinned endpoints exactly.
 n,m,l,r=legs(p);trial=p+(.005*weights[...,None]*got)
 q,err,steps=retract_pairs(trial.copy(),weights,l,r,l,r)
 assert err<=PAIR_TOL and np.array_equal(q[weights==0],p[weights==0])
 print("MORPHSTAGE_LOCAL_PAIR_ORACLE",json.dumps({"svd_cases":len(p),"includes_rank1":True,"max_weighted_displacement_error":maxerr,"max_tangent_residual":float(np.max(np.abs(res))),"finite_pair_retraction_error":err,"retraction_iterations":steps}),flush=True)
oracle()
def energy_all(x):
 val,_=bend_data(x,B)
 return .5*float(np.sum((val-bend_rest)**2/bend_compliance))
def measure_strain(x):
 length=np.linalg.norm(x[E[:,0]]-x[E[:,1]],axis=1)
 p=x[F];area=.5*np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)
 return length,area
def project_bends(x,w,lam):
 start=time.perf_counter()
 accepted=[];rejected=0;tries=0;maxres=0.;maxret=0.;maxdelta=0.;energy_start=energy_all(x)
 for group in bend_groups:
  ids=B[group];weights=w[ids];old=x[ids].copy()
  value,grad=bend_data(x,ids)
  gt,res=projected_gradient(old,weights,grad)
  comp=bend_compliance[group]/DT**2
  den=np.sum(weights*np.sum(gt*gt,axis=2),axis=1)+comp
  dl=(-(value-bend_rest[group])-comp*lam[group])/den
  proposal=weights[...,None]*dl[:,None,None]*gt
  # The actual raw differential displacement is tangent to both
  # adjacent structural legs, independent of arbitrary gradient scale.
  n,m,l,r=legs(old)
  t1=np.sum(n*(proposal[:,0]-proposal[:,1]),axis=1)
  t2=np.sum(m*(proposal[:,1]-proposal[:,2]),axis=1)
  rel=max(float(np.max(np.abs(t1)/l0[group])),float(np.max(np.abs(t2)/l1[group])))
  maxres=max(maxres,rel)
  before_l,before_a=measure_strain(x);energy0=energy_all(x)
  low=np.minimum(before_l,.92*rest_e);high=np.maximum(before_l,1.08*rest_e)
  alow=np.minimum(before_a,.92*tri_area);ahigh=np.maximum(before_a,1.08*tri_area)
  total_bound=max(abs(float(before_a.sum()/tri_area.sum())-1.),.001)
  group_ok=False
  for i in range(MAX_GROUP_BACKTRACK+1):
   alpha=2.**(-i);tries+=1
   q=old+alpha*proposal
   try:q,err,_=retract_pairs(q,weights,l,r,l0[group],l1[group])
   except RuntimeError:continue
   if err>PAIR_TOL:continue
   y=x.copy();y[ids.ravel()]=q.reshape(-1,3)
   ll,ar=measure_strain(y)
   ok=(np.all(ll>=low-1e-10) and np.all(ll<=high+1e-10) and np.all(ar>=alow-1e-10) and np.all(ar<=ahigh+1e-10) and abs(float(ar.sum()/tri_area.sum())-1.)<=total_bound+1e-10)
   if not ok or energy_all(y)>energy0+1e-12:continue
   maxdelta=max(maxdelta,float(np.linalg.norm(q-old,axis=2).max()*1000))
   maxret=max(maxret,err);accepted.append(alpha)
   x[:]=y;lam[group]+=alpha*dl;group_ok=True;break
  if not group_ok:rejected+=1
 assert np.array_equal(x[fixed],x0[fixed])
 LOCAL_STATS.append({"groups":len(bend_groups),"accepted_groups":len(accepted),"rejected_groups":rejected,"accepted_alpha":quant(accepted),"tries":tries,"max_pair_tangent_residual_relative":maxres,"max_pair_retraction_relative":maxret,"max_group_vertex_displacement_mm":maxdelta,"energy_before_j":energy_start,"energy_after_j":energy_all(x),"elapsed_s":time.perf_counter()-start})

assert nverts==960 and len(F)==1728 and abs(W_mat-1.8776983822550797)<1e-12 and abs(float(rest_len.min())-.010764810977845443)<1e-12
x=x0.copy();v=np.zeros_like(x);cache=fresh_contact_cache();initial=energy_all(x)
complete=[]
for k in range(1,6):
 start=time.perf_counter();before_n=len(LOCAL_STATS)
 x,v,hits,speed=step(x,v,m_area,w,False,(k-1)*DT,cache)
 pp=x.astype(np.float32);old_body=[collide.penetration_stats(q,surface,c) for q,c in zip([pp,pp[E].mean(1),pp[F].mean(1)],[.001,0.,0.],strict=True)]
 tree=BVHTree.FromPolygons(pp.tolist(),F.tolist(),all_triangles=True,epsilon=0.)
 self0=sum(1 for i,j in tree.overlap(tree) if i<j and not np.any(F[i,:,None]==F[j,None,:]))
 body0=len(tree.overlap(body_tree));others={name:len(tree.overlap(tr)) for name,tr,_,_ in colliders}
 ll,ar=measure_strain(x);rr=ll/rest_e;aa=ar/tri_area
 M={"step":k,"edge_min":float(rr.min()),"edge_max":float(rr.max()),"compressed":int((rr<.92).sum()),"extended":int((rr>1.08).sum()),"area_min":float(aa.min()),"area_max":float(aa.max()),"area_outside":int(((aa<.92)|(aa>1.08)).sum()),"area_total_ratio":float(ar.sum()/tri_area.sum()),"fixed_support_mm":float(np.linalg.norm(x[fixed]-x0[fixed],axis=1).max()*1000),"bend_energy_j":energy_all(x),"body_sample_v_e_f":old_body,"self_overlap":self0,"body_overlap":body0,"other_overlaps":others,"contact_projections":list(hits),"elapsed_s":time.perf_counter()-start}
 M["early_gate_pass"]=not(M["compressed"] or M["extended"] or M["area_outside"] or abs(M["area_total_ratio"]-1.)>.001 or M["fixed_support_mm"] or self0 or body0 or any(others.values()) or any(r[0] for r in old_body))
 complete.append(M)
 for j,q in enumerate(LOCAL_STATS[before_n:]):
  print("MORPHSTAGE_LOCAL_PAIR_BEND",json.dumps({"step":k,"iteration":j+1,**q},allow_nan=False,separators=(",",":")),flush=True)
 print("MORPHSTAGE_LOCAL_PAIR_STEP",json.dumps(M,allow_nan=False,separators=(",",":")),flush=True)
 if not M["early_gate_pass"]:break
print("MORPHSTAGE_LOCAL_PAIR_EARLY_FINAL",json.dumps({"completed_steps":len(complete),"all_early_gate":all(q["early_gate_pass"] for q in complete),"initial_energy_j":initial,"final_energy_j":energy_all(x),"accepted_groups":sum(q["accepted_groups"] for q in LOCAL_STATS),"rejected_groups":sum(q["rejected_groups"] for q in LOCAL_STATS),"max_pair_tangent_relative":max(q["max_pair_tangent_residual_relative"] for q in LOCAL_STATS),"max_pair_retraction_relative":max(q["max_pair_retraction_relative"] for q in LOCAL_STATS),"max_accepted_vertex_displacement_mm":max(q["max_group_vertex_displacement_mm"] for q in LOCAL_STATS),"total_cpu_elapsed_s":sum(q["elapsed_s"] for q in complete),"unverified":"full source cover, wind and gait"},allow_nan=False),flush=True)
