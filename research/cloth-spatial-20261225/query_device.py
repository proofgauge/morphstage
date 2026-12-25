"""Local-only Blender 4.3.2 CPU cloth resolution comparison on an authentic hem band.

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
parser.add_argument("--warp-device",choices=("cpu","cuda:0"),default="cpu",help="Explicit compute device; GPU request never silently falls back.")
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
render_path=None
if args.local_render_dir is not None:
 render_dir=args.local_render_dir.resolve()
 if not render_dir.is_dir() or ROOT==render_dir or ROOT in render_dir.parents or stat.S_IMODE(render_dir.stat().st_mode)&0o077:
  parser.error('Use a pre-created private (0700) local directory outside source checkout')
 render_path=render_dir/'blender-chiton-spatial-comparison.png'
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

base_rest=rest.copy();base_init=initial.copy();base_f=F.copy();base_edges=E.copy()
base_area=area;original_count=len(base_rest)
def tri_area(v,f):
 q=v.astype(np.float64)[f]
 return np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)/2
def refine(mode):
 rr=[p.copy() for p in base_rest];ii=[p.copy() for p in base_init]
 mids={};pins=set(range(N));hems=set(range(original_count-N,original_count))
 for a,b in base_edges:
  a,b=int(a),int(b)
  if mode=='base':continue
  if mode=='hem' and min(a//N,b//N)<7:continue
  k=(a,b);mids[k]=len(rr)
  rr.append((base_rest[a]+base_rest[b])*.5);ii.append((base_init[a]+base_init[b])*.5)
  if a<N and b<N:pins.add(mids[k])
  if a>=original_count-N and b>=original_count-N:hems.add(mids[k])
 def mid(a,b):return mids.get(tuple(sorted((a,b))))
 out=[];parent=[]
 def add(tris,fi):
  out.extend(tris);parent.extend([fi]*len(tris))
 for fi,t in enumerate(base_f):
  a,b,c=map(int,t);ab,bc,ca=mid(a,b),mid(b,c),mid(c,a)
  n=sum(x is not None for x in (ab,bc,ca))
  if n==0:add([(a,b,c)],fi);continue
  if n==3:add([(a,ab,ca),(ab,b,bc),(ca,bc,c),(ab,bc,ca)],fi);continue
  if n==1:
   while ab is None:a,b,c=b,c,a;ab,bc,ca=mid(a,b),mid(b,c),mid(c,a)
   add([(a,ab,c),(ab,b,c)],fi)
  elif n==2:
   while ab is None or bc is None:a,b,c=b,c,a;ab,bc,ca=mid(a,b),mid(b,c),mid(c,a)
   add([(a,ab,bc),(ab,b,bc),(a,bc,c)],fi)
 v=np.array(rr,np.float32);p=np.array(ii,np.float32);f=np.array(out,np.int32);parents=np.array(parent)
 for srcv,newv in ((base_rest,v),(base_init,p)):
  old_a=tri_area(srcv,base_f);new_a=tri_area(newv,f)
  totals=np.bincount(parents,weights=new_a,minlength=len(base_f))
  assert np.all(new_a>0) and np.allclose(totals,old_a,rtol=1e-5,atol=1e-9),(mode,np.max(np.abs(totals-old_a)))
  # Preserve orientation and surface (all edge-midpoint vertices are convex affine combinations).
  q0=srcv.astype(np.float64)[base_f[parents]];q1=newv.astype(np.float64)[f]
  assert np.all(np.sum(np.cross(q0[:,1]-q0[:,0],q0[:,2]-q0[:,0])*np.cross(q1[:,1]-q1[:,0],q1[:,2]-q1[:,0]),axis=1)>0)
 assert np.array_equal(v[:original_count],base_rest) and np.array_equal(p[:original_count],base_init)
 edges=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
 return v,p,f,edges,np.array(sorted(pins)),np.array(sorted(hems)),mids
def edge_lengths(v,e):
 return np.linalg.norm(v.astype(np.float64)[e[:,0]]-v.astype(np.float64)[e[:,1]],axis=1)
def quant(a):return np.quantile(a,[0,.05,.5,.95,1]).tolist()

# Optional NVIDIA Warp 1.20.1 installed in an isolated research target.
# No GPU assumed; this run uses CPU and validates true triangle distance only.
BASE_DIR=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE_DIR/'target'))
import warp as wp
from mathutils.bvhtree import BVHTree
from mathutils import Vector
wp.config.kernel_cache_dir=str(BASE_DIR/'jit-cache')
wp.init()
assert wp.__version__=='1.20.1'
if args.warp_device=='cuda:0' and not wp.get_cuda_devices():raise RuntimeError('Explicit CUDA requested but no compatible CUDA device; CPU fallback forbidden')
device=wp.get_device(args.warp_device)
if args.warp_device=='cuda:0' and not device.is_cuda:raise RuntimeError('Explicit CUDA device selection failed')
if args.warp_device=='cpu' and not device.is_cpu:raise RuntimeError('CPU device selection failed')
print('WARP_ENV',json.dumps({'version':wp.__version__,'gpu_devices':len(wp.get_cuda_devices()),'selected_device':str(device),'request':args.warp_device}),flush=True)
@wp.kernel
def query_unsigned(mesh_id:wp.uint64,samples:wp.array(dtype=wp.vec3),out_distance:wp.array(dtype=wp.float32),out_face:wp.array(dtype=wp.int32)):
 i=wp.tid();p=samples[i];q=wp.mesh_query_point_no_sign(mesh_id,p,0.16)
 out_face[i]=-1;out_distance[i]=-1.0
 if q.result:
  closest=wp.mesh_eval_position(mesh_id,q.face,q.u,q.v)
  out_face[i]=q.face;out_distance[i]=wp.length(p-closest)
verts=np.ascontiguousarray(skin_vertices,np.float32);faces=np.ascontiguousarray(skin_faces,np.int32)
assert np.isfinite(verts).all() and faces.min()>=0 and faces.max()<len(verts)
start=time.perf_counter();mesh=wp.Mesh(points=wp.array(verts,dtype=wp.vec3,device=device),indices=wp.array(faces.reshape(-1),dtype=wp.int32,device=device));wp.synchronize_device(device);build_warp=time.perf_counter()-start
start=time.perf_counter();bvh=BVHTree.FromPolygons(verts.tolist(),faces.tolist(),all_triangles=True);build_ref=time.perf_counter()-start
print('WARP_BUILD',json.dumps({'skin_vertices':len(verts),'skin_triangles':len(faces),'warp_build_s':build_warp,'blender_bvh_build_s':build_ref,'unsigned_only':True}),flush=True)
for mode in ('base','hem','uniform'):
 v,p,f,e,pin,hem,mids=refine(mode);qq=np.ascontiguousarray(np.concatenate((p,p[e].mean(1),p[f].mean(1))),np.float32)
 setup_started=time.perf_counter();data=wp.array(qq,dtype=wp.vec3,device=device);od=wp.empty(len(qq),dtype=wp.float32,device=device);of=wp.empty(len(qq),dtype=wp.int32,device=device);wp.synchronize_device(device);device_setup_s=time.perf_counter()-setup_started
 def ref():
  out=[]
  for x in qq:
   loc,normal,index,dist=bvh.find_nearest(Vector(x),.16);out.append(-1. if index is None else dist)
  return np.array(out,np.float64)
 def candidate():
  wp.launch(query_unsigned,dim=len(qq),inputs=[mesh.id,data],outputs=[od,of],device=device);wp.synchronize_device(device);return od.numpy().copy(),of.numpy().copy()
 t=time.perf_counter();dist,fid=candidate();cold=time.perf_counter()-t
 reference=ref();hit=reference>=0;got=fid>=0;assert np.array_equal(hit,got),(mode,np.sum(hit!=got))
 err=np.abs(dist[hit].astype(np.float64)-reference[hit]);assert (err.max(initial=0)<1e-5)
 assert np.all(fid[got]<len(faces));timing=[]
 for i in range(3):
  times={}
  for label,func in ((('reference',ref),('warp',candidate)) if i%2==0 else (('warp',candidate),('reference',ref))):
   t=time.perf_counter();res=func();times[label]=time.perf_counter()-t
   if label=='warp':np.testing.assert_array_equal(res[0],dist);np.testing.assert_array_equal(res[1],fid)
   else:np.testing.assert_array_equal(res,reference)
  timing.append(times)
 print('WARP_ACTUAL',json.dumps({'mode':mode,'queries':len(qq),'hits':int(hit.sum()),'max_unsigned_distance_error_mm':float(err.max(initial=0)*1000),'p95_unsigned_distance_error_mm':float(np.quantile(err,.95)*1000) if len(err) else 0.,'cold_or_first_call_s':cold,'device_setup_s':device_setup_s,'warm_rounds_s':timing,'near_8mm_uncertainty_10um':int(np.sum(np.abs(reference[hit]-.008)<.00001)),'not_collision_proof':True},allow_nan=False),flush=True)
