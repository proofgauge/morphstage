"""Pinned PR18 scalp one-condition native evaluated-position diagnosis.
Blender 4.3.2 CPU, official local source; no physical contact acceptance.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_shared_scalp_refresh.py -- FORMAL_PACK baseline|candidate
"""
from pathlib import Path
from dataclasses import replace
from time import perf_counter
import hashlib,json,sys
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"));sys.path.insert(0,str(ROOT/"tests"))
from lib.gnm_io import load_gnm_asset
from lib import character
from lib.scene import load_scene,validate_scene_dict
from lib.gnm_scene import GnmScene
from lib.hair_strands import StrandBundle,make_native_hair_object,srgb_to_linear,hex_to_rgb
import native_dense_curve_io as pr
args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=2 or args[1] not in ("baseline","candidate"):raise ValueError("Pass authorized official local pack and baseline|candidate mode")
pack,mode=Path(args[0]),args[1]
assert hashlib.sha256((pack/"body.bin").read_bytes()).hexdigest()=="562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf"
a=load_gnm_asset(pack);character._ASSET=a
assert a["manifest"]["sourceWeightsSha256"]=="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
assert len(a["facial_groom_groups"])==21
def bits(a,b):
 return bool(np.array_equal(np.ascontiguousarray(a,dtype=np.float32).view(np.uint32),np.ascontiguousarray(b,dtype=np.float32).view(np.uint32)))
def scene(length,color,present=True):
 s=load_scene(ROOT/"presets"/"athletic_walk.json")
 s["animation"]["clip"]="idle"
 s["render"].update(engine="cycles",format="png_seq",device="CPU")
 s["character"].update(hair="short_textured",hair_present=present,hair_density=.5,hair_detail="native_strands",hair_length_m=length,hair_color=color,
                      facial_groom_detail="legacy")
 return validate_scene_dict(s)
e0=character.evaluate_character(scene(.035,"#1e1510"),0.)
e1=character.evaluate_character(scene(.070,"#694b36"),0.)
assert e0["asset"] is a is e1["asset"] and bits(e0["body"],e1["body"]) and bits(e0["rest"],e1["rest"])
assert bits(e0["wind_force"],e1["wind_force"]) and len(e0["hair"])==0==len(e1["hair"])
g=GnmScene();g._root=bpy.data.objects.new("Scalp audit actor root",None);bpy.context.collection.objects.link(g._root)
def resources():
 return dict(objects=len(bpy.data.objects),curves=len(bpy.data.hair_curves),materials=len(bpy.data.materials),groups=len(bpy.data.node_groups))
initial=resources()
print("RUN",json.dumps(dict(mode=mode,blender=bpy.app.version_string,body_sha="562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf",density=.5,nominal_m=[.035,.07],same_asset_and_body=True)),flush=True)
def sync(e):
 t=perf_counter();g._sync_scalp(e);return perf_counter()-t
try: t0=sync(e0)
except ValueError as err:
 print("OLD_CONTROL_GATE_REFERENCE_HOLD",str(err),flush=True);raise
obj=g.objects["hair"];b=g._hair_bindings["hair"];count=len(b.strand_ids)
assert count==60000 and len(obj.data.curves)==count and len(obj.data.points)==count*8
assert obj.parent==g._root and obj.pass_index==1
assert len(obj.modifiers)==(1 if mode=="candidate" else 0)
def identity():
 o=g.objects["hair"];d=o.data
 return (int(o.as_pointer()),int(d.as_pointer()),int(d.materials[0].as_pointer()),
         id(g._hair_bindings["hair"]),
         tuple((int(m.as_pointer()),int(m.node_group.as_pointer())) for m in o.modifiers))
old_id=identity();active=resources()
assert active["objects"]==initial["objects"]+1 and active["curves"]==initial["curves"]+1 and active["materials"]==initial["materials"]+1
assert active["groups"]==initial["groups"]+(1 if mode=="candidate" else 0)
# Predeclare a fixed area-ID stratified + source cap boundary sample before new
# native update or curve-contact inspection. No selection by a later failure.
order=np.argsort(b.strand_ids,kind="stable")
rank=order[np.linspace(0,count-1,96,dtype=np.int64)]
edges=np.sort(np.concatenate((b.faces[:,[0,1]],b.faces[:,[1,2]],b.faces[:,[2,0]])),axis=1)
unique,number=np.unique(edges,axis=0,return_counts=True)
boundary={tuple(v) for v in unique[number==1].tolist()}
border=np.array([any(tuple(sorted((int(f[i]),int(f[j])))) in boundary for i,j in ((0,1),(1,2),(2,0))) for f in b.faces],bool)
fringe=order[border[b.root_faces[order]]]
assert len(fringe)>0
fringe=fringe[np.linspace(0,len(fringe)-1,min(32,len(fringe)),dtype=np.int64)]
rows=np.unique(np.r_[rank,fringe]);ids=b.strand_ids[rows]
print("SAMPLE",json.dumps(dict(n=len(rows),rank_n=len(rank),boundary_n=len(fringe),ids=ids.astype(int).tolist(),root_faces=b.root_faces[rows].astype(int).tolist(),
 digest=hashlib.sha256(np.ascontiguousarray(ids,dtype="<i4").tobytes()).hexdigest())),flush=True)
def shader_color(o,e):
 c=next(n for n in o.data.materials[0].node_tree.nodes if n.type=="BSDF_HAIR_PRINCIPLED").inputs["Color"].default_value
 want=np.asarray((*srgb_to_linear(hex_to_rgb(e["colors"]["hair"])),1.),float)
 assert np.max(np.abs(np.asarray(c,float)-want))<=1.e-6
 return list(c)
def read(e):
 o=g.objects["hair"];d=o.data
 p=np.empty(count*8*3,np.float32);d.attributes["position"].data.foreach_get("vector",p)
 z=p.reshape(count,8,3);p=np.stack((z[:,:,0],z[:,:,2],-z[:,:,1]),axis=-1)
 r=np.empty(count*8,np.float32);d.attributes["radius"].data.foreach_get("value",r);r=r.reshape(count,8)
 src=b.cap[b.faces[b.root_faces]];tri=e["body"][src].astype(float)
 canonical=np.einsum("ni,nij->nj",b.barycentric.astype(float),tri)
 errors=np.linalg.norm(p[:,0].astype(float)-canonical,axis=1)
 assert errors.max()<=5e-7
 p85,r85=pr.read_evaluated(o,count)
 assert p85.shape==(count,85,3) and r85.shape==(count,85)
 # Select only *after* full native evaluation; thinning geometry before
 # evaluation could invalidate caches and mask stale curves.
 q=p85[rows].copy();rq=r85[rows].copy();del p85,r85
 assert np.isfinite(q).all() and np.isfinite(rq).all()
 arc=np.linalg.norm(np.diff(q.astype(float),axis=1),axis=2).sum(1)
 control_arc=np.linalg.norm(np.diff(p[rows].astype(float),axis=1),axis=2).sum(1)
 return dict(p=p,r=r,q=q,rq=rq,arc=arc,control_arc=control_arc,root_max_um=float(errors.max()*1e6),color=shader_color(o,e),
             diag=dict(g.hair_diagnostics["hair"]),knots=bits(q[:,::12],p[rows]) and bits(rq[:,::12],r[rows]))
old=read(e0);assert old["knots"]
print("REFERENCE",json.dumps(dict(root_max_um=old["root_max_um"],color=old["color"],gate=old["diag"],seconds=t0)),flush=True)
before_ids=b.strand_ids.copy();before_faces=b.root_faces.copy();before_bary=b.barycentric.copy();before_radius=b.radius.copy()
try:t1=sync(e1)
except ValueError as err:
 print("OLD_CONTROL_GATE_MEDIUM_HOLD",str(err),flush=True);raise
new=read(e1);assert identity()==old_id and resources()==active
assert b is g._hair_bindings["hair"] and np.array_equal(b.strand_ids,before_ids) and np.array_equal(b.root_faces,before_faces)
assert bits(b.barycentric,before_bary) and bits(b.radius,before_radius) and bits(old["r"],new["r"]) and bits(old["rq"],new["rq"])
assert not bits(old["p"],new["p"]) and old["color"]!=new["color"]
# Direct plain native subset oracle from the *actual new authored* current
# sample. It is not a runtime fallback and does not replace the full object.
bs=replace(b,strand_ids=b.strand_ids[rows],root_faces=b.root_faces[rows],barycentric=b.barycentric[rows],radius=b.radius[rows])
oracle=make_native_hair_object("Independent plain native sample oracle",StrandBundle(new["p"][rows],new["r"][rows],bs,len(bs.cap)),e1["colors"]["hair"])
oracle.parent=g._root;oracle.pass_index=1
try:
 fq,fr=pr.read_evaluated(oracle,len(rows))
 assert bits(fq[:,::12],new["p"][rows]) and bits(fr[:,::12],new["r"][rows])
 assert bits(fr,new["rq"]) and shader_color(oracle,e1)==new["color"]
finally:
 data=oracle.data;mat=data.materials[0];bpy.data.objects.remove(oracle,do_unlink=True)
 if data.users==0:bpy.data.hair_curves.remove(data)
 if mat.users==0:bpy.data.materials.remove(mat)
assert resources()==active and identity()==old_id
root_old=old["p"][:,0];root_new=new["p"][:,0]
root_changed=np.any(root_old.view(np.uint32)!=root_new.view(np.uint32),axis=1)
root_drift=np.linalg.norm(root_old.astype(float)-root_new.astype(float),axis=1)
root_sample_diff=root_changed[rows]
old_q,new_q=old["q"],new["q"]
same_old=np.all(old_q.view(np.uint32)==new_q.view(np.uint32),axis=(1,2))
same_fresh=np.all(fq.view(np.uint32)==new_q.view(np.uint32),axis=(1,2))
oracle_arc=np.linalg.norm(np.diff(fq.astype(float),axis=1),axis=2).sum(1)
def stats(x):return np.quantile(x,[0,.25,.5,.95,1]).tolist()
res=dict(sample_n=len(rows),all_same_object_data_material_binding=True,source_ID_bary_radius_bits_same=True,all_authored_radii_exact=True,
 sample_native_radii_exact=True,full_control_root_bit_changed=int(root_changed.sum()),sample_control_root_bit_changed=int(root_sample_diff.sum()),
 max_source_root_drift_nm=float(root_drift.max()*1e9),root_canonical_max_um=[old["root_max_um"],new["root_max_um"]],
 sample_eval85_same_old_rows=int(same_old.sum()),sample_eval85_same_fresh_rows=int(same_fresh.sum()),sample_eval85_matches_new_authored_knots=bool(new["knots"]),
 sample_eval85_max_absolute_knot_error_mm=float(np.abs(new["q"][:,::12].astype(float)-new["p"][rows]).max()*1e3),
 sample_eval85_max_absolute_fresh_error_mm=float(np.abs(new["q"].astype(float)-fq).max()*1e3),
 sample_actual_arc_old_mm=stats(old["arc"]*1e3),sample_actual_arc_new_mm=stats(new["arc"]*1e3),sample_oracle_arc_new_mm=stats(oracle_arc*1e3),
 sample_actual_arc_ratio=stats(new["arc"]/old["arc"]),sample_oracle_arc_ratio=stats(oracle_arc/old["arc"]),
 old_color=old["color"],new_color=new["color"],same_source_body=True,old_gate_reference=old["diag"],old_gate_medium=new["diag"],sync_seconds=[t0,t1],
 fixed_sample_digest=hashlib.sha256(np.ascontiguousarray(ids,dtype="<i4").tobytes()).hexdigest(),native_source_curves=count)
print("LIVE_SAMPLE",json.dumps(res),flush=True)
if mode=="baseline":
 if not same_fresh.all() and same_old.all() and not new["knots"]:print("ACTUAL_NATIVE_STALE_REPRODUCED",flush=True)
 elif same_fresh.all() and new["knots"]:print("ACTUAL_NATIVE_UPDATE_ALREADY_CORRECT",flush=True)
 else:raise ValueError("Unknown mixed live state; HOLD")
else:
 assert same_fresh.all() and not same_old.any() and new["knots"]
 print("CANDIDATE_LIFECYCLE_PASS_ONLY",flush=True)
# Removal of the owned native object at the same controls. No new length or
# density, no further update, and no face or body mesh construction.
off=character.evaluate_character(scene(.070,"#694b36",False),0.)
assert bits(off["body"],e1["body"]);sync(off)
assert not g.objects and not g._hair_bindings and resources()==initial
if mode=="candidate":assert not g._scalp_refresh
print("CLEANUP",json.dumps(dict(initial=initial,active=active,final=resources())),flush=True)
print("PHYSICAL_CONTACT_HOLD","unchanged local 8-control proxy only; no continuous finite skin/all120k or visual/motion acceptance",flush=True)
