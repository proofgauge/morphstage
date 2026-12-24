"""One source-informed longitudinal brow density candidate, not production.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_brow_density_research.py -- FORMAL_PACK OFFICIAL_LOCAL_WEIGHTS
"""
from pathlib import Path
import hashlib,json,sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"));sys.path.insert(0,str(ROOT/"tests"))
from lib.gnm_io import load_gnm_asset
from lib import character,facial_groom as fg,facial_runtime as fr
from lib.scene import load_scene,validate_scene_dict
from lib.hair_strands import srgb_to_linear,hex_to_rgb
from lib.brow_density_research import prepare_brow_density_binding,redistrib_full,density_fields
import native_dense_curve_io as pr
import native_continuous_clearance as continuous
args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=2:raise ValueError("Pass authorized local formal pack and official local weights")
pack,weights=map(Path,args)
assert hashlib.sha256((pack/"body.bin").read_bytes()).hexdigest()=="562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf"
a=load_gnm_asset(pack);groups=a["facial_groom_groups"];official=fg.read_verified_facial_groups(weights,a)
assert len(groups)==21 and set(groups)==set(official)==set(fg.GROUPS) and all(np.array_equal(groups[k],official[k]) for k in groups)
character._ASSET=a
KEYS={r:"facial_"+r for r in ("brows","jaw","mustache")};KEY=KEYS["brows"]
def scene(length,color,*,density=1.,present=True):
 s=load_scene(ROOT/"presets"/"athletic_walk.json");s["animation"]["clip"]="idle"
 s["render"].update(engine="cycles",format="png_seq",device="CPU")
 s["character"].update(hair_present=False,facial_groom_detail="native_strands",beard="full")
 s["character"][KEY]=dict(length_m=length,color=color,density=density,present=present)
 for r,length0 in (("jaw",.016),("mustache",.012)):
  s["character"][KEYS[r]]=dict(length_m=length0,color="#332211",density=1.,present=False)
 return validate_scene_dict(s)
e0=character.evaluate_character(scene(.006,"#442200"),0.)
e1=character.evaluate_character(scene(.008,"#694B36"),0.)
def bits(a,b):return np.array_equal(np.ascontiguousarray(a,np.float32).view(np.uint32),np.ascontiguousarray(b,np.float32).view(np.uint32))
assert e0["asset"] is a is e1["asset"] and bits(e0["body"],e1["body"]) and bits(e0["rest"],e1["rest"])
assert len(e0["hair"])==len(e1["hair"])==len(e0["beard"])==len(e1["beard"])==0
# A neutral source-only decision before candidate posed contact evaluation.
b0=fg.prepare_facial_binding(a,groups,"brows");b1,field=redistrib_full(a,b0)
n=len(b0.strand_ids);assert n==761
assert np.array_equal(b0.cap,b1.cap) and np.array_equal(b0.faces,b1.faces) and np.array_equal(b0.neighbour,b1.neighbour)
assert np.array_equal(b0.strand_ids,b1.strand_ids) and bits(b0.barycentric,b1.barycentric) and bits(b0.radius,b1.radius) and np.array_equal(b0.flow,b1.flow)
moved=np.flatnonzero(field["moved"]);stable=np.flatnonzero(~field["moved"]);assert len(moved)>0
sample_digest=hashlib.sha256(np.ascontiguousarray(b0.strand_ids[moved],dtype="<i4").tobytes()).hexdigest()
side=field["side"];q=field["u"][b0.faces].mean(1);zones=np.digitize(q,(.15,.75))
def report_density():
 result={}
 before=field["old_counts"];after=field["target_counts"];want=field["expected"]
 for s in (-1,1):
  rows=[]
  for i,name in enumerate(("head","body","tail")):
   f=(side==s)&(zones==i);area_cm2=field["area"][f].sum()*1e4
   if area_cm2<=0:raise ValueError("Missing actual neutral brow zone")
   rows.append(dict(zone=name,area_cm2=float(area_cm2),before=int(before[f].sum()),after=int(after[f].sum()),target=float(want[f].sum()),
        density_before=float(before[f].sum()/area_cm2),density_after=float(after[f].sum()/area_cm2),density_target=float(want[f].sum()/area_cm2)))
  result[str(s)]=rows
 result["quota_abs_error_before"]=float(np.abs(before-want).sum());result["quota_abs_error_after"]=float(np.abs(after-want).sum())
 result["max_abs_face_error_after"]=float(np.max(np.abs(after-want)))
 return result
density_evidence=report_density()
print("LOCKED_BROW_DENSITY",json.dumps(dict(full_count=n,moved=len(moved),stable=len(stable),moved_ids=b0.strand_ids[moved].astype(int).tolist(),
 sample_digest=sample_digest,source_faces=len(b0.faces),density=density_evidence)),flush=True)
# Verify lower-density nesting and unrelated regions without building them.
half=prepare_brow_density_binding(a,groups,"brows",density=.5)
assert half is not None and np.array_equal(half.strand_ids,b1.strand_ids[:len(half.strand_ids)]) and np.array_equal(half.root_faces,b1.root_faces[:len(half.strand_ids)])
assert bits(half.barycentric,b1.barycentric[:len(half.strand_ids)]) and bits(half.radius,b1.radius[:len(half.strand_ids)])
assert prepare_brow_density_binding(a,groups,"brows",density=0.) is None
assert prepare_brow_density_binding(a,groups,"brows",present=False) is None
for reg in ("jaw","mustache"):
 old=fg.prepare_facial_binding(a,groups,reg,density=.5);new=prepare_brow_density_binding(a,groups,reg,density=.5)
 assert np.array_equal(old.cap,new.cap) and np.array_equal(old.faces,new.faces) and np.array_equal(old.root_faces,new.root_faces)
 assert np.array_equal(old.strand_ids,new.strand_ids) and np.array_equal(old.flow,new.flow) and bits(old.barycentric,new.barycentric) and bits(old.radius,new.radius)
root=bpy.data.objects.new("Brow audit actor root",None);bpy.context.collection.objects.link(root)
def resources():
 return dict(objects=len(bpy.data.objects),curves=len(bpy.data.hair_curves),materials=len(bpy.data.materials),groups=len(bpy.data.node_groups))
initial=resources()
def read(runtime,objects,e,nominal,color):
 obj=objects[KEY];state=runtime.states[KEY];b=state["binding"]
 p,r=pr.read_evaluated(obj,len(b.strand_ids))
 assert p.shape==(n,85,3) and r.shape==(n,85)
 bundle=fg.build_facial_strands(a,e["rest"],e["body"],b,length_m=nominal)
 assert bits(p[:,::12],bundle.positions) and bits(r[:,::12],bundle.radii)
 src=b.cap[b.faces[b.root_faces]];tri=e["body"][src].astype(float)
 canonical=np.einsum("ni,nij->nj",b.barycentric.astype(float),tri)
 err=np.linalg.norm(p[:,0].astype(float)-canonical,axis=1)
 assert err.max()<=5e-7
 shader=next(node for node in obj.data.materials[0].node_tree.nodes if node.type=="BSDF_HAIR_PRINCIPLED")
 vals=np.asarray(shader.inputs["Color"].default_value,float)
 assert np.max(np.abs(vals-np.asarray((*srgb_to_linear(hex_to_rgb(color)),1.),float)))<=1.e-6
 arc=np.linalg.norm(np.diff(p.astype(float),axis=1),axis=2).sum(1)
 ident=(int(obj.as_pointer()),int(obj.data.as_pointer()),int(obj.data.materials[0].as_pointer()),int(obj.modifiers[0].as_pointer()),
        int(state["position_refresh"].as_pointer()),id(b))
 return dict(p=p,r=r,src=src,canonical=canonical,root_max_um=float(err.max()*1e6),color=vals.tolist(),arc=arc,identity=ident,contact=dict(runtime.diagnostics[KEY]["contact"]))
oldrt=fr.FacialRuntime();oldo={};oldrt.sync(e1,keys=KEYS,objects=oldo,root=root)
old=read(oldrt,oldo,e1,.008,"#694B36")
assert np.array_equal(oldrt.states[KEY]["binding"].root_faces,b0.root_faces)
# The research wrapper is explicitly confined to this diagnostic runtime.
# It does not change the ordinary GnmScene/FacialRuntime source or default.
original_prepare=fr.prepare_facial_binding
fr.prepare_facial_binding=prepare_brow_density_binding
newrt=fr.FacialRuntime();newo={}
try:
 newrt.sync(e0,keys=KEYS,objects=newo,root=root);reference=read(newrt,newo,e0,.006,"#442200")
 newrt.sync(e1,keys=KEYS,objects=newo,root=root);new=read(newrt,newo,e1,.008,"#694B36")
 assert np.array_equal(newrt.states[KEY]["binding"].root_faces,b1.root_faces)
 assert new["identity"]==reference["identity"] and bits(new["p"][:,0],reference["p"][:,0]) and bits(new["r"],reference["r"])
 assert new["color"]!=reference["color"] and np.all(new["arc"]>reference["arc"])
 # Unchanged rows have precisely unchanged evaluated geometry at same medium.
 assert bits(old["p"][stable],new["p"][stable]) and bits(old["r"],new["r"]) and np.array_equal(old["src"][stable],new["src"][stable])
 displacement=np.linalg.norm(old["p"][:,0].astype(float)-new["p"][:,0].astype(float),axis=1)
 print("BROW_ACTUAL",json.dumps(dict(old_contact=old["contact"],new_contact=new["contact"],root_max_before_um=old["root_max_um"],root_max_after_um=new["root_max_um"],
    unchanged_native_rows=len(stable),all_radii_exact=True,root_moved_min_mm=float(displacement[moved].min()*1e3),
    root_moved_median_mm=float(np.median(displacement[moved])*1e3),root_moved_max_mm=float(displacement[moved].max()*1e3),
    live_same_identity=True,live_root_bits=True,reference_median_arc_mm=float(np.median(reference["arc"])*1e3),
    medium_median_arc_mm=float(np.median(new["arc"])*1e3),old_density_median_arc_mm=float(np.median(old["arc"])*1e3),
    half_prefix_count=len(half.strand_ids),old_color=reference["color"],new_color=new["color"])),flush=True)
 # Actual finite native tessellation contact for EVERY relocated ID before/after.
 # Verify the exact dense explicit POLY audit geometry, not the output
 # representation. Neither continuous Catmull between evaluations nor
 # rendered curves are replaced; use the established strict span contract.
 for tag,x in (("old",old),("new",new)):
  p0=x["p"][moved];r0=x["r"][moved]
  poly=pr.make_poly("Brow exact native tessellation audit "+tag,p0,r0)
  d=poly.data;ng=poly.modifiers[0].node_group
  try:
   fp,rr=pr.read_evaluated(poly,len(moved))
   assert bits(fp,p0) and bits(rr,r0)
  finally:
   bpy.data.objects.remove(poly,do_unlink=True)
   if d.users==0:bpy.data.hair_curves.remove(d)
   if ng.users==0:bpy.data.node_groups.remove(ng)
 # Same hardened geometry gate and exact root exemption. Unchanged native
 # rows are equal on same actual skin; the prior physical HOLD is not passed.
 body=e1["body"];fullfaces=np.asarray(a["indices"],np.int64).reshape(-1,3)
 skinmask=np.asarray(a["masks"]["skin"],bool);skinfaces=fullfaces[skinmask[fullfaces].all(1)]
 bound=np.concatenate((old["p"][moved],new["p"][moved]),axis=0).astype(float).reshape(-1,3)
 guard=.024+float(new["r"].max())+continuous.EPS+continuous.numeric_margin(bound)
 lo=bound.min(0)-guard;hi=bound.max(0)+guard
 tri=body[skinfaces];selected=skinfaces[np.all((tri.min(1)<=hi)&(tri.max(1)>=lo),axis=1)]
 allmask=np.ones(len(body),bool)
 def small_asset(f):
  return dict(indices=np.ascontiguousarray(f,dtype=np.int64).ravel(),masks={"head":allmask,"skin":allmask})
 class TriangleProxy:
  def __init__(self,f):
   self.faces=f;self.tree=BVHTree.FromPolygons(np.asarray(body).tolist(),f.tolist(),all_triangles=True,epsilon=0.)
  def gap(self,p):
   point=Vector(p);co,n,_ix,distance=self.tree.find_nearest(point,.024)
   if co is None:return None,float("inf"),.024
   return np.array(n,dtype=np.float64),float((point-co).dot(n)),float(distance)
 ts=continuous.ActualTriangles(small_asset(selected),body);proxy=TriangleProxy(selected)
 assert np.array_equal(ts.faces,proxy.faces)
 oral_mask=fg._group(groups,"mouth_sock","upper_lip","lower_lip")
 oral=fullfaces[oral_mask[fullfaces].all(1)];cornea=np.asarray(a["parts"]["cornea"],np.int64).reshape(-1,3)
 extra={name:continuous.ActualTriangles(small_asset(f),body) for name,f in (("oral",oral),("cornea",cornea))}
 def extra_check(T,p,r):
  names={"safe":0,"uncertain":1,"collision":2};counts=np.zeros(3,int);hits=0;nonclear=0
  for j in range(1,len(p)):
   tag,_,_=T.span(p[j-1],p[j],r[j-1],r[j]);counts[names[tag]]+=1
   if tag!="safe":
    z,_,_=T.span(p[j-1],p[j],0.,0.);nonclear+=int(z!="safe");hits+=int(bool(T.root_hits(p[j-1],p[j])))
  return dict(spans=counts.tolist(),centerline_hits=hits,centerline_nonclear=nonclear)
 def inspect(x,i):
  p=x["p"][i];r=x["r"][i];face=x["src"][i]
  normal=np.cross(body[face[1]].astype(float)-body[face[0]],body[face[2]].astype(float)-body[face[0]])
  normal/=np.linalg.norm(normal);assert np.linalg.norm(p[0].astype(float)-x["canonical"][i])<=5e-7
  sk=continuous.inspect_continuous(ts,proxy,p,r,face,normal)
  return dict(skin=sk,extra={name:extra_check(T,p,r) for name,T in extra.items()})
 def losses(before,after):
  b=before["skin"];n=after["skin"]
  out=[]
  for k in ("radius_spans","prox_events","mid_events"):
   if any(n[k][i]>b[k][i] for i in (1,2)):out.append(k)
  for k in ("centerline_intersection_spans","centerline_uncertain","negative_dense_signed"):
   if n[k]>b[k]:out.append(k)
  if n["root_source_status"]!="outward" and n["root_source_status"]!=b["root_source_status"]:out.append("root_source_status")
  if len(n["root_other_hits"])>len(b["root_other_hits"]):out.append("root_other_hits")
  if len(n["root_storage_crossings_um"])>len(b["root_storage_crossings_um"]) or max(n["root_storage_crossings_um"],default=0)>max(b["root_storage_crossings_um"],default=0):out.append("root_storage_crossings_um")
  def worst(z):
   return 0. if z["worst"] is None else min(0.,float(z["worst"][1])) if z["worst"][1] is not None else float("-inf")
  if worst(n)<worst(b):out.append("worst_radius_clearance")
  if n["source_departure_dot"]<=0.<b["source_departure_dot"]:out.append("source_departure")
  for name in extra:
   o=before["extra"][name];x=after["extra"][name]
   if any(x["spans"][j]>o["spans"][j] for j in (1,2)) or x["centerline_hits"]>o["centerline_hits"] or x["centerline_nonclear"]>o["centerline_nonclear"]:out.append(name)
  return out
 measurements=[]
 for k,i in enumerate(moved):
  bef=inspect(old,i);aft=inspect(new,i);bad=losses(bef,aft)
  measurements.append(dict(id=int(b0.strand_ids[i]),source_face_old=int(b0.root_faces[i]),source_face_new=int(b1.root_faces[i]),old=bef,new=aft,worsened=bad))
  if (k+1)%20==0:print("BROW_FINITE_PROGRESS",k+1,len(moved),flush=True)
 def summ(key):
  rr=[x[key]["skin"] for x in measurements]
  return dict(n=len(rr),radius_clear=sum(not (x["radius_spans"][1] or x["radius_spans"][2]) for x in rr),
   definite_rows=sum(bool(x["radius_spans"][2]) for x in rr),radius_span_counts=np.asarray([x["radius_spans"] for x in rr]).sum(0).tolist(),
   strict_hold=sum(continuous.continuous_hold(x) for x in rr),
   root_HOLD=sum(bool(x["root_source_status"]!="outward" or x["root_storage_crossings_um"] or x["root_other_hits"]) for x in rr),
   centerline_intersection_rows=sum(bool(x["centerline_intersection_spans"] or x["root_other_hits"]) for x in rr),
   other={name:np.asarray([x[key]["extra"][name]["spans"] for x in measurements]).sum(0).tolist() for name in extra},
   worst_gap_um=min((x["worst"][1]*1.e6 for x in rr if x["worst"] is not None and x["worst"][1] is not None),default=None))
 print("BROW_FINITE",json.dumps(dict(old=summ("old"),new=summ("new"),worsened_rows=sum(bool(x["worsened"]) for x in measurements),
   worsening_reasons={name:sum(name in d["worsened"] for d in measurements) for name in sorted({r for x in measurements for r in x["worsened"]})},
   moved_IDS_all=True,skin_all=len(skinfaces),skin_candidate_faces=len(selected),cornea_faces=len(cornea),oral_faces=len(oral),old_gate_not_relaxed=True)),flush=True)
 print("BROW_SCALAR_WITNESSES",json.dumps([dict(id=x["id"],old_source=x["source_face_old"],new_source=x["source_face_new"],
   old_counts=x["old"]["skin"]["radius_spans"],new_counts=x["new"]["skin"]["radius_spans"],
   old_worst=x["old"]["skin"]["worst"],new_worst=x["new"]["skin"]["worst"],
   old_root_status=x["old"]["skin"]["root_source_status"],new_root_status=x["new"]["skin"]["root_source_status"],worsened=x["worsened"]) for x in measurements]),flush=True)
 # Presence and zero density separately, then deterministic medium restore.
 zero=character.evaluate_character(scene(.008,"#694B36",density=0.),0.);newrt.sync(zero,keys=KEYS,objects=newo,root=root);assert not newo and not newrt.states
 newrt.sync(e1,keys=KEYS,objects=newo,root=root);back=read(newrt,newo,e1,.008,"#694B36");assert bits(back["p"],new["p"]) and bits(back["r"],new["r"])
 off=character.evaluate_character(scene(.008,"#694B36",present=False),0.);newrt.sync(off,keys=KEYS,objects=newo,root=root);assert not newo and not newrt.states
 print("BROW_PHYSICAL_HOLD",json.dumps(dict(relocated_new_strict_HOLD=sum(continuous.continuous_hold(x["new"]["skin"]) for x in measurements),
    any_worsened=any(x["worsened"] for x in measurements),original_physical_HOLD_retained=True,zero_density_off=True,
    deterministic_full_native_restore=True,presence_off=True)),flush=True)
finally:
 fr.prepare_facial_binding=original_prepare
 for o,rt in ((oldo,oldrt),(newo,newrt)):
  for key in tuple(o):rt.drop(key,o)
 assert resources()==initial
 print("BROW_LIFECYCLE",json.dumps(dict(resources_restored=True,initial=initial,final=resources())),flush=True)
