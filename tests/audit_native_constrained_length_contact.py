"""Actual native85 strict finite-contact audit of one frozen length target.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/audit_native_constrained_length_contact.py -- FORMAL_PACK PRIVATE_CONTRACT EXPECTED_SHA256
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
from lib.hair_static_density_research import prepare_transition,check_transition,root_source,digest
from lib.native_position_refresh_research import make_native_refresh_object,update_native_refresh_object,drop_native_refresh_object
from lib.native_spline_lengths_research import read_lengths_and_endpoints,verify_direct_evaluated_length
from lib.hair_constrained_length_research import select_fixed,control_arc,constrained_child_bundle
import native_dense_curve_io as pr
import native_continuous_clearance as continuous
args=sys.argv[sys.argv.index("--")+1:];assert len(args)==3
pack,contract,expected_sha=Path(args[0]),Path(args[1]),args[2]
assert hashlib.sha256((pack/"body.bin").read_bytes()).hexdigest()=="562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf"
with contract.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==expected_sha
with np.load(contract,allow_pickle=False) as z:
 all_ids=z["ids"].copy();target=z["old_native"].copy();oldC=z["old_control"].copy();unscaledL=z["unscaled_native"].copy();unscaledC=z["unscaled_control"].copy();fixed=z["selected"].copy();key=z["binding_hash"].item()
assert np.array_equal(fixed,select_fixed(target,unscaledL,oldC,unscaledC))
official=pack.parent.parent.parent/"morphstage-official-gnm"/"gnm_body.npz"
a=load_gnm_asset(pack);character._ASSET=a;groups=a["facial_groom_groups"];assert len(groups)==21
t,rep=prepare_transition(a,official);root_binding=check_transition(a,t,official);legacy=t.old_binding
assert rep["binding_hash"]==key=="db87c116de298bc05fbf53c211cd97ac27df579578eefc6028e19b092d43ecda" and np.array_equal(all_ids,root_binding.strand_ids)
# Same previous 34-ID strata, selected before candidate contact results.
membership={"ear_reassigned":[57703,9988,17718,37231,25692,112882],
 "face_reassigned":[31444,93830,3496,18527,117786,31437],
 "density_reassigned":[69030,98985,16665,15600,37201,112383],
 "retained_boundary":[77067,109289,45528,99312,15711,17495],
 "retained_interior":[34614,95029,36240,65068,16555,114114],
 "previous_fixed_ids":[39213,39763,7538,112479]}
wanted=np.unique([k for z in membership.values() for k in z]);rows=np.flatnonzero(np.isin(all_ids,wanted));assert len(rows)==34
ids=all_ids[rows];assert digest(ids.astype("<i4"))=="c6bcfc8929a7c68eb2dc5230d88ef61116ea2d419800ca9cdda379351e273058"
select=fixed[rows];targets=target[rows];ctrl=oldC[rows]
def subset(b):return replace(b,strand_ids=b.strand_ids[rows],root_faces=b.root_faces[rows],barycentric=b.barycentric[rows],radius=b.radius[rows])
bindings={"reference":subset(legacy),"unscaled":subset(root_binding),"constrained":subset(root_binding)}
print("CONSTRAINED_LENGTH_SAMPLE_LOCK",json.dumps(dict(ids=ids.tolist(),strata=membership,selected_ids=ids[select].tolist(),contract_sha=expected_sha,root_binding_hash=key)),flush=True)
s=load_scene(ROOT/"presets"/"athletic_walk.json")
s["render"].update(engine="cycles",format="png_seq",device="CPU")
s["character"].update(hair="short_textured",hair_present=True,hair_density=1.,hair_detail="native_strands",hair_length_m=.035,hair_color="#1e1510",facial_groom_detail="legacy",beard="none")
s=validate_scene_dict(s);expected_body=("f05f8927db0232fcc04fc0c3a440b03abd3ff30bc3bab64c6c974cf233ec2ae0","cd9b6d7c8046e93b470060b9f56cdd325f6a0d4c510563cfea7dee4947a45210","52f89a9bcd3a0cd8612397ba69fe8c9d89e43da59f6394931225eaa390f9c022","2058ea42e640a58e4a8c93a085daddda9fe28aa65ef8857e312d4ab099c0b3eb")
def bits(a,b):return np.array_equal(np.ascontiguousarray(a,np.float32).view(np.uint32),np.ascontiguousarray(b,np.float32).view(np.uint32))
def norm(x):return np.linalg.norm(x,axis=-1)
def angle(a,b):return np.degrees(np.arctan2(norm(np.cross(a,b)),np.sum(a*b,axis=-1)))
def resources():return dict(objects=len(bpy.data.objects),curves=len(bpy.data.hair_curves),materials=len(bpy.data.materials),groups=len(bpy.data.node_groups))
start=resources();objects={};refs={}
def build(b,e):return hc.build_scalp_rest_comb(a,e["rest"],e["body"],style=e["hair_style"],length_m=.035,binding=b,wind=e["wind_force"])
def gate(result):return dict(guide_inside=result.guide_inside_count,child_radius=result.child_radius_gap_failures,guide_arc=[result.guide_arc_min_ratio,result.guide_arc_max_ratio])
def read(mode,bundle,e):
 if mode not in objects:
  obj,g=make_native_refresh_object("Constrained length sample "+mode,bundle,e["colors"]["hair"]);objects[mode]=(obj,g)
 else:
  obj,g=objects[mode];update_native_refresh_object(obj,g,bundle,e["colors"]["hair"])
 id0=(obj.as_pointer(),obj.data.as_pointer(),obj.modifiers[0].as_pointer(),g.as_pointer(),obj.data.materials[0].as_pointer())
 if mode in refs:assert id0==refs[mode]
 else:refs[mode]=id0
 p,r=pr.read_evaluated(obj,len(ids));assert p.shape==(len(ids),85,3) and r.shape==(len(ids),85)
 assert bits(p[:,::12],bundle.positions) and bits(r[:,::12],bundle.radii)
 L,ep,er=read_lengths_and_endpoints(obj,len(ids));assert bits(ep,p[:,[0,-1]]) and bits(er,r[:,[0,-1]])
 proof=verify_direct_evaluated_length(L,p)
 src=root_source(bundle.binding);tri=e["body"][src].astype(float);can=np.einsum("ni,nij->nj",bundle.binding.barycentric.astype(float),tri)
 root=p[:,0].astype(float);err=norm(root-can);assert err.max()<=5e-7
 a0=tri[:,1]-tri[:,0];n=np.cross(a0,tri[:,2]-tri[:,0]);a0/=norm(a0)[:,None];n/=norm(n)[:,None];tan=np.cross(n,a0)
 basis=np.stack((a0,tan,n),axis=1);local=np.einsum("nij,npj->npi",basis,p.astype(float)-root[:,None,:])
 d=np.diff(p.astype(float),axis=1);ds=norm(d);assert np.all(ds>1e-8)
 direction=d/ds[...,None];turn=angle(direction[:,:-1],direction[:,1:]);dl=np.diff(local,axis=1);localdir=dl/norm(dl)[...,None]
 return dict(p=p,r=r,src=src,can=can,root_error_um=float(err.max()*1e6),length_field_um=proof,arc=L.astype(float),control=control_arc(bundle.positions),
             angle=turn,local=local,direction=localdir)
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

previous=None;frames=[]
try:
 for frame in range(4):
    e=character.evaluate_character(s,frame/24.)
    assert hashlib.sha256(np.ascontiguousarray(e["body"],dtype="<f4").tobytes()).hexdigest()==expected_body[frame]
    ref_result=build(bindings["reference"],e);base=build(bindings["unscaled"],e)
    o0=read("reference",ref_result.bundle,e);o=read("unscaled",base.bundle,e)
    if frame==0:
     assert np.max(np.abs(o0["arc"]-targets))<=1.e-6 and np.max(np.abs(o["arc"]-unscaledL[rows]))<=1.e-6
    candidate,info=constrained_child_bundle(a,e["body"],base.bundle,targets,select,e["wind_force"])
    p=read("constrained",candidate,e)
    assert bits(o["p"][:,0],p["p"][:,0]) and bits(o["r"],p["r"]) and np.array_equal(o["src"],p["src"])
    assert bits(o["p"][~select],p["p"][~select])
    ratio=p["arc"]/targets;ratio_same_frame=p["arc"]/o0["arc"];control_ratio=p["control"]/ctrl
    added0=np.maximum(0.,p["angle"]-o0["angle"]).max(1);added1=np.maximum(0.,p["angle"]-o["angle"]).max(1)
    bad=(ratio<.98)|(ratio>1.02)|(control_ratio<.98)|(control_ratio>1.02)|(added0>12.)|(added1>12.)
    # Compare true finite-radius and source/contact status against the
    # exact unscaled new root layout; source attachments now identical.
    physical=contact(e,o,p)
    row=dict(frame=frame,old_unscaled_gate=gate(base),reference_gate=gate(ref_result),postconstraint=info,
     root_bits_same=True,radius_bits_same=True,unselected_evaluated_bits_same=True,
     field_error_um=dict(reference=o0["length_field_um"],unscaled=o["length_field_um"],candidate=p["length_field_um"]),
     shape_bad=ids[bad].tolist(),geometry=[dict(id=int(i),fixed=bool(select[j]),native_ratio=float(ratio[j]),native_ratio_old_same_frame=float(ratio_same_frame[j]),
       control_ratio=float(control_ratio[j]),added_turn_old=float(added0[j]),added_turn_unscaled=float(added1[j])) for j,i in enumerate(ids)],physical=physical)
    if previous:
     for k,x in (("unscaled",o),("constrained",p)):
      row[k+"_step_mm"]=(norm(x["local"]-previous[k]["local"]).max(1)*1e3).tolist()
      row[k+"_angular_deg_s"]=(angle(x["direction"],previous[k]["direction"]).max(1)*24.).tolist()
    frames.append(row);previous={"unscaled":o,"constrained":p}
    print("CONSTRAINED_LENGTH_CONTACT_FRAME",json.dumps(row),flush=True)
finally:
 for obj,g in objects.values():drop_native_refresh_object(obj,g)
 assert resources()==start
def aggregate(wanted):
 ii=np.flatnonzero(np.isin(ids,wanted));set0=set(int(ids[i]) for i in ii)
 physical=[p for row in frames for p in row["physical"] if p["id"] in set0]
 out=dict(children=len(ii),strand_frames=len(physical),worse=sum(bool(r["worse"]) for r in physical),shape_bad=sum(sum(k in set0 for k in row["shape_bad"]) for row in frames),
   native_ratio_bad=sum(sum(x["id"] in set0 and not (.98<=x["native_ratio"]<=1.02) for x in row["geometry"]) for row in frames),
   control_ratio_bad=sum(sum(x["id"] in set0 and not (.98<=x["control_ratio"]<=1.02) for x in row["geometry"]) for row in frames))
 for k,tag in (("old","unscaled"),("new","constrained")):
  out[tag]=dict(HOLD=sum(bool(x[k]["HOLD"]) for x in physical),definite=sum(x[k]["skin"]["radius_spans"][2] for x in physical),uncertain=sum(x[k]["skin"]["radius_spans"][1] for x in physical),
    centerline_hits=sum(x[k]["skin"]["centerline_intersection_spans"] for x in physical),root_HOLD=sum(x[k]["skin"]["root_source_status"]!="outward" for x in physical),
    eye_oral_nonsafe=sum(sum(v["radius_spans"][1]+v["radius_spans"][2] for v in x[k]["extra"].values()) for x in physical),
    max_step_mm=float(np.max([np.asarray(row[tag+"_step_mm"])[ii] for row in frames[1:]])),max_angular_deg_s=float(np.max([np.asarray(row[tag+"_angular_deg_s"])[ii] for row in frames[1:]])))
 return out
agg={k:aggregate(v) for k,v in membership.items()};agg["all_unique"]=aggregate(ids.tolist());agg["selected"]=aggregate(ids[select].tolist())
clear=not any((agg["all_unique"]["constrained"]["HOLD"],agg["all_unique"]["worse"],agg["all_unique"]["shape_bad"])) and all(x["postconstraint"]["child_radius_gap_failures"]==0 for x in frames)
print("CONSTRAINED_LENGTH_CONTACT_SUMMARY",json.dumps(dict(verdict="LIMITED_NOT_PRODUCTION" if clear else "HOLD",strata=agg,actual_85_samples=True,full_finite_not_tested=True,resources_restored=True)),flush=True)
