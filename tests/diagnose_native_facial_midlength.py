
"""One additional facial native-control condition, fixed real actor and full binding.
Official local asset only; no downloads, no scalp creation, no production.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_facial_midlength.py -- FORMAL_PACK OFFICIAL_LOCAL_WEIGHTS
"""
from pathlib import Path
import hashlib,json,sys,copy
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"));sys.path.insert(0,str(ROOT/"tests"))
from lib.gnm_io import load_gnm_asset,groom_source_asset
from lib import character,facial_groom as fg
from lib.scene import load_scene,validate_scene_dict
from lib.facial_runtime import FacialRuntime
from lib.hair_strands import srgb_to_linear,hex_to_rgb
import native_dense_curve_io as pr
import native_continuous_clearance as continuous
ARGS=sys.argv[sys.argv.index("--")+1:]
if len(ARGS)!=2:raise ValueError("Pass two authorized local official paths")
pack,weights=map(Path,ARGS)
assert hashlib.sha256((pack/"body.bin").read_bytes()).hexdigest()=="562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf"
def bit_equal(a,b):
 return bool(np.array_equal(np.ascontiguousarray(a,dtype=np.float32).view(np.uint32),np.ascontiguousarray(b,dtype=np.float32).view(np.uint32)))
a=load_gnm_asset(pack);groups=a["facial_groom_groups"]
verified=fg.read_verified_facial_groups(weights,a)
assert len(groups)==21 and set(groups)==set(fg.GROUPS)==set(verified)
assert all(np.array_equal(groups[k],verified[k]) for k in fg.GROUPS)
character._ASSET=a
REGIONS=("brows","jaw","mustache")
KEYS={r:"facial_"+r for r in REGIONS}
REFERENCE={"brows":(.006,"#442200"),"jaw":(.016,"#332211"),"mustache":(.012,"#221100")}
MEDIUM={"brows":(.008,"#694B36"),"jaw":(.025,"#6A523F"),"mustache":(.015,"#9B8069")}
SAMPLE_N={"brows":36,"jaw":48,"mustache":36}
BORDER_N=8
def scene(settings,present=None):
 s=load_scene(ROOT/"presets"/"athletic_walk.json");s["animation"]["clip"]="idle"
 s["render"].update(engine="cycles",format="png_seq",device="CPU")
 s["character"].update(hair_present=False,facial_groom_detail="native_strands",beard="full")
 for reg in REGIONS:
  length,color=settings[reg];s["character"][KEYS[reg]]=dict(present=True if present is None else present[reg],density=1.,length_m=length,color=color)
 return validate_scene_dict(s)
e0=character.evaluate_character(scene(REFERENCE),0.)
assert groom_source_asset(e0) is a and len(e0['beard'])==0 and len(e0['beard_indices'])==0
runtime=FacialRuntime();objects={}
runtime.sync(e0,keys=KEYS,objects=objects,root=None)
assert set(objects)==set(KEYS.values()) and set(runtime.states)==set(KEYS.values())
def pointer_map():
 return {k:int(obj.as_pointer()) for k,obj in objects.items()}
def color_read(obj,s):
 shader=next(n for n in obj.data.materials[0].node_tree.nodes if n.type=="BSDF_HAIR_PRINCIPLED")
 color=np.asarray(shader.inputs["Color"].default_value,float)
 wanted=np.asarray((*srgb_to_linear(hex_to_rgb(s)),1.),float)
 assert np.max(np.abs(color-wanted))<=1.e-6
 return color.tolist()
def control_read(obj,n):
 flat=np.empty(n*8*3,np.float32);obj.data.attributes["position"].data.foreach_get("vector",flat)
 b=flat.reshape(n,8,3);p=np.stack((b[:,:,0],b[:,:,2],-b[:,:,1]),axis=-1)
 rr=np.empty(n*8,np.float32);obj.data.attributes["radius"].data.foreach_get("value",rr)
 return p,rr.reshape(n,8)
def snapshot(e,settings,*,strict=True):
 body=e["body"];out={}
 for reg in REGIONS:
  key=KEYS[reg];binding=runtime.states[key]["binding"];obj=objects[key];n=len(binding.strand_ids)
  p8,r8=control_read(obj,n);bundle=fg.build_facial_strands(a,e["rest"],body,binding,length_m=settings[reg][0])
  assert bit_equal(p8,bundle.positions) and bit_equal(r8,bundle.radii)
  p,r=pr.read_evaluated(obj,n)
  assert p.shape==(n,85,3) and r.shape==(n,85)
  knots_exact=bit_equal(p[:,::12],p8) and bit_equal(r[:,::12],r8)
  if strict:assert knots_exact
  source_tri=binding.cap[binding.faces[binding.root_faces]]
  tri=body[source_tri].astype(float)
  canonical=np.einsum("ni,nij->nj",binding.barycentric.astype(float),tri)
  error=np.linalg.norm(p[:,0].astype(float)-canonical,axis=1)
  assert error.max()<=5.e-7
  arc=np.linalg.norm(np.diff(p.astype(float),axis=1),axis=2).sum(1)
  control_arc=np.linalg.norm(np.diff(p8.astype(float),axis=1),axis=2).sum(1)
  out[reg]=dict(binding=binding,p=p,r=r,p8=p8,r8=r8,canonical=canonical,tri=source_tri,source_normals=None,arc=arc,
      color=color_read(obj,settings[reg][1]),max_root_error_um=float(error.max()*1e6),control_arc=control_arc,knots_exact=knots_exact,
      knot_position_max_error_mm=float(np.linalg.norm(p[:,::12].astype(float)-p8,axis=2).max()*1e3),
      knot_radius_max_error_um=float(np.abs(r[:,::12].astype(float)-r8).max()*1e6))
 return out
old= snapshot(e0,REFERENCE);ptr0=pointer_map();states0={k:runtime.states[k]["binding"] for k in objects}
# Sample chosen exclusively from immutable root ID/area ordering and cap
# boundary membership, before the new length or any strict contact tests.
sample={}
for reg in REGIONS:
 b=old[reg]["binding"];order=np.argsort(b.strand_ids,kind="stable")
 idx=order[np.linspace(0,len(order)-1,SAMPLE_N[reg],dtype=np.int64)]
 edge=np.sort(np.concatenate((b.faces[:,[0,1]],b.faces[:,[1,2]],b.faces[:,[2,0]]),axis=0),axis=1)
 uniq,num=np.unique(edge,axis=0,return_counts=True)
 boundary={tuple(x) for x in uniq[num==1].tolist()}
 border=np.array([any(tuple(sorted((int(f[i]),int(f[j])))) in boundary for i,j in ((0,1),(1,2),(2,0))) for f in b.faces],bool)
 bord_order=order[border[b.root_faces[order]]]
 if not len(bord_order):raise ValueError("No facial source-boundary sample")
 bord=bord_order[np.linspace(0,len(bord_order)-1,min(BORDER_N,len(bord_order)),dtype=np.int64)]
 rows=np.unique(np.r_[idx,bord]);sample[reg]=rows
 info=dict(region=reg,full_count=len(order),area_cm2=b.area_cm2,cap_faces=len(b.faces),area_rank_n=len(idx),boundary_rank_n=len(bord),
     boundary_total=len(bord_order),sample_n=len(rows),ids=b.strand_ids[rows].astype(int).tolist(),
     source_face_ids=b.root_faces[rows].astype(int).tolist(),boundary_sample=border[b.root_faces[rows]].astype(int).tolist(),
     digest=hashlib.sha256(np.ascontiguousarray(b.strand_ids[rows],dtype="<i4").tobytes()).hexdigest())
 print("SAMPLE",json.dumps(info),flush=True)
# One additional nominal-length condition: same pose, actor, density and
# original formal source. Existing oral/cornea preflight fails closed.
e1=character.evaluate_character(scene(MEDIUM),0.)
assert groom_source_asset(e1) is a and bit_equal(e0["body"],e1["body"]) and bit_equal(e0["rest"],e1["rest"]) and len(e1['beard'])==0 and len(e1['beard_indices'])==0
try:runtime.sync(e1,keys=KEYS,objects=objects,root=None)
except ValueError as err:
 print("MEDIUM_OLD_GATE_HOLD",json.dumps(dict(error=str(err),all_removed=not objects and not runtime.states)),flush=True)
 raise
live=snapshot(e1,MEDIUM,strict=False);assert pointer_map()==ptr0
assert all(runtime.states[KEYS[reg]]["binding"] is states0[KEYS[reg]] for reg in REGIONS)
def live_report(s):
 return {reg:dict(actual_evaluated_knots_match_new_controls=s[reg]["knots_exact"],
   knot_position_max_error_mm=s[reg]["knot_position_max_error_mm"],knot_radius_max_error_um=s[reg]["knot_radius_max_error_um"],
   actual_native85_equals_old=bit_equal(s[reg]["p"],old[reg]["p"]),
   actual_native_radius_equals_old=bit_equal(s[reg]["r"],old[reg]["r"]),
   new_control8_equals_old=bit_equal(s[reg]["p8"],old[reg]["p8"]),
   actual_arc_ratio_median=float(np.median(s[reg]["arc"]/old[reg]["arc"])),
   authored_control_arc_ratio_median=float(np.median(s[reg]["control_arc"]/old[reg]["control_arc"])),
   root_radius_color_checked=True) for reg in REGIONS}
print("LIVE_UPDATE_DIRECT",json.dumps(live_report(live)),flush=True)
selected_mode="live_direct"
new=live;refreshed=None
if not all(x["knots_exact"] for x in live.values()):
 # One documented same-condition depsgraph display-data refresh, not a
 # length sweep, control tweak or production patch.
 try:
  for obj in objects.values():
   obj.data.update_tag(refresh={"DATA"});obj.update_tag(refresh={"DATA"})
  bpy.context.view_layer.update()
  refreshed=snapshot(e1,MEDIUM,strict=False)
  print("LIVE_UPDATE_REFRESH",json.dumps(live_report(refreshed)),flush=True)
 except RuntimeError as err:
  print("LIVE_REFRESH_UNSUPPORTED",json.dumps(dict(error=str(err),refresh_method="ID DATA + ViewLayer update",not_a_fix=True)),flush=True)
 if refreshed is not None and all(x["knots_exact"] for x in refreshed.values()):
  new=refreshed;selected_mode="live_explicit_refresh"
 else:
  # Direct initial creation at *the same* medium condition is an independent
  # diagnostic to locate the lifecycle defect; it is not a runtime update fix
  # or a fallback. Already observed stale update is still HOLD.
  for key in tuple(objects):runtime.drop(key,objects)
  assert not objects and not runtime.states
  runtime=FacialRuntime();objects={}
  runtime.sync(e1,keys=KEYS,objects=objects,root=None)
  new=snapshot(e1,MEDIUM,strict=True)
  selected_mode="fresh_same_condition_only_live_update_HOLD"
  print("FRESH_SAME_CONDITION",json.dumps(live_report(new)),flush=True)
selected_ptr=pointer_map();selected_states={k:runtime.states[k]["binding"] for k in objects}
print("SELECTED_MODE",selected_mode,flush=True)
def qmm(a):
 return (np.quantile(a,[0,.25,.5,.95,1.])*1e3).tolist()
def q(a):
 return np.quantile(a,[0,.25,.5,.95,1.]).tolist()
control_evidence={}
for reg in REGIONS:
 key=KEYS[reg];o,n=old[reg],new[reg]
 bo,bn=o["binding"],n["binding"]
 assert live[reg]["binding"] is bo is states0[key]
 assert np.array_equal(bo.cap,bn.cap) and np.array_equal(bo.faces,bn.faces) and np.array_equal(bo.root_faces,bn.root_faces)
 assert np.array_equal(bo.strand_ids,bn.strand_ids) and bit_equal(bo.barycentric,bn.barycentric) and bit_equal(bo.radius,bn.radius)
 assert bit_equal(o["p"][:,0],n["p"][:,0]) and bit_equal(o["r"],n["r"]) and bit_equal(o["r8"],n["r8"])
 # Preserve all full root/radius/control material state; actual evaluated
 # arc length can vary with shape and is measured rather than assumed.
 vals=dict(n=len(bo.strand_ids),live_pointer_unchanged=True,live_binding_unchanged=True,selected_mode=selected_mode,
    selected_binding_identity=bool(bo is bn),ids_unchanged=True,all_native_roots_exact=True,
    all_native_radius_bits_exact=True,source_faces_same=True,root_canonical_error_before_um=o["max_root_error_um"],root_canonical_error_after_um=n["max_root_error_um"],
    reference_nominal_m=REFERENCE[reg][0],medium_nominal_m=MEDIUM[reg][0],expected_nominal_ratio=MEDIUM[reg][0]/REFERENCE[reg][0],
    actual_evaluated_arc_before_mm=qmm(o["arc"]),actual_evaluated_arc_after_mm=qmm(n["arc"]),
    actual_evaluated_arc_ratio=q(n["arc"]/o["arc"]),actual_control_arc_ratio=q(n["control_arc"]/o["control_arc"]),
    reference_color=o["color"],medium_color=n["color"],color_change=True,legacy_region_contact=runtime.diagnostics[key]["contact"])
 assert min(n["arc"])>0 and not np.array_equal(o["color"],n["color"])
 control_evidence[reg]=vals
print("CONTROL_EVIDENCE",json.dumps(control_evidence),flush=True)
# Exact actual native evaluated positions/radii on sampled rows. The
# read-back tessellation is an audit of the evaluated native geometry,
# not a change to renderer representation.
sub_p=[];sub_r=[];sub_reg=[];sub_poolid=[];sub_face=[];sub_can=[]
for reg in REGIONS:
 x=new[reg];idx=sample[reg]
 sub_p.extend(x["p"][idx]);sub_r.extend(x["r"][idx]);sub_reg.extend([reg]*len(idx))
 sub_poolid.extend(x["binding"].strand_ids[idx]);sub_face.extend(x["tri"][idx]);sub_can.extend(x["canonical"][idx])
sub_p=np.asarray(sub_p,np.float32);sub_r=np.asarray(sub_r,np.float32);sub_face=np.asarray(sub_face,np.int64);sub_can=np.asarray(sub_can,np.float64)
poly=pr.make_poly("Exact native facial tessellation audit only",sub_p,sub_r)
fp,fr=pr.read_evaluated(poly,len(sub_p));assert bit_equal(fp,sub_p) and bit_equal(fr,sub_r)
# Full skin topology plus every relevant selected actual cornea/oral face.
# Cull skin triangles only using one union sample box expanded by >24mm
# (the existing actual signed BVH search radius, plus max shaft radius).
# This excludes neither actual finite-radius nor bounded signed witnesses.
body=e1["body"];fullfaces=np.asarray(a["indices"],np.int64).reshape(-1,3)
skinmask=np.asarray(a["masks"]["skin"],bool)
skinfaces=fullfaces[skinmask[fullfaces].all(1)]
bound=fp.astype(float).reshape(-1,3)
R=.024+float(fr.max())+continuous.EPS+continuous.numeric_margin(bound)
lo=bound.min(0)-R;hi=bound.max(0)+R
tri=body[skinfaces]
active=np.all((tri.min(1)<=hi)&(tri.max(1)>=lo),axis=1)
skin_selected=skinfaces[active]
allmask=np.ones(len(body),bool)
def small_asset(f):
 return {"indices":np.ascontiguousarray(f,dtype=np.int64).ravel(),"masks":{"head":allmask,"skin":allmask}}
S=small_asset(skin_selected)
from mathutils import Vector
from mathutils.bvhtree import BVHTree
class ActualFaceSurface:
 # Same actual triangle nearest signed projection and search used by
 # existing scalp TriangleSurface. Finite radius remains independent.
 def __init__(self,asset,posed):
  self.faces=np.asarray(asset["indices"],np.int64).reshape(-1,3)
  self.tree=BVHTree.FromPolygons(np.asarray(posed).tolist(),self.faces.tolist(),all_triangles=True,epsilon=0.)
 def gap(self,p):
  point=Vector(p);co,n,_ix,distance=self.tree.find_nearest(point,.024)
  if co is None:return None,float("inf"),.024
  return np.array(n,dtype=np.float64),float((point-co).dot(n)),float(distance)
ts=continuous.ActualTriangles(S,body);surface=ActualFaceSurface(S,body)
assert np.array_equal(ts.faces,surface.faces)
oral_mask=fg._group(groups,"mouth_sock","upper_lip","lower_lip")
oral_faces=fullfaces[oral_mask[fullfaces].all(1)]
cornea_faces=np.asarray(a["parts"]["cornea"],np.int64).reshape(-1,3)
assert len(oral_faces)>0 and len(cornea_faces)>0
extra={"oral":continuous.ActualTriangles(small_asset(oral_faces),body),
       "cornea":continuous.ActualTriangles(small_asset(cornea_faces),body)}
print("ACTUAL_SURFACES",json.dumps(dict(skin_all=len(skinfaces),skin_bounds_candidates=len(skin_selected),cornea=len(cornea_faces),
 oral=len(oral_faces),sample_rows=len(fp),coordinates_per_row=85,skin_cull_guard_m=R)),flush=True)
def auxiliary(T,p,r):
 # No root exemption at eye or oral surfaces; count each actual span.
 names={"safe":0,"uncertain":1,"collision":2};c=np.zeros(3,np.int64);hits=0;unknown=0
 for j in range(1,len(p)):
  tag,t,g=T.span(p[j-1],p[j],r[j-1],r[j]);c[names[tag]]+=1
  if tag!="safe":
   # Centerline checking for any finite fail separately; safe finite shaft
   # implies its own centerline is separated from these actual surfaces.
   q,_,_=T.span(p[j-1],p[j],0.,0.)
   unknown+=int(q!="safe");hits+=int(bool(T.root_hits(p[j-1],p[j])))
 return dict(spans=c.tolist(),centerline_intersection_spans=hits,centerline_nonclear_spans=unknown)
rows=[]
for j,(p,r,face,reg) in enumerate(zip(fp,fr,sub_face,sub_reg)):
 tri=body[face].astype(float)
 n=np.cross(tri[1]-tri[0],tri[2]-tri[0]);n/=np.linalg.norm(n)
 assert np.linalg.norm(p[0].astype(float)-sub_can[j])<=5.e-7
 sk=continuous.inspect_continuous(ts,surface,p,r,face,n)
 aux={name:auxiliary(T,p,r) for name,T in extra.items()}
 rows.append(dict(region=reg,pool_id=int(sub_poolid[j]),skin=sk,aux=aux))
 if (j+1)%40==0:print("FACIAL_FINITE_PROGRESS",j+1,flush=True)
def summary(reg):
 rr=[v for v in rows if v["region"]==reg or reg=="all"];sk=[v["skin"] for v in rr]
 return dict(sample_n=len(rr),skin_radius_clear=sum(not (x["radius_spans"][1] or x["radius_spans"][2]) for x in sk),
    skin_radius_definite=sum(bool(x["radius_spans"][2]) for x in sk),
    skin_radius_uncertain_only=sum(bool(x["radius_spans"][1] and not x["radius_spans"][2]) for x in sk),
    skin_radius_span_counts=np.asarray([x["radius_spans"] for x in sk]).sum(0).tolist(),
    strict_skin_HOLD=sum(continuous.continuous_hold(x) for x in sk),root_HOLD=sum(bool(x["root_source_status"]!="outward" or x["root_storage_crossings_um"] or x["root_other_hits"]) for x in sk),
    skin_centerline_intersection_rows=sum(bool(x["centerline_intersection_spans"] or x["root_other_hits"]) for x in sk),
    other_surfaces={name:dict(radius_clear=sum(not (v["aux"][name]["spans"][1] or v["aux"][name]["spans"][2]) for v in rr),
      radius_definite=sum(bool(v["aux"][name]["spans"][2]) for v in rr),
      radius_uncertain_only=sum(bool(v["aux"][name]["spans"][1] and not v["aux"][name]["spans"][2]) for v in rr),
      radius_span_counts=np.asarray([v["aux"][name]["spans"] for v in rr]).sum(0).tolist(),
      centerline_intersection_rows=sum(bool(v["aux"][name]["centerline_intersection_spans"]) for v in rr)) for name in extra})
print("FINITE_SUMMARY",json.dumps({reg:summary(reg) for reg in (*REGIONS,"all")}),flush=True)
# Root/shape/radius and color kept when removing just moustache at the
# same medium lengths and exact pose. No fallback and no extra length test.
off={r:r!="mustache" for r in REGIONS}
eoff=character.evaluate_character(scene(MEDIUM,off),0.)
assert bit_equal(e1["body"],eoff["body"])
runtime.sync(eoff,keys=KEYS,objects=objects,root=None)
assert KEYS["mustache"] not in objects and KEYS["mustache"] not in runtime.states
assert set(objects)=={KEYS[r] for r in ("brows","jaw")}
for reg in ("brows","jaw"):
 key=KEYS[reg];assert objects[key].as_pointer()==selected_ptr[key] and runtime.states[key]["binding"] is selected_states[key]
 x,r=control_read(objects[key],len(new[reg]["binding"].strand_ids))
 assert bit_equal(x,new[reg]["p8"]) and bit_equal(r,new[reg]["r8"])
 assert color_read(objects[key],MEDIUM[reg][1])==new[reg]["color"]
# Reappearance at same medium condition, deterministic same material roots.
runtime.sync(e1,keys=KEYS,objects=objects,root=None)
b_back=runtime.states[KEYS["mustache"]]["binding"];b_prev=new["mustache"]["binding"]
assert b_back is not b_prev and np.array_equal(b_back.strand_ids,b_prev.strand_ids) and bit_equal(b_back.barycentric,b_prev.barycentric)
x,r=control_read(objects[KEYS["mustache"]],len(b_back.strand_ids))
assert bit_equal(x,new["mustache"]["p8"]) and bit_equal(r,new["mustache"]["r8"])
assert color_read(objects[KEYS["mustache"]],MEDIUM["mustache"][1])==new["mustache"]["color"]
alloff=character.evaluate_character(scene(MEDIUM,{r:False for r in REGIONS}),0.)
runtime.sync(alloff,keys=KEYS,objects=objects,root=None)
assert not objects and not runtime.states and not any(o.name.startswith('MS_NativeFacial_') for o in bpy.data.objects)
print("LIFECYCLE",json.dumps(dict(selected_mode=selected_mode,mustache_off_independent=True,other_two_control_bytes_and_pointer_and_colors_exact=True,mustache_reappears_same_material_ids_roots_radii=True,
 all_three_present_false_removes_curve_objects=True,no_legacy_fallback=True)),flush=True)
# Scalar row results (no source positions or upstream assets).
print("FACIAL_SAMPLE_ROWS",json.dumps(rows),flush=True)
