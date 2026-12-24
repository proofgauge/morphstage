"""Explain the exact 002 temporal failure; no new candidate or correction.

The original selected source, point identity, full rotations, measured
clock, ankle goals, finite IK branches and actual skin are untouched.
All output is scalar diagnostics, not a pose/trajectory export.
"""
from __future__ import annotations
import math
import numpy as np

from .hold_cross_source_support import diagnose_cross_source
from .hold_constrained_retarget_diagnostic import FLOOR,_partial_pose_frame
from .hold_support_transfer_diagnostic import SIDES
from .constrained_retarget_prototype import choose_continuous
from .retarget_math_prototype import RetargetError
from .gnm_io import apply_morphs
from .lbs import linear_blend_skin


def jerk(x,dt):
    q=np.asarray(x,dtype=np.float64)
    if q.ndim!=2 or q.shape[1]!=3 or len(q)<4 or not np.isfinite(q).all() or not math.isfinite(dt) or dt<=0:
        raise ValueError("invalid finite-difference trace")
    return np.diff(q,n=3,axis=0)/dt**3


def _norm(v):
    return float(np.linalg.norm(v))


def _peak(v,first,stencil_offset):
    n=np.linalg.norm(v,axis=1);i=int(np.argmax(n))
    return {"norm_max":float(n[i]),"peak_stencil_end_frame":int(first+i+stencil_offset)}


def _pair_at(a,b):
    na=_norm(a);nb=_norm(b)
    return {"first_norm":na,"second_norm":nb,"resultant_norm":_norm(a+b),
            "dot_product":float(a@b),"cosine":float((a@b)/(na*nb)) if na>0 and nb>0 else None}


def _vector_at(v):
    return {"m_s3_xyz":[float(x) for x in v],"norm_m_s3":_norm(v),
            "horizontal_m_s3":_norm(v[[0,2]]),"vertical_signed_m_s3":float(v[1])}


def _so3_rate(rotations,dt):
    """Geodesic increment vectors in the existing relevant reference frame.

    Matrix log of R[n+1] R[n]^T, no componentwise Euler differentiation or
    wrapping. Derivatives of these sampled rates remain diagnostics,
    not claims about measured angular accelerometers/clinical limits.
    """
    r=np.asarray(rotations,dtype=np.float64)
    if (r.ndim!=3 or r.shape[1:]!=(3,3) or len(r)<4 or not np.isfinite(r).all()
            or np.max(np.abs(r.swapaxes(-1,-2)@r-np.eye(3)))>2e-6):
        raise ValueError("invalid rotation samples")
    Q=r[1:]@r[:-1].swapaxes(-1,-2)
    vee=.5*np.column_stack((Q[:,2,1]-Q[:,1,2],Q[:,0,2]-Q[:,2,0],Q[:,1,0]-Q[:,0,1]))
    sin=np.linalg.norm(vee,axis=1);cos=(np.trace(Q,axis1=1,axis2=2)-1)/2.
    theta=np.arctan2(sin,cos)
    if np.any(theta>math.pi/2):raise RetargetError("large angular increment ambiguous")
    factor=np.divide(theta,sin,out=np.ones_like(theta),where=sin>1e-12)
    return vee*factor[:,None]/dt


def angular_summary(rotations,dt,first):
    omega=_so3_rate(rotations,dt)
    return {
        "sampled_rate_deg_s":_peak(np.rad2deg(omega),first,1),
        "sampled_rate_first_difference_deg_s2":_peak(np.rad2deg(np.diff(omega,axis=0)/dt),first,2),
        "sampled_rate_second_difference_deg_s3":_peak(np.rad2deg(np.diff(omega,n=2,axis=0)/dt**2),first,3)}


def _decompose(data,asset,local,targets,spec,masks,candidates,ticks,dt):
    lo,hi=int(ticks[0]),int(ticks[-1])
    if (lo,hi)!=(609,643):raise RetargetError("must use original selected 002 run")
    s="right";tn=data["tn"];sn=data["names"];bind=data["bind"]
    f,t=[tn[s+"_"+j] for j in ("foot","toe_base")]
    ids,chosen,station,_,_=spec[s]
    idx=int(ids[chosen])
    weight=float(np.sum(asset["skin_weight"][idx]*(asset["skin_index"][idx]==t)))
    p=apply_morphs(asset,{})[idx].astype(np.float64)
    R=targets[s][1];D=local[s][ticks]
    rigid=np.einsum("nij,j->ni",R,p-bind[f])
    toe_local=weight*(np.einsum("nij,j->ni",D,p-bind[t])-(p-bind[t]))
    toe=np.einsum("nij,nj->ni",R,toe_local)
    goal=targets[s][0]
    expected=station[None]-rigid-toe
    equality=float(np.max(np.linalg.norm(goal-expected,axis=1)))
    if equality>1e-10:raise RetargetError("fixed-point ankle goal not same analytical decomposition")
    source=data["source_world"][ticks,sn["RightFoot"]]
    correction=goal-source
    js,jc,jg=jerk(source,dt),jerk(correction,dt),jerk(goal,dt)
    jr,jt=-jerk(rigid,dt),-jerk(toe,dt)
    norm=np.linalg.norm(jg,axis=1);ip=int(np.argmax(norm))
    peak_frame=lo+ip+3
    e1=float(np.max(np.linalg.norm(js+jc-jg,axis=1)))
    e2=float(np.max(np.linalg.norm(jr+jt-jg,axis=1)))
    if max(e1,e2)>1e-6:raise RetargetError("third-difference identities failed")
    # Quantities at exactly the target peak stencil, not unrelated maxima.
    at_peak={"end_frame":peak_frame,"source":_vector_at(js[ip]),"station_correction":_vector_at(jc[ip]),
             "fixed_target":_vector_at(jg[ip]),"negative_rigid_rotation_contribution":_vector_at(jr[ip]),
             "negative_toe_rotation_contribution":_vector_at(jt[ip]),
             "source_plus_correction":_pair_at(js[ip],jc[ip]),
             "rigid_plus_toe":_pair_at(jr[ip],jt[ip])}
    decomp={"goal_derivative_identity_error_m_s3":max(e1,e2),"goal_position_identity_error_m":equality,
            "source_ankle_jerk_m_s3":_peak(js,lo,3),"fixed_target_jerk_m_s3":_peak(jg,lo,3),
            "correction_jerk_m_s3":_peak(jc,lo,3),"rigid_rotation_jerk_contribution_m_s3":_peak(jr,lo,3),
            "toe_rotation_jerk_contribution_m_s3":_peak(jt,lo,3),
            "actual_point_to_ankle_bind_distance_m":_norm(p-bind[f]),
            "actual_point_to_ankle_max_rotated_distance_m":float(np.linalg.norm(rigid+toe,axis=1).max()),
            "actual_point_to_toe_bind_distance_m":_norm(p-bind[t]),"fixed_point_toe_skin_weight":weight,
            "target_peak_stencil_decomposition":at_peak,
            "source_foot_world_angular":angular_summary(R,dt,lo),
            "source_mapped_toe_local_angular":angular_summary(D,dt,lo)}
    # Same existing DP, no candidate added/removed or branch costs changed.
    seq={s:choose_continuous(candidates[s],dt) for s in SIDES}
    joints={}
    for s in SIDES:
        for key,attr in (("leg","hip_rotation"),("knee","knee_rotation"),("foot","foot_rotation")):
            target=np.array([getattr(c,attr) for c in seq[s]])
            source_local=data["prefs"][s+"_"+key][ticks]
            joints[s+"_"+key]={"actual_IK":angular_summary(target,dt,lo),
                              "source_mapped_local_preference":angular_summary(source_local,dt,lo)}
    both=np.flatnonzero(masks["left"]|masks["right"])
    sub={"positions":asset["positions"][both],
         "morphs":{k:v[both] for k,v in asset["morphs"].items()},
         "correctives":{k:v[both] for k,v in asset["correctives"].items()}}
    right=masks["right"][both]
    points=[];lowest=[];min_y=[];within=[];actual_ankle=[]
    for n,i in enumerate(ticks):
        wp,wr,cor=_partial_pose_frame(data,asset,seq,n,i)
        for ss in SIDES:
            ff,tt=[tn[ss+"_"+j] for j in ("foot","toe_base")]
            wr[tt]=wr[ff]@local[ss][i]
        sk=linear_blend_skin(apply_morphs(sub,{},cor),asset["joint_bind"],asset["skin_index"][both],
                            asset["skin_weight"][both],wp.astype(np.float32),wr.astype(np.float32))
        if not np.isfinite(sk).all():raise RetargetError("nonfinite actual skin")
        q=sk[right].astype(np.float64);points.append(q[chosen]);lowest.append(int(np.argmin(q[:,1])))
        y=float(np.min(q[:,1]));min_y.append(y-FLOOR);within.append(float(q[chosen,1]-y))
        actual_ankle.append(wp[f].copy())
    pts=np.array(points);ank=np.array(actual_ankle);actual_jerk=jerk(ank,dt)
    if np.max(np.linalg.norm(ank-goal,axis=1))>1e-9:raise RetargetError("actual IK ankle goal mismatch")
    skin={"actual_lowest_material_id_is_same_as_selected_ticks":sum(q==chosen for q in lowest),
          "actual_lowest_material_id_changes":int(np.sum(np.diff(lowest)!=0)),
          "actual_surface_floor_min_max_m":[float(min(min_y)),float(max(min_y))],
          "selected_point_above_actual_min_max_m":float(max(within)),
          "actual_material_point_station_error_max_m":float(np.linalg.norm(pts-station,axis=1).max()),
          "actual_material_point_residual_jerk_max_m_s3":_peak(jerk(pts-station,dt),lo,3)["norm_max"],
          "actual_IK_ankle_jerk_max_m_s3":_peak(actual_jerk,lo,3)["norm_max"],
          "actual_IK_ankle_goal_residual_jerk_max_m_s3":_peak(jerk(ank-goal,dt),lo,3)["norm_max"],
          "ground_skin_measurement_not_used_to_modify_ankle_goal":True}
    # Numerical sensitivity only. A bounded independent per-tick positional
    # error epsilon enters ||Delta^3|| with coefficient sum 8/dt^3.
    # This does not assert that the authentic source has any such error.
    sensitivity={"position_sample_error_bound_1um_jerk_m_s3":8.e-6/dt**3,
                 "position_sample_error_bound_10um_jerk_m_s3":8.e-5/dt**3,
                 "known_source_sample_measurement_error":False,
                 "measured_ground_forces_or_contact_pressure_available":False,
                 "true_anatomical_toe_ROM_or_joint_axis_verified":False}
    return {"stencil_decomposition":decomp,"local_joint_rotation_derivatives":joints,
            "actual_weighted_skin_floor_and_IK_residuals":skin,"numeric_sensitivity_not_capture_error":sensitivity}


def diagnose_cross_source_jerk(clip,asset,fixture_path):
    details={}
    def callback(data,local,targets,spec,masks,candidates,ticks):
        details.update(_decompose(data,asset,local,targets,spec,masks,candidates,ticks,clip.frame_time_s))
    original=diagnose_cross_source(clip,asset,fixture_path,detail_callback=callback)
    if original.get("conditional_complete_selected_run_numeric_pass") or not details or not original.get(
            "full_selected_run_joints_valid"):
        raise RetargetError("expected exact stored 002 joint and temporal outcome")
    base=original["actual_weighted_blocks"][0]["sides"]["right"]
    decomp=details["stencil_decomposition"]
    if (abs(base["target_ankle_third_difference_m_s3"]-
             decomp["fixed_target_jerk_m_s3"]["norm_max"])>1e-6 or
        abs(base["source_ankle_third_difference_m_s3"]-
             decomp["source_ankle_jerk_m_s3"]["norm_max"])>1e-6):
        raise RetargetError("decomposition no longer matches original failed checker")
    return {"source_sha256":original["source_sha256"],"target_source_weights_sha256":original["target_source_weights_sha256"],
            "frames":[609,643],"same_source_selected_material_clock_orientation_and_goals":True,
            "original_checker_still_failed":True,"original_jerk_ratio":base["source_relative_ankle_jerk_ratio"],
            "original_jerk_guard":1.15,"decomposition":details,
            "no_new_correction_or_pose_accepted":True,"upper_body_neutral":True}
