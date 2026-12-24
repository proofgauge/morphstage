"""Isolate authored reach-height twist-grid branch jumps and one zero branch.

No measured capture, smoothing, retiming, floor/ROM threshold edits or
production solver. Both candidates use the same 241 original ankle goals,
root, hinge geometry and neutral preference. Only the candidate set differs.
"""
from __future__ import annotations

import math
import numpy as np

from .constrained_retarget_prototype import axis_rotation,align_vectors,hinge_reach_angles
from .authored_root_height import SOFTMIN_M,RESERVE_M
from .authored_one_step_diagnostic import RATE,LIFT
from .gait_cause_audit import _authored_body,metrics,_subset_report
from .retarget_math_prototype import RetargetError

DT=1./RATE


def angular_trace(rotations):
    """Angular log increments in parent-local frame, then finite differences."""
    R=np.asarray(rotations,dtype=np.float64)
    if (R.ndim!=3 or R.shape[1:]!=(3,3) or len(R)<4 or not np.isfinite(R).all()
            or np.max(np.abs(np.swapaxes(R,1,2)@R-np.eye(3)))>2e-6
            or np.max(np.abs(np.linalg.det(R)-1.))>2e-6):
        raise ValueError("proper local rotation series required")
    rel=R[1:]@np.swapaxes(R[:-1],1,2)
    skew=.5*np.column_stack((rel[:,2,1]-rel[:,1,2],rel[:,0,2]-rel[:,2,0],rel[:,1,0]-rel[:,0,1]))
    sin=np.linalg.norm(skew,axis=1);cos=(np.trace(rel,axis1=1,axis2=2)-1.)/2.
    angle=np.arctan2(sin,cos)
    if np.any((sin<1e-10)&(cos<0.)):raise RetargetError("ambiguous near-pi rotation increment")
    w=np.rad2deg(skew*np.divide(angle,sin,out=np.ones_like(angle),where=sin>1e-10)[:,None])/DT
    a=np.diff(w,axis=0)/DT;j=np.diff(a,axis=0)/DT
    return w,a,j


def _sinusoid_range(c,a,b,lo,hi):
    if not np.isfinite([c,a,b,lo,hi]).all() or not lo<=hi:
        raise ValueError("invalid continuous sinusoid")
    phase=math.atan2(b,a)
    q=[lo,hi]+[phase+k*math.pi for k in range(-3,4) if lo<=phase+k*math.pi<=hi]
    v=[c+a*math.cos(x)+b*math.sin(x) for x in q]
    return float(min(v)),float(max(v))


def zero_branch_geometry_proof(u,v,axis,limits,*,hip_offset_y,goal_y_min,side,height):
    """Continuous straightest neutral alignment is nonsingular, or fail.

    Existing hinge D² is strictly monotone on the real ROM. Conservative
    all-time vertical separation supplies a lower reach distance and hence
    an upper hinge-angle bound. The neutral resultant and target delta
    both have strictly negative Y, so they can never become antipodal.
    This proves continuity of the chosen geometric branch, not continuous
    semantic ROM, actual flesh collision or balance.
    """
    u=np.asarray(u,dtype=np.float64);v=np.asarray(v,dtype=np.float64)
    n=np.asarray(axis,dtype=np.float64)
    if (u.shape!=(3,) or v.shape!=(3,) or n.shape!=(3,) or not all(np.isfinite(x).all() for x in (u,v,n))
            or not np.isfinite([hip_offset_y,goal_y_min,*limits]).all()
            or not 0.<=limits[0]<=limits[1]<=180. or side not in ("left","right")
            or not height or not height["continuous_geometric_reach_certificate"]):
        raise ValueError("expected unchanged reach-height geometry")
    nlen=float(np.linalg.norm(n))
    if not np.isfinite(nlen) or nlen<=1e-9:
        raise ValueError("invalid finite hinge axis")
    n=n/nlen;par=n*(n@v);perp=v-par;cross=np.cross(n,v)
    A=float(2.*(u@perp));B=float(2.*(u@cross))
    lo,hi=np.deg2rad(limits)
    d2_derivative=_sinusoid_range(0.,B,-A,lo,hi)
    strict_monotone=d2_derivative[1]<-1e-12
    yfloor=min(x["continuous_root_max_bound_floor_m"] for x in height["sides"].values())-SOFTMIN_M*math.log(2.)-RESERVE_M
    down=yfloor+hip_offset_y-(goal_y_min+(LIFT if side=="left" else 0.))
    reach=height["sides"][side]["hinge_reach_distance_interval_m"]
    if not (strict_monotone and 0.<down<reach[1]):
        return {"continuous_unique_nonsingular_geometric_branch":False,
                "D2_derivative_bound_m2_per_rad":list(d2_derivative),
                "continuous_target_downward_component_lower_m":down}
    if down<=reach[0]:
        theta_max=hi
    else:
        roots=hinge_reach_angles(u,v,n,down,limits)
        if len(roots)!=1:
            return {"continuous_unique_nonsingular_geometric_branch":False,"distance_bound_root_count":len(roots)}
        theta_max=roots[0]
    dy=_sinusoid_range(float(u[1]+par[1]),float(perp[1]),float(cross[1]),lo,theta_max)
    return {"continuous_unique_nonsingular_geometric_branch":dy[1]<0.,
            "D2_derivative_bound_m2_per_rad":list(d2_derivative),
            "continuous_target_downward_component_lower_m":down,
            "continuous_hinge_angle_upper_deg":math.degrees(theta_max),
            "continuous_neutral_resultant_Y_bound_m":list(dy),
            "no_antipodal_alignment":dy[1]<0.,
            "not_continuous_other_joint_ROM_or_dynamic_balance":True}


def selection_report(side,seq,candidate_ids,root_counts,hips,goals,u,v,axis,height,asset):
    if len(seq)!=241 or len(candidate_ids)!=241 or len(root_counts)!=241:
        raise RetargetError("expected all unchanged original ticks")
    delta=goals-hips
    tw=np.rad2deg([c.twist_rad for c in seq])
    actual={"hip":np.array([c.hip_rotation for c in seq]),
            "knee":np.array([c.knee_rotation for c in seq]),
            "ankle":np.array([c.foot_rotation for c in seq])}
    initial=[];error=0.;foot_error=0.;alignment=[]
    for i,c in enumerate(seq):
        d=u+c.knee_rotation@v
        b=align_vectors(d,delta[i])
        expected=axis_rotation(delta[i],c.twist_rad)@b
        error=max(error,float(np.max(np.abs(expected-c.hip_rotation))))
        foot_error=max(foot_error,float(np.max(np.abs((expected@c.knee_rotation).T-c.foot_rotation))))
        alignment.append(float((d@delta[i])/(np.linalg.norm(d)*np.linalg.norm(delta[i]))))
        initial.append(b)
    if max(error,foot_error)>1e-10:
        raise RetargetError("declared twist decomposition does not reconstruct selected candidate")
    base={"hip":np.array(initial),"knee":actual["knee"],
          "ankle":np.swapaxes(np.array(initial)@actual["knee"],1,2)}
    dtw=np.diff(tw);tw_jerk=np.diff(tw,n=3)/DT**3
    changes=np.flatnonzero(np.abs(dtw)>1e-10)
    result={"selected_unique_twists_deg":sorted(set(float(x) for x in np.round(tw,12))),
            "nonzero_twist_grid_change_count":int(len(changes)),
            "first_last_twist_change_end_ticks":[int(changes[0]+1),int(changes[-1]+1)] if len(changes) else None,
            "max_twist_step_deg":float(np.max(np.abs(dtw))),
            "max_twist_third_difference_deg_s3":float(np.max(np.abs(tw_jerk))),
            "analytic_root_count_range":[min(root_counts),max(root_counts)],
            "alignment_direction_dot_min":float(min(alignment)),
            "actual_rotation_reconstruction_max_residual":max(error,foot_error),
            "peak_joint_angular_jerk_stencils":{}}
    for name in actual:
        w,a,j=angular_trace(actual[name]);bw,ba,bj=angular_trace(base[name])
        peak=int(np.argmax(np.linalg.norm(j,axis=1)))
        i=list(range(peak,peak+4))
        result["peak_joint_angular_jerk_stencils"][name]={
            "stencil_ticks":i,"stencil_twist_deg":tw[i].tolist(),
            "stencil_candidate_indices":list(map(int,[candidate_ids[k] for k in i])),
            "stencil_knee_flex_deg":[float(seq[k].knee_flex_deg) for k in i],
            "actual_peak_angular_jerk_deg_s3":float(np.linalg.norm(j[peak])),
            "base_no_twist_at_same_stencil_jerk_deg_s3":float(np.linalg.norm(bj[peak])),
            "base_no_twist_global_peak_angular_jerk_deg_s3":float(np.linalg.norm(bj,axis=1).max()),
            "twist_scalar_third_difference_at_same_stencil_deg_s3":float(tw_jerk[peak]),
            "not_vector_additive_or_a_ROM_acceptance_test":True}
    tn={s:i for i,s in enumerate(asset["rig"]["jointNames"])}
    bind=asset["joint_bind"].astype(np.float64)
    h=bind[tn[side+"_leg"]]-bind[tn["hips"]]
    result["zero_branch_continuity_proof"]=zero_branch_geometry_proof(
        u,v,axis,asset["rig"]["rom"][side+"_knee"]["flex"],hip_offset_y=float(h[1]),
        goal_y_min=float(goals[0,1]),side=side,height=height)
    return result


def audit_twist(asset,zero_twist_branch):
    rows={}
    def selection(*args):
        side=args[0]
        rows[side]=selection_report(*args,asset)
    # Candidate constrained to the one existing zero twist, never a
    # best-of-many angles or smoothing of the grid-selected pose.
    b,R,p,labels,d=_authored_body(asset,reachable_height=True,
                                  zero_twist_branch=zero_twist_branch,selection_observer=selection)
    out={"zero_twist_branch":zero_twist_branch,"selection":rows,"numeric":d}
    if b is not None:
        out["full"]=metrics(b,R,DT,p,labels)
        out["initial_static"]=_subset_report(b,R,DT,p,labels,0,30)
        out["terminal_static"]=_subset_report(b,R,DT,p,labels,210,240)
    out["one_continuous_zero_branch_geometric_proof"]=bool(zero_twist_branch and len(rows)==2 and
        all(x["zero_branch_continuity_proof"]["continuous_unique_nonsingular_geometric_branch"] for x in rows.values()))
    out["natural_gait_accepted"]=False
    return out
