"""Actual fixed-strand finite-contact invariance under the optical-only coat.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/audit_native_cap_optics_contact.py -- FORMAL_PACK
"""
from pathlib import Path
from dataclasses import replace
import hashlib,json,sys
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"));sys.path.insert(0,str(ROOT/"tests"))
from lib.gnm_io import load_gnm_asset
from lib import character,hair_rest_comb as hc
from lib.scene import load_scene,validate_scene_dict
from lib.hair_strands import prepare_scalp_binding
from lib.native_position_refresh_research import make_native_refresh_object,drop_native_refresh_object
from lib.hair_primary_glint_research import apply_primary_coat
import native_dense_curve_io as pr
import native_continuous_clearance as continuous
args=sys.argv[sys.argv.index("--")+1:];assert len(args)==1
pack=Path(args[0]);assert hashlib.sha256((pack/"body.bin").read_bytes()).hexdigest()=="562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf"
a=load_gnm_asset(pack);character._ASSET=a;groups=a["facial_groom_groups"];assert len(groups)==21
s=load_scene(ROOT/"presets"/"athletic_walk.json")
s["render"].update(engine="cycles",format="png_seq",device="CPU")
s["character"].update(hair="short_textured",hair_present=True,hair_density=1.,hair_detail="native_strands",hair_length_m=.035,hair_color="#1e1510",facial_groom_detail="legacy",beard="none")
s=validate_scene_dict(s);e=character.evaluate_character(s,0.)
assert hashlib.sha256(np.ascontiguousarray(e["body"],dtype="<f4").tobytes()).hexdigest()=="f05f8927db0232fcc04fc0c3a440b03abd3ff30bc3bab64c6c974cf233ec2ae0"
full=prepare_scalp_binding(a,1.)
# Frozen prior strata and IDs, not selected by new shading or contact result.
wanted=[10152,20532,22338,22461,112459,97870,102675,41528,106988,11093,7453,109370,112479,39763,7538,39213]
rows=np.flatnonzero(np.isin(full.strand_ids,wanted));assert len(rows)==16
ids=full.strand_ids[rows];b=replace(full,strand_ids=ids,root_faces=full.root_faces[rows],barycentric=full.barycentric[rows],radius=full.radius[rows])
def bits(a,b):return np.array_equal(np.ascontiguousarray(a,np.float32).view(np.uint32),np.ascontiguousarray(b,np.float32).view(np.uint32))
def norm(x):return np.linalg.norm(x,axis=-1)
result=hc.build_scalp_rest_comb(a,e["rest"],e["body"],style=e["hair_style"],length_m=.035,binding=b,wind=e["wind_force"])
assert not result.guide_inside_count and not result.child_radius_gap_failures and .90<=result.guide_arc_min_ratio<=result.guide_arc_max_ratio<=1.18
def resources():return dict(objects=len(bpy.data.objects),curves=len(bpy.data.hair_curves),materials=len(bpy.data.materials),groups=len(bpy.data.node_groups))
start=resources();obj,g=make_native_refresh_object("Material-only native finite contact",result.bundle,e["colors"]["hair"])
shader=next(q for q in obj.data.materials[0].node_tree.nodes if q.type=="BSDF_HAIR_PRINCIPLED")
def read():
 p,r=pr.read_evaluated(obj,len(ids));assert p.shape==(16,85,3) and r.shape==(16,85)
 assert bits(p[:,::12],result.bundle.positions) and bits(r[:,::12],result.bundle.radii)
 src=b.cap[b.faces[b.root_faces]];can=np.einsum("ni,nij->nj",b.barycentric.astype(float),e["body"][src].astype(float))
 err=norm(p[:,0].astype(float)-can);assert err.max()<=5e-7
 return dict(p=p,r=r,src=src,can=can,root_error_um=float(err.max()*1e6))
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
  span_tags={"radius":[],"center":[]}
  original_span=T.span
  def capture(p0,p1,r0,r1):
   out=original_span(p0,p1,r0,r1);kind="center" if r0==0. and r1==0. else "radius"
   span_tags[kind].append(out);return out
  T.span=capture
  try:z=continuous.inspect_continuous(T,proxy,p,r,face,n)
  finally:T.span=original_span
  js=np.flatnonzero(np.r_[0.,np.cumsum(norm(np.diff(p.astype(float),axis=0)))]>2.*float(r[0]))
  assert len(span_tags["radius"])==len(js) and len(span_tags["center"])==len(p)-2
  indexed={"radius":{int(j):v for j,v in zip(js,span_tags["radius"])},"center":{j:v for j,v in zip(range(2,len(p)),span_tags["center"])}}
  ex={}
  for name,T0 in extra.items():
   counts=np.zeros(3,int);hits=0;tags={"safe":0,"uncertain":1,"collision":2}
   for j in range(1,len(p)):
    tag,_,_=T0.span(p[j-1],p[j],r[j-1],r[j]);counts[tags[tag]]+=1
    if tag!="safe":hits+=int(bool(T0.root_hits(p[j-1],p[j])))
   ex[name]=dict(radius_spans=counts.tolist(),centerline_hits=hits)
  return dict(skin=z,extra=ex,HOLD=continuous.continuous_hold(z),indexed=indexed)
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
  grades={"safe":0,"uncertain":1,"collision":2}
  for k in ("radius","center"):
   newslots=x["indexed"][k];oldslots=o["indexed"][k]
   for j,q in newslots.items():
    if j not in oldslots: # newly exposed span: uncertainty/collision cannot be ignored
     if q[0]!="safe":bad.append(k+"_new_exposed_"+str(j))
    else:
     prev=oldslots[j]
     if grades[q[0]]>grades[prev[0]]:bad.append(k+"_slot_"+str(j))
     elif q[0]==prev[0]=="collision" and q[2]<prev[2]:bad.append(k+"_deeper_"+str(j))
  return bad
 results=[]
 for i in range(len(ids)):
  before=inspect_row(old,i);after=inspect_row(new,i);w=compare(before,after);del before['indexed'];del after['indexed'];results.append(dict(id=int(ids[i]),old=before,new=after,worse=w))
 return results

try:
 before=read();ref=(obj.as_pointer(),obj.data.as_pointer(),obj.modifiers[0].as_pointer(),g.as_pointer())
 co=apply_primary_coat(shader);after=read()
 assert bits(before["p"],after["p"]) and bits(before["r"],after["r"]) and np.array_equal(before["src"],after["src"])
 assert ref==(obj.as_pointer(),obj.data.as_pointer(),obj.modifiers[0].as_pointer(),g.as_pointer())
 comparisons=contact(e,before,after)
 assert all(not r["worse"] and r["old"]==r["new"] for r in comparisons)
 print("CAP_COAT_FINITE_SAME",json.dumps(dict(ids=ids.tolist(),actual_evaluated_points=85,point_bits_same=True,radius_bits_same=True,object_same=True,
  root_error_um=before["root_error_um"],old_control_gate=True,shape_and_motion_geometry_unchanged=True,physical_HOLD=sum(bool(r["old"]["HOLD"]) for r in comparisons),
  definite_spans=sum(r["old"]["skin"]["radius_spans"][2] for r in comparisons),uncertain_spans=sum(r["old"]["skin"]["radius_spans"][1] for r in comparisons),
  root_source_HOLD=sum(r["old"]["skin"]["root_source_status"]!="outward" for r in comparisons),
  eye_oral_nonsafe=sum(sum(v["radius_spans"][1]+v["radius_spans"][2] for v in r["old"]["extra"].values()) for r in comparisons),coat=co,per_row=comparisons)),flush=True)
finally:
 drop_native_refresh_object(obj,g)
 assert resources()==start
