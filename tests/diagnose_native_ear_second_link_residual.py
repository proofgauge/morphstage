"""Predeclared residual classification on guarded native Catmull tangent sample.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_ear_second_link_residual.py -- FORMAL_RUNTIME_PACK PRIOR_CALIBRATED_PACK PINNED_LOCAL_WEIGHTS
No further geometry candidate is created in this script.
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

# Single source-face departure candidate on existing native Catmull controls.
# No change to root, radii, interpolation representation or contact thresholds.
TARGET_EXTRA_M=1.e-6
FIRST_MAX_M=.00075
def source_elevation_candidate(p,r,evaluated,evaluated_r,source_tri,n,canonical):
 old=evaluated.astype(float);rad=evaluated_r.astype(float)
 if (p.shape!=(8,3) or r.shape!=(8,) or old.shape!=(85,3) or rad.shape!=(85,) or
     p.dtype!=np.float32 or r.dtype!=np.float32 or np.any(rad<=0.) or
     not all(np.isfinite(a).all() for a in (p,r,old,rad,source_tri,n,canonical)) or
     np.linalg.norm(old[0]-canonical)>5.e-7 or abs(np.linalg.norm(n)-1.)>1.e-6 or
     not bit_equal(p[0],evaluated[0]) or not bit_equal(r,evaluated_r[::12])):
  raise ValueError("Canonical/root/radius invalid; HOLD")
 d=old[1]-old[0];L=float(np.linalg.norm(d));s0=2.*rad[0]
 if L<=s0+1.e-6:return p.copy(),dict(status="boundary_not_first_link_HOLD")
 v=d/L
 r_at_s=float(rad[0]+(rad[1]-rad[0])*(s0/L))
 # Eligibility is predeclared root-boundary definite actual finite radius
 # overlap, not any later midshaft event or manually picked good case.
 x=old[0]+v*s0
 tag,t,g=T.span(x,old[1],r_at_s,float(rad[1]))
 if not (tag=="collision" and t is not None and abs(t*(L-s0))<=1.e-10):
  return p.copy(),dict(status="not_first_link_boundary_collision")
 h=float(np.dot(old[0]-source_tri[0],n));goal=r_at_s+continuous.EPS+continuous.numeric_margin(old,source_tri)+TARGET_EXTRA_M
 need=(goal-h)/s0
 if not -1.<need<1.:return p.copy(),dict(status="required_source_angle_unreachable_HOLD",eligible=True)
 theta=float(np.arcsin(need));required=float(np.degrees(theta));current=angle(d,n)
 allowed=min(60.,current+30.)
 if required>allowed:return p.copy(),dict(status="departure_bound_HOLD",eligible=True,current=current,required=required)
 if current>=required:return p.copy(),dict(status="not_source_plane_deficit_HOLD",eligible=True,current=current,required=required)
 tan=v-n*np.dot(v,n);norm=np.linalg.norm(tan)
 if norm<1.e-6:return p.copy(),dict(status="undefined_source_azimuth_HOLD",eligible=True)
 tan/=norm;direction=np.cos(theta)*tan+np.sin(theta)*n
 candidate_witness=old[0]+direction*s0
 ab=source_tri[1]-source_tri[0];ac=source_tri[2]-source_tri[0];N=np.cross(ab,ac);nn=float(np.dot(N,N))
 if nn<=1.e-28:return p.copy(),dict(status="degenerate_source_face_HOLD",eligible=True)
 z=candidate_witness-source_tri[0]
 u=float(np.dot(np.cross(z,ac),N)/nn);w=float(np.dot(np.cross(ab,z),N)/nn)
 if min(u,w,1.-u-w)<=1.e-8:return p.copy(),dict(status="source_face_edge_HOLD",eligible=True)
 # With a duplicated first endpoint the standard cubic's first
 # evaluated position's coefficient on original knot 1 is A(t).
 # The observed native root-link displacement is changed by exactly
 # A * the control correction in real arithmetic; actual float32
 # native readback must subsequently satisfy every shape/contact gate.
 t1=1./12.;A=.5*(t1+4.*t1*t1-3.*t1*t1*t1)
 delta=(L*direction-d)/A
 q=p.copy();q[1]=(p[1].astype(float)+delta).astype(np.float32)
 shift=float(np.linalg.norm(q[1].astype(float)-p[1]))
 info=dict(status="proposed",eligible=True,current=current,required=required,source_gap_um=h*1e6,design_first_link_m=L,
     required_knot1_shift_mm=shift*1e3,baseline_boundary_gap_um=float(g*1e6),
     deterministic_target_source_gap_um=float((s0*np.sin(theta)+h-r_at_s)*1e6))
 if not np.isfinite(q).all() or shift>FIRST_MAX_M:
  info["status"]="first_knot_0p75mm_HOLD";return p.copy(),info
 if not bit_equal(p[np.r_[0,2:8]],q[np.r_[0,2:8]]):raise ValueError("Unexpected authored root/knot change")
 return q,info
def local_curvature_radii(path):
 d=np.diff(path,axis=0);a=np.linalg.norm(d[:-1],axis=1);bb=np.linalg.norm(d[1:],axis=1)
 chord=np.linalg.norm(path[2:]-path[:-2],axis=1);cross=np.linalg.norm(np.cross(d[:-1],d[1:]),axis=1)
 return np.divide(.5*a*bb*chord,cross,out=np.full_like(a,np.inf),where=cross>1.e-15)
def shape_measured(old,q,ra,n,info):
 a,z=old.astype(float),q.astype(float);delta=np.linalg.norm(z-a,axis=1)
 arc_ratio=float(maths.length(z)/maths.length(a));t0,t1=maths.turns(a),maths.turns(z)
 growth=float(np.maximum(0.,t1-t0).max());a0=angle(a[1]-a[0],n);a1=angle(z[1]-z[0],n)
 fixed=np.r_[0,np.arange(24,85,12)]
 R0=float(np.min(local_curvature_radii(a[:13])));R1=float(np.min(local_curvature_radii(z[:13])))
 R_floor=max(10.*float(np.max(ra[:13])),min(.001,.5*R0))
 delta_link=abs(float(np.linalg.norm(z[1]-z[0]))-info["design_first_link_m"])
 gate=dict(unchanged_fixed_knots=bit_equal(old[fixed],q[fixed]),unchanged_after_third_knot=bit_equal(old[36:],q[36:]),
      strict_half_um_root=True,shift_knot1_mm=float(delta[12]*1e3),max_shift_mm=float(delta.max()*1e3),
      arc_ratio=arc_ratio,max_added_turn_deg=growth,turn_total_ratio=float(t1.sum()/(t0.sum()+1.e-12)),
      turn_total_pass=bool(t1.sum()<=1.25*t0.sum()+10.),new_angle=a1,added_angle=a1-a0,
      curvature_min_m=R1,curvature_floor_m=R_floor,first_length_delta_um=delta_link*1e6)
 tests=dict(knots=gate["unchanged_fixed_knots"] and gate["unchanged_after_third_knot"],
      noncollapse=bool(np.linalg.norm(np.diff(z,axis=0),axis=1).min()>1.e-8),arc=.98<=arc_ratio<=1.02,
      shift=bool(delta[12]<=FIRST_MAX_M and delta.max()<=.008),turn=growth<=12. and gate["turn_total_pass"],
      angle=a1<=60. and a1-a0<=30.,curvature=R1>=R_floor,link=delta_link<=1.e-7)
 gate["failed"]=[k for k,v in tests.items() if not v]
 return not gate["failed"],gate
# Keep exact original eight controls and radii for every unsupported row.
candidate_p=control_p.copy();info=[]
for j in range(len(ids)):
 q,meta=source_elevation_candidate(control_p[j],control_r[j],p[j],r[j],tri[j],normals[j],canonical[j])
 candidate_p[j]=q;info.append(meta)
from collections import Counter
print("PROPOSALS",json.dumps(dict(rows=len(ids),statuses=dict(Counter(x["status"] for x in info)),
    eligible=int(sum(bool(x.get("eligible")) for x in info)),required_angle_deg=quant([x["required"] for x in info if "required" in x]),
    first_control_shift_mm=quant([x["required_knot1_shift_mm"] for x in info if "required_knot1_shift_mm" in x]))),flush=True)
assert bit_equal(candidate_p[:,0],control_p[:,0]) and bit_equal(candidate_p[:,2:],control_p[:,2:])
bundle=replace(proof.bundle,positions=candidate_p,radii=proof.bundle.radii)
trial=make_native_hair_object("Actual native source tangent candidate",bundle,"#24190f")
tp,tr=pr.read_evaluated(trial,len(ids))
assert tp.shape==p.shape and bit_equal(tr,r) and bit_equal(tp[:,::12],candidate_p) and bit_equal(tp[:,0],p[:,0])
kept=np.zeros(len(ids),bool);shape_meta={};failed_guard=Counter()
for j,meta in enumerate(info):
 if meta["status"]!="proposed":continue
 good,gate=shape_measured(p[j],tp[j],r[j],normals[j],meta)
 shape_meta[j]=gate
 # Preserve existing eight point/ray/radius/old proxy requirements too.
 eight=ct.inspect_strand(surface,candidate_p[j],control_r[j],normals[j])[0]
 before_c=maths.inspect(surface,proxy,control_p[j],control_r[j],normals[j],False)[0]
 after_c=maths.inspect(surface,proxy,candidate_p[j],control_r[j],normals[j],False)[0]
 assert eight.total()>=0 and not before_c.any()
 if eight.total() or after_c.any():gate["failed"].append("old_eight_gate");good=False
 old_dense_before=maths.inspect(surface,proxy,p[j],r[j],normals[j],False)[0]
 old_dense_after=maths.inspect(surface,proxy,tp[j],tr[j],normals[j],False)[0]
 if np.any(old_dense_after>old_dense_before):gate["failed"].append("old_dense_regression");good=False
 if good:kept[j]=True
 else:failed_guard.update(gate["failed"])
q_final=control_p.copy();q_final[kept]=candidate_p[kept]
actual_final=make_native_hair_object("Actual native guarded tangent candidate",replace(proof.bundle,positions=q_final,radii=proof.bundle.radii),"#24190f")
fp,fr=pr.read_evaluated(actual_final,len(ids))
assert bit_equal(fp[kept],tp[kept]) and bit_equal(fp[~kept],p[~kept]) and bit_equal(fr,r) and bit_equal(fp[:,0],p[:,0])
# Measured readback exact span geometry only; rendered candidate object
# remains the eight-control native Catmull instance.
obj=pr.make_poly("Native tessellation collision readback",fp,fr)
rp,rr=pr.read_evaluated(obj,len(ids))
assert bit_equal(rp,fp) and bit_equal(rr,fr)
assert bit_equal(q_final[:,np.r_[0,2:8]],control_p[:,np.r_[0,2:8]]) and bit_equal(fr[:,::12],control_r)
print("GUARDS",json.dumps(dict(proposed=int(sum(x["status"]=="proposed" for x in info)),kept=int(kept.sum()),rejected=dict(failed_guard),
 all_root_bits_unchanged=True,all_radius_bits_unchanged=True,all_other_authored_knots_unchanged=True,
 native_interpolation_remains_catmull=True,shape_measurement_rows=len(shape_meta),
 kept_metrics={k:quant([gate[k] for j,gate in shape_meta.items() if kept[j]]) for k in ("shift_knot1_mm","max_shift_mm","arc_ratio","max_added_turn_deg","new_angle","added_angle","first_length_delta_um")},
 proposed_metrics={k:quant([gate[k] for gate in shape_meta.values()]) for k in ("shift_knot1_mm","arc_ratio","max_added_turn_deg","new_angle","first_length_delta_um")})),flush=True)

# Classification committed before a further candidate is built.
residual=[]
for j in np.flatnonzero((~kept)|(ids==610)):
 row,trace,arc=eval_trace(rp[j],rr[j],j)
 all_bad=[]
 for li,(a0,a1,r0,r1,(tag,t,g)) in trace:
  if tag=="safe":continue
  if t is None:raise ValueError("Uncertain or collision without witness; HOLD")
  s0=2.*float(rr[j,0]);L=arc[li+1]-arc[li]
  u=max(0.,min(1.,(s0-arc[li])/L))
  ss=float(arc[li]+(u+(1.-u)*t)*L)
  x=a0+(a1-a0)*t;ra=float(r0+(r1-r0)*t);n,d,ix=nearest(x)
  if n is None:raise ValueError("Bad finite-radius witness lacks skin neighborhood")
  all_bad.append(dict(link=int(li+1),control_interval=int(li//12+1),s_mm=ss*1e3,tag=tag,
     gap_um=float(g*1e6),radius_um=ra*1e6,at_2r=bool(abs(ss-s0)<=1.e-10),
     actual_nearest_normal_angle_deg=float(np.degrees(np.arccos(np.clip(np.dot(n,normals[j]),-1.,1.)))),
     tangent_local_angle_deg=angle(rp[j,li+1].astype(float)-rp[j,li],n)))
 arc0=2.*float(rr[j,0]);li=int(np.searchsorted(arc,arc0,side="right")-1)
 defects=bool(row["radius_spans"][1] or row["radius_spans"][2])
 kind="radius_clear"
 if defects:
  if info[j]["status"]=="source_face_edge_HOLD":kind="source_face_edge_HOLD"
  elif int(ids[j])==610 and kept[j]:
   kind="middle_unchanged_HOLD"
   assert all(x["control_interval"]==4 for x in all_bad)
  elif info[j]["status"]=="boundary_not_first_link_HOLD":
   kind="boundary_inside_second_link_HOLD" if li==1 and arc[1]+1.e-6<arc0<arc[2]-1.e-6 else "boundary_other_or_too_close_HOLD"
  else:kind="other_radius_HOLD"
 res=dict(pool_id=int(ids[j]),kept_first=bool(kept[j]),first_candidate_status=info[j]["status"],kind=kind,
     stable=bool(stable[j]),s0_um=arc0*1e6,first_link_um=float(arc[1]*1e6),second_link_um=float((arc[2]-arc[1])*1e6),
     exposure_link=li+1,exposure_after_first_um=float((arc0-arc[1])*1e6),
     root_status=row["root_source_status"],hard_hold=continuous.continuous_hold(row),
     radius_counts=row["radius_spans"],events=all_bad)
 residual.append(res)
print("CLASSIFIED",json.dumps(residual),flush=True)
assert len(residual)==15
assert sum(bool(x["radius_counts"][2]) for x in residual)==10
assert sum(bool(x["radius_counts"][1] and not x["radius_counts"][2]) for x in residual)==1
print("CLASSIFICATION_COUNTS",json.dumps(dict(Counter(x["kind"] for x in residual))),flush=True)
