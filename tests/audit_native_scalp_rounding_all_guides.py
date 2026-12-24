"""Whole-guide and stratified-child audit of narrow binary32-rounding tangent response.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/audit_native_scalp_rounding_all_guides.py -- FORMAL_PACK
"""
from pathlib import Path
from dataclasses import replace
import inspect,hashlib,json,sys,time
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"));sys.path.insert(0,str(ROOT/"tests"))
from lib.gnm_io import load_gnm_asset
from lib import character,hair_rest_comb as hc
from lib.scene import load_scene,validate_scene_dict
from lib.hair_strands import prepare_scalp_binding,_random,POINTS_PER_STRAND,_surface_frame
from lib.hair_groom import _unit
from lib.hair_guide_rounding_research import rounding_prevent_direction,BAND,U32,GAMMA5,MAX_NORM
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

# Fixed source frames and a single narrow rounding-band response.
full=prepare_scalp_binding(a,.5);n=len(full.cap)
def bits(a,b):
 return np.array_equal(np.ascontiguousarray(a,np.float32).view(np.uint32),np.ascontiguousarray(b,np.float32).view(np.uint32))
def digest(x):return hashlib.sha256(np.ascontiguousarray(x,dtype="<f4").tobytes()).hexdigest()
source_bytes=Path(hc.__file__).read_bytes()
assert hashlib.sha1(("blob "+str(len(source_bytes))).encode()+b"\x00"+source_bytes).hexdigest()=="9655b44712d5bd9b54c1281d2097cb177bfc8c9f"
orig_guide=hc._rest_guides;orig_repair=hc._repair_guide_paths
source=inspect.getsource(orig_guide)
expr="desired=np.where(prevent[:,None],_unit(projected+n*.10,transported),desired)"
assert source.count(expr)==1

# Analytic controls for the exact scheme including negative edge, zero sign,
# and far negative bit identity. Legacy uses identical broadcasting.
iv=np.array([-.2,-2.*BAND,-BAND,np.nextafter(-BAND,0.),-.5*BAND,-2.8587698874815715e-9,-1e-12,0.,1e-12,4.604290892995522e-9],np.float64)
nn=np.repeat([[0.,0.,1.]],len(iv),axis=0);dd=np.column_stack((np.sqrt(1.-iv**2),np.zeros(len(iv)),iv))
pp=dd-nn*iv[:,None];tt=np.repeat([[1.,0.,0.]],len(iv),axis=0);pr0=iv<0.
legacy=np.where(pr0[:,None],_unit(pp+nn*.10,tt),dd)
candidate=rounding_prevent_direction(dd,pp,nn,iv,pr0,tt)
outside=~(pr0&(iv>-BAND))
assert np.array_equal(candidate[outside].view(np.uint64),legacy[outside].view(np.uint64))
assert np.linalg.norm(candidate[2]-candidate[3])<1e-14
assert np.linalg.norm(candidate[6]-candidate[7])<1e-10
assert abs(BAND-4.172329e-7)<1e-10
print("ROUNDING_SYNTH",json.dumps(dict(BAND=BAND,u32=U32,gamma5=GAMMA5,max_norm=MAX_NORM,outside_bits=True,
 negative_edge_jump=float(np.linalg.norm(candidate[2]-candidate[3])),
 zero_near_jump=float(np.linalg.norm(candidate[6]-candidate[7])),
 actual_old_sign_case_new_normal_component=float(candidate[5,2]),actual_old_sign_case_legacy_normal_component=float(legacy[5,2]))),flush=True)
trace_rows=[]
def observe(j,inward,prevent,desired,normal):
 inside=prevent&(inward>-BAND)
 near=np.abs(inward)<BAND
 trace_rows.append(dict(step=int(j),prevent=int(prevent.sum()),in_band=int(inside.sum()),near_signed=int(near.sum()),
  min_negative_magnitude=float(np.min(-inward[inside])) if np.any(inside) else None,
  max_negative_magnitude=float(np.max(-inward[inside])) if np.any(inside) else None,
  max_desired_norm=float(np.max(np.linalg.norm(desired[inside],axis=1))) if np.any(inside) else None,
  max_normal_norm=float(np.max(np.linalg.norm(normal[inside],axis=1))) if np.any(inside) else None))
def tracked(desired,projected,normal,inward,prevent,transported):
 old=np.where(prevent[:,None],_unit(projected+normal*.10,transported),desired)
 result=rounding_prevent_direction(desired,projected,normal,inward,prevent,transported)
 inside=prevent&(inward>-BAND)
 assert np.array_equal(result[~inside].view(np.uint64),old[~inside].view(np.uint64))
 return result
observe_line="projected=desired-n*inward[:,None]"
assert source.count(observe_line)==1
observed=source.replace(observe_line,observe_line+"\n        _observe(j,inward,prevent,desired,n)")
def compile_guide(code):
 ns=dict(hc.__dict__);ns["_continuous"]=tracked;ns["_observe"]=observe
 exec(compile(code,"<fixed rounding tangent response>","exec"),ns)
 return ns["_rest_guides"]
old_guide=compile_guide(observed)
new_guide=compile_guide(observed.replace(expr,"desired=_continuous(desired,projected,n,inward,prevent,transported)"))

def quant(x):
 x=np.asarray(x,float);assert np.isfinite(x).all()
 return [float(q) for q in np.quantile(x,[0.,.5,.90,.95,.99,1.])]
def norm(x):return np.linalg.norm(x,axis=-1)
def angle(a,b):return np.degrees(np.arctan2(norm(np.cross(a,b)),np.sum(a*b,axis=-1)))
def guide_measure(kind,e):
 trace_rows.clear();begin=time.perf_counter();field=hc.HeadSurface(a,e["body"],full.cap)
 raw,nom=(old_guide if kind=="old" else new_guide)(a,full,e["rest"],e["body"],e["hair_style"],.035,e["wind_force"],field)
 guides,repairs=orig_repair(field,raw,nom,full)
 hit=field.query(guides[:,1:].reshape(-1,3));wall=time.perf_counter()-begin
 assert bits(guides[:,0],e["body"][full.cap]) and np.isfinite(guides).all()
 d=np.diff(guides.astype(float),axis=1);arc=norm(d).sum(1);assert np.all(norm(d)>1e-8)
 nn,u,v=_surface_frame(e["body"][full.cap].astype(float),full.faces,full.neighbour)
 bases=np.stack((u,v,nn),axis=1)
 local=np.einsum("nij,npj->npi",bases,guides.astype(float)-guides[:,:1].astype(float))
 dl=np.diff(local,axis=1);direction=dl/norm(dl)[...,None]
 signed=np.where(hit.near,hit.signed,np.inf).reshape(n,-1);near=hit.near.reshape(n,-1)
 return dict(raw=raw,nom=nom,guides=guides,local=local,direction=direction,arc=arc,arc_ratio=arc/nom,
  near=near,signed=signed,repair_count=repairs,wall_s=wall,turn=angle(direction[:,:-1],direction[:,1:]),trace=list(trace_rows))
def guide_summary(x):
 near=x["near"];sg=x["signed"];ar=x["arc_ratio"]
 return dict(near=int(near.sum()),negative=int((sg<0.).sum()),inside=int((sg< -hc.CONTACT_TOLERANCE).sum()),
  min_signed_um=float(sg.min()*1e6),arc_ratio=quant(ar),out_of_arc_gate=int(((ar<.90)|(ar>1.18)).sum()),
  repaired=int(x["repair_count"]),turn_degrees=quant(x["turn"].max(1)),wall_s=x["wall_s"],rounding_trace=x["trace"])
frames=[];guide_rows=[];changed=np.zeros(n,bool)
print("GUIDE_LOCK",json.dumps(dict(N=n,frames=[0,1,2,3],source_ids_sha=hashlib.sha256(full.cap.astype("<i8").tobytes()).hexdigest(),
 pool=len(full.strand_ids),pool_ids_sha=hashlib.sha256(full.strand_ids.astype("<i4").tobytes()).hexdigest(),source_contact_tol_m=hc.CONTACT_TOLERANCE)),flush=True)
for frame in range(4):
 e=character.evaluate_character(s,frame/24.);assert digest(e["body"])==expected_body[frame]
 order=("old","new") if frame%2==0 else ("new","old")
 pair={k:guide_measure(k,e) for k in order};o=pair["old"];p=pair["new"]
 assert bits(o["guides"][:,0],p["guides"][:,0]) and np.array_equal(o["nom"],p["nom"])
 changed0=np.any(o["guides"].view(np.uint32)!=p["guides"].view(np.uint32),axis=(1,2));changed|=changed0
 ratio=p["arc"]/o["arc"];addturn=(p["turn"]-o["turn"]).max(1)
 same_near=o["near"]&p["near"];dsg=np.zeros_like(o["signed"]);dsg[same_near]=p["signed"][same_near]-o["signed"][same_near]
 bad=(p["signed"]< -hc.CONTACT_TOLERANCE)&~(o["signed"]< -hc.CONTACT_TOLERANCE);neg=(p["signed"]<0.)&~(o["signed"]<0.)
 row=dict(frame=frame,old=guide_summary(o),new=guide_summary(p),changed_guides=int(changed0.sum()),
  arc_ratio_new_old=quant(ratio),out_of_research_arc_ratio=int(((ratio<.98)|(ratio>1.02)).sum()),
  max_added_turn_degrees=float(addturn.max()),added_turn_over_12deg=int((addturn>12.).sum()),
  new_negative_slots=int(neg.sum()),new_inside_slots=int(bad.sum()),
  old_negative_slots_cleared=int(((o["signed"]<0.)&~(p["signed"]<0.)).sum()),
  near_lost=int((o["near"]&~p["near"]).sum()),near_gained=int((~o["near"]&p["near"]).sum()),
  both_near_gap_lower_slots=int(((dsg<0.)&same_near).sum()),max_both_near_gap_loss_um=float(-dsg.min()*1e6),
  new_guide_gate_pass=bool(not np.any(p["signed"]< -hc.CONTACT_TOLERANCE) and np.all((p["arc_ratio"]>=.90)&(p["arc_ratio"]<=1.18))),
  old_guide_gate_pass=bool(not np.any(o["signed"]< -hc.CONTACT_TOLERANCE) and np.all((o["arc_ratio"]>=.90)&(o["arc_ratio"]<=1.18))))
 if frame:
  for k,x in pair.items():
   earlier=frames[-1]["pair"][k]
   row[k+"_step_mm"]=quant(norm(x["local"]-earlier["local"]).max(1)*1e3)
   row[k+"_angular_speed_deg_s"]=quant(angle(x["direction"],earlier["direction"]).max(1)*24.)
 guide_rows.append(row);frames.append(dict(e=e,pair=pair))
 print("GUIDE_FRAME",json.dumps(row),flush=True)
# Whole-guide frame derivatives in attached local coordinates, not simulated forces.
metrics={}
for k in ("old","new"):
 local=np.stack([f["pair"][k]["local"] for f in frames])
 direction=np.stack([f["pair"][k]["direction"] for f in frames])
 velocity=np.diff(local,axis=0)*24.
 step=norm(np.diff(local,axis=0))*1e3
 angular=angle(direction[1:],direction[:-1])*24.
 accel=norm(np.diff(velocity,axis=0))*24.*1e3
 d1=velocity[:-1];d2=velocity[1:];both=(norm(d1)>1e-12)&(norm(d2)>1e-12)
 cos=np.divide((d1*d2).sum(-1),norm(d1)*norm(d2),out=np.ones(both.shape),where=both)
 flip=(cos<-.90)&both
 metrics[k]=dict(step_mm=step.max((0,2)),angular_deg_s=angular.max((0,2)),second_diff_mm_s2=accel.max((0,2)),
  reverse_max_step_mm=np.where(flip,np.minimum(norm(d1),norm(d2))*1e3/24.,0.).max((0,2)))
def ranked(x,largest=True,K=2):return np.lexsort((full.cap,-x if largest else x))[:K]
all_temporal={}
for name,x in metrics["old"].items():
 y=metrics["new"][name];d=y-x
 all_temporal[name]=dict(old_quant=quant(x),new_quant=quant(y),delta_quant=quant(d),number_larger=int((d>0).sum()),
  number_smaller=int((d<0).sum()),number_equal=int((d==0).sum()),
  max_old_id=int(full.cap[ranked(x,K=1)[0]]),max_new_id=int(full.cap[ranked(y,K=1)[0]]),
  worst_increased_id=int(full.cap[ranked(d,K=1)[0]]),worst_increase=float(d.max()))
print("ALL_GUIDE_TEMPORAL",json.dumps(dict(quantile_order=[0,.5,.90,.95,.99,1.],metrics=all_temporal,changed_any_frame=int(changed.sum()))),flush=True)
# Predefined stratification: two worst old/new/delta guides per measure,
# strongest barycentric incident child (ties lowest ID), two each smallest
# old/new gap and largest gap loss. Eight bit-changed guides by fixed hash;
# twelve independently hashed pool children; original known two.
strata={};tri=full.faces[full.root_faces]
def associated(g):
 loc=np.argwhere(tri==g)
 if not len(loc):raise ValueError("No actual child incident to targeted guide; HOLD")
 w=full.barycentric[loc[:,0],loc[:,1]]
 return int(loc[np.lexsort((full.strand_ids[loc[:,0]],-w))[0],0])
def add_guides(label,gi):
 for g in gi:
  strata.setdefault(label,[]).append((associated(int(g)),int(full.cap[g])))
for name,x in metrics["old"].items():
 y=metrics["new"][name];d=y-x
 add_guides("worst_old_"+name,ranked(x));add_guides("worst_new_"+name,ranked(y))
 add_guides("worst_increase_"+name,[i for i in ranked(d) if d[i]>0.])
old_min=np.min(np.stack([z["pair"]["old"]["signed"].min(1) for z in frames]),axis=0)
new_min=np.min(np.stack([z["pair"]["new"]["signed"].min(1) for z in frames]),axis=0)
loss=np.zeros(n,float)
for z in frames:
 o,p=z["pair"]["old"],z["pair"]["new"];m=o["near"]&p["near"]
 gap=np.zeros_like(o["signed"]);gap[m]=o["signed"][m]-p["signed"][m];loss=np.maximum(loss,gap.max(1))
add_guides("worst_old_guide_gap",ranked(old_min,False));add_guides("worst_new_guide_gap",ranked(new_min,False));add_guides("worst_guide_gap_loss",ranked(loss))
ci=np.flatnonzero(changed);ci=ci[np.lexsort((full.cap[ci],_random(full.cap[ci],0xC417A109)))[:8]]
add_guides("changed_guide_hashed",ci)
fixed=np.lexsort((full.strand_ids,_random(full.strand_ids,0xB5952F4D)))[:12]
strata["independent_random"]=[(int(r),None) for r in fixed]
strata["original_two"]=[(int(np.flatnonzero(full.strand_ids==k)[0]),None) for k in (7538,39213)]
# Prior whole-guide experiment had actual-depth regressions at 96692/39763;
# 78161 had a definite→uncertain transition. Do not omit those previous witnesses.
strata["prior_broad_witnesses"]=[(int(np.flatnonzero(full.strand_ids==k)[0]),None) for k in (96692,39763,78161)]
rows=np.unique([r for vs in strata.values() for r,g in vs]);ids=full.strand_ids[rows]
membership={k:[int(full.strand_ids[r]) for r,g in v] for k,v in strata.items()}
print("LOCKED_CHILD_SAMPLE",json.dumps(dict(n=len(rows),strata={k:[dict(id=int(full.strand_ids[r]),guide=g) for r,g in v] for k,v in strata.items()},
 ids=ids.tolist(),sha=hashlib.sha256(ids.astype("<i4").tobytes()).hexdigest())),flush=True)
b=replace(full,strand_ids=ids,root_faces=full.root_faces[rows],barycentric=full.barycentric[rows],radius=full.radius[rows])
def resource():
 return dict(objects=len(bpy.data.objects),curves=len(bpy.data.hair_curves),materials=len(bpy.data.materials),groups=len(bpy.data.node_groups))
initial=resource();objects={};previous_ids={};previous={};child_rows=[]
def run_child(kind,e,cache):
 # Verbatim already-audited full guide paths, unchanged child builder.
 def raw(*args,**kwargs):return cache["raw"].copy(),cache["nom"].copy()
 def repaired(field,paths,lengths,binding):
  assert bits(paths,cache["raw"]) and np.array_equal(lengths,cache["nom"])
  assert np.array_equal(binding.cap,full.cap) and np.array_equal(binding.faces,full.faces)
  return cache["guides"].copy(),cache["repair_count"]
 hc._rest_guides=raw;hc._repair_guide_paths=repaired
 try:
  start=time.perf_counter()
  result=hc.build_scalp_rest_comb(a,e["rest"],e["body"],style=e["hair_style"],length_m=.035,binding=b,wind=e["wind_force"])
  elapsed=time.perf_counter()-start
 finally:hc._rest_guides=orig_guide;hc._repair_guide_paths=orig_repair
 assert bits(result.guide_paths,cache["guides"])
 gate=dict(guide_inside=result.guide_inside_count,child_radius_failures=result.child_radius_gap_failures,
  guide_arc=[result.guide_arc_min_ratio,result.guide_arc_max_ratio],guide_repairs=result.guide_repaired_points,
  child_projected=result.child_projected_points,child_inside=result.child_inside_count,child_min_gap_m=result.child_min_signed_m,wall_s=elapsed)
 gate["pass"]=bool(not gate["guide_inside"] and not gate["child_radius_failures"] and gate["guide_arc"][0]>=.90 and gate["guide_arc"][1]<=1.18)
 # Diagnostic native readback even if unchanged existing renderer gate rejects; never production adoption.
 if kind not in objects:
  obj,group=make_native_refresh_object("Guide sample "+kind,result.bundle,e["colors"]["hair"]);objects[kind]=(obj,group)
 else:
  obj,group=objects[kind];update_native_refresh_object(obj,group,result.bundle,e["colors"]["hair"])
 identity=(int(obj.as_pointer()),int(obj.data.as_pointer()),int(obj.data.materials[0].as_pointer()),int(obj.modifiers[0].as_pointer()),int(group.as_pointer()))
 if kind in previous_ids:assert identity==previous_ids[kind]
 else:previous_ids[kind]=identity
 p,r=pr.read_evaluated(obj,len(ids));assert bits(p[:,::12],result.bundle.positions) and bits(r[:,::12],result.bundle.radii)
 src=b.cap[b.faces[b.root_faces]];tri0=e["body"][src].astype(float);can=np.einsum("ni,nij->nj",b.barycentric.astype(float),tri0)
 root=p[:,0].astype(float);err=norm(root-can);assert err.max()<=5e-7
 a0=tri0[:,1]-tri0[:,0];normal=np.cross(a0,tri0[:,2]-tri0[:,0]);a0/=norm(a0)[:,None];normal/=norm(normal)[:,None];tan=np.cross(normal,a0)
 basis=np.stack((a0,tan,normal),axis=1);local=np.einsum("nij,npj->npi",basis,p.astype(float)-root[:,None,:])
 d=np.diff(p.astype(float),axis=1);ds=norm(d);assert np.all(ds>1e-8)
 direction=d/ds[...,None];turn=angle(direction[:,:-1],direction[:,1:])
 locald=np.diff(local,axis=1);localdir=locald/norm(locald)[...,None]
 return dict(p=p,r=r,src=src,can=can,local=local,direction=localdir,arc=ds.sum(1),angle=turn,gate=gate,root_error_um=float(err.max()*1e6))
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
 for f,entry in enumerate(frames):
  e=entry["e"];o=run_child("old",e,entry["pair"]["old"]);p=run_child("new",e,entry["pair"]["new"])
  assert bits(o["p"][:,0],p["p"][:,0]) and bits(o["r"],p["r"]) and np.array_equal(o["src"],p["src"])
  ar=p["arc"]/o["arc"];added=np.maximum(0.,p["angle"]-o["angle"]).max(1)
  shape=(ar>=.98)&(ar<=1.02)&(added<=12.)
  row=dict(frame=f,old_gate=o["gate"],new_gate=p["gate"],root_same_bits=True,radii_same_bits=True,
   old_root_error_um=o["root_error_um"],new_root_error_um=p["root_error_um"],
   shape_bad_ids=ids[~shape].tolist(),arc_ratio=quant(ar),max_added_turn_deg=float(added.max()),
   geometry=[dict(id=int(i),arc_ratio=float(ar[j]),added_turn_deg=float(added[j])) for j,i in enumerate(ids)])
  if f:
   for k,x in (("old",o),("new",p)):
    d=x["local"]-previous[k]["local"]
    row[k+"_step_mm"]=(norm(d).max(1)*1e3).tolist()
    row[k+"_angular_deg_s"]=(angle(x["direction"],previous[k]["direction"]).max(1)*24.).tolist()
   id0=int(np.flatnonzero(ids==7538)[0]);id1=int(np.flatnonzero(ids==39213)[0])
   if f==1:assert abs(row["old_step_mm"][id0]-.7189998895156912)<1e-8
   if f==2:assert abs(row["old_step_mm"][id0]-.7190101275867934)<1e-8
   if f==3:assert abs(row["old_step_mm"][id1]-.5351641908364896)<1e-8
  previous={"old":o,"new":p};physical=contact(e,o,p);row["physical"]=physical;child_rows.append(row)
  print("CHILD_FRAME",json.dumps(row),flush=True)
finally:
 hc._rest_guides=orig_guide;hc._repair_guide_paths=orig_repair
 for obj,group in objects.values():drop_native_refresh_object(obj,group)
 assert resource()==initial
if len(child_rows)==4:
 def aggregate(ids0):
  idx=np.flatnonzero(np.isin(ids,ids0));selected=set(int(ids[i]) for i in idx)
  phys=[p for row in child_rows for p in row["physical"] if p["id"] in selected]
  result=dict(children=len(idx),strand_frames=len(phys),worse=int(sum(bool(x["worse"]) for x in phys)),shape_bad=int(sum(sum(k in selected for k in row["shape_bad_ids"]) for row in child_rows)))
  for k in ("old","new"):
   result[k]=dict(HOLD=int(sum(x[k]["HOLD"] for x in phys)),
    radius_definite=int(sum(x[k]["skin"]["radius_spans"][2] for x in phys)),
    radius_uncertain=int(sum(x[k]["skin"]["radius_spans"][1] for x in phys)),
    centerline_hits=int(sum(x[k]["skin"]["centerline_intersection_spans"] for x in phys)),
    root_HOLD=int(sum(x[k]["skin"]["root_source_status"]!="outward" for x in phys)),
    eye_oral_nonsafe=int(sum(sum(v["radius_spans"][1:][0]+v["radius_spans"][1:][1] for v in x[k]["extra"].values()) for x in phys)),
    max_step_mm=float(np.max([np.asarray(row[k+"_step_mm"])[idx] for row in child_rows[1:]])),
    max_angular_deg_s=float(np.max([np.asarray(row[k+"_angular_deg_s"])[idx] for row in child_rows[1:]])))
  return result
 sets={"all_unique":ids.tolist(),"worst_all":sorted(set(i for k,v in membership.items() if k.startswith("worst_") for i in v)),
  "changed_guide_hashed":membership["changed_guide_hashed"],"independent_random":membership["independent_random"],"original_two":membership["original_two"],"prior_broad_witnesses":membership["prior_broad_witnesses"]}
 result={k:aggregate(v) for k,v in sets.items()}
 result.update({k:aggregate(v) for k,v in membership.items() if k.startswith("worst_") and v})
 guide_gate=all(x["old_guide_gate_pass"] and x["new_guide_gate_pass"] for x in guide_rows)
 guide_shape=all(not x["out_of_research_arc_ratio"] and not x["added_turn_over_12deg"] for x in guide_rows)
 child_gate=all(row["old_gate"]["pass"] and row["new_gate"]["pass"] for row in child_rows)
 verdict="HOLD" if (not guide_gate or not guide_shape or not child_gate or result["all_unique"]["worse"] or result["all_unique"]["new"]["HOLD"] or result["all_unique"]["shape_bad"]) else "LIMITED_AUDIT_CLEAR_NOT_PRODUCTION"
 print("ALL_GUIDE_CHILD_SUMMARY",json.dumps(dict(verdict=verdict,all_guide_gate_both=guide_gate,all_guide_research_shape=guide_shape,
  all_sample_old_gate_both=child_gate,strata=result,physical_sample_only=True,full_pool_not_tested=True,resources_restored=True,
  candidate_only_rounding_band=True,legacy_outside_band_bits_all_actual_calls=True,guide_wall_s_old=sum(r["old"]["wall_s"] for r in guide_rows),guide_wall_s_new=sum(r["new"]["wall_s"] for r in guide_rows))),flush=True)
