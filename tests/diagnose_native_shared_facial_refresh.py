
"""PR18 shared groom evaluated-position lifecycle; the same fixed facial condition only.
No new asset, scalp, contact geometry or production claim.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_shared_facial_refresh.py -- FORMAL_PACK OFFICIAL_LOCAL_WEIGHTS
"""
from pathlib import Path
import hashlib,json,sys
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"));sys.path.insert(0,str(ROOT/"tests"))
from lib.gnm_io import load_gnm_asset
from lib import character,facial_groom as fg
from lib.scene import load_scene,validate_scene_dict
from lib.facial_runtime import FacialRuntime
from lib.hair_strands import srgb_to_linear,hex_to_rgb
import native_dense_curve_io as pr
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
print("SOURCE_CONTEXT",json.dumps(dict(current_pr18_asset_joint_bind=True,eye_aware_extension_active=bool(a.get("eye_bind") is not None),groom_groups=len(groups))),flush=True)
REGIONS=("brows","jaw","mustache")
KEYS={r:"facial_"+r for r in REGIONS}
REFERENCE={"brows":(.006,"#442200"),"jaw":(.016,"#332211"),"mustache":(.012,"#221100")}
MEDIUM={"brows":(.008,"#694B36"),"jaw":(.025,"#6A523F"),"mustache":(.015,"#9B8069")}
def scene(settings,present=None):
 s=load_scene(ROOT/"presets"/"athletic_walk.json");s["animation"]["clip"]="idle"
 s["render"].update(engine="cycles",format="png_seq",device="CPU")
 s["character"].update(hair_present=False,facial_groom_detail="native_strands",beard="full")
 for reg in REGIONS:
  length,color=settings[reg];s["character"][KEYS[reg]]=dict(present=True if present is None else present[reg],density=1.,length_m=length,color=color)
 return validate_scene_dict(s)
e0=character.evaluate_character(scene(REFERENCE),0.)
assert e0["asset"] is a and len(e0['beard'])==0 and len(e0['beard_indices'])==0
from time import perf_counter
from lib.hair_strands import make_native_hair_object
from lib.native_position_refresh_research import drop_native_refresh_object
runtime=FacialRuntime();objects={}
root=bpy.data.objects.new("Facial audit actor root",None);bpy.context.collection.objects.link(root)
def resource_counts():
 return {"objects":len(bpy.data.objects),"curves":len(bpy.data.hair_curves),
         "materials":len(bpy.data.materials),"groups":len(bpy.data.node_groups)}
initial=resource_counts()
def do_sync(e):
 t=perf_counter();runtime.sync(e,keys=KEYS,objects=objects,root=root)
 return perf_counter()-t
timings={"reference_sync":do_sync(e0)}
assert set(objects)==set(KEYS.values()) and set(runtime.states)==set(KEYS.values())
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
def identity():
 out={}
 for reg in REGIONS:
  key=KEYS[reg];obj=objects[key];state=runtime.states[key];g=state["position_refresh"]
  assert obj.parent==root and obj.pass_index==1 and len(obj.modifiers)==1
  assert obj.modifiers[0].node_group==g and obj.modifiers[0].show_render and obj.modifiers[0].show_viewport
  # Only one existing native position graph and no data swap.
  assert len(g.nodes)==4 and len(g.links)==3
  out[reg]=(int(obj.as_pointer()),int(obj.data.as_pointer()),int(obj.data.materials[0].as_pointer()),
            int(g.as_pointer()),int(obj.modifiers[0].as_pointer()),id(state["binding"]))
 return out
def snapshots(e,settings):
 t=perf_counter();x=snapshot(e,settings,strict=True)
 return x,perf_counter()-t
def fresh_comparison(e,setting,expected):
 # A direct independent ordinary native initial creation is a test
 # oracle only; the actual runtime never replaces data to recover.
 out={}
 for reg in REGIONS:
  key=KEYS[reg];b=expected[reg]["binding"]
  bundle=fg.build_facial_strands(a,e["rest"],e["body"],b,length_m=setting[reg][0])
  obj=make_native_hair_object("Independent plain initial oracle "+reg,bundle,setting[reg][1])
  obj.parent=root;obj.pass_index=1
  try:
   p,r=pr.read_evaluated(obj,bundle.strand_count)
   ep,er=expected[reg]["p"],expected[reg]["r"]
   out[reg]=dict(n=bundle.strand_count,native85_full_position_bits=bit_equal(p,ep),native85_radius_bits=bit_equal(r,er),
                 max_absolute_position_error_um=float(np.abs(p.astype(float)-ep).max()*1e6),
                 max_absolute_radius_error_um=float(np.abs(r.astype(float)-er).max()*1e6),
                 color_equal=bool(color_read(obj,setting[reg][1])==expected[reg]["color"]))
   assert out[reg]["native85_full_position_bits"] and out[reg]["native85_radius_bits"] and out[reg]["color_equal"]
  finally:drop_native_refresh_object(obj)
 return out
def qmm(x):return (np.quantile(x,[0,.25,.5,.95,1])*1e3).tolist()
old,timings["reference_native_read"]=snapshots(e0,REFERENCE)
ident0=identity();active=resource_counts()
assert all(active[k]-initial[k]==3 for k in active)
print("REFERENCE_PLAIN_ORACLE",json.dumps(fresh_comparison(e0,REFERENCE,old)),flush=True)
assert resource_counts()==active and identity()==ident0
e1=character.evaluate_character(scene(MEDIUM),0.)
assert e1["asset"] is a and bit_equal(e0["body"],e1["body"]) and bit_equal(e0["rest"],e1["rest"]) and len(e1["beard"])==0 and len(e1["beard_indices"])==0
timings["medium_sync"]=do_sync(e1)
new,timings["medium_native_read"]=snapshots(e1,MEDIUM)
assert identity()==ident0 and resource_counts()==active
# Complete actual 85 points/strand equality to an independently initialized
# plain native new same-condition oracle. No physics or tolerance relaxation.
t=perf_counter();medium_oracle=fresh_comparison(e1,MEDIUM,new);timings["medium_oracle"]=perf_counter()-t
assert resource_counts()==active and identity()==ident0
print("MEDIUM_PLAIN_ORACLE",json.dumps(medium_oracle),flush=True)
out={}
for reg in REGIONS:
 o,n=old[reg],new[reg];bo,bn=o["binding"],n["binding"];key=KEYS[reg]
 assert bo is bn and np.array_equal(bo.strand_ids,bn.strand_ids)
 assert np.array_equal(bo.cap,bn.cap) and np.array_equal(bo.faces,bn.faces) and np.array_equal(bo.root_faces,bn.root_faces)
 assert bit_equal(bo.barycentric,bn.barycentric) and bit_equal(bo.radius,bn.radius)
 assert bit_equal(o["p"][:,0],n["p"][:,0]) and bit_equal(o["r"],n["r"]) and bit_equal(o["r8"],n["r8"])
 assert not bit_equal(o["p"],n["p"]) and not bit_equal(o["p8"],n["p8"])
 ratio=n["arc"]/o["arc"]
 assert np.isfinite(ratio).all() and np.all(ratio>1.)
 assert n["color"]!=o["color"]
 out[reg]=dict(n=len(bn.strand_ids),same_object_data_material_modifier_nodegroup_and_binding_identity=True,
  unchanged_root_material_coordinates_source_ids_radii=True,all_actual_native85_matches_plain_new=medium_oracle[reg]["native85_full_position_bits"],
  all_new_authored8_exact_native_knots=True,max_root_error_um=n["max_root_error_um"],
  reference_nominal_m=REFERENCE[reg][0],medium_nominal_m=MEDIUM[reg][0],expected_nominal_ratio=MEDIUM[reg][0]/REFERENCE[reg][0],
  native_arc_old_mm=qmm(o["arc"]),native_arc_new_mm=qmm(n["arc"]),
  native_arc_ratio=np.quantile(ratio,[0,.25,.5,.95,1]).tolist(),
  old_color=o["color"],new_color=n["color"],legacy_region_contact=runtime.diagnostics[key]["contact"])
print("LIVE_ACTUAL_FIXED",json.dumps(out),flush=True)
# Repeat same medium: no fresh objects, data or graph replacements.
timings["repeat_medium_sync"]=do_sync(e1)
repeat,timings["repeat_medium_native_read"]=snapshots(e1,MEDIUM)
assert identity()==ident0 and resource_counts()==active
assert all(bit_equal(repeat[r]["p"],new[r]["p"]) and bit_equal(repeat[r]["r"],new[r]["r"]) for r in REGIONS)
# Off one facial region at the same lengths/pose: other two exact; release the
# one object's data/material/modifier group. Reappearance only where requested.
off={r:r!="mustache" for r in REGIONS};eoff=character.evaluate_character(scene(MEDIUM,off),0.)
assert bit_equal(e1["body"],eoff["body"])
timings["off_sync"]=do_sync(eoff)
assert KEYS["mustache"] not in objects and KEYS["mustache"] not in runtime.states
assert all(resource_counts()[k]==active[k]-1 for k in active)
for reg in ("brows","jaw"):
 key=KEYS[reg];obj=objects[key];state=runtime.states[key];g=state["position_refresh"]
 assert (int(obj.as_pointer()),int(obj.data.as_pointer()),int(obj.data.materials[0].as_pointer()),
         int(g.as_pointer()),int(obj.modifiers[0].as_pointer()),id(state["binding"]))==ident0[reg]
 p,r=pr.read_evaluated(obj,len(new[reg]["binding"].strand_ids))
 assert bit_equal(p,new[reg]["p"]) and bit_equal(r,new[reg]["r"])
 assert color_read(obj,MEDIUM[reg][1])==new[reg]["color"]
timings["on_sync"]=do_sync(e1)
back,timings["on_native_read"]=snapshots(e1,MEDIUM)
ident_back=identity()
assert resource_counts()==active
for reg in REGIONS:
 if reg!="mustache":assert ident_back[reg]==ident0[reg]
 b,bn=back[reg]["binding"],new[reg]["binding"]
 assert np.array_equal(b.strand_ids,bn.strand_ids) and np.array_equal(b.root_faces,bn.root_faces)
 assert np.array_equal(b.cap,bn.cap) and np.array_equal(b.faces,bn.faces)
 assert bit_equal(b.barycentric,bn.barycentric) and bit_equal(b.radius,bn.radius)
 assert bit_equal(back[reg]["p"],new[reg]["p"]) and bit_equal(back[reg]["r"],new[reg]["r"])
 assert back[reg]["color"]==new[reg]["color"]
all_off=character.evaluate_character(scene(MEDIUM,{r:False for r in REGIONS}),0.)
timings["all_off_sync"]=do_sync(all_off)
assert not objects and not runtime.states and resource_counts()==initial
# Missing/disabled modifier is a hard lifecycle failure, not stale fallback.
do_sync(e0);objects[KEYS["jaw"]].modifiers[0].show_render=False
failed=False
try:do_sync(e1)
except ValueError as err:
 assert "refresh is missing" in str(err);failed=True
assert failed and not objects and not runtime.states and resource_counts()==initial
print("LIFECYCLE",json.dumps(dict(repeat_medium_same_all_bits_and_resources=True,off_mustache_others_full_native_exact=True,
 on_mustache_deterministic_full_native_exact=True,all_off_resources_restored=True,missing_modifier_fail_closed=True,
 resources_initial=initial,resources_active=active,resources_final=resource_counts(),no_new_resources_during_live_update=True,seconds=timings)),flush=True)
print("KNOWN_PHYSICAL_HOLD","Formal eye-aware 4c9a82a baseline: all 141 selected finite skin shafts intersect; 62 root rounding HOLD; 0.10m remains HOLD. Current PR18 lacks that eye-aware source path. This test neither transfers a physical pass nor retests contact.",flush=True)
print("FACIAL_POSITION_REFRESH_LIFECYCLE_PASS_ONLY",flush=True)
