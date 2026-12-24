"""Offline small actual-curve probe. Diagnostic only, not a production change.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_dense_poly_contact.py -- /absolute/path/to/verified/gnm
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
prefix=np.arange(8192,dtype=np.int64);small=sel(b,prefix)
raw=cm.build_scalp_rest_comb(a,e['rest'],e['body'],binding=small,style='short_textured',length_m=.10,wind=e['wind_force'])
assert raw.child_radius_gap_failures==0 and raw.guide_inside_count==0
strict=ct.correct_native_triangle_contact(a,e['body'],raw.bundle)
assert strict.accepted
changed=np.flatnonzero(np.any(strict.bundle.positions!=raw.bundle.positions,axis=(1,2)))
ids=np.unique(np.r_[np.arange(0,len(prefix),128),changed])
bi=sel(small,ids);bundle=StrandBundle(strict.bundle.positions[ids],strict.bundle.radii[ids],bi,strict.bundle.guide_count)
sobj=make_native_hair_object("Adaptive baseline diagnostic",bundle,"#24190f")
v,r=pr.read_evaluated(sobj,len(ids))
assert v.shape==(len(ids),85,3) and np.array_equal(v[:,::12],bundle.positions) and np.array_equal(r[:,::12],bundle.radii)
surface=TriangleSurface(a,e['body']);proxy=HeadSurface(a,e['body'],bi.cap)
tri=e['body'][bi.cap[bi.faces[bi.root_faces]]].astype(float)
normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);normals/=np.linalg.norm(normals,axis=1,keepdims=True)
print('DENSE base',len(ids),len(changed),np.min(r),np.max(r),flush=True)
outputs=[];passing=[];initial=[];finals=[];levels=[];metrics=[];root_exact=[]
for i,(path,rad) in enumerate(zip(v,r)):
 q,h,hq,okay,amt=maths.refine(surface,proxy,path,rad,normals[i])
 outputs.append(q);passing.append(okay);initial.append(h);finals.append(hq);levels.append(amt)
 metrics.append(maths.shape(path.astype(float),q.astype(float)))
 if h.any():print('ROW',int(ids[i]),h.tolist(),okay,amt,hq.tolist(),metrics[-1],flush=True)
outputs=np.asarray(outputs)
o=pr.make_poly("Dense contact-constrained native strands",outputs,r);o.data.materials.append(sobj.data.materials[0])
actual,r2=pr.read_evaluated(o,len(ids))
assert np.array_equal(actual,outputs) and np.array_equal(r2,r)
again=np.asarray([maths.inspect(surface,proxy,p,rx,n,False)[0] for p,rx,n in zip(actual,r2,normals)])
initial=np.asarray(initial);finals=np.asarray(finals)
assert np.array_equal(again,finals)
m=np.asarray([row[1:] for row in metrics])
direct_ratio=[maths.length(q.astype(float))/maths.length(co.astype(float)) for q,co in zip(actual,bundle.positions)]
print('DENSE RESULT',json.dumps(dict(checked=len(ids),old_corrected_prefix=changed.tolist(),prefix=len(prefix),dense_per=85,old_counts=initial.sum(axis=0).tolist(),after_actual=again.sum(axis=0).tolist(),all_bad_before=int(np.count_nonzero(np.any(initial,axis=1))),all_bad_after=int(np.count_nonzero(np.any(again,axis=1))),unchanged=int(np.count_nonzero(~np.any(actual!=v,axis=(1,2)))),accepted_rows=int(np.sum(passing)),failed_rows=int(np.sum(~np.asarray(passing))),exact_native=bool(np.array_equal(actual,outputs)),exact_root=bool(np.array_equal(actual[:,::12],bundle.positions)),exact_radii=bool(np.array_equal(r2,r)),arc_range=[m[:,0].min(),m[:,0].max()],vs_coarse_range=[min(direct_ratio),max(direct_ratio)],max_disp_mm=m[:,1].max()*1000.,max_added_turn_deg=m[:,2].max())),flush=True)

if np.any(again) or not all(passing) or not all(row[0] for row in metrics) or not all(.90<=x<=1.18 for x in direct_ratio):
 raise ValueError("The measured small dense candidate is HOLD; never extrapolate a partial pass")
