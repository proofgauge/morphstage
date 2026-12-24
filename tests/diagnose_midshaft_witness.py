"""One actual middle-shaft contact candidate; prior root evidence remains fixed.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_midshaft_witness.py -- /private/verified/gnm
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
import native_root_support_math as research
import native_source_emergence as em
import native_midshaft_witness as middle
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
o=pr.make_poly("Physically assessed predecessor",dense,r);o.data.materials.append(sobj.data.materials[0]);oldnative,rr=pr.read_evaluated(o,len(dense))
assert np.array_equal(oldnative,dense) and np.array_equal(rr,r) and np.array_equal(oldnative[:,0],v[:,0])
old_gate=np.array([maths.inspect(surface,proxy,p,rad,n,False)[0] for p,rad,n in zip(oldnative,rr,normals)])
prox_gate=np.array([maths.inspect(surface,proxy,p[:25],rad[:25],n,False)[0] for p,rad,n in zip(oldnative,rr,normals)])
assert old_gate.sum(0).tolist()==[13,6,70,61,0] and prox_gate.sum(0).tolist()==[0,0,18,43,0]
triangles=continuous.ActualTriangles(a,e['body']);assert np.array_equal(triangles.faces,surface.faces)
root_faces=bi.cap[bi.faces[bi.root_faces]]
source_tri=np.asarray(e['body'][root_faces],float)
canonical=np.einsum('ni,nij->nj',bi.barycentric.astype(float),source_tri)
assert np.max(np.linalg.norm(oldnative[:,0]-canonical,axis=1))<=5.e-7
assert np.allclose(np.linalg.norm(normals,axis=1),1.,rtol=0.,atol=1.e-9)
target_idx=np.flatnonzero(prox_gate.any(1));assert len(target_idx)==17
candidate=oldnative.copy();details={}
for i in target_idx:
 q,detail=em.propose(oldnative[i],rr[i],v[i],source_tri[i],normals[i],canonical[i])
 candidate[i]=q;details[int(i)]=detail
 print("PROPOSAL",int(prefix[i]),json.dumps(detail,default=lambda x:x.item()),flush=True)
assert np.array_equal(candidate[:,0],oldnative[:,0]) and np.array_equal(candidate[:,12:],oldnative[:,12:])
assert np.array_equal(candidate[:,::12],oldnative[:,::12])
obj=pr.make_poly("One source-elevation transition candidate",candidate,rr);obj.data.materials.append(sobj.data.materials[0])
pp,actual_r=pr.read_evaluated(obj,len(candidate))
assert np.array_equal(pp,candidate) and np.array_equal(actual_r,rr)
assert np.max(np.linalg.norm(pp[:,0]-canonical,axis=1))<=5.e-7
new_gate=np.array([maths.inspect(surface,proxy,p,rad,n,False)[0] for p,rad,n in zip(pp,actual_r,normals)])

# The completed prior source-elevation stage was reproduced, not modified.
baseline=pp.copy();base_r=actual_r.copy()
assert new_gate.sum(0).tolist()==[13,6,52,53,0]
mid_idx=np.flatnonzero(new_gate.any(1)&~prox_gate.any(1))
assert prefix[mid_idx].tolist()==[243,5265,7679]
q=baseline.copy();proposed={}
for i in mid_idx:
 z,detail=middle.propose(triangles,surface,baseline[i],base_r[i],v[i],normals[i],canonical[i])
 q[i]=z;proposed[int(i)]=detail
 print("MID PROPOSE",int(prefix[i]),json.dumps(detail,default=lambda x:x.item()),flush=True)
changed=np.any(q!=baseline,axis=(1,2))
assert np.array_equal(q[:,0],baseline[:,0]) and np.array_equal(q[:,::12],baseline[:,::12])
assert np.array_equal(q[:,:36],baseline[:,:36])
assert np.all(~changed|np.isin(np.arange(len(q)),mid_idx))
obj=pr.make_poly("One actual midshaft witness correction",q,base_r);obj.data.materials.append(sobj.data.materials[0])
after,after_r=pr.read_evaluated(obj,len(q))
assert np.array_equal(after,q) and np.array_equal(after_r,base_r) and np.max(np.linalg.norm(after[:,0]-canonical,axis=1))<=5.e-7
after_gate=np.array([maths.inspect(surface,proxy,p,r,n,False)[0] for p,r,n in zip(after,after_r,normals)])
oldres=[];newres=[]
for i,(p,rad) in enumerate(zip(baseline,base_r)):
 x=continuous.inspect_continuous(triangles,surface,p,rad,root_faces[i],normals[i])
 if changed[i]:
  y=continuous.inspect_continuous(triangles,surface,after[i],after_r[i],root_faces[i],normals[i])
 else:y=x
 oldres.append(x);newres.append(y)
 if i in mid_idx:
  print("MID ACTUAL",int(prefix[i]),json.dumps(dict(before=x,after=y,oldgate=new_gate[i].tolist(),newgate=after_gate[i].tolist())),flush=True)
def summarize(rows,ids):
 x=[rows[i] for i in ids]
 return dict(n=len(x),radius_clear=int(sum(y["radius_spans"][1]==0 and y["radius_spans"][2]==0 for y in x)),
   radius_collision=int(sum(y["radius_spans"][2]>0 for y in x)),
   radius_spans=np.array([y["radius_spans"] for y in x]).sum(0).tolist(),
   strict_HOLD=int(sum(continuous.continuous_hold(y) for y in x)),
   root_HOLD=int(sum(y["root_source_status"]!="outward" or bool(y["root_storage_crossings_um"]) or bool(y["root_other_hits"]) for y in x)),
   center_intersection_rows=int(sum(y["centerline_intersection_spans"]>0 for y in x)),
   center_negative_rows=int(sum(y["negative_dense_signed"]>0 for y in x)))
beforestats=summarize(oldres,np.arange(len(q)))
assert beforestats['radius_clear']==54 and beforestats['radius_collision']==17
print("MID RESULT",json.dumps(dict(target_before=summarize(oldres,mid_idx),target_after=summarize(newres,mid_idx),
   all_before=beforestats,all_after=summarize(newres,np.arange(len(q))),
   old_gate_counts=new_gate.sum(0).tolist(),candidate_gate_counts=after_gate.sum(0).tolist(),
   old_fail_rows=int(new_gate.any(1).sum()),new_fail_rows=int(after_gate.any(1).sum()),
   target_gate_before=new_gate[mid_idx].sum(0).tolist(),target_gate_after=after_gate[mid_idx].sum(0).tolist(),
   changed=int(changed.sum()),all_root_and_radii_knots_exact=True,root_error_max_um=float(np.max(np.linalg.norm(after[:,0]-canonical,axis=1))*1e6),
   preexisting_proxy_conflict_rows=17)),flush=True)

if np.any(after_gate) or any(continuous.continuous_hold(y) for y in newres):
    raise ValueError("Old or hardened continuous contact unresolved: HOLD")
