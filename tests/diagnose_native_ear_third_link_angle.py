"""One actual native source-witness-angle trial for maximum residual 533.
blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_ear_third_link_angle.py -- FORMAL_RUNTIME_PACK PRIOR_CALIBRATED_PACK PINNED_LOCAL_WEIGHTS
Root/taper/other authored knots fixed, no second trial, no threshold change.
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

from fractions import Fraction
import math
EDGE_IDS=(2013,4708)
assert tuple(x["pool_id"] for x in residual if x["kind"]=="source_face_edge_HOLD")==EDGE_IDS

def vf(x):return tuple(Fraction(float(q)) for q in x)
def vsub(a,b):return tuple(x-y for x,y in zip(a,b))
def vadd(a,b):return tuple(x+y for x,y in zip(a,b))
def vmul(a,t):return tuple(x*t for x in a)
def vdot(a,b):return sum(x*y for x,y in zip(a,b))
def exact_finite_triangle_point(x,tri):
 """Exact squared distance and nearest feature at a stored binary point.
 No float projection or sign tolerance is used to choose the finite feature.
 """
 q=vf(x);a,b,c=map(vf,tri);pts=(a,b,c);X=vsub(q,a);e=vsub(b,a);f=vsub(c,a)
 g00=vdot(e,e);g01=vdot(e,f);g11=vdot(f,f);den=g00*g11-g01*g01
 cand=[]
 def submit(z,feature):
  d=vsub(q,z);cand.append((vdot(d,d),feature))
 bary=None
 if den>0:
  u=(g11*vdot(e,X)-g01*vdot(f,X))/den
  v=(g00*vdot(f,X)-g01*vdot(e,X))/den
  bary=(1-u-v,u,v)
  if min(bary)>=0:
   k=sum(b==0 for b in bary)
   submit(vadd(a,vadd(vmul(e,u),vmul(f,v))),("face" if k==0 else "edge" if k==1 else "vertex"))
 for i,j in ((0,1),(1,2),(2,0)):
  s,t=pts[i],pts[j];d=vsub(t,s);ll=vdot(d,d)
  if ll==0:submit(s,"vertex");continue
  u=vdot(vsub(q,s),d)/ll
  u=min(Fraction(1),max(Fraction(0),u))
  submit(vadd(s,vmul(d,u)),"edge" if 0<u<1 else "vertex")
 if not cand:raise ValueError("No exact finite feature")
 best=min(t[0] for t in cand)
 return dict(d2=best,features=sorted({c[1] for c in cand if c[0]==best}),bary=bary,degenerate=bool(den==0))

def exact_point_contact(x,r,root_face):
 x=np.asarray(x,np.float64);r=float(r)
 if x.shape!=(3,) or not np.isfinite(x).all() or not np.isfinite(r) or r<=0.:raise ValueError("Invalid exact finite point")
 source_key=tuple(sorted(int(k) for k in root_face));source_idx=T.face_map[source_key][0]
 assert len(T.face_map[source_key])==1
 # Broad phase includes all finite triangles whose Cartesian box could be
 # within the radius+guard. Widen candidate enumeration only: strict pass
 # threshold is unchanged. Independently include all incident source
 # triangles (source, source-edge, source-vertex) even outside that box.
 guard=continuous.EPS+max(T.numeric_margin,continuous.numeric_margin(x))
 R=r+2.*guard
 ids_box=np.flatnonzero(np.all((T.lo<=x+R)&(T.hi>=x-R),axis=1))
 shared=np.isin(T.faces,np.asarray(root_face)).sum(1)
 ids_adj=np.flatnonzero(shared>0);ids_set=sorted(set(ids_box.tolist()+ids_adj.tolist()))
 rows=[]
 lo=Fraction(float(r))-Fraction(float(guard));hi=Fraction(float(r))+Fraction(float(guard))
 for i in ids_set:
  info=exact_finite_triangle_point(x,T.tri[i])
  d2=info["d2"]
  tag="collision" if lo>0 and d2<lo*lo else "safe" if d2>hi*hi and not info["degenerate"] else "uncertain"
  rows.append(dict(face_index=int(i),source_face=bool(i==source_idx),shared_source_vertices=int(shared[i]),
     broadphase_candidate=bool(i in ids_box),feature=info["features"],degenerate=info["degenerate"],
     projected_bary_min=None if info["bary"] is None else float(min(info["bary"])),
     projected_inside=None if info["bary"] is None else bool(min(info["bary"])>=0),
     squared_distance_exact=str(d2),exact_gap_um=(math.sqrt(float(d2))-r)*1e6,tag=tag))
 nearest=min(rows,key=lambda v:Fraction(v["squared_distance_exact"]))
 # Strict all-skin continuous-span point proof must independently agree;
 # only both safe is accepted in a predicted or actual candidate.
 ct_tag,_,ct_gap=T.span(x,x,r,r)
 source_row=next(v for v in rows if v["source_face"])
 adjacent=[v for v in rows if v["shared_source_vertices"]==2]
 bad=[v for v in rows if v["tag"]!="safe"]
 return dict(source=source_row,nearest=nearest,adjacent_edges=adjacent,
     all_exact_candidates=len(rows),broadphase_n=len(ids_box),incident_n=len(ids_adj),
     bad_faces=bad,exact_all_safe=not bad,strict_point_tag=ct_tag,
     strict_point_gap_um=None if ct_gap is None else float(ct_gap*1e6),
     point_guard_um=guard*1e6)
def first_exposure(x,r):
 p=x.astype(float);rad=r.astype(float)
 d=p[1]-p[0];L=float(np.linalg.norm(d));s=2.*rad[0]
 if L<=s+1.e-6:raise ValueError("Wrong predeclared first-link exposure")
 u=s/L;R=float((1.-u)*rad[0]+u*rad[1])
 return p[0]+d*u,R,L,s,d
def edge_same_candidate(q0,rad0,x,r,source_tri,n,root_face,canonical):
 p=x.astype(float);rad=r.astype(float)
 if (q0.shape!=(8,3) or x.shape!=(85,3) or r.shape!=(85,) or
     not all(np.isfinite(v).all() for v in (q0,rad0,p,rad,source_tri,n,canonical)) or
     np.linalg.norm(p[0]-canonical)>5.e-7 or np.any(rad<=0) or abs(np.linalg.norm(n)-1.)>1.e-6 or
     not bit_equal(q0[0],x[0]) or not bit_equal(rad0,r[::12])):
  raise ValueError("Invalid canonical edge sample")
 at,R,L,s,d=first_exposure(x,r)
 before=exact_point_contact(at,R,root_face)
 if before["strict_point_tag"]!="collision":raise ValueError("Locked first-edge-boundary collision not reproduced")
 h=float(np.dot(p[0]-source_tri[0],n))
 goal=R+continuous.EPS+continuous.numeric_margin(p,source_tri)+TARGET_EXTRA_M
 need=(goal-h)/s
 if not -1.<need<1.:return q0.copy(),dict(status="source_angle_unreachable_HOLD",before=before)
 theta=float(np.arcsin(need));required=float(np.degrees(theta));current=angle(d,n)
 if required>min(60.,current+30.) or required<=current:
  return q0.copy(),dict(status="source_departure_angle_HOLD",before=before)
 unit=d/L;tan=unit-n*np.dot(unit,n);tn=np.linalg.norm(tan)
 if tn<1.e-6:return q0.copy(),dict(status="invalid_azimuth_HOLD",before=before)
 tan/=tn;direction=np.cos(theta)*tan+np.sin(theta)*n
 # Exactly the first candidate's same source-angle prescription, but the
 # prior source-face-edge condition is retained in the audit and the
 # predicted *finite* points and full first link are now examined directly.
 pred_x=p[0]+direction*s;end=p[0]+direction*L
 predicted=exact_point_contact(pred_x,R,root_face)
 if predicted["source"]["projected_inside"] is not False:
  raise ValueError("Expected prior source face exterior projection not reproduced")
 link_model=np.vstack((p[0],end))
 link_proof=continuous.inspect_continuous(T,surface,link_model,rad[:2],root_face,n)
 data=dict(status="preflight",first_length_m=L,design_first_link_m=L,required_angle_deg=required,current_angle_deg=current,
     before=before,predicted=predicted,predicted_first_link=link_proof,old_face_projection_HOLD=True)
 if (not predicted["exact_all_safe"] or predicted["strict_point_tag"]!="safe" or continuous.continuous_hold(link_proof)):
  data["status"]="adjacent_finite_face_or_link_HOLD";return q0.copy(),data
 t=1./12.;A=.5*(t+4.*t*t-3.*t*t*t)
 delta=(L*direction-d)/A
 q=q0.copy();q[1]=(q0[1].astype(float)+delta).astype(np.float32)
 shift=float(np.linalg.norm(q[1].astype(float)-q0[1]));data["first_control_shift_mm"]=shift*1e3
 if shift>FIRST_MAX_M or not np.isfinite(q).all():
  data["status"]="first_knot_0p75mm_HOLD";return q0.copy(),data
 data["status"]="proposed_same_source_angle_and_exact_finite_preflight"
 return q,data
def old_slots(x,r,n):
 # Preserve the exact legacy inspect event positions as well as its aggregate
 # counts. No event relocation may create a new slot.
 x=x.astype(float);r=r.astype(float)
 seg=np.linalg.norm(np.diff(x,axis=0),axis=1);arc=np.r_[0.,np.cumsum(seg)]
 slots=set()
 if np.dot(x[1]-x[0],n)< -1.e-7:slots.add((4,1,0))
 h=proxy.query(x[1:]);bad=h.near&(h.signed<r[1:])&(arc[1:]>2*r[0])
 for j in np.flatnonzero(bad)+1:slots.add((3,int(j),0))
 for j in range(1,len(x)):
  _,g,_=surface.gap(x[j])
  if g< -1.e-7:slots.add((0,j,0))
  if arc[j]>2*r[0] and g<r[j]:slots.add((2,j,0))
  n0,_,_=surface.segment(x[j-1],x[j],j==1)
  if n0 is not None:slots.add((1,j,0))
  for ix,u in enumerate((.25,.5,.75),1):
   if arc[j-1]+u*seg[j-1]<=2*r[0]:continue
   q=x[j-1]*(1.-u)+x[j]*u;R=r[j-1]*(1.-u)+r[j]*u
   _,g,_=surface.gap(q)
   if g<R:slots.add((2,j,ix))
 counts=np.asarray([sum(s[0]==k for s in slots) for k in range(5)])
 assert np.array_equal(counts,maths.inspect(surface,proxy,x,r,n,False)[0])
 return slots,counts

def strict_radius_bad_spans(trace):
 return {int(li):(result[0],float(result[2])) for li,(*_,result) in trace if result[0]!="safe"}
def root_hold(row):
 return bool(row["root_source_status"]!="outward" or row["root_storage_crossings_um"] or row["root_other_hits"])
def pair_regressions(before,after,old_trace,new_trace,bslots,aslots):
 bad=[]
 if aslots-bslots:bad.append("new_legacy_event_slot")
 # Match physical continuous witness intervals, even if aggregate counts
 # would improve. Newly bad intervals or worse classification are vetoes.
 b=strict_radius_bad_spans(old_trace);a=strict_radius_bad_spans(new_trace)
 order={"uncertain":1,"collision":2}
 for k,(tag,g) in a.items():
  if k not in b or order[tag]>order[b[k][0]] or g<b[k][1]:bad.append("new_or_worse_radius_span");break
 for k in ("negative_dense_signed","centerline_uncertain","centerline_intersection_spans"):
  if after[k]>before[k]:bad.append("new_"+k)
 if (root_hold(after) and not root_hold(before)) or len(after["root_other_hits"])>len(before["root_other_hits"]) or len(after["root_storage_crossings_um"])>len(before["root_storage_crossings_um"]):
  bad.append("root_regression")
 if continuous.continuous_hold(after) and not continuous.continuous_hold(before):bad.append("strict_regression")
 return bad

q_edge=q_final.copy();edge_meta={};edge_before={}
for ident in EDGE_IDS:
 j=int(np.flatnonzero(ids==ident)[0]);assert not kept[j]
 b_row,b_trace,b_arc=eval_trace(rp[j],rr[j],j)
 bslots,bcounts=old_slots(rp[j],rr[j],normals[j])
 edge_before[j]=(b_row,b_trace,bslots,bcounts)
 q,m=edge_same_candidate(q_final[j],control_r[j],rp[j],rr[j],tri[j],normals[j],rootfaces[j],canonical[j])
 q_edge[j]=q;edge_meta[j]=m
print("EDGE_DIAGNOSIS",json.dumps([dict(pool_id=int(ids[j]),**m) for j,m in edge_meta.items()]),flush=True)
assert bit_equal(q_edge[:,np.r_[0,2:8]],q_final[:,np.r_[0,2:8]])
edge_native=make_native_hair_object("Same source-angle edge actual native trial",replace(proof.bundle,positions=q_edge,radii=proof.bundle.radii),"#24190f")
ep,er=pr.read_evaluated(edge_native,len(ids))
assert bit_equal(ep[:,::12],q_edge) and bit_equal(er,rr) and bit_equal(ep[:,0],rp[:,0])
edge_kept=np.zeros(len(ids),bool);trial_edge=[]
for j,m in edge_meta.items():
 b_row,b_trace,bslots,bcounts=edge_before[j]
 if m["status"]!="proposed_same_source_angle_and_exact_finite_preflight":
  assert bit_equal(ep[j],rp[j]);continue
 ok,gate=shape_measured(rp[j],ep[j],er[j],normals[j],m)
 eights=ct.inspect_strand(surface,q_edge[j],control_r[j],normals[j])[0]
 if eights.total() or maths.inspect(surface,proxy,q_edge[j],control_r[j],normals[j],False)[0].any():gate["failed"].append("old_eight_gate")
 after,a_trace,a_arc=eval_trace(ep[j],er[j],j)
 aslots,acounts=old_slots(ep[j],er[j],normals[j])
 if a_arc[1]<=2.*float(er[j,0])+1.e-6:
  gate["failed"].append("new_exposure_not_first_link");actual=None
 else:
  x,R,L,s,d=first_exposure(ep[j],er[j]);actual=exact_point_contact(x,R,rootfaces[j])
  if not actual["exact_all_safe"] or actual["strict_point_tag"]!="safe":gate["failed"].append("actual_finite_triangle_HOLD")
 # Existing strict radius/root/centerline checks remain required.
 if continuous.continuous_hold(after):gate["failed"].append("actual_strict_continuous_HOLD")
 gate["failed"]+=pair_regressions(b_row,after,b_trace,a_trace,bslots,aslots)
 edge_kept[j]=bool(ok and not gate["failed"])
 trial_edge.append(dict(pool_id=int(ids[j]),retained=bool(edge_kept[j]),shape=gate,actual_exposure=actual,
    before_radius=b_row["radius_spans"],after_radius=after["radius_spans"],before_rootH=root_hold(b_row),after_rootH=root_hold(after),
    before_strict_H=continuous.continuous_hold(b_row),after_strict_H=continuous.continuous_hold(after),
    before_old=bcounts.tolist(),after_old=acounts.tolist(),new_legacy_slots=sorted(aslots-bslots),
    before_bad_spans=strict_radius_bad_spans(b_trace),after_bad_spans=strict_radius_bad_spans(a_trace)))
print("EDGE_TRIALS",json.dumps(trial_edge),flush=True)
q_result=q_final.copy();q_result[edge_kept]=q_edge[edge_kept]
real_final=make_native_hair_object("Guarded native finite edge result",replace(proof.bundle,positions=q_result,radii=proof.bundle.radii),"#24190f")
rp2,rr2=pr.read_evaluated(real_final,len(ids))
assert bit_equal(rp2[~edge_kept],rp[~edge_kept]) and bit_equal(rp2[edge_kept],ep[edge_kept]) and bit_equal(rr2,rr)
assert bit_equal(rp2[:,0],rp[:,0]) and bit_equal(q_result[:,np.r_[0,2:8]],q_final[:,np.r_[0,2:8]])
poly=pr.make_poly("Native evaluated finite audit only",rp2,rr2)
fp2,fr2=pr.read_evaluated(poly,len(ids))
assert bit_equal(fp2,rp2) and bit_equal(fr2,rr2)

# Prior witness extraction, unmodified except the surrounding explicit
# native-control representation. Never use old nearest-vertex proxy as a
# correction drive. The actual hard/legacy gates remain acceptance vetoes.
TARGET_MARGIN_M=1.e-6
def witnesses(triangles,surface,p,r):
    """Locate actual finite-span and signed real-face contacts, not old vertex proxy."""
    p=np.asarray(p,np.float64);r=np.asarray(r,np.float64)
    arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    result=[]
    pad=continuous.EPS+continuous.numeric_margin(p)+TARGET_MARGIN_M
    def add(k,t,kind,euclidean=None):
        x=p[k]*(1.-t)+p[k+1]*t
        radius=float(r[k]*(1.-t)+r[k+1]*t)
        s=float(arc[k]*(1.-t)+arc[k+1]*t)
        if s<=.003:return  # this hypothesis never edits proximal root geometry
        normal,gap,_=surface.gap(x)
        if normal is None or not np.isfinite(normal).all() or not np.isfinite(gap):
            raise ValueError("Contact witness lacks valid actual triangle normal")
        normal=np.asarray(normal,np.float64);length=np.linalg.norm(normal)
        if length<.5:raise ValueError("Invalid actual triangle direction")
        normal/=length
        # Actual nearest face normal is the authored outward direction.
        # Retain the signed projected approach where it is more conservative
        # than the unsigned Euclidean collision witness, particularly when
        # the centreline has already entered the surface.
        need=max(radius-gap,-euclidean if euclidean is not None else 0.)+pad
        if need>0.:
            result.append(dict(k=int(k),t=float(t),normal=normal,need=float(need),arc=s,
                projected_gap=float(gap),kind=kind,euclidean=euclidean,radius=radius))
    for k in range(0,len(p)-1):
        if arc[k+1]<=.003:continue
        tag,t,gap=triangles.span(p[k],p[k+1],r[k],r[k+1])
        if tag!="safe" and t is not None:add(k,t,"continuous_"+tag,gap)
        for face,t,out,bary in triangles.root_hits(p[k],p[k+1]):
            add(k,t,"actual_center_intersection",0.)
        # Existing signed true-facet point and quarter samples remain
        # meaningful directional witnesses, not a replacement for min d-r.
        for t in (.25,.5,.75,1.):
            x=p[k]*(1.-t)+p[k+1]*t
            radius=float(r[k]*(1.-t)+r[k+1]*t)
            normal,gap,_=surface.gap(x)
            if gap<radius:add(k,t,"projected_true_facet")
    return result


MID_ID=610
j=int(np.flatnonzero(ids==MID_ID)[0]);assert kept[j] and not edge_kept[j]
old_mid=fp2[j];radius_mid=fr2[j];controls_mid=q_result[j]
b_row,b_trace,b_arc=eval_trace(old_mid,radius_mid,j)
bslots,bcounts=old_slots(old_mid,radius_mid,normals[j])
obs=witnesses(T,surface,old_mid,radius_mid)
spans=sorted(set(w["k"]//12 for w in obs))
# Exact native cardinal displacement on chosen authored knot 4.
def native_cardinal(knot):
 out=[]
 for i in range(85):
  k=min(i//12,6);t=i/12.-k
  weights=.5*np.array([-t+2*t*t-t*t*t,2.-5*t*t+3*t*t*t,t+4*t*t-3*t*t*t,-t*t+t*t*t])
  positions=(max(0,k-1),k,k+1,min(7,k+2))
  out.append(float(sum(w for w,q in zip(weights,positions) if q==knot)))
 return np.array(out)
basis=native_cardinal(4)
assert np.all(basis[:25]==0.) and np.all(basis[72:]==0.) and basis[48]==1.
exact_witnesses=[]
for li,(a0,a1,r0,r1,(tag,t,g)) in b_trace:
 if tag=="safe":continue
 point=a0+(a1-a0)*t;rad=r0+(r1-r0)*t
 ex=exact_point_contact(point,rad,rootfaces[j])
 exact_witnesses.append(dict(link=int(li+1),source_interval=int(li//12+1),tag=tag,
   s_mm=float((b_arc[li]+(b_arc[li+1]-b_arc[li])*t)*1e3),
   exact_nearest_face=int(ex["nearest"]["face_index"]),nearest_feature=ex["nearest"]["feature"],
   exact_nearest_clearance_um=ex["nearest"]["exact_gap_um"],analytic_span_gap_um=float(g*1e6)))
v=np.asarray([w["normal"] for w in obs]);depth=np.asarray([w["need"] for w in obs])
drive=(v*depth[:,None]).sum(0);norm=float(np.linalg.norm(drive));dq=drive/max(norm,1.e-30)
dot=v@dq
gains=np.asarray([basis[w["k"]]*(1.-w["t"])+basis[w["k"]+1]*w["t"] for w in obs])*dot
# Aggregate scalar and directions relative to actual chosen witness direction.
# No source vertices or raw position arrays are written or published.
report=dict(pool_id=MID_ID,spans=spans,witness_n=len(obs),
   exact_continuous=exact_witnesses,witnesses=[dict(link=w["k"]+1,kind=w["kind"],arc_mm=w["arc"]*1e3,
    projected_gap_um=w["projected_gap"]*1e6,needed_um=w["need"]*1e6,normal_alignment=float(dot[k]),native_cardinal_gain=float(gains[k]))
    for k,w in enumerate(obs)],native_cardinal_support_original_intervals=[3,4,5,6],
   basis_range=[float(basis.min()),float(basis.max())],before_radius=b_row["radius_spans"],before_old=bcounts.tolist(),
   root_HOLD=root_hold(b_row),strict_HOLD=continuous.continuous_hold(b_row),
   source_root_status=b_row["root_source_status"],
   predicted_amplitude_mm=None if np.any(gains<=1.e-9) or norm<=1.e-12 else float(np.max(depth/gains)*1e3))
print("MID_LOCKED_DIAG",json.dumps(report),flush=True)

# One locked source-normal amplitude, one native control P4, no second trial.
assert spans==[3] and len(obs)==22 and len(exact_witnesses)==4
assert b_arc[24]>.003 and b_arc[36]>.003
assert norm>1.e-12 and np.all(gains>1.e-9)
amplitude=float(np.max(depth/gains))
assert abs(amplitude*1e3-.1567676838653762)<1.e-9
constraint=int(np.argmax(depth/gains))
if amplitude>.008:raise ValueError("Native midshaft bound exceeded; HOLD")
q_mid=q_result.copy()
q_mid[j,4]=(q_mid[j,4].astype(float)+amplitude*dq).astype(np.float32)
assert bit_equal(q_mid[j,np.r_[0:4,5:8]],q_result[j,np.r_[0:4,5:8]])
trial=make_native_hair_object("One genuine native midshaft cardinal control",replace(proof.bundle,positions=q_mid,radii=proof.bundle.radii),"#24190f")
tp,tr=pr.read_evaluated(trial,len(ids))
assert bit_equal(tp[:,::12],q_mid) and bit_equal(tr,fr2) and bit_equal(tp[:,0],fp2[:,0])
different=np.any(tp.view(np.uint32)!=fp2.view(np.uint32),axis=(1,2))
assert int(different.sum())<=1 and not np.any(different[np.arange(len(ids))!=j])
op=old_mid.astype(float);np_=tp[j].astype(float);delta=np.linalg.norm(np_-op,axis=1)
t0,t1=maths.turns(op),maths.turns(np_);arc_ratio=float(maths.length(np_)/maths.length(op))
turn_growth=float(np.maximum(0.,t1-t0).max())
local_guards=[]
# Old midpoint curvature guard applies to the collision span and every
# other original interval affected by native clamped cardinal side lobes.
for lo,hi in [(24,72),(24,36),(36,48),(48,60),(60,72)]:
 old_R=float(np.min(local_curvature_radii(op[lo:hi+1])))
 new_R=float(np.min(local_curvature_radii(np_[lo:hi+1])))
 floor=max(10.*float(np.max(radius_mid[lo:hi+1])),min(.001,.5*old_R))
 local_guards.append(dict(support=[lo,hi],old_min_m=old_R,new_min_m=new_R,floor_m=floor,pass_gate=bool(new_R>=floor)))
shape=dict(all_other_authored_knots_bits=bit_equal(tp[j,np.r_[0,12,24,36,60,72,84]],fp2[j,np.r_[0,12,24,36,60,72,84]]),
    near_root_through_knot2_bits=bit_equal(tp[j,:25],fp2[j,:25]),outside_end_from_knot6_bits=bit_equal(tp[j,72:],fp2[j,72:]),
    root_and_radii_bits=True,max_control_delta_mm=float(np.linalg.norm(q_mid[j,4].astype(float)-q_result[j,4])*1e3),
    max_shift_mm=float(delta.max()*1e3),arc_ratio=arc_ratio,max_added_turn_deg=turn_growth,
    total_turn_pass=bool(t1.sum()<=1.25*t0.sum()+10.),
    proximal_end_mm=float(b_arc[24]*1e3),mid_shaft_start_mm=float(b_arc[36]*1e3),
    curvature_guards=local_guards)
gate=dict(knots=shape["all_other_authored_knots_bits"],near_root=shape["near_root_through_knot2_bits"],
    outside=shape["outside_end_from_knot6_bits"],noncollapsed=bool(np.min(np.linalg.norm(np.diff(np_,axis=0),axis=1))>1.e-8),
    shift=bool(delta.max()<=.008),arc=.98<=arc_ratio<=1.02,turn=turn_growth<=12. and shape["total_turn_pass"],
    curvature=all(x["pass_gate"] for x in local_guards))
failed=[k for k,v in gate.items() if not v]
after,a_trace,a_arc=eval_trace(tp[j],tr[j],j)
aslots,acounts=old_slots(tp[j],tr[j],normals[j])
# Old native-eight sampled geometry must not develop new authored-slot
# failures either; existing physical failures in current baseline are
# compared rather than silently assuming authoring controls are perfect.
cb_slots,cb_counts=old_slots(q_result[j],control_r[j],normals[j]);ca_slots,ca_counts=old_slots(q_mid[j],control_r[j],normals[j])
before_eight=ct.inspect_strand(surface,q_result[j],control_r[j],normals[j])[0].dict()
after_eight=ct.inspect_strand(surface,q_mid[j],control_r[j],normals[j])[0].dict()
if ca_slots-cb_slots or any(after_eight[k]>before_eight[k] for k in before_eight):failed.append("old_eight_gate_regression")
failed+=pair_regressions(b_row,after,b_trace,a_trace,bslots,aslots)
if after["radius_spans"][1] or after["radius_spans"][2] or after["negative_dense_signed"] or after["centerline_intersection_spans"]:
 failed.append("midshaft_actual_finite_or_centerline_HOLD")
# Earlier root cannot be repaired or hidden by an unrelated midpoint.
if (after["root_source_status"]!=b_row["root_source_status"] or after["root_storage_crossings_um"]!=b_row["root_storage_crossings_um"] or
    after["root_other_hits"]!=b_row["root_other_hits"]):failed.append("root_state_changed")
# Confirm actual offset tracks the intended native basis, without claiming
# a separately rendered replacement spline or exact float32 polynomial.
expected=op+basis[:,None]*amplitude*dq[None,:]
shape["actual_vs_native_cardinal_prediction_max_um"]=float(np.linalg.norm(np_-expected,axis=1).max()*1e6)
keep_mid=not failed
print("MID_TRIAL",json.dumps(dict(pool_id=MID_ID,retained=bool(keep_mid),shape=shape,failed=failed,
  amplitude_mm=amplitude*1e3,limiting_witness=report["witnesses"][constraint],
  before_radius=b_row["radius_spans"],after_radius=after["radius_spans"],
  before_root=b_row["root_source_status"],after_root=after["root_source_status"],
  root_crossings_unchanged=after["root_storage_crossings_um"]==b_row["root_storage_crossings_um"],
  before_strict_H=continuous.continuous_hold(b_row),after_strict_H=continuous.continuous_hold(after),
  before_centerline_intersection=b_row["centerline_intersection_spans"],after_centerline_intersection=after["centerline_intersection_spans"],
  before_old=bcounts.tolist(),after_old=acounts.tolist(),new_legacy_slots=sorted(aslots-bslots),
  before_eight=before_eight,after_eight=after_eight,new_eight_slots=sorted(ca_slots-cb_slots),
  before_bad_spans=strict_radius_bad_spans(b_trace),after_bad_spans=strict_radius_bad_spans(a_trace))),flush=True)
q_final_mid=q_result.copy()
if keep_mid:q_final_mid[j]=q_mid[j]
actual=make_native_hair_object("Guarded native actual midshaft research",replace(proof.bundle,positions=q_final_mid,radii=proof.bundle.radii),"#24190f")
ap,ar=pr.read_evaluated(actual,len(ids))
mask=np.ones(len(ids),bool);mask[j]=False
assert bit_equal(ap[mask],fp2[mask]) and bit_equal(ar,fr2) and bit_equal(ap[:,0],fp2[:,0])
assert bit_equal(ap[j],tp[j] if keep_mid else fp2[j])
assert bit_equal(q_final_mid[j,np.r_[0:4,5:8]],q_result[j,np.r_[0:4,5:8]])
obj=pr.make_poly("Native evaluated tessellation finite audit only",ap,ar)
xp,xr=pr.read_evaluated(obj,len(ids));assert bit_equal(xp,ap) and bit_equal(xr,ar)

# Complete the seam curvature audit of the prior midshaft candidate from
# the exact same native arrays, without changing it or redoing its fit.
seams=[]
for lo,hi in [(24,72),(24,36),(36,48),(48,60),(60,72),(24,24),(72,72)]:
 a0=max(0,lo-1);b0=min(85,hi+2)
 before_R=float(np.min(local_curvature_radii(old_mid[a0:b0].astype(float))))
 after_R=float(np.min(local_curvature_radii(xp[j,a0:b0].astype(float))))
 floor=max(10.*float(np.max(radius_mid[a0:b0])),min(.001,.5*before_R))
 seams.append(dict(centers=[lo,hi],old_min_m=before_R,new_min_m=after_R,floor_m=floor,pass_gate=bool(after_R>=floor)))
print("PRIOR_MID_SEAMS",json.dumps(seams),flush=True)
assert all(v["pass_gate"] for v in seams), "Prior midshaft seam curvature unresolved"
# Current true residual cohort: no other row is edited.
remaining_ids=(131,243,533,1537,5265,6528,88320)
ranked=[];before_residual={}
for ident in remaining_ids:
 rowidx=int(np.flatnonzero(ids==ident)[0])
 row,trace,arc=eval_trace(xp[rowidx],xr[rowidx],rowidx)
 assert row["radius_spans"][2]>0
 bevent=[]
 for li,(a0,a1,r0,r1,(tag,t,g)) in trace:
  if tag!="collision":continue
  bevent.append(dict(link=int(li+1),interval=int(li//12+1),gap_um=float(g*1e6)))
 ranked.append(dict(pool_id=ident,radius_counts=row["radius_spans"],worst_gap_um=min(x["gap_um"] for x in bevent),events=bevent))
 before_residual[rowidx]=(row,trace,arc)
ranked=sorted(ranked,key=lambda x:x["worst_gap_um"])
print("THIRD_RESIDUAL_RANK",json.dumps(ranked),flush=True)
assert ranked[0]["pool_id"]==533
ID3=533;k3=int(np.flatnonzero(ids==ID3)[0]);before3,trace3,arc3=before_residual[k3]
x3=xp[k3];r3=xr[k3];control3=q_final_mid[k3];n3=normals[k3]
assert np.linalg.norm(x3[0].astype(float)-canonical[k3])<=5.e-7
d3=np.diff(x3.astype(float),axis=0);L3=np.linalg.norm(d3,axis=1)
s3=2.*float(r3[0])
assert arc3[2]+1.e-6<s3<arc3[3]-1.e-6
boundary_fraction=(s3-arc3[2])/L3[2]
boundary_x=x3[2].astype(float)+boundary_fraction*d3[2]
boundary_r=float(r3[2])*(1.-boundary_fraction)+float(r3[3])*boundary_fraction
exact_boundary=exact_point_contact(boundary_x,boundary_r,rootfaces[k3])
R0=float(np.min(local_curvature_radii(x3[:13].astype(float))))
Rfloor=max(10.*float(np.max(r3[:13])),min(.001,.5*R0))
print("THIRD_SHAPE_BASE",json.dumps(dict(pool_id=533,root_status=before3["root_source_status"],first_three_link_um=(L3[:3]*1e6).tolist(),
 root_angles_deg=[angle(v,n3) for v in d3[:6]],first_three_turn_deg=maths.turns(x3[:4].astype(float)).tolist(),
 root12_min_curvature_m=R0,root_curvature_floor_m=Rfloor,first_control_distance_mm=float(np.linalg.norm(control3[1].astype(float)-control3[0])*1e3),
 second_control_from_root_mm=float(np.linalg.norm(control3[2].astype(float)-control3[0])*1e3),
 physical_boundary_arc_um=s3*1e6,third_link_fraction=float(boundary_fraction),boundary_exact=exact_boundary,
 radius_counts=before3["radius_spans"],old_counts=maths.inspect(surface,proxy,x3,r3,n3,False)[0].tolist())),flush=True)

# The one proposed family is the frozen first-link length/azimuth native
# inverse P1 with a source angle derived from all actual local witnesses.
# Collect prior real-facet witness classes at radius-exposed locations.
b1=native_cardinal(1);assert abs(b1[1]-7./128.)<1.e-16
p3=x3.astype(float);rr3=r3.astype(float)
w3=[]
pad=continuous.EPS+continuous.numeric_margin(p3)+TARGET_MARGIN_M
def add3(li,t,kind,eu=None):
 t=float(t);P=p3[li]*(1.-t)+p3[li+1]*t
 s=float(arc3[li]+L3[li]*t);R=float(rr3[li]*(1.-t)+rr3[li+1]*t)
 n,g,d=surface.gap(P)
 if n is None or not np.isfinite(g) or not np.isfinite(n).all():raise ValueError("Missing actual face, HOLD")
 n=np.asarray(n,float);n/=np.linalg.norm(n)
 # Do not force radius away inside the exact root zone; centerline is
 # still mandatory after source departure.
 target=R if s>=s3-1.e-12 else 0.
 need=max(target-g,-eu if eu is not None else 0.)+pad
 if need<=0:return
 gain=float((1.-t)*b1[li]+t*b1[li+1])
 w3.append(dict(li=int(li),t=t,s=s,R=R,g=float(g),n=n,need=float(need),gain=gain,kind=kind))
for li,(a0,a1,R0_,R1_,(tag,t,g)) in trace3:
 if tag!="safe":
  u=max(0.,min(1.,(s3-arc3[li])/L3[li]));tfull=u+(1.-u)*float(t)
  add3(li,tfull,"continuous_"+tag,float(g))
# Signed facet checks and actual centerline crossing witnesses, same
# bounded search, exact source exception only. No legacy proxy force.
for li in range(84):
 for _,t,_,_ in T.root_hits(p3[li],p3[li+1]):
  if li==0 and t==0.:continue
  add3(li,t,"actual_center_intersection")
 for t in (.25,.5,.75,1.):
  P=p3[li]*(1.-t)+p3[li+1]*t;s=float(arc3[li]+L3[li]*t)
  _,g,_=surface.gap(P);R=float(rr3[li]*(1.-t)+rr3[li+1]*t)
  if (s>s3 and g<R) or (s<=s3 and li>0 and g<0.):add3(li,t,"projected_true_facet")
# Exact boundary witness itself is necessary if collision is present.
if exact_boundary["strict_point_tag"]!="safe":add3(2,boundary_fraction,"exposure_boundary",exact_boundary["strict_point_gap_um"]*1.e-6)
w_spans=sorted(set(w["li"]//12 for w in w3))
assert len(w3)>0
old_u=d3[0]/L3[0];tan=old_u-n3*np.dot(old_u,n3);tan/=np.linalg.norm(tan)
angle0=float(np.radians(angle(d3[0],n3)));anglemax=float(np.radians(min(60.,np.degrees(angle0)+30.)))
A1=7./128.;solution=[]
status="one_theta"
for w in w3:
 nw=w["n"];g=w["gain"];a=float(np.dot(nw,tan));b=float(np.dot(nw,n3));old=float(np.dot(nw,old_u))
 if g<=1.e-9:
  status="nonpositive_native_gain_HOLD";solution.append(None);continue
 need_dir=old+w["need"]*A1/(g*L3[0])
 # Monotonic condition over allowed elevation range, no numerical grid.
 # a cosθ+b sinθ is increasing when θ+atan2(a,b) stays in
 # [-pi/2,pi/2]. Restrict the family rather than trying arbitrary angles.
 phi=float(np.arctan2(a,b));amp=float(np.hypot(a,b))
 max_dir=a*np.cos(anglemax)+b*np.sin(anglemax)
 if not (amp>1.e-12 and angle0+phi>=-np.pi/2 and anglemax+phi<=np.pi/2):
  status="nonmonotone_direction_HOLD";solution.append(None)
 elif need_dir>max_dir or need_dir/amp>1.:
  status="unreachable_within_first_angle_HOLD";solution.append(None)
 else:
  theta=max(angle0,float(np.arcsin(np.clip(need_dir/amp,-1.,1.))-phi));solution.append(theta)
 w.update(required_theta_deg=None if solution[-1] is None else float(np.degrees(solution[-1])),
     max_directional_lift_um=float(g*L3[0]/A1*(max_dir-old)*1e6),need_um=w["need"]*1e6)
# Record no raw vectors. Actual radius/signed/root contacts determine all required angles.
report3=dict(pool_id=533,status=status,witness_count=len(w3),source_intervals=w_spans,
   baseline_angle_deg=float(np.degrees(angle0)),allowed_angle_deg=float(np.degrees(anglemax)),
   maximum_required_angle_deg=None if any(a is None for a in solution) else float(np.degrees(max(solution))),
   rows=[dict(link=w["li"]+1,s_mm=w["s"]*1e3,kind=w["kind"],source_normal_alignment=float(np.dot(w["n"],n3)),
      native_gain=w["gain"],need_um=w["need"]*1e6,max_lift_um=w.get("max_directional_lift_um"),required_theta_deg=w.get("required_theta_deg")) for w in w3])
print("THIRD_WITNESS",json.dumps(report3),flush=True)

# One analytic source-witness inverse P1, no search/tuning.
assert report3["status"]=="one_theta" and report3["source_intervals"]==[0]
assert len(solution)==len(w3) and all(v is not None for v in solution)
theta=float(max(solution));assert angle0<=theta<=anglemax
direction=np.cos(theta)*tan+np.sin(theta)*n3
delta=L3[0]/A1*(direction-old_u)
q_trial=q_final_mid.copy()
q_trial[k3,1]=(control3[1].astype(float)+delta).astype(np.float32)
shift=float(np.linalg.norm(q_trial[k3,1].astype(float)-control3[1]))
assert shift<=FIRST_MAX_M and bit_equal(q_trial[k3,np.r_[0,2:8]],control3[np.r_[0,2:8]])
limit=int(np.argmax(solution))
print("THIRD_SINGLE_PROPOSAL",json.dumps(dict(pool_id=533,target_deg=float(np.degrees(theta)),first_control_shift_mm=shift*1e3,
    limiting_witness=report3["rows"][limit],required_legacy_root_angle_bound_deg=float(np.degrees(anglemax)))),flush=True)
objtrial=make_native_hair_object("Actual native worst third-link single witness angle",replace(proof.bundle,positions=q_trial,radii=proof.bundle.radii),"#24190f")
tp3,tr3=pr.read_evaluated(objtrial,len(ids))
assert bit_equal(tp3[:,::12],q_trial) and bit_equal(tr3,xr) and bit_equal(tp3[:,0],xp[:,0])
mask=np.ones(len(ids),bool);mask[k3]=False
assert bit_equal(tp3[mask],xp[mask])
bslots,bcounts=old_slots(x3,r3,n3)
good,gate=shape_measured(x3,tp3[k3],r3,n3,dict(design_first_link_m=float(L3[0])))
lp=np.linalg.norm(np.diff(tp3[k3,:4].astype(float),axis=0),axis=1)
cur_turn=maths.turns(tp3[k3,:4].astype(float));old_turn=maths.turns(x3[:4].astype(float))
gate["first_three_length_delta_um"]=np.abs(lp-L3[:3]).tolist()
gate["first_three_length_delta_um"]=[v*1e6 for v in gate["first_three_length_delta_um"]]
gate["first_three_turn_delta_deg"]=np.abs(cur_turn-old_turn).tolist()
if any(v>.1 for v in gate["first_three_length_delta_um"]):gate["failed"].append("old_rigid_link_length_0p1um")
if any(v>.1 for v in gate["first_three_turn_delta_deg"]):gate["failed"].append("old_rigid_pair_turn_0p1deg")
# Same legacy slot and geometry guards, no new root correction.
after,a_trace,a_arc=eval_trace(tp3[k3],tr3[k3],k3)
aslots,acounts=old_slots(tp3[k3],tr3[k3],n3)
old8_slots,old8_counts=old_slots(control3,control_r[k3],n3)
new8_slots,new8_counts=old_slots(q_trial[k3],control_r[k3],n3)
old8=ct.inspect_strand(surface,control3,control_r[k3],n3)[0].dict()
new8=ct.inspect_strand(surface,q_trial[k3],control_r[k3],n3)[0].dict()
if new8_slots-old8_slots or any(new8[k]>old8[k] for k in old8):gate["failed"].append("old_eight_gate_regression")
gate["failed"]+=pair_regressions(before3,after,trace3,a_trace,bslots,aslots)
if continuous.continuous_hold(after):gate["failed"].append("actual_strict_HOLD")
# Actual arc split must stay in the third link, a distinct candidate domain.
s_new=2.*float(tr3[k3,0])
actual_boundary=None
if not a_arc[2]+1.e-6<s_new<a_arc[3]-1.e-6:gate["failed"].append("actual_boundary_not_in_third_HOLD")
else:
 u=(s_new-a_arc[2])/(a_arc[3]-a_arc[2])
 x=tp3[k3,2].astype(float)*(1.-u)+tp3[k3,3].astype(float)*u
 R=float(tr3[k3,2])*(1.-u)+float(tr3[k3,3])*u
 actual_boundary=exact_point_contact(x,R,rootfaces[k3])
 if not actual_boundary["exact_all_safe"] or actual_boundary["strict_point_tag"]!="safe":gate["failed"].append("actual_boundary_finite_HOLD")
gate["actual_exposure_link"]=int(np.searchsorted(a_arc,s_new,side="right"))
# Actual model vs measured native before reinserting any row.
keep=bool(good and not gate["failed"])
print("THIRD_TRIAL",json.dumps(dict(pool_id=533,retained=keep,shape=gate,
  before_radius=before3["radius_spans"],after_radius=after["radius_spans"],
  before_rootH=root_hold(before3),after_rootH=root_hold(after),before_hardH=continuous.continuous_hold(before3),
  after_hardH=continuous.continuous_hold(after),before_old=bcounts.tolist(),after_old=acounts.tolist(),new_legacy_slots=sorted(aslots-bslots),
  before_bad_spans=strict_radius_bad_spans(trace3),after_bad_spans=strict_radius_bad_spans(a_trace),
  before_eight=old8,after_eight=new8,new_eight_slots=sorted(new8_slots-old8_slots),actual_boundary=actual_boundary)),flush=True)
q_out=q_final_mid.copy()
if keep:q_out[k3]=q_trial[k3]
genuine=make_native_hair_object("Guarded genuine native third-link result",replace(proof.bundle,positions=q_out,radii=proof.bundle.radii),"#24190f")
p_out,r_out=pr.read_evaluated(genuine,len(ids))
assert bit_equal(r_out,xr) and bit_equal(p_out[:,0],xp[:,0]) and bit_equal(p_out[mask],xp[mask])
assert bit_equal(p_out[k3],tp3[k3] if keep else xp[k3])
obj=pr.make_poly("Exact native evaluated finite contact audit only",p_out,r_out)
xp3,xr3=pr.read_evaluated(obj,len(ids));assert bit_equal(xp3,p_out) and bit_equal(xr3,r_out)
final3=[]
for k in range(len(ids)):
 assert np.linalg.norm(xp3[k,0].astype(float)-canonical[k])<=5.e-7
 row=continuous.inspect_continuous(T,surface,xp3[k],xr3[k],rootfaces[k],normals[k])
 c=maths.inspect(surface,proxy,xp3[k],xr3[k],normals[k],False)[0].tolist()
 final3.append((row,c))
 if (k+1)%60==0:print("THIRD_PROGRESS",k+1,flush=True)
def third_summary(mask):
 vals=[final3[k] for k in np.flatnonzero(mask)];q=[v[0] for v in vals]
 return dict(n=len(q),radius_clear=sum(not (v["radius_spans"][1] or v["radius_spans"][2]) for v in q),
  radius_collisions=sum(bool(v["radius_spans"][2]) for v in q),radius_uncertain_only=sum(bool(v["radius_spans"][1] and not v["radius_spans"][2]) for v in q),
  radius_span_counts=np.asarray([v["radius_spans"] for v in q],np.int64).reshape(-1,3).sum(0).tolist(),
  hard_HOLD=sum(continuous.continuous_hold(v) for v in q),root_HOLD=sum(root_hold(v) for v in q),
  old_fail_rows=sum(any(v[1]) for v in vals),old_counts=np.asarray([v[1] for v in vals],np.int64).reshape(-1,5).sum(0).tolist())
after_final,c_final=final3[k3]
print("THIRD_FINAL",json.dumps(dict(applied=int(keep),all_other_162_native_bit_exact=True,all_roots_and_radii_bit_exact=True,
 groups={k:third_summary(v) for k,v in {**groups,"target":ids==533}.items()},
 transition=dict(pool_id=533,modified=bool(keep),before_radius=before3["radius_spans"],after_radius=after_final["radius_spans"],
   before_rootH=root_hold(before3),after_rootH=root_hold(after_final),before_hardH=continuous.continuous_hold(before3),
   after_hardH=continuous.continuous_hold(after_final),before_old=bcounts.tolist(),after_old=c_final))),flush=True)
