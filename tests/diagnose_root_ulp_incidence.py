"""Exact finite float32-neighbourhood root incidence diagnosis; no root edits.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_root_ulp_incidence.py -- /private/verified/gnm
"""
from pathlib import Path
import sys,hashlib,json
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"));sys.path.insert(0,str(ROOT/"tests"))
from lib import character,hair_rest_comb_adaptive as cm,hair_triangle_contact as ct
from lib.gnm_io import load_gnm_asset
from lib.scene import load_scene
from lib.hair_strands import prepare_scalp_binding
import native_dense_contact_math as maths
import native_dense_curve_io as pr
import native_root_rounding as rounding
import native_root_ulp_incidence as ulp
import bpy
args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=1:raise ValueError("Provide one authorized local pack path")
from dataclasses import replace
from lib.hair_strands import StrandBundle,make_native_hair_object
from lib.hair_rest_comb_adaptive import HeadSurface
from lib.hair_triangle_contact import TriangleSurface
directory=Path(args[0]); digest=hashlib.sha256((directory/"body.bin").read_bytes()).hexdigest()
if digest!="4653de8455f695a63054072c2cb59fa110da983afae12b0ef65b835eb3524295":
 raise ValueError("Unexpected actual calibrated GNM pack")
a=load_gnm_asset(directory)
if a["manifest"]["sourceWeightsSha256"]!="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353":
 raise ValueError("Unexpected GNM source")
character._ASSET=a
sc=load_scene(ROOT/"presets"/"athletic_walk.json")
sc["character"].update(hair="short_textured",hair_detail="native_strands",hair_present=True,hair_density=1.,hair_length_m=.10,hair_color="#24190f")
b=prepare_scalp_binding(a,1.)
if len(b.strand_ids)!=120000 or len(np.unique(b.root_faces))!=4720:raise ValueError("Unexpected root pool")
sc['animation']['clip']='idle'
e=character.evaluate_character(sc,0.)

def sel(b,ids):
 return replace(b,strand_ids=b.strand_ids[ids],root_faces=b.root_faces[ids],barycentric=b.barycentric[ids],radius=b.radius[ids])
prefix=np.unique(np.r_[np.arange(0,8192,128),[243,610,1352,1537,4970,5265,7679]]).astype(np.int64);small=sel(b,prefix)
raw=cm.build_scalp_rest_comb(a,e['rest'],e['body'],binding=small,style='short_textured',length_m=.10,wind=e['wind_force'])
assert raw.child_radius_gap_failures==0 and raw.guide_inside_count==0
strict=ct.correct_native_triangle_contact(a,e['body'],raw.bundle)
assert strict.accepted
changed=np.flatnonzero(np.any(strict.bundle.positions!=raw.bundle.positions,axis=(1,2)))
ids=np.arange(len(prefix))
bi=sel(small,ids);bundle=StrandBundle(strict.bundle.positions[ids],strict.bundle.radii[ids],bi,strict.bundle.guide_count)
sobj=make_native_hair_object("Adaptive baseline diagnostic",bundle,"#24190f")
v,r=pr.read_evaluated(sobj,len(ids))
assert v.shape==(len(ids),85,3) and np.array_equal(v[:,::12],bundle.positions) and np.array_equal(r[:,::12],bundle.radii)
surface=TriangleSurface(a,e['body']);proxy=HeadSurface(a,e['body'],bi.cap)
tri=e['body'][bi.cap[bi.faces[bi.root_faces]]].astype(float)
normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);normals/=np.linalg.norm(normals,axis=1,keepdims=True)
from lib.gnm_scene import _make_mesh,_part_indices
skinobj=_make_mesh("Exact root support skin",e["body"],_part_indices(a,"skin"),None)
skin_eval=skinobj.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=skin_eval.to_mesh()
co=np.empty(len(mesh.vertices)*3,np.float32);mesh.vertices.foreach_get("co",co);co=co.reshape(-1,3)
actual_skin=np.stack((co[:,0],co[:,2],-co[:,1]),axis=1)
faces_flat=np.empty(len(mesh.loops),np.int32);mesh.loops.foreach_get("vertex_index",faces_flat)
totals=np.empty(len(mesh.polygons),np.int32);mesh.polygons.foreach_get("loop_total",totals)
assert np.all(totals==3);faces=set(tuple(int(x) for x in f) for f in faces_flat.reshape(-1,3))
skin_eval.to_mesh_clear()
assert rounding.bit_equal(actual_skin,e["body"])
root_faces=bi.cap[bi.faces[bi.root_faces]]
for f in root_faces:
 a0=tuple(int(x) for x in f)
 assert a0 in faces or (a0[1],a0[2],a0[0]) in faces or (a0[2],a0[0],a0[1]) in faces
# Reconstruct the exact same ROOT values, previously proved in ba3cffd
# to be unchanged all the way to the 85-point e1f native result. No
# full-groom or contact rerun is needed for this coordinate-only question.
native=v[:,0].copy()
assert rounding.bit_equal(native,raw.bundle.positions[:,0])
dense=pr.make_poly("Unmodified stored root neighbourhood audit",v,r)
direct,rr=pr.read_evaluated(dense,len(v))
assert rounding.bit_equal(direct,v) and rounding.bit_equal(rr,r)
assert rounding.bit_equal(direct[:,0],native)
canonical=np.einsum("ni,nij->nj",bi.barycentric.astype(np.float64),actual_skin[root_faces].astype(np.float64))
sources=[]
negative=[]
for i,p in enumerate(native):
 V,w,W,N,U,exact=rounding.source_reference(actual_skin[root_faces[i]],bi.barycentric[i])
 side=rounding.sign(rounding.dot(rounding.minus(rounding.fvec(p),V[0]),N))
 assert rounding.sq(rounding.minus(rounding.fvec(p),exact))<=rounding.HALF_UM**2
 assert rounding.sq(rounding.minus(rounding.fvec(p),rounding.fvec(canonical[i])))<=rounding.HALF_UM**2
 if side<0:negative.append(i)
 sources.append(side)
assert len(negative)==40 and sources.count(1)==31 and sources.count(0)==0
print("ROOT REPLAY",json.dumps(dict(root_bits=True,render_skin_bits=True,all_unchanged_native_dense_position_and_radius_bits=True,
 actual_negative=len(negative),ids=prefix[negative].tolist())),flush=True)
rows=[]
for i in negative:
 result=ulp.search(actual_skin[root_faces[i]],bi.barycentric[i],native[i],canonical[i])
 result["id"]=int(prefix[i]);rows.append(result);print("ULP",json.dumps(result),flush=True)
# No root candidate coordinate is emitted or loaded into a scene.
summary=dict(n=len(rows),complete_none=sum(x["status"]=="NONE_COMPLETE" for x in rows),
 complete_exists=sum(x["status"]=="EXISTS" for x in rows),
 incomplete_exists=sum(x["status"]=="EXISTS_LIMITED_UNKNOWN_COUNT_HOLD" for x in rows),
 unknown=sum(x["status"]=="UNKNOWN_PAIR_BUDGET_HOLD" for x in rows),
 small_actual_exists=sum(x["small_actual"]["exact_incident_points"]>0 for x in rows),
 small_math_exists=sum(x["small_math"]["exact_incident_points"]>0 for x in rows),
 pairs_checked=sum(x["pairs_checked"] for x in rows),
 max_pairs_per_root=max(x["pairs_checked"] for x in rows),
 old_gate_previous_record="e1f752e/ba3cffd 20 failures, 39 old proxy events; unchanged, no new actual gate verdict",
 all_actual_negative_root_HOLD=True)
print("ULP SUMMARY",json.dumps(summary),flush=True)

if negative:
    raise ValueError("Existing actual negative source roots remain HOLD")
