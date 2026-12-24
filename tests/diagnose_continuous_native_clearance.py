"""Audit the actual native dense polyline radius over every span, 71 fixed rows.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_continuous_native_clearance.py -- /private/verified/gnm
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
import native_root_transition_math as rt
import native_continuous_clearance as continuous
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
before=[]; prevh=[]; prevr=[]; proximal=[]
for j,(orig,rad) in enumerate(zip(v,r)):
 q,h,hq,ok,amt=maths.refine(surface,proxy,orig,rad,normals[j])
 before.append(q);prevh.append(maths.inspect(surface,proxy,q,rad,normals[j],False)[0])
 proximal.append(maths.inspect(surface,proxy,q[:25],rad[:25],normals[j],False)[0])
before=np.array(before);prevh=np.array(prevh);proximal=np.array(proximal)
assert prevh.sum(axis=0).tolist()==[20,12,159,118,0] and np.count_nonzero(prevh.any(axis=1))==58
print('ROOT BASE',prevh.sum(axis=0).tolist(),proximal.sum(axis=0).tolist(),flush=True)
dense=[]
for old,rad,n in zip(before,r,normals):
 q,ok,pa=rt.root_transition(surface,proxy,old,rad,n,allow_first=True);dense.append(q)
dense=np.array(dense)
o=pr.make_poly("Finite radius actual native audit",dense,r);o.data.materials.append(sobj.data.materials[0]);pp,rr=pr.read_evaluated(o,len(dense))
assert np.array_equal(pp,dense) and np.array_equal(rr,r) and np.array_equal(pp[:,0],v[:,0])
old=np.array([maths.inspect(surface,proxy,p,r,n,False)[0] for p,r,n in zip(pp,rr,normals)])
prox=np.array([maths.inspect(surface,proxy,p[:25],r[:25],n,False)[0] for p,r,n in zip(pp,rr,normals)])
assert old.sum(0).tolist()==[13,6,70,61,0] and prox.sum(0).tolist()==[0,0,18,43,0]
triangles=continuous.ActualTriangles(a,e['body'])
assert np.array_equal(triangles.faces,surface.faces)
root_faces=bi.cap[bi.faces[bi.root_faces]]
canonical=np.einsum('ni,nij->nj',bi.barycentric.astype(float),np.asarray(e['body'][root_faces],float))
assert np.max(np.linalg.norm(pp[:,0]-canonical,axis=1))<=5.e-7
rows=[]
for i,(p,rad) in enumerate(zip(pp,rr)):
 result=continuous.inspect_continuous(triangles,surface,p,rad,root_faces[i],normals[i])
 result.update(id=int(prefix[i]),old=old[i].tolist(),prox_old=prox[i].tolist(),root_canonical_error_um=float(np.linalg.norm(p[0]-canonical[i])*1.e6))
 rows.append(result)
 if old[i].any() or result['radius_spans'][1] or result['radius_spans'][2] or result['root_other_hits'] or result['centerline_intersection_spans']:
  print("ROW",json.dumps(result),flush=True)
mask=np.any(prox,axis=1)
def stats(group):
 z=[rows[i] for i in group]
 return dict(n=len(z),radius_clear=int(sum(row["radius_spans"][1]==0 and row["radius_spans"][2]==0 for row in z)),
   radius_colliding=int(sum(row["radius_spans"][2]>0 for row in z)),
   radius_uncertain_only=int(sum(row["radius_spans"][2]==0 and row["radius_spans"][1]>0 for row in z)),
   signed_negative_rows=int(sum(row["negative_dense_signed"]>0 for row in z)),
   centerline_intersect_rows=int(sum(row["centerline_intersection_spans"]>0 or len(row["root_other_hits"])>0 for row in z)),
   centerline_uncertain_rows=int(sum(row["centerline_uncertain"]>0 for row in z)),
   root_rounding_rows=int(sum(bool(row["root_storage_crossings_um"]) for row in z)),
   radius_totals=np.array([row["radius_spans"] for row in z]).sum(0).tolist() if z else [])
print("TOTAL",json.dumps(dict(all_rows=stats(np.arange(len(rows))),old_prox=stats(np.flatnonzero(mask)),old_middle=stats(np.flatnonzero(np.any(old,axis=1)&~mask)),old_clear=stats(np.flatnonzero(~np.any(old,axis=1))),root_error_max_um=float(np.max(np.linalg.norm(pp[:,0]-canonical,axis=1))*1.e6),bvh_triangles=len(triangles.faces),actual_native_count=len(pp),actual_vertices_per_row=pp.shape[1],radius_exception_m=float(2*r[0,0]),old_totals=old.sum(0).tolist(),prox_totals=prox.sum(0).tolist())),flush=True)

if np.any(old) or any(row["radius_spans"][1] or row["radius_spans"][2] or row["root_other_hits"] or row["centerline_intersection_spans"] or row["centerline_uncertain"] or row["negative_dense_signed"] for row in rows):
 raise ValueError("Residual old or continuous contact conditions: HOLD")
