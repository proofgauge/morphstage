"""One continuous tangent-prevention candidate for two real moving scalp tips.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_scalp_continuous_tangent.py -- FORMAL_PACK
"""
from pathlib import Path
from dataclasses import replace
import inspect,hashlib,json,sys
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"));sys.path.insert(0,str(ROOT/"tests"))
from lib.gnm_io import load_gnm_asset
from lib import character,hair_rest_comb as hc
from lib.scene import load_scene,validate_scene_dict
from lib.hair_strands import prepare_scalp_binding,_random,POINTS_PER_STRAND
from lib.hair_groom import _unit
from lib.hair_guide_tangent_research import continuous_prevent_direction
from lib.native_position_refresh_research import make_native_refresh_object,update_native_refresh_object,drop_native_refresh_object
import native_dense_curve_io as pr
import native_continuous_clearance as continuous
from mathutils import Vector
from mathutils.bvhtree import BVHTree
args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=1:raise ValueError("Pass authorized official local pack")
pack=Path(args[0]);assert hashlib.sha256((pack/"body.bin").read_bytes()).hexdigest()=="562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf"
a=load_gnm_asset(pack);groups=a["facial_groom_groups"];assert len(groups)==21;character._ASSET=a
s=load_scene(ROOT/"presets"/"athletic_walk.json");assert s["animation"]["clip"]=="walk_cycle"
s["render"].update(engine="cycles",format="png_seq",device="CPU")
s["character"].update(hair="short_textured",hair_present=True,hair_density=.5,hair_detail="native_strands",hair_length_m=.035,hair_color="#1e1510",
 facial_groom_detail="native_strands",beard="full")
for reg,(length,color) in {"brows":(.008,"#694B36"),"jaw":(.025,"#6A523F"),"mustache":(.015,"#9B8069")}.items():
 s["character"]["facial_"+reg]=dict(length_m=length,color=color,density=1.,present=True)
s=validate_scene_dict(s)
expected_body=("f05f8927db0232fcc04fc0c3a440b03abd3ff30bc3bab64c6c974cf233ec2ae0",
 "cd9b6d7c8046e93b470060b9f56cdd325f6a0d4c510563cfea7dee4947a45210",
 "52f89a9bcd3a0cd8612397ba69fe8c9d89e43da59f6394931225eaa390f9c022",
 "2058ea42e640a58e4a8c93a085daddda9fe28aa65ef8857e312d4ab099c0b3eb")
full=prepare_scalp_binding(a,.5);target_ids=np.array([7538,39213],np.int32)
rows=np.asarray([int(np.flatnonzero(full.strand_ids==k)[0]) for k in target_ids])
b=replace(full,strand_ids=full.strand_ids[rows],root_faces=full.root_faces[rows],barycentric=full.barycentric[rows],radius=full.radius[rows])
guides_idx=b.faces[b.root_faces];selected=np.unique(guides_idx)
print("LOCKED_TIPS",json.dumps(dict(ids=target_ids.tolist(),original_pool_rows=rows.tolist(),source_faces=b.root_faces.tolist(),guide_ids=b.cap[guides_idx].tolist(),full_pool_count=len(full.strand_ids),child_count=len(b.strand_ids))),flush=True)
def bits(a,b):return np.array_equal(np.ascontiguousarray(a,np.float32).view(np.uint32),np.ascontiguousarray(b,np.float32).view(np.uint32))
def digest(x):return hashlib.sha256(np.ascontiguousarray(x,dtype="<f4").tobytes()).hexdigest()
# Analytic continuity control, no arbitrary collision margin or fake pore.
inward=np.array([-1e-9,-.10,-.20,.0,1e-9],float)
normal=np.repeat([[0.,0.,1.]],len(inward),axis=0)
desired=np.column_stack((np.sqrt(1.-inward**2),np.zeros(len(inward)),inward));projected=desired-normal*inward[:,None]
transported=np.repeat([[1.,0.,0.]],len(inward),axis=0);prevent=inward<0
old=np.where(prevent[:,None],_unit(projected+normal*.10,transported),desired)
new=continuous_prevent_direction(desired,projected,normal,inward,prevent,transported)
assert np.array_equal(new[1:3],old[1:3]) and np.array_equal(new[3:],old[3:])
print("CONTINUITY_SYNTH",json.dumps(dict(old_zero_jump=float(np.linalg.norm(old[0]-old[3])),new_zero_jump=float(np.linalg.norm(new[0]-new[3])),strong_old_response_exact=True,nonprevent_exact=True)),flush=True)
# Only exact original repository implementation is instrumented. The
# candidate substitutes one expression, never the contact predicate/gates.
source_bytes=Path(hc.__file__).read_bytes()
assert hashlib.sha1(("blob "+str(len(source_bytes))).encode()+b"\x00"+source_bytes).hexdigest()=="9655b44712d5bd9b54c1281d2097cb177bfc8c9f"
original=hc._rest_guides;source=inspect.getsource(original)
line="prevent=hit.near & (hit.signed<np.maximum(clearance,.0025)) & (inward<0.)"
expr="desired=np.where(prevent[:,None],_unit(projected+n*.10,transported),desired)"
assert source.count(line)==source.count(expr)==1
watch={int(np.flatnonzero(b.cap==v)[0]):j for v,j in ((21724,7),(28914,5),(28911,4))}
observations={}
def watch_source(j,hit,inward,prevent,clearance):
 for gi,step in watch.items():
  if j==step:
   observations[str(int(b.cap[gi]))]=dict(step=j,inward=float(inward[gi]),prevent=bool(prevent[gi]),hit_gap_um=float(hit.signed[gi]*1e6),clearance_um=float(clearance[gi]*1e6))
old_source=source.replace(line,line+"\n        _watch(j,hit,inward,prevent,clearance)")
new_source=old_source.replace(expr,"desired=_continuous(desired,projected,n,inward,prevent,transported)")
def compile_guide(x):
 ns=dict(hc.__dict__);ns["_watch"]=watch_source;ns["_continuous"]=continuous_prevent_direction
 exec(compile(x,"<pinned single guide steering research>","exec"),ns)
 return ns["_rest_guides"]
old_guide=compile_guide(old_source);new_guide=compile_guide(new_source)
def resource():
 return dict(objects=len(bpy.data.objects),curves=len(bpy.data.hair_curves),materials=len(bpy.data.materials),groups=len(bpy.data.node_groups))
initial=resource();objects={};previous={};rows_out=[];previous_ids={};physical=[]
def run(kind,e):
 observations.clear();hc._rest_guides=old_guide if kind=="old" else new_guide
 result=hc.build_scalp_rest_comb(a,e["rest"],e["body"],style=e["hair_style"],length_m=.035,binding=b,wind=e["wind_force"])
 gate=dict(guide_inside=result.guide_inside_count,child_radius_failures=result.child_radius_gap_failures,guide_arc=[result.guide_arc_min_ratio,result.guide_arc_max_ratio],
  guide_repairs=result.guide_repaired_points,child_projected=result.child_projected_points)
 passed=(not result.guide_inside_count and not result.child_radius_gap_failures and result.guide_arc_min_ratio>=.90 and result.guide_arc_max_ratio<=1.18)
 if not passed:print("OLD_SCALP_GATE_HOLD",json.dumps(dict(kind=kind,gate=gate)),flush=True);raise ValueError("Existing renderer scalp gate rejected candidate")
 if kind not in objects:
  obj,group=make_native_refresh_object("Target tip "+kind,result.bundle,e["colors"]["hair"]);objects[kind]=(obj,group)
 else:
  obj,group=objects[kind];update_native_refresh_object(obj,group,result.bundle,e["colors"]["hair"])
 identity=(int(obj.as_pointer()),int(obj.data.as_pointer()),int(obj.data.materials[0].as_pointer()),int(obj.modifiers[0].as_pointer()),int(group.as_pointer()))
 if kind in previous_ids:assert identity==previous_ids[kind]
 else:previous_ids[kind]=identity
 p,r=pr.read_evaluated(obj,len(b.strand_ids))
 assert bits(p[:,::12],result.bundle.positions) and bits(r[:,::12],result.bundle.radii)
 src=b.cap[b.faces[b.root_faces]];tri=e["body"][src].astype(float);can=np.einsum("ni,nij->nj",b.barycentric.astype(float),tri)
 root=p[:,0].astype(float);err=np.linalg.norm(root-can,axis=1)
 assert err.max()<=5e-7
 a0=tri[:,1]-tri[:,0];normal=np.cross(a0,tri[:,2]-tri[:,0]);a0/=np.linalg.norm(a0,axis=1,keepdims=True);normal/=np.linalg.norm(normal,axis=1,keepdims=True);tan=np.cross(normal,a0)
 basis=np.stack((a0,tan,normal),axis=1);local=np.einsum("nij,npj->npi",basis,p.astype(float)-root[:,None,:])
 d=np.diff(p.astype(float),axis=1);ds=np.linalg.norm(d,axis=2);assert np.all(ds>1e-8)
 angle=np.degrees(np.arccos(np.clip(np.sum(d[:,:-1]*d[:,1:],axis=2)/(ds[:,:-1]*ds[:,1:]),-1.,1.)))
 cross=np.linalg.norm(np.cross(d[:,:-1],d[:,1:]),axis=2);chord=np.linalg.norm(d[:,:-1]+d[:,1:],axis=2)
 radius=np.divide(ds[:,:-1]*ds[:,1:]*chord,2.*cross,out=np.full_like(cross,np.inf),where=cross>1e-30)
 return dict(p=p,r=r,src=src,can=can,local=local,arc=ds.sum(1),angle=angle,radius=radius,gate=gate,watch=dict(observations),guides=result.guide_paths)
def contact(e,old,new):
 body=e["body"];points=np.concatenate((old["p"],new["p"]));radii=np.concatenate((old["r"],new["r"]))
 poly=pr.make_poly("Target native tessellation audit only",points,radii);d=poly.data;group=poly.modifiers[0].node_group
 try:
  pp,rr=pr.read_evaluated(poly,len(points));assert bits(pp,points) and bits(rr,radii)
 finally:
  bpy.data.objects.remove(poly,do_unlink=True)
  if d.users==0:bpy.data.hair_curves.remove(d)
  if group.users==0:bpy.data.node_groups.remove(group)
 allfaces=np.asarray(a["indices"],np.int64).reshape(-1,3);sm=np.asarray(a["masks"]["skin"],bool);skin=allfaces[sm[allfaces].all(1)]
 bound=pp.astype(float).reshape(-1,3);guard=.024+float(rr.max())+continuous.EPS+continuous.numeric_margin(bound)
 tri=body[skin];lo=bound.min(0)-guard;hi=bound.max(0)+guard
 selected=skin[np.all((tri.min(1)<=hi)&(tri.max(1)>=lo),axis=1)];allmask=np.ones(len(body),bool)
 def small(f):return dict(indices=np.ascontiguousarray(f,dtype=np.int64).ravel(),masks={"head":allmask,"skin":allmask})
 T=continuous.ActualTriangles(small(selected),body)
 class Proxy:
  def __init__(self):self.tree=BVHTree.FromPolygons(np.asarray(body).tolist(),selected.tolist(),all_triangles=True,epsilon=0.)
  def gap(self,x):
   x=Vector(x);co,n,_ix,d=self.tree.find_nearest(x,.024)
   if co is None:return None,float("inf"),.024
   return np.asarray(n,float),float((x-co).dot(n)),float(d)
 proxy=Proxy()
 om=np.logical_or.reduce([groups[k] for k in ("mouth_sock","upper_lip","lower_lip")])
 oral=allfaces[om[allfaces].all(1)];cornea=np.asarray(a["parts"]["cornea"],np.int64).reshape(-1,3)
 extra={name:continuous.ActualTriangles(small(f),body) for name,f in (("oral",oral),("cornea",cornea))}
 def inspect_row(x,i):
  p=x["p"][i];r=x["r"][i];face=x["src"][i];tri=body[face].astype(float)
  assert np.linalg.norm(p[0].astype(float)-x["can"][i])<=5e-7
  n=np.cross(tri[1]-tri[0],tri[2]-tri[0]);n/=np.linalg.norm(n)
  z=continuous.inspect_continuous(T,proxy,p,r,face,n);ex={}
  for name,T0 in extra.items():
   counts=np.zeros(3,int);hits=0;tags={"safe":0,"uncertain":1,"collision":2}
   for j in range(1,len(p)):
    tag,_,_=T0.span(p[j-1],p[j],r[j-1],r[j]);counts[tags[tag]]+=1
    if tag!="safe":hits+=int(bool(T0.root_hits(p[j-1],p[j])))
   ex[name]=dict(radius_spans=counts.tolist(),centerline_hits=hits)
  return dict(skin=z,extra=ex,HOLD=continuous.continuous_hold(z))
 def compare(o,x):
  b=o["skin"];n=x["skin"];bad=[]
  def worst(z):
   return 0. if z["worst"] is None else min(0.,float(z["worst"][1])) if z["worst"][1] is not None else float("-inf")
  if worst(n)<worst(b):bad.append("worst_gap")
  for k in ("radius_spans","prox_events","mid_events"):
   if any(n[k][i]>b[k][i] for i in (1,2)):bad.append(k)
  for k in ("centerline_intersection_spans","centerline_uncertain","negative_dense_signed"):
   if n[k]>b[k]:bad.append(k)
  if n["root_source_status"]!="outward" and n["root_source_status"]!=b["root_source_status"]:bad.append("root_status")
  if len(n["root_other_hits"])>len(b["root_other_hits"]):bad.append("root_other_hits")
  if len(n["root_storage_crossings_um"])>len(b["root_storage_crossings_um"]) or max(n["root_storage_crossings_um"],default=0)>max(b["root_storage_crossings_um"],default=0):bad.append("root_storage_crossings")
  if n["source_departure_dot"]<=0.<b["source_departure_dot"]:bad.append("source_departure")
  for name in extra:
   old0=o["extra"][name];new0=x["extra"][name]
   if any(new0["radius_spans"][i]>old0["radius_spans"][i] for i in (1,2)) or new0["centerline_hits"]>old0["centerline_hits"]:bad.append(name)
  return bad
 results=[]
 for i in range(len(b.strand_ids)):
  before=inspect_row(old,i);after=inspect_row(new,i);results.append(dict(id=int(b.strand_ids[i]),old=before,new=after,worse=compare(before,after)))
 return results
try:
 for frame in range(4):
  e=character.evaluate_character(s,frame/24.);assert digest(e["body"])==expected_body[frame]
  old=run("old",e);new=run("new",e)
  root_same=bits(old["p"][:,0],new["p"][:,0]);radii_same=bits(old["r"],new["r"]);assert np.array_equal(old["src"],new["src"])
  geo=dict(root_same_bits=bool(root_same),radius_same_bits=bool(radii_same),arc_ratio_new_to_old=(new["arc"]/old["arc"]).tolist(),
   max_added_turn_degrees=np.maximum(0.,new["angle"]-old["angle"]).max(1).tolist(),
   min_curvature_radius_old_mm=(old["radius"].min(1)*1e3).tolist(),min_curvature_radius_new_mm=(new["radius"].min(1)*1e3).tolist(),
   changed_full_guide_rows=int(np.count_nonzero(np.any(old["guides"].view(np.uint32)!=new["guides"].view(np.uint32),axis=(1,2)))))
  shape_ok=bool(root_same and radii_same and np.all(new["arc"]/old["arc"]>=.98) and np.all(new["arc"]/old["arc"]<=1.02) and np.max(new["angle"]-old["angle"])<=12.)
  row=dict(frame=frame,old_watch=old["watch"],new_watch=new["watch"],old_gate=old["gate"],new_gate=new["gate"],geometry=geo,shape_ok=shape_ok)
  if frame:
   for kind,x in (("old",old),("new",new)):
    d=x["local"]-previous[kind]["local"]
    row[kind+"_max_local_step_mm"]=(np.linalg.norm(d,axis=2).max(1)*1e3).tolist()
    row[kind+"_endpoint_step_mm"]=(d[:,-1]*1e3).tolist()
   # Only exact measured old dominant values from the 60k source audit.
   if frame==1:assert abs(row["old_max_local_step_mm"][0]-.7189998895156912)<1e-8
   if frame==2:assert abs(row["old_max_local_step_mm"][0]-.7190101275867934)<1e-8
   if frame==3:assert abs(row["old_max_local_step_mm"][1]-.5351641908364896)<1e-8
  previous={"old":old,"new":new}
  row["physical"]=contact(e,old,new);rows_out.append(row)
  print("TANGENT_CANDIDATE_FRAME",json.dumps(row),flush=True)
finally:
 hc._rest_guides=original
 for obj,group in objects.values():drop_native_refresh_object(obj,group)
 assert resource()==initial
if len(rows_out)==4:
 o=np.asarray([x["old_max_local_step_mm"] for x in rows_out[1:]]);n=np.asarray([x["new_max_local_step_mm"] for x in rows_out[1:]])
 worse=[x for row in rows_out for x in row["physical"] if x["worse"]]
 held=[x for row in rows_out for x in row["physical"] if x["new"]["HOLD"]]
 verdict="HOLD" if worse or held or not all(x["shape_ok"] for x in rows_out) else "LIMITED_TWO_ID_PHYSICAL_SAMPLE_CLEAR_NOT_PRODUCTION"
 print("TANGENT_CANDIDATE_SUMMARY",json.dumps(dict(verdict=verdict,root_and_radii_all=all(x["geometry"]["root_same_bits"] and x["geometry"]["radius_same_bits"] for x in rows_out),
  old_max_steps_mm=o.max(0).tolist(),new_max_steps_mm=n.max(0).tolist(),old_step_sums_mm=o.sum(0).tolist(),new_step_sums_mm=n.sum(0).tolist(),
  worse_strand_frames=len(worse),new_strict_HOLD=len(held),shape_ok_all=all(x["shape_ok"] for x in rows_out),old_gates_unchanged=True,
  tested_children=2,physical_strand_frames=8,not_full_pool=True,resources_restored=True)),flush=True)
