"""Predeclared paired actual stable-ear migration contact experiment, no renderer change.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_ear_contact.py -- FORMAL_RUNTIME_PACK PRIOR_CALIBRATED_PACK PINNED_LOCAL_WEIGHTS
"""
from pathlib import Path
import sys,hashlib,json
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
repo=ROOT
sys.path.insert(0,str(ROOT/"blender"));sys.path.insert(0,str(ROOT/"tests"))
from lib.gnm_io import load_gnm_asset
from lib.hair_strands import prepare_scalp_binding
from lib import native_ear_migration_research as migration
from lib import hair_rest_comb_adaptive as cm,hair_triangle_contact as ct
import native_ear_contact_sample as selection
import native_dense_curve_io as pr
import native_dense_contact_math as maths
import native_continuous_clearance as continuous

def bit_equal(a,b):
    return bool(np.array_equal(np.ascontiguousarray(a,dtype=np.float32).view(np.uint32),np.ascontiguousarray(b,dtype=np.float32).view(np.uint32)))

args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=3:raise ValueError("Pass three authorized verified local input paths")
pack,oldpack,weights=map(Path,args)
assert hashlib.sha256((pack/"body.bin").read_bytes()).hexdigest()=="562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf"
assert hashlib.sha256((oldpack/"body.bin").read_bytes()).hexdigest()=="4653de8455f695a63054072c2cb59fa110da983afae12b0ef65b835eb3524295"
a=load_gnm_asset(pack);prior_a=load_gnm_asset(oldpack);prior=prepare_scalp_binding(prior_a,1.);old=prepare_scalp_binding(a,1.)
full,report=migration.prepare_ear_migration(a,weights,1.);new=migration.checked_binding(a,full);ear=migration.verified_ears(weights)
ids,tags,stable,sel=selection.select_sample(prior,old,new,ear)
print("SELECTION",json.dumps(sel),flush=True)
from dataclasses import replace
from lib import character
from lib.scene import load_scene,validate_scene_dict
from lib.gnm_io import groom_source_asset
from lib.hair_strands import StrandBundle,make_native_hair_object
expected="2f382b2b172afc23f1feb59e4cf5cbd35fe7395e0f03dea00bfcb518034c605d"
assert sel["selection_digest"]==expected and sel["sample"]==163
assert report["source_fingerprint"]=="acddd994cf1c2538a61af1098ee720b9e6a3ab915bc8a1325198d6abab571624"
assert report["policy_fingerprint"]=="d5304248572a9ffae8e3ff382df3c24040ca36866d8946cb5beeec5043b0c578"
assert sel["retained_historical"]==65 and sel["historical_relocated"]==6 and sel["historical_source_drift"]==0
assert sel["stable_sample"]==94 and sel["relocated_sample"]==69 and sel["new_edge_sample"]==45
character._ASSET=a
s=load_scene(repo/"presets"/"athletic_walk.json")
s["animation"].update(clip="idle")
s["character"].update(hair="short_textured",hair_present=False)
e=character.evaluate_character(validate_scene_dict(s),0.)
source=groom_source_asset(e);assert source is a
# Actual stable source material projection identity on the real posed mesh,
# separate from actual guide/interpolation/curve representation.
allstable=~ear[migration.root_source_triangles(old)].any(1)
assert migration.preserved_root_bits(old,new,allstable,e["body"])
def subset(b):
 x=replace(b,strand_ids=b.strand_ids[ids],root_faces=b.root_faces[ids],barycentric=b.barycentric[ids],radius=b.radius[ids])
 # Detached diagnostic subset only; not returned to any renderer cache.
 return x
groups={**tags,"stable":stable,"relocated":~stable,"all":np.ones(len(ids),bool)}
def summary(rows,old_counts,subset_mask):
 q=np.flatnonzero(subset_mask);rr=[rows[k] for k in q];valid=[row for row in rr if row is not None]
 return dict(n=len(rr),evaluated=len(valid),unknown_rows=len(rr)-len(valid),
    native_finite_radius_clear=int(sum(row["radius_spans"][1]==0 and row["radius_spans"][2]==0 for row in valid)),
    radius_collision_rows=int(sum(row["radius_spans"][2]>0 for row in valid)),
    radius_uncertain_only=int(sum(row["radius_spans"][2]==0 and row["radius_spans"][1]>0 for row in valid)),
    radius_spans=np.array([x["radius_spans"] for x in valid]).sum(0).tolist() if valid else [0,0,0],
    strict_continuous_HOLD=len(rr)-len(valid)+int(sum(continuous.continuous_hold(row) for row in valid)),
    root_HOLD=int(sum(row["root_source_status"]!="outward" or bool(row["root_storage_crossings_um"]) or bool(row["root_other_hits"]) for row in valid)),
    centerline_negative_rows=int(sum(row["negative_dense_signed"]>0 for row in valid)),
    centerline_intersection_rows=int(sum(row["centerline_intersection_spans"]>0 or bool(row["root_other_hits"]) for row in valid)),
    old_dense_fail_rows=int(np.sum(old_counts[q].any(1))) if len(q) else 0,
    old_dense_counts=old_counts[q].sum(0).tolist() if len(q) else [0,0,0,0,0])
def evaluate(label,b):
 b=subset(b)
 result=cm.build_scalp_rest_comb(source,e["rest"],e["body"],binding=b,style="short_textured",length_m=.10,wind=e["wind_force"])
 initial_raw=dict(guide_inside=result.guide_inside_count,child_inside=result.child_inside_count,child_radius_fail=result.child_radius_gap_failures,guide_arc=[result.guide_arc_min_ratio,result.guide_arc_max_ratio])
 print("GUIDE",label,json.dumps(initial_raw),flush=True)
 # Existing true-triangle/radius witness check at original eight points;
 # failures are never removed. A small subset proof is not full coverage.
 proof=ct.correct_native_triangle_contact(source,e["body"],result.bundle)
 eight=dict(checked=proof.checked_strands,requested=proof.requested_strands,accepted=proof.accepted,
    initial=proof.initially.dict(),remaining=proof.remaining.dict(),changed=proof.changed_strands,routes=proof.failed_routes,
    local_proxy=proof.local_proxy_failures,arc=proof.arc_guard_failures,kink=proof.kink_guard_failures,
    displacement=proof.displacement_guard_failures,max_shift_m=proof.max_displacement_m)
 print("EIGHT",label,json.dumps(eight),flush=True)
 hair=make_native_hair_object("Ear sample "+label,proof.bundle,"#24190f")
 p,r=pr.read_evaluated(hair,len(ids))
 assert p.shape==(len(ids),85,3) and bit_equal(p[:,::12],proof.bundle.positions) and bit_equal(r[:,::12],proof.bundle.radii)
 obj=pr.make_poly("Explicit dense evaluation "+label,p,r)
 actual,rad=pr.read_evaluated(obj,len(ids))
 assert bit_equal(actual,p) and bit_equal(rad,r)
 rootfaces=b.cap[b.faces[b.root_faces]]
 tri=e["body"][rootfaces].astype(float)
 normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);normals/=np.linalg.norm(normals,axis=1,keepdims=True)
 canonical=np.einsum("ni,nij->nj",b.barycentric.astype(float),tri)
 root_errors=np.linalg.norm(actual[:,0]-canonical,axis=1)
 triangles=continuous.ActualTriangles(source,e["body"]);surface=ct.TriangleSurface(source,e["body"])
 proxy=cm.HeadSurface(source,e["body"],b.cap)
 assert np.array_equal(triangles.faces,surface.faces)
 rows=[];oldcounts=[];unknown=[]
 for j,(pos,rd) in enumerate(zip(actual,rad)):
  try:
   c=maths.inspect(surface,proxy,pos,rd,normals[j],False)[0]
   oldcounts.append(c)
   if root_errors[j]>5.e-7:raise ValueError("Existing canonical root >0.5um")
   q=continuous.inspect_continuous(triangles,surface,pos,rd,rootfaces[j],normals[j]);rows.append(q)
  except (ValueError,FloatingPointError) as err:
   # No row deletion or false PASS if actual geometry cannot be certified.
   if len(oldcounts)==j:oldcounts.append(np.ones(5,dtype=int))
   rows.append(None);unknown.append((int(ids[j]),str(err)))
 oldcounts=np.array(oldcounts)
 report=dict(label=label,old_eight=eight,guide_raw=initial_raw,native_rows=len(ids),native_coords_per=85,
      assigned_faces_bit_count=int(np.unique(b.root_faces).size),root_coordinate_fail_rows=int(np.count_nonzero(root_errors>5.e-7)),
      maximum_canonical_root_error_um=float(root_errors.max()*1e6),all_bit_readback=True,unknown=unknown,
      groups={k:summary(rows,oldcounts,mask) for k,mask in groups.items()})
 print("CONTACT",json.dumps(report),flush=True)
 return result,proof,actual,rad,canonical,rows,report
O,Op,oldpos,oldrad,oldcanonical,orows,old_report=evaluate("old_formal",old)
N,Np,newpos,newrad,newcanonical,nrows,new_report=evaluate("migrated_formal",new)
assert bit_equal(oldcanonical[stable].astype(np.float32),newcanonical[stable].astype(np.float32))
old_native_root=oldpos[:,0].copy();new_native_root=newpos[:,0].copy()
rootdiff=np.linalg.norm(old_native_root.astype(float)-new_native_root.astype(float),axis=1)*1000.
rawdiff=np.linalg.norm(O.bundle.positions.astype(float)-N.bundle.positions.astype(float),axis=2).max(1)*1000.
nativediff=np.linalg.norm(oldpos.astype(float)-newpos.astype(float),axis=2).max(1)*1000.
oldmap=np.searchsorted(old.cap,new.cap);assert np.array_equal(old.cap[oldmap],new.cap)
guide_old=O.guide_paths[oldmap];guide_new=N.guide_paths
if guide_old.shape!=guide_new.shape:raise ValueError("Guide sample parameter mismatch, not a geometry improvement")
guide_change=np.linalg.norm(guide_old.astype(float)-guide_new.astype(float),axis=2).max(1)*1000
def metric(x,mask):
 y=x[mask]
 return [float(t) for t in np.quantile(y,[0,.5,.95,1.])] if len(y) else []
def rootbits(p,q,mask):
 return int(np.count_nonzero(np.all(p[mask].view(np.uint32)==q[mask].view(np.uint32),axis=1)))
print("PAIRED",json.dumps(dict(selection=sel["selection_digest"],sample=len(ids),stable=int(stable.sum()),relocated=int((~stable).sum()),
 old_new_material_canonical_bits_stable=True,native_root_bits_match_stable=rootbits(old_native_root,new_native_root,stable),
 raw_root_bits_match_stable=rootbits(O.bundle.positions[:,0],N.bundle.positions[:,0],stable),
 native_root_displacement_mm_stable=metric(rootdiff,stable),native_root_displacement_mm_relocated=metric(rootdiff,~stable),
 raw_strand_max_change_mm_stable=metric(rawdiff,stable),raw_strand_max_change_mm_relocated=metric(rawdiff,~stable),
 dense_strand_max_change_mm_stable=metric(nativediff,stable),dense_strand_max_change_mm_relocated=metric(nativediff,~stable),
 raw_guide_retained_new_cap_n=len(guide_change),raw_guide_retained_max_change_mm_quartiles=metric(guide_change,np.ones(len(guide_change),bool)),
 raw_guide_changed_gt_1um=int(np.count_nonzero(guide_change>.001)),
 sample_old_new_root_radii_exact=bit_equal(oldrad[:,0],newrad[:,0]),
 sampled_old_new_scale_n=163,actual_71_previous_acceptance_transferred=False)),flush=True)

if (not new_report["old_eight"]["accepted"] or new_report["groups"]["all"]["strict_continuous_HOLD"] or new_report["groups"]["all"]["old_dense_fail_rows"]):
    raise ValueError("New topology remains physically unresolved; HOLD")
