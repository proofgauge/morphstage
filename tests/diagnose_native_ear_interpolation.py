"""Same fixed 163 roots, native interpolation root-cause audit. Research only.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_ear_interpolation.py -- FORMAL_RUNTIME_PACK PRIOR_CALIBRATED_PACK PINNED_LOCAL_WEIGHTS
The 8-knot polyline is a counterfactual diagnosis, never accepted as production geometry.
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


# Classification only; no polyline replacement candidate.
b=subset(new)
result=cm.build_scalp_rest_comb(source,e["rest"],e["body"],binding=b,style="short_textured",length_m=.10,wind=e["wind_force"])
proof=ct.correct_native_triangle_contact(source,e["body"],result.bundle)
assert proof.accepted and proof.checked_strands==163 and proof.requested_strands==163
control_p=np.asarray(proof.bundle.positions,np.float32);control_r=np.asarray(proof.bundle.radii,np.float32)
hair=make_native_hair_object("Actual native 163 root-cause baseline",proof.bundle,"#24190f")
native_p,native_r=pr.read_evaluated(hair,len(ids))
assert native_p.shape==(163,85,3) and bit_equal(native_p[:,::12],control_p) and bit_equal(native_r[:,::12],control_r)
dense_obj=pr.make_poly("Exact finite evaluation test geometry",native_p,native_r)
p,r=pr.read_evaluated(dense_obj,len(ids))
assert bit_equal(p,native_p) and bit_equal(r,native_r)
rootfaces=b.cap[b.faces[b.root_faces]]
tri=e["body"][rootfaces].astype(float)
normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);normals/=np.linalg.norm(normals,axis=1,keepdims=True)
canonical=np.einsum("ni,nij->nj",b.barycentric.astype(float),tri)
assert np.max(np.linalg.norm(p[:,0]-canonical,axis=1))<=5.e-7
assert bit_equal(p[:,0],control_p[:,0]) and bit_equal(r[:,0],control_r[:,0])
surface=ct.TriangleSurface(source,e["body"]);proxy=cm.HeadSurface(source,e["body"],b.cap)
class Traced(continuous.ActualTriangles):
 def span(self,p,q,r0,r1):
  out=super().span(p,q,r0,r1)
  if self.record and max(r0,r1)>0.:self.events.append((np.array(p),np.array(q),float(r0),float(r1),out))
  return out
 def __init__(self,*args):
  super().__init__(*args);self.record=False;self.events=[]
T=Traced(source,e["body"])
assert np.array_equal(T.faces,surface.faces)
def eval_trace(x,y,j):
 T.events=[];T.record=True
 try: row=continuous.inspect_continuous(T,surface,x,y,rootfaces[j],normals[j])
 finally:T.record=False
 ds=np.linalg.norm(np.diff(x.astype(float),axis=0),axis=1)
 arc=np.r_[0.,np.cumsum(ds)];s=2.*float(y[0])
 links=np.where(arc[1:]>s)[0]
 assert len(T.events)==len(links)
 return row,list(zip(links,T.events)),arc
def catmull(x,duplicate=True):
 q=x.astype(float)
 padded=np.concatenate(((q[:,0:1] if duplicate else 2*q[:,0:1]-q[:,1:2]),q,(q[:,-1:] if duplicate else 2*q[:,-1:]-q[:,-2:-1])),axis=1)
 out=[]
 for k in range(7):
  a,b,c,d=[padded[:,i:i+1] for i in range(k,k+4)]
  for t in np.arange(12)/12.:
   out.append(.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
 return np.concatenate(out+[q[:,-1:]],axis=1)
def linear(x):
 q=x.astype(float)
 return np.concatenate([q[:,k:k+1]*(1.-u)+q[:,k+1:k+2]*u for k in range(7) for u in np.arange(12)/12.]+[q[:,-1:]],axis=1)
def quant(v):
 return np.quantile(v,[0,.25,.5,.95,1.]).tolist() if len(v) else []
lin_p=linear(control_p);lin_r=linear(control_r)
print("INTERPOLATION",json.dumps(dict(pos_duplicate_error_um_max=float(np.linalg.norm(p.astype(float)-catmull(control_p),axis=2).max()*1.e6),
 pos_extrapolate_error_um_max=float(np.linalg.norm(p.astype(float)-catmull(control_p,False),axis=2).max()*1.e6),
 radius_duplicate_error_um_max=float(np.abs(r.astype(float)-catmull(control_r)).max()*1.e6),
 radius_extrapolate_error_um_max=float(np.abs(r.astype(float)-catmull(control_r,False)).max()*1.e6),
 radius_linear_error_um_max=float(np.abs(r.astype(float)-lin_r).max()*1.e6),
 radius_native_minus_linear_um=quant((r.astype(float)-lin_r).flatten()*1.e6),
 position_native_minus_linear_um=quant(np.linalg.norm(p.astype(float)-lin_p,axis=2).flatten()*1.e6))),flush=True)
def angle(v,n):
 return float(np.degrees(np.arcsin(np.clip(np.dot(v,n)/np.linalg.norm(v),-1.,1.))))
def nearest(p):
 co,n,ix,d=surface.tree.find_nearest(surface.Vector(p),.024)
 if co is None:return None,None,None
 return np.asarray(n,dtype=float),float(d),int(ix)
rows=[]
events=[]
for j in range(len(ids)):
 cp,cr=control_p[j],control_r[j]
 np_,nr=p[j],r[j]
 c_row,c_trace,c_arc=eval_trace(cp,cr,j)
 n_row,n_trace,n_arc=eval_trace(np_,nr,j)
 old_c=maths.inspect(surface,proxy,cp,cr,normals[j],False)[0]
 old_n=maths.inspect(surface,proxy,np_,nr,normals[j],False)[0]
 root_angle_c=angle(cp[1].astype(float)-cp[0],normals[j]);root_angle_n=angle(np_[1].astype(float)-np_[0],normals[j])
 rows.append(dict(control=c_row,native=n_row,old_c=old_c.tolist(),old_n=old_n.tolist(),
    root_angle_control=root_angle_c,root_angle_native=root_angle_n,root_angle_change=root_angle_n-root_angle_c,
    radius_root_um=float(cr[0]*1e6),control_arclength_mm=float(c_arc[-1]*1e3),native_arclength_mm=float(n_arc[-1]*1e3)))
 for li,(a0,a1,r0,r1,(tag,t,g)) in n_trace:
  if tag=="safe":continue
  if t is None:raise ValueError("Non-safe event without minimizing witness")
  seglen=n_arc[li+1]-n_arc[li];start=max(0.,min(1.,(2.*float(nr[0])-n_arc[li])/seglen))
  u=start+(1.-start)*t;k=int(li//12);f=(li%12+u)/12.
  x=a0+(a1-a0)*t;ra=r0+(r1-r0)*t
  chord=cp[k].astype(float)*(1.-f)+cp[k+1].astype(float)*f
  radius=float(cr[k])*(1.-f)+float(cr[k+1])*f
  s_n=n_arc[li]+u*seglen;s_c=c_arc[k]+f*(c_arc[k+1]-c_arc[k])
  # Counterfactual witness uses same native parameter, not a production
  # substitution; if control witness lies in its own root exemption mark it.
  lin_tag,_,lin_gap=T.span(chord,chord,radius,radius)
  nlinear_tag,_,nlinear_gap=T.span(x,x,radius,radius)
  tangent_n=np_[li+1].astype(float)-np_[li];tangent_c=cp[k+1].astype(float)-cp[k]
  normal,dist,face_ix=nearest(x)
  if normal is None:raise ValueError("Actual collision missing BVH neighborhood, HOLD")
  record=dict(row=j,k=k,li=int(li),tag=tag,s_mm=float(s_n*1e3),control_s_mm=float(s_c*1e3),
      at_boundary=bool(abs(s_n-2.*float(nr[0]))<=1.e-10),
      control_exempt=bool(s_c<=2.*float(cr[0])),native_gap_um=float(g*1e6),
      matched_control_tag=lin_tag,matched_control_gap_um=None if lin_gap is None else float(lin_gap*1e6),
      matched_native_linear_radius_tag=nlinear_tag,matched_native_linear_radius_gap_um=None if nlinear_gap is None else float(nlinear_gap*1e6),
      radius_um=float(ra*1e6),radius_delta_um=float((ra-radius)*1e6),
      center_delta_um=float(np.linalg.norm(x-chord)*1e6),delta_into_local_plane_um=float(np.dot(x-chord,normal)*1e6),
      local_surface_root_normal_deg=float(np.degrees(np.arccos(np.clip(np.dot(normal,normals[j]),-1.,1.)))),
      control_local_angle=angle(tangent_c,normal),native_local_angle=angle(tangent_n,normal),
      root_angle_control=root_angle_c,root_angle_native=root_angle_n,
      bvh_distance_minus_radius_um=float((dist-ra)*1e6))
  events.append(record)
 if (j+1)%40==0:print("PROGRESS",j+1,flush=True)
def failed(q):return bool(q["radius_spans"][1] or q["radius_spans"][2])
def cols(q):return bool(q["radius_spans"][2])
def summarize(mask):
 q=[rows[j] for j in np.flatnonzero(mask)];ev=[x for x in events if mask[x["row"]]]
 coll=[x for x in ev if x["tag"]=="collision"]
 return dict(n=len(q),control_clear=sum(not failed(x["control"]) for x in q),native_clear=sum(not failed(x["native"]) for x in q),
   control_collisions=sum(cols(x["control"]) for x in q),native_collisions=sum(cols(x["native"]) for x in q),
   control_uncertain_only=sum(failed(x["control"]) and not cols(x["control"]) for x in q),
   native_uncertain_only=sum(failed(x["native"]) and not cols(x["native"]) for x in q),
   control_clear_native_collision=sum(not failed(x["control"]) and cols(x["native"]) for x in q),
   control_collision_native_clear=sum(cols(x["control"]) and not failed(x["native"]) for x in q),
   both_collision=sum(cols(x["control"]) and cols(x["native"]) for x in q),
   control_hard_hold=sum(continuous.continuous_hold(x["control"]) for x in q),
   native_hard_hold=sum(continuous.continuous_hold(x["native"]) for x in q),
   old_control_fail_rows=sum(any(x["old_c"]) for x in q),old_native_fail_rows=sum(any(x["old_n"]) for x in q),
   control_span_counts=np.asarray([x["control"]["radius_spans"] for x in q]).sum(0).tolist(),
   native_span_counts=np.asarray([x["native"]["radius_spans"] for x in q]).sum(0).tolist(),
   n_events=len(ev),collision_events=len(coll),
   collision_by_control_span=[sum(x["k"]==k for x in coll) for k in range(7)],
   collision_in_first_native_link=sum(x["li"]==0 for x in coll),
   collision_in_first_two_native_links=sum(x["li"]<2 for x in coll),
   collision_at_2r_in_first_native_link=sum(x["at_boundary"] and x["li"]==0 for x in coll),
   collision_by_arc=[sum(lo<=x["s_mm"]<hi for x in coll) for lo,hi in [(0.,1.),(1.,10.),(10.,1000.)]],
   collision_at_2r_boundary=sum(x["at_boundary"] for x in coll),
   collision_counterfactual_control_exempt=sum(x["control_exempt"] for x in coll),
   collision_counterfactual_control_exposed_clear=sum(not x["control_exempt"] and x["matched_control_tag"]=="safe" for x in coll),
   collision_counterfactual_control_exposed_collide=sum(not x["control_exempt"] and x["matched_control_tag"]=="collision" for x in coll),
   collision_counterfactual_control_exposed_uncertain=sum(not x["control_exempt"] and x["matched_control_tag"]=="uncertain" for x in coll),
   collision_counterfactual_native_linear_radius_still_collides=sum(x["matched_native_linear_radius_tag"]=="collision" for x in coll),
   root_angles_control_deg=quant([x["root_angle_control"] for x in q]),root_angles_native_deg=quant([x["root_angle_native"] for x in q]),
   root_angles_change_deg=quant([x["root_angle_change"] for x in q]),
   collider_native_radius_um=quant([x["radius_um"] for x in coll]),
   collider_radius_delta_um=quant([x["radius_delta_um"] for x in coll]),
   collider_center_delta_um=quant([x["center_delta_um"] for x in coll]),
   collider_center_normal_delta_um=quant([x["delta_into_local_plane_um"] for x in coll]),
   collider_native_gap_um=quant([x["native_gap_um"] for x in coll]),
   collider_actual_root_normal_offset_deg=quant([x["local_surface_root_normal_deg"] for x in coll]),
   collider_native_local_angle_deg=quant([x["native_local_angle"] for x in coll]),
   collider_control_local_angle_deg=quant([x["control_local_angle"] for x in coll]))
print("COMPARISON",json.dumps({k:summarize(mask) for k,mask in groups.items()},default=lambda v:v.item() if isinstance(v,np.generic) else (_ for _ in ()).throw(TypeError(type(v).__name__))),flush=True)
print("COLLIDER_INTERVAL",json.dumps({str(k):dict(n=sum(x["k"]==k and x["tag"]=="collision" for x in events),
    gap_um=quant([x["native_gap_um"] for x in events if x["k"]==k and x["tag"]=="collision"]),
    root_distance_mm=quant([x["s_mm"] for x in events if x["k"]==k and x["tag"]=="collision"]),
    center_normal_shift_um=quant([x["delta_into_local_plane_um"] for x in events if x["k"]==k and x["tag"]=="collision"]),
    radius_shift_um=quant([x["radius_delta_um"] for x in events if x["k"]==k and x["tag"]=="collision"]))
    for k in range(7)}),flush=True)
print("WORST",json.dumps([{"pool_id":int(ids[x["row"]]),**{k:x[k] for k in ("k","li","s_mm","native_gap_um","control_exempt","matched_control_tag","matched_control_gap_um","radius_delta_um","center_delta_um","delta_into_local_plane_um","root_angle_control","root_angle_native","control_local_angle","native_local_angle")}} for x in sorted(events,key=lambda x:x["native_gap_um"])[:12]]),flush=True)
