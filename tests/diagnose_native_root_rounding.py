"""Audit exact source mathematical incidence vs stored native root float32.
Never changes the follicle, renderer or gates. Reconstruct e1f752e 71 fixture.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_root_rounding.py -- /private/verified/gnm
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
import native_second_link_emergence as second
import native_midshaft_refinement as refinement
import native_root_rounding as rounding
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

# The root-only parent 0d31 contains prior 17 root corrections but NO
# later midshaft trial. Verify the actual old gate and select the extra
# 14 by independent continuous physics, not by an authored hair-ID list.
baseline=pp.copy();parent_r=actual_r.copy();assert new_gate.sum(0).tolist()==[13,6,52,53,0]
oldres=[]
for i,(p,rad) in enumerate(zip(baseline,parent_r)):
 x=continuous.inspect_continuous(triangles,surface,p,rad,root_faces[i],normals[i])
 oldres.append(x)
extra_idx=np.array([i for i,x in enumerate(oldres) if not new_gate[i].any() and x["prox_events"][2]>0 and x["radius_spans"][2]>0],dtype=np.int64)
assert prefix[extra_idx].tolist()==[384,512,610,1408,2304,3328,3456,3712,4352,6016,6144,6272,6528,6784]
q=baseline.copy();details={}
for i in extra_idx:
 z,detail=em.propose(baseline[i],parent_r[i],v[i],source_tri[i],normals[i],canonical[i])
 q[i]=z;details[int(i)]=detail
 print("EXTRA PROPOSE",int(prefix[i]),json.dumps(detail,default=lambda x:x.item()),flush=True)
changed=np.any(q!=baseline,axis=(1,2))
assert np.all(~changed|np.isin(np.arange(len(q)),extra_idx))
assert np.array_equal(q[:,0],baseline[:,0]) and np.array_equal(q[:,::12],baseline[:,::12]) and np.array_equal(q[:,12:],baseline[:,12:])
obj=pr.make_poly("Unchanged source-elevation rule on extra root rows",q,parent_r);obj.data.materials.append(sobj.data.materials[0])
after,after_r=pr.read_evaluated(obj,len(q))
assert np.array_equal(after,q) and np.array_equal(after_r,parent_r) and np.max(np.linalg.norm(after[:,0]-canonical,axis=1))<=5.e-7
after_gate=np.array([maths.inspect(surface,proxy,p,rad,n,False)[0] for p,rad,n in zip(after,after_r,normals)])

# Reproduce the exact preceding root-only extension and its one exception.
rootonly=after.copy();rr0=after_r.copy();parent_gate=after_gate.copy()
parentres=list(oldres)
for j in np.flatnonzero(changed):
 parentres[j]=continuous.inspect_continuous(triangles,surface,rootonly[j],rr0[j],root_faces[j],normals[j])
assert parent_gate.any(1).sum()==20
assert sum(row["radius_spans"][2]>0 for row in parentres)==4
assert sum(row["radius_spans"][1]==0 and row["radius_spans"][2]==0 for row in parentres)==67
found=[j for j in extra_idx if parentres[j]["radius_spans"][2]>0]
assert len(found)==1 and int(prefix[found[0]])==6528
i=found[0]
assert not parent_gate[i].any() and np.array_equal(rootonly[i],baseline[i])
candidate=rootonly.copy()
z,detail=second.propose(rootonly[i],rr0[i],v[i],source_tri[i],normals[i],canonical[i])
candidate[i]=z
print("SECOND PROPOSAL",json.dumps(detail,default=lambda x:x.item()),flush=True)
assert np.array_equal(candidate[:,0],rootonly[:,0]) and np.array_equal(candidate[:,::12],rootonly[:,::12])
assert np.array_equal(candidate[:,12:],rootonly[:,12:])
changes=np.any(candidate!=rootonly,axis=(1,2));assert int(changes.sum())<=1 and np.all(~changes|(np.arange(len(candidate))==i))
obj=pr.make_poly("Single second-link root exception diagnostic",candidate,rr0);obj.data.materials.append(sobj.data.materials[0])
p2,r2=pr.read_evaluated(obj,len(candidate))
assert np.array_equal(p2,candidate) and np.array_equal(r2,rr0)
assert np.max(np.linalg.norm(p2[:,0]-canonical,axis=1))<=5.e-7
newgate=np.array([maths.inspect(surface,proxy,p,rad,n,False)[0] for p,rad,n in zip(p2,r2,normals)])
y=continuous.inspect_continuous(triangles,surface,p2[i],r2[i],root_faces[i],normals[i])
newres=list(parentres);newres[i]=y
cert=research.all_possible_nearest_planes(proxy,p2[i,0],r2[i,0],np.min(r2[i,:25]),np.linalg.norm(p2[i,24].astype(float)-p2[i,0]))
print("SECOND ACTUAL",json.dumps(dict(id=int(prefix[i]),before=parentres[i],after=y,oldgate=parent_gate[i].tolist(),newgate=newgate[i].tolist(),extra_proxy_certificate=cert)),flush=True)

# The 31-row root-side physical result of 7f84518 is reconstructed.
# No midshaft candidate from the previous separate branch is carried over.
baseline=p2.copy();base_r=r2.copy();beforegate=newgate.copy();before_rows=list(newres)
assert sum(row["radius_spans"][2]>0 for row in before_rows)==3
assert sum(row["radius_spans"][1]==0 and row["radius_spans"][2]==0 for row in before_rows)==68
assert beforegate.any(1).sum()==20
mid_idx=np.array([k for k,row in enumerate(before_rows) if row["mid_events"][2]>0],dtype=np.int64)
assert prefix[mid_idx].tolist()==[243,5265,7679]
trial=baseline.copy()
for k in mid_idx:
 z,detail=refinement.propose(triangles,surface,baseline[k],base_r[k],v[k],normals[k],canonical[k])
 trial[k]=z
 print("MEASURED MID PROPOSE",int(prefix[k]),json.dumps(detail,default=lambda x:x.item()),flush=True)
changes=np.any(trial!=baseline,axis=(1,2))
assert np.all(~changes|np.isin(np.arange(len(trial)),mid_idx))
assert np.array_equal(trial[:,0],baseline[:,0]) and np.array_equal(trial[:,::12],baseline[:,::12])
assert np.array_equal(trial[:,:36],baseline[:,:36])
obj=pr.make_poly("Measured middle witness updated, full root physical predecessor",trial,base_r);obj.data.materials.append(sobj.data.materials[0])
after,after_r=pr.read_evaluated(obj,len(trial))
assert np.array_equal(after,trial) and np.array_equal(after_r,base_r)
assert np.max(np.linalg.norm(after[:,0]-canonical,axis=1))<=5.e-7
aftergate=np.array([maths.inspect(surface,proxy,p,rad,n,False)[0] for p,rad,n in zip(after,after_r,normals)])

assert aftergate.sum(0).tolist()==[0,0,0,39,0] and int(aftergate.any(1).sum())==20
# Read actual evaluated skin constructed through the identical Blender mesh
# entry as GnmScene, rather than treating a private source array alone as
# the rendered triangle. Neither body nor hair coordinates are modified.
from lib.gnm_scene import _make_mesh,_part_indices
skinobj=_make_mesh("RootProofSameSkin",e["body"],_part_indices(a,"skin"),None)
assert len(skinobj.modifiers)==0 and np.allclose(np.array(skinobj.matrix_world),np.eye(4),rtol=0.,atol=0.)
def get_skin(mesh):
 co=np.empty(len(mesh.vertices)*3,np.float32);mesh.vertices.foreach_get("co",co);co=co.reshape(-1,3)
 return np.stack((co[:,0],co[:,2],-co[:,1]),axis=1)
stored_skin=get_skin(skinobj.data);skin_eval=skinobj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=skin_eval.to_mesh()
actual_skin=get_skin(m)
faces_flat=np.empty(len(m.loops),np.int32);m.loops.foreach_get("vertex_index",faces_flat)
totals=np.empty(len(m.polygons),np.int32);m.polygons.foreach_get("loop_total",totals)
assert np.all(totals==3);faces_set=set(tuple(int(x) for x in f) for f in faces_flat.reshape(-1,3))
skin_eval.to_mesh_clear()
assert np.array_equal(actual_skin,e["body"]) and np.array_equal(stored_skin,e["body"])
source_bits=rounding.bit_equal(actual_skin[root_faces],e["body"][root_faces])
assert source_bits
for f in root_faces:
 verts=tuple(int(x) for x in f)
 assert verts in faces_set or (verts[1],verts[2],verts[0]) in faces_set or (verts[2],verts[0],verts[1]) in faces_set
# Direct Blender native attribute and evaluated Geometry Nodes readback.
flat=np.empty(len(obj.data.points)*3,np.float32);obj.data.attributes["position"].data.foreach_get("vector",flat)
xyz=flat.reshape(len(after),85,3)
direct_native=np.stack((xyz[:,:,0],xyz[:,:,2],-xyz[:,:,1]),axis=-1)
assert rounding.bit_equal(direct_native[:,0],after[:,0])
raw_r=np.empty(len(obj.data.points),np.float32);obj.data.attributes["radius"].data.foreach_get("value",raw_r)
assert rounding.bit_equal(raw_r.reshape(len(after),85),after_r)
assert rounding.bit_equal(trial,after) and rounding.bit_equal(after[:,0],raw.bundle.positions[:,0])
assert rounding.bit_equal(after_r,r) and rounding.bit_equal(after_r[:,::12],raw.bundle.radii)

# Reproduce the exact adaptive comb source-root arithmetic before any
# contact/shape corrections. The guide-root itself must be the actual
# posed floating source coordinate, not a nominal analytic location.
guide=raw.guide_paths
assert rounding.bit_equal(guide[:,0],actual_skin[bi.cap])
gtri=guide[bi.faces[bi.root_faces]];bary=bi.barycentric
direct_curve=np.einsum("ni,nipd->npd",bary,gtri,optimize=True)
direct_root=direct_curve[:,0].copy()
spread=np.maximum.reduce([np.linalg.norm(gtri[:,i]-gtri[:,j],axis=2) for i,j in ((0,1),(1,2),(2,0))])
divergent=np.max(spread-spread[:,:1],axis=1)>.006
replay=direct_curve.copy();bases={};offsets={}
if np.any(divergent):
 dg=gtri[divergent,np.argmax(bary[divergent],axis=1)]
 offs=replay[divergent,:1]-dg[:,:1]
 fade=np.linspace(1.,.45,guide.shape[1],dtype=np.float32)
 replay[divergent]=dg+offs*fade[None,:,None]
 for i,gb,of in zip(np.flatnonzero(divergent),dg[:,0],offs[:,0]):
  bases[int(i)]=gb;offsets[int(i)]=of
assert rounding.bit_equal(replay[:,0],raw.bundle.positions[:,0])
results=[]
for j in range(len(after)):
 t=rounding.witness(actual_skin[root_faces[j]],bary[j],direct_root[j],
                    bases.get(j),offsets.get(j),replay[j,0],after[j,0],after[j,1])
 t["id"]=int(prefix[j]);results.append(t)
 print("ROUND ROOT",json.dumps(t),flush=True)
assert sum(x["exact_normal_source_side"]<0 for x in results)==40
assert all(x["mathematical_incidence_rounded_rn"] in (-1,0,1) for x in results)
summary=dict(n=len(results),actual_negative=40,actual_positive=sum(x["exact_normal_source_side"]>0 for x in results),
 actual_exact_zero=sum(x["exact_normal_source_side"]==0 for x in results),
 normalized_exact_incidence=sum(x["math_exact_incidence"] for x in results),
 normalized_exactly_representable=sum(x["mathematical_nearest_values_exactly_representable"] for x in results),
 normalized_nearest_unique=sum(x["mathematical_nearest_unique"] for x in results),
 normalized_nearest_negative=sum(x["mathematical_incidence_rounded_rn"]<0 for x in results),
 unnormalized_nearest_negative=sum(x["unnormalized_rounded_side"]<0 for x in results),
 weight_sum_not_exact=sum(x["weight_sum_delta"]!=0 for x in results),
 divergent=sum(x["divergent"] for x in results),
 native_matches_norm_nearest=sum(x["actual_matches_normalized_nearest_bits"] for x in results),
 native_matches_raw_nearest=sum(x["actual_matches_unnormalized_nearest_bits"] for x in results),
 gamma5_pass=sum(x["float32_direct_gamma5_bound_ok"] for x in results),
 fallback_bound_pass=sum(x["float32_divergence_subadd_bound_ok"] for x in results),
 rigorous_plane_bound_pass=sum(x["rigorous_decomposition_plane_bound_ok"] for x in results),
 source_face_exact_crossings=sum(x["source_crossing_inside_finite_face"] is True for x in results),
 actual_native_root_bit_exact=rounding.bit_equal(raw.bundle.positions[:,0],after[:,0]),
 actual_render_skin_root_triangle_bit_exact=source_bits,
 all_rooted_native_positions_bit_exact=rounding.bit_equal(trial,after),
 all_native_radii_bit_exact=rounding.bit_equal(r,after_r),
 actual_skin_all_vertices_bit_exact=rounding.bit_equal(actual_skin,e["body"]),
 actual_skin_direct_eval_bit_exact=rounding.bit_equal(stored_skin,actual_skin),
 norm_math_coordinate_bound_pass=sum(x["exact_math_anchor_coordinate_within_existing_half_um"] for x in results),
 max_math_root_error_um=max(x["exact_math_anchor_error_um"] for x in results),
 known_old_gate_failing_rows=int(aftergate.any(1).sum()),known_old_gate_counts=aftergate.sum(0).tolist())
print("ROUND SUMMARY",json.dumps(summary),flush=True)

if any(x["exact_normal_source_side"]<0 for x in results) or np.any(aftergate):
    raise ValueError("Actual native root and existing contact failures remain HOLD")
