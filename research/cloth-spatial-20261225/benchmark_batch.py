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


sys.path.insert(0,str(Path(__file__).resolve().parent))
from batch_nearest import nearest_batch,penetration_stats_batch
import statistics
for mode in ("base","hem","uniform"):
 v,p,f,e,pin,hem,mids=refine(mode)
 q=np.concatenate((p,p[e].mean(1),p[f].mean(1)))
 # Geometry from the actual source; 0 and -5mm vertical shifted are an
 # additional diagnostic perturbation, not simulated poses.
 for delta in (0.,-.005):
  qq=q.copy();qq[:,1]+=delta
  ta=time.perf_counter();old=[surface.nearest(x,.16) for x in qq];old_time=time.perf_counter()-ta
  tb=time.perf_counter();ids,dist=nearest_batch(surface,qq,.16);new_time=time.perf_counter()-tb
  actual_ids=np.array([-1 if r is None else r[0] for r in old])
  assert np.array_equal(ids,actual_ids),(mode,delta,int(np.sum(ids!=actual_ids)))
  for j,r in enumerate(old):
   if r is not None:assert math.sqrt(float(dist[j]))==r[1],(j,dist[j],r)
  # Independent original scalar signed-gap calculation, without skipping bad samples.
  for clearance in (0.,.001,.008):
   a=collide.penetration_stats(qq,surface,clearance);b=penetration_stats_batch(qq,surface,clearance);assert a==b,(mode,delta,clearance,a,b)
  print("BATCH_ACTUAL",json.dumps({"mode":mode,"queries":len(qq),"delta_m":delta,"id_and_distance_exact":True,"penetration_exact":True,"old_s":old_time,"new_s":new_time,"speed_ratio":old_time/new_time}),flush=True)
# Synthetic exact ties by insertion order, cross-ring, empty and boundary radius.
for seed in (11,12,13):
 rng=np.random.default_rng(seed);sim=rng.uniform(-.2,.2,(400,3)).astype(np.float32);sim[:4]=[[0,0,0],[0,0,0],[.04,0,0],[-.04,0,0]]
 ss=collide.SurfaceHash(sim,np.ones_like(sim));qq=np.concatenate((rng.uniform(-.4,.4,(200,3)).astype(np.float32),np.array([[0,0,0],[.02,0,0],[-.02,0,0],[.16,0,0]],np.float32)))
 a=[ss.nearest(x,.16) for x in qq];ids,ds=nearest_batch(ss,qq,.16);assert np.array_equal(ids,[-1 if x is None else x[0] for x in a]);assert all(x is None or math.sqrt(float(ds[j]))==x[1] for j,x in enumerate(a))
 print("BATCH_SYNTHETIC",seed,len(qq),flush=True)

# Fixed representative uniform source query, repeat alternating order.
v,p,f,e,pin,hem,mids=refine("uniform");qq=np.concatenate((p,p[e].mean(1),p[f].mean(1)))
rows=[]
for i in range(3):
 def old_run():return [surface.nearest(x,.16) for x in qq]
 def batch_run():return nearest_batch(surface,qq,.16)
 res={};times={}
 for name,fn in ((("old",old_run),("batch",batch_run)) if i%2==0 else (("batch",batch_run),("old",old_run))):
  t=time.perf_counter();res[name]=fn();times[name]=time.perf_counter()-t
 ids,ds=res["batch"];assert np.array_equal(ids,[-1 if x is None else x[0] for x in res["old"]]);assert all(x is None or math.sqrt(float(ds[j]))==x[1] for j,x in enumerate(res["old"]))
 rows.append(times)
print("BATCH_INTERLEAVED",json.dumps({"queries":len(qq),"rounds":rows,"old_median_s":statistics.median(q["old"] for q in rows),"batch_median_s":statistics.median(q["batch"] for q in rows)},allow_nan=False),flush=True)
