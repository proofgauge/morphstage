"""Short real native groom temporal attachment diagnosis; no physical pass.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_groom_attachment_motion.py -- FORMAL_PACK OFFICIAL_LOCAL_WEIGHTS
"""
from pathlib import Path
from dataclasses import replace
import hashlib,json,sys,time
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"));sys.path.insert(0,str(ROOT/"tests"))
from lib.gnm_io import load_gnm_asset
from lib import character,gnm_scene as gs,facial_groom as fg
from lib.scene import load_scene,validate_scene_dict
from lib.hair_strands import StrandBundle,make_native_hair_object,srgb_to_linear,hex_to_rgb
from lib.native_position_refresh_research import drop_native_refresh_object
import native_dense_curve_io as pr
import native_continuous_clearance as continuous
args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=2:raise ValueError("Pass two authorized official local inputs")
pack,weights=map(Path,args)
assert hashlib.sha256((pack/"body.bin").read_bytes()).hexdigest()=="562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf"
a=load_gnm_asset(pack);groups=a["facial_groom_groups"];official=fg.read_verified_facial_groups(weights,a)
assert len(groups)==21 and set(groups)==set(official) and all(np.array_equal(groups[k],official[k]) for k in groups)
character._ASSET=a
s=load_scene(ROOT/"presets"/"athletic_walk.json")
assert s["animation"]["clip"]=="walk_cycle"
s["render"].update(engine="cycles",format="png_seq",device="CPU")
s["character"].update(hair="short_textured",hair_present=True,hair_density=.5,hair_detail="native_strands",hair_length_m=.035,hair_color="#1e1510",
 facial_groom_detail="native_strands",beard="full")
SET={"brows":(.008,"#694B36"),"jaw":(.025,"#6A523F"),"mustache":(.015,"#9B8069")}
for reg,(length,color) in SET.items():
 s["character"]["facial_"+reg]=dict(length_m=length,color=color,density=1.,present=True)
s=validate_scene_dict(s)
FPS=24;TIMES=[i/FPS for i in range(4)]
g=gs.GnmScene();g._root=bpy.data.objects.new("Temporal attachment audit root",None);bpy.context.collection.objects.link(g._root)
REGIONS=("scalp","brows","jaw","mustache")
def resources():
 return dict(objects=len(bpy.data.objects),curves=len(bpy.data.hair_curves),materials=len(bpy.data.materials),groups=len(bpy.data.node_groups))
initial=resources()
def bits(a,b):
 return np.array_equal(np.ascontiguousarray(a,np.float32).view(np.uint32),np.ascontiguousarray(b,np.float32).view(np.uint32))
def digest(a,d):
 return hashlib.sha256(np.ascontiguousarray(a,dtype=d).tobytes()).hexdigest()
def q(x):return np.quantile(np.asarray(x,float),[0,.5,.95,1]).tolist()
def bind_signature(b):
 return tuple((name,digest(getattr(b,name),dtype)) for name,dtype in (("cap","<i4"),("faces","<i4"),("root_faces","<i4"),("strand_ids","<i4"),("barycentric","<f4"),("radius","<f4")))
# Transparent capture of the actual unmodified result from the scene entry.
real_comb=gs.build_scalp_rest_comb;capture={}
def actual_comb(*args,**kwargs):
 r=real_comb(*args,**kwargs);capture["result"]=r;return r
gs.build_scalp_rest_comb=actual_comb
trace_sizes={"scalp":(96,32),"brows":(36,8),"jaw":(48,8),"mustache":(36,8)}
samples={};history={r:[] for r in REGIONS};prev={};baseline={};dead=set();events=[];strict_previous={}
def sample(b,reg):
 order=np.argsort(b.strand_ids,kind="stable");N,B=trace_sizes[reg]
 rank=order[np.linspace(0,len(order)-1,N,dtype=np.int64)]
 ed=np.sort(np.concatenate((b.faces[:,[0,1]],b.faces[:,[1,2]],b.faces[:,[2,0]])),axis=1);u,n=np.unique(ed,axis=0,return_counts=True)
 boundary={tuple(v) for v in u[n==1].tolist()}
 border=np.array([any(tuple(sorted((int(f[i]),int(f[j])))) in boundary for i,j in ((0,1),(1,2),(2,0))) for f in b.faces],bool)
 edge=order[border[b.root_faces[order]]];assert len(edge)>0
 fringe=edge[np.linspace(0,len(edge)-1,min(B,len(edge)),dtype=np.int64)]
 rows=np.unique(np.r_[rank,fringe]);strict=np.unique(np.r_[rank[np.linspace(0,len(rank)-1,8,dtype=np.int64)],
    fringe[np.linspace(0,len(fringe)-1,min(4,len(fringe)),dtype=np.int64)]])
 assert np.isin(strict,rows).all()
 take=np.searchsorted(rows,strict)
 samples[reg]=dict(rows=rows,strict_rows=strict,strict_take=take)
 print("MOTION_SAMPLE",json.dumps(dict(region=reg,trace_n=len(rows),strict_n=len(strict),trace_ids=b.strand_ids[rows].astype(int).tolist(),
  strict_ids=b.strand_ids[strict].astype(int).tolist(),trace_digest=digest(b.strand_ids[rows],"<i4"),strict_digest=digest(b.strand_ids[strict],"<i4"))),flush=True)
def read_region(reg,e,frame):
 key="hair" if reg=="scalp" else "facial_"+reg;obj=g.objects[key]
 if reg=="scalp":
  b=g._hair_bindings[key];group=g._scalp_refresh[key];bundle=capture["result"].bundle
  assert bundle.binding is b
  nominal=.035;color=e["colors"]["hair"];gate=dict(g.hair_diagnostics[key])
 else:
  state=g._facial_runtime.states[key];b=state["binding"];group=state["position_refresh"]
  nominal,color=SET[reg];bundle=fg.build_facial_strands(a,e["rest"],e["body"],b,length_m=nominal);gate=dict(g.facial_diagnostics[key])
 n=len(b.strand_ids);assert n=={"scalp":60000,"brows":761,"jaw":6022,"mustache":559}[reg]
 if reg not in samples:sample(b,reg)
 ss=samples[reg];rows=ss["rows"]
 assert obj.parent==g._root and obj.pass_index==1 and len(obj.modifiers)==1 and obj.modifiers[0].node_group==group
 ident=(int(obj.as_pointer()),int(obj.data.as_pointer()),int(obj.data.materials[0].as_pointer()),int(obj.modifiers[0].as_pointer()),int(group.as_pointer()),id(b))
 sig=bind_signature(b)
 d=obj.data;flat=np.empty(n*8*3,np.float32);d.attributes["position"].data.foreach_get("vector",flat);x=flat.reshape(n,8,3)
 p8=np.stack((x[:,:,0],x[:,:,2],-x[:,:,1]),axis=-1);r8=np.empty(n*8,np.float32);d.attributes["radius"].data.foreach_get("value",r8);r8=r8.reshape(n,8)
 assert bits(p8,bundle.positions) and bits(r8,bundle.radii)
 p85,r85=pr.read_evaluated(obj,n);assert p85.shape==(n,85,3) and r85.shape==(n,85)
 assert np.isfinite(p85).all() and np.isfinite(r85).all() and np.all(r85>0.)
 root=p85[:,0].copy();pp=p85[rows].copy();rr=r85[rows].copy();radius_hash=digest(r85,"<f4");del p85,r85
 # Full actual native roots, all source triangles, and direct controls.
 src=b.cap[b.faces[b.root_faces]];tri=e["body"][src].astype(float);canonical=np.einsum("ni,nij->nj",b.barycentric.astype(float),tri)
 root_err=np.linalg.norm(root.astype(float)-canonical,axis=1)
 root_knot_different=np.any(root.view(np.uint32)!=p8[:,0].view(np.uint32),axis=1)
 # Native fresh initial creation uses only fixed sample *after* actual readback.
 bs=replace(b,strand_ids=b.strand_ids[rows],root_faces=b.root_faces[rows],barycentric=b.barycentric[rows],radius=b.radius[rows])
 oracle=make_native_hair_object("Current-frame plain oracle "+reg,StrandBundle(p8[rows],r8[rows],bs,len(bs.cap)),color);oracle.parent=g._root
 try:op,orr=pr.read_evaluated(oracle,len(rows))
 finally:drop_native_refresh_object(oracle)
 same_fresh=np.all(pp.view(np.uint32)==op.view(np.uint32),axis=(1,2));fresh_radius=bits(rr,orr)
 knot_match=bits(pp[:,::12],p8[rows]) and bits(rr[:,::12],r8[rows])
 # Rigid material triangle frame at each actual root. Remove local rigid
 # transport for displacement diagnosis, not as a new physical prediction.
 tri_sample=tri[rows];axis=tri_sample[:,1]-tri_sample[:,0];norm=np.cross(axis,tri_sample[:,2]-tri_sample[:,0])
 axis/=np.linalg.norm(axis,axis=1,keepdims=True);norm/=np.linalg.norm(norm,axis=1,keepdims=True)
 tan=np.cross(norm,axis);basis=np.stack((axis,tan,norm),axis=1)
 local=np.einsum("nij,npj->npi",basis,pp.astype(float)-pp[:,:1].astype(float))
 ds=np.linalg.norm(np.diff(pp.astype(float),axis=1),axis=2);arc=ds.sum(1)
 actual_color=np.asarray(next(v for v in obj.data.materials[0].node_tree.nodes if v.type=="BSDF_HAIR_PRINCIPLED").inputs["Color"].default_value,float)
 assert np.max(np.abs(actual_color-np.asarray((*srgb_to_linear(hex_to_rgb(color)),1.),float)))<=1.e-6
 div=None;comb_info=None
 if reg=="scalp":
  comb=capture["result"];gt=comb.guide_paths[b.faces[b.root_faces[rows]]]
  spread=np.maximum.reduce([np.linalg.norm(gt[:,i]-gt[:,j],axis=2) for i,j in ((0,1),(1,2),(0,2))])
  div=np.max(spread-spread[:,:1],axis=1)>.006
  comb_info=dict(guide_repaired=comb.guide_repaired_points,child_projected=comb.child_projected_points,guide_arc=[comb.guide_arc_min_ratio,comb.guide_arc_max_ratio],sample_divergent=int(div.sum()))
 hard=dict(root_over_half_um=int(np.count_nonzero(root_err>5e-7)),root_knot_mismatches=int(root_knot_different.sum()),fresh_mismatch_rows=int(np.count_nonzero(~same_fresh)),
           fresh_radius_mismatch=not fresh_radius,control_mismatch=not knot_match,collapsed_segments=int(np.count_nonzero(ds<=1.e-8)))
 row=dict(region=reg,frame=frame,curves=n,trace_n=len(rows),hard=hard,root_max_um=float(root_err.max()*1e6),
  fresh_max_abs_error_um=float(np.abs(pp.astype(float)-op).max()*1e6),arc_mm=q(arc*1e3),
  step_mm=q(ds.ravel()*1e3),gate=gate,comb_info=comb_info,color=actual_color.tolist())
 if reg in baseline:
  same_identity=ident==baseline[reg]["identity"];same_bind=sig==baseline[reg]["binding"]
  same_radii=radius_hash==baseline[reg]["radii"];row.update(same_identity=same_identity,same_binding=same_bind,same_all_native_radii=same_radii)
  hard.update(identity_changed=not same_identity,binding_changed=not same_bind,radii_changed=not same_radii)
 else:baseline[reg]=dict(identity=ident,binding=sig,radii=radius_hash)
 if reg in prev:
  old=prev[reg];rootdelta=canonical-old["canon"]
  root_follow=np.linalg.norm((root.astype(float)-old["root"].astype(float))-rootdelta,axis=1)
  localdelta=np.linalg.norm(local-old["local"],axis=2);when=np.unravel_index(int(np.argmax(localdelta)),localdelta.shape)
  movement=np.linalg.norm(rootdelta,axis=1);actual_delta=np.linalg.norm(pp.astype(float)-old["p"].astype(float),axis=2)
  same_old=np.all(pp.view(np.uint32)==old["p"].view(np.uint32),axis=(1,2))
  row.update(root_motion_mm=q(movement*1e3),root_follow_residual_um=q(root_follow*1e6),shaft_local_step_mm=q(localdelta[:,1:].ravel()*1e3),
      shaft_actual_step_mm=q(actual_delta[:,1:].ravel()*1e3),arc_ratio=q(arc/old["arc"]),
      max_local=dict(id=int(b.strand_ids[rows[when[0]]]),point=int(when[1]),mm=float(localdelta[when]*1e3),arc_fraction=float(np.sum(ds[when[0],:when[1]])/arc[when[0]])),
      exact_old_native_rows=int(same_old.sum()))
  hard["root_follow_over_1um"]=int(np.count_nonzero(root_follow>1e-6))
  if div is not None:
   flips=div!=old["div"];row["comb_info"].update(divergent_flips=int(flips.sum()),max_local_id_flipped=bool(flips[when[0]]),
      max_local_flip_mm=float(localdelta[flips].max()*1e3) if np.any(flips) else None,
      max_local_nonflip_mm=float(localdelta[~flips].max()*1e3) if np.any(~flips) else None)
 prev[reg]=dict(canon=canonical,root=root,p=pp,local=local,arc=arc,div=div)
 history[reg].append(row)
 print("MOTION_REGION",json.dumps(row),flush=True)
 take=ss["strict_take"];strict=ss["strict_rows"]
 return dict(region=reg,p=pp[take],r=rr[take],source=src[strict],canon=canonical[strict],ids=b.strand_ids[strict],row=row)
def physical(frame,e,snapshots):
 if not snapshots:return
 body=e["body"];ps=np.concatenate([x["p"] for x in snapshots]);rs=np.concatenate([x["r"] for x in snapshots])
 faces=np.concatenate([x["source"] for x in snapshots]);can=np.concatenate([x["canon"] for x in snapshots]);ids=np.concatenate([x["ids"] for x in snapshots])
 regs=[x["region"] for x in snapshots for _ in x["ids"]]
 # Existing exact native tessellation span proof; this temporary POLY is
 # audit-only, never visible output or a substitution for native curves.
 poly=pr.make_poly("Temporal exact native tessellation audit",ps,rs);data=poly.data;ng=poly.modifiers[0].node_group
 try:
  p,r=pr.read_evaluated(poly,len(ps));assert bits(p,ps) and bits(r,rs)
 finally:
  bpy.data.objects.remove(poly,do_unlink=True)
  if data.users==0:bpy.data.hair_curves.remove(data)
  if ng.users==0:bpy.data.node_groups.remove(ng)
 allfaces=np.asarray(a["indices"],np.int64).reshape(-1,3)
 sm=np.asarray(a["masks"]["skin"],bool);skin=allfaces[sm[allfaces].all(1)]
 bound=p.astype(float).reshape(-1,3);guard=.024+float(r.max())+continuous.EPS+continuous.numeric_margin(bound)
 tri=body[skin];lo=bound.min(0)-guard;hi=bound.max(0)+guard
 use=skin[np.all((tri.min(1)<=hi)&(tri.max(1)>=lo),axis=1)];mask=np.ones(len(body),bool)
 def small(f):return dict(indices=np.ascontiguousarray(f,dtype=np.int64).ravel(),masks={"head":mask,"skin":mask})
 T=continuous.ActualTriangles(small(use),body)
 class Proxy:
  def __init__(self):self.tree=BVHTree.FromPolygons(np.asarray(body).tolist(),use.tolist(),all_triangles=True,epsilon=0.)
  def gap(self,x):
   xx=Vector(x);co,n,_ix,d=self.tree.find_nearest(xx,.024)
   if co is None:return None,float("inf"),.024
   return np.asarray(n,float),float((xx-co).dot(n)),float(d)
 proxy=Proxy()
 om=fg._group(groups,"mouth_sock","upper_lip","lower_lip");oral=allfaces[om[allfaces].all(1)]
 cornea=np.asarray(a["parts"]["cornea"],np.int64).reshape(-1,3)
 extra={name:continuous.ActualTriangles(small(f),body) for name,f in (("oral",oral),("cornea",cornea))}
 names={"safe":0,"uncertain":1,"collision":2}
 def extras(x,y):
  out={}
  for name,S in extra.items():
   counts=np.zeros(3,int);hits=0
   for j in range(1,len(x)):
    tag,_,_=S.span(x[j-1],x[j],y[j-1],y[j]);counts[names[tag]]+=1
    if tag!="safe":hits+=int(bool(S.root_hits(x[j-1],x[j])))
   out[name]=dict(radius_spans=counts.tolist(),centerline_hits=hits)
  return out
 measurements=[]
 for i,(reg,id0) in enumerate(zip(regs,ids)):
  xi,ri,face=p[i],r[i],faces[i];root_error=np.linalg.norm(xi[0].astype(float)-can[i])
  if root_error>5.e-7:
   measurements.append(dict(region=reg,id=int(id0),unknown="root canonical bound failed"));continue
  tri=body[face].astype(float);normal=np.cross(tri[1]-tri[0],tri[2]-tri[0]);normal/=np.linalg.norm(normal)
  try:z=continuous.inspect_continuous(T,proxy,xi,ri,face,normal);ex=extras(xi,ri)
  except ValueError as err:
   measurements.append(dict(region=reg,id=int(id0),unknown=str(err)));continue
  d=dict(region=reg,id=int(id0),strict_HOLD=continuous.continuous_hold(z),radius_spans=z["radius_spans"],prox_events=z["prox_events"],mid_events=z["mid_events"],
   root_source_status=z["root_source_status"],root_crossings=z["root_storage_crossings_um"],root_other_hits=len(z["root_other_hits"]),
   centerline_uncertain=z["centerline_uncertain"],centerline_hits=z["centerline_intersection_spans"],negative_dense_signed=z["negative_dense_signed"],
   first_bad=z["first_bad"],worst=z["worst"],extra=ex)
  old=strict_previous.get((reg,int(id0)))
  if old and "radius_spans" in old:
   d["definite_span_delta_previous"]=d["radius_spans"][2]-old["radius_spans"][2]
  strict_previous[(reg,int(id0))]=d
  measurements.append(d)
 print("MOTION_FINITE",json.dumps(dict(frame=frame,skin_all=len(skin),skin_candidates=len(use),cornea_faces=len(cornea),oral_faces=len(oral),
   results=measurements)),flush=True)
try:
 for frame,t in enumerate(TIMES):
  e=character.evaluate_character(s,t);assert e["asset"] is a and len(e["hair"])==len(e["beard"])==0
  print("MOTION_FRAME",json.dumps(dict(frame=frame,t=t,wind=np.asarray(e["wind_force"],float).tolist(),body_digest=digest(e["body"],"<f4"))),flush=True)
  if "scalp" not in dead:
   capture.clear()
   try:g._sync_scalp(e)
   except ValueError as err:
    print("MOTION_OLD_SCALP_GATE_HOLD",json.dumps(dict(frame=frame,error=str(err))),flush=True)
    g._drop_scalp("hair");dead.add("scalp");events.append(dict(region="scalp",frame=frame,error=str(err)))
  if "face" not in dead:
   try:g._sync_face(e)
   except ValueError as err:
    print("MOTION_OLD_FACE_GATE_HOLD",json.dumps(dict(frame=frame,error=str(err))),flush=True)
    dead.add("face");events.append(dict(region="face",frame=frame,error=str(err)))
  snapshots=[]
  for reg in REGIONS:
   if (reg=="scalp" and "scalp" in dead) or (reg!="scalp" and "face" in dead):continue
   snapshots.append(read_region(reg,e,frame))
  physical(frame,e,snapshots)
 print("MOTION_DIAGNOSIS_COMPLETE",json.dumps(dict(frames=TIMES,available={r:len(v) for r,v in history.items()},old_gate_HOLD=events,
    no_full120k=True,no_between_frame_certificate=True,no_artistic_acceptance=True)),flush=True)
finally:
 gs.build_scalp_rest_comb=real_comb
 g._drop_scalp("hair")
 for key in tuple(g._facial_runtime.states):g._facial_runtime.drop(key,g.objects)
 assert not g.objects and not g._hair_bindings and not g._scalp_refresh and not g._facial_runtime.states and resources()==initial
 print("MOTION_CLEANUP",json.dumps(dict(initial=initial,final=resources())),flush=True)
