"""Offline small actual-curve probe. Diagnostic only, not a production change.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_root_transition.py -- /absolute/path/to/verified/gnm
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
last_hold=True
for allow_first in [False,True]:
 outs=[];oks=[];pars=[];stats=[]
 for j,(old,rad) in enumerate(zip(before,r)):
  q,ok,pa=rt.root_transition(surface,proxy,old,rad,normals[j],allow_first=allow_first)
  outs.append(q);oks.append(ok);pars.append(pa);stats.append(rt.assess_shape(old.astype(float),q.astype(float),normals[j],allow_first))
 outs=np.array(outs)
 obj2=pr.make_poly('Actual root-to-shaft candidate '+str(allow_first),outs,r);obj2.data.materials.append(sobj.data.materials[0])
 p2,r2=pr.read_evaluated(obj2,len(outs));assert np.array_equal(outs,p2) and np.array_equal(r2,r)
 final=np.array([maths.inspect(surface,proxy,q,rr,n,False)[0] for q,rr,n in zip(p2,r2,normals)])
 local=np.array([maths.inspect(surface,proxy,q[:25],rr[:25],n,False)[0] for q,rr,n in zip(p2,r2,normals)])
 fixed=np.r_[0,np.arange(24,85,12)] if allow_first else np.arange(0,85,12)
 stats=np.array(stats);new=np.any(before!=p2,axis=(1,2));oldarc=np.array([maths.length(q)/maths.length(orig) for q,orig in zip(p2.astype(float),v.astype(float))])
 t0=np.array([maths.turns(u.astype(float)) for u in v]);t1=np.array([maths.turns(u.astype(float)) for u in p2])
 shape_pass=np.logical_and.reduce((oldarc>=.98,oldarc<=1.02,np.maximum(t1-t0,0).max(1)<=12.,t1.sum(1)<=1.25*t0.sum(1)+10.))
 last_hold=bool(final.any() or not np.all(shape_pass))
 print('ROOT RESULTS',json.dumps(dict(allow_first=allow_first,fullbad=int(final.any(1).sum()),bad_prox=int(local.any(1).sum()),fixedroot=bool(np.array_equal(p2[:,0],v[:,0])),allotherknots=bool(np.array_equal(p2[:,fixed],v[:,fixed])),native_shape_radius_exact=bool(np.array_equal(outs,p2) and np.array_equal(r2,r)),initial_prox_bad=int(proximal.any(1).sum()),counts=final.sum(0).tolist(),proxcounts=local.sum(0).tolist(),whole_arc_range=[oldarc.min(),oldarc.max()],max_added_turn_from_original=float(np.maximum(t1-t0,0).max()),shape_fail_original=int(np.sum(~shape_pass)),changed_ids=prefix[new].tolist(),max_new_shift_mm=float(stats[:,2].max()*1000),max_original_knot1_shift_mm=float(stats[:,5].max()*1000),max_changed_emergence_deg=float(stats[new,4].max()) if np.any(new) else None)),flush=True)

if last_hold:
 raise ValueError("Actual root/shaft transition is not fully clear; no full-groom trial")
