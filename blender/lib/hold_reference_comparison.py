"""Source comparison and explicit geometry-axis hinge math, not a new evaluator.

No skinning, target scene, angle clamps, frame replacement or ROM changes.
"""
from __future__ import annotations

from dataclasses import replace
import math

import numpy as np

from .hold_bvh_intake import BvhClip, BvhIntakeError, evaluate_native_fk
from .hold_source_analysis import source_report, UP
from .hold_gnm_transfer_diagnostic import (
    _frames, _axis_angles_xyz, signed_knee_geometry, diagnose_transfer,
)
from .retarget_math_prototype import RetargetError, validate_target_layout


def explicit_anatomical_hinge(canonical_rotation, target_axis, flex_limits):
    """Proposed explicit physical-axis representation of a pure source hinge.

    Source canonical X rotation only (verified SO(3) and fixed axis);
    flex angle must be within the UNCHANGED semantic ROM. Return an
    explicit axis-angle matrix, not a SIGN-mapped Euler representation.
    This is only a math check. A production evaluator must explicitly
    support/validate this anatomical axis, actual body geometry, motion
    continuity and contacts before use. Never clip a negative angle.
    """
    r = np.asarray(canonical_rotation,dtype=np.float64)
    axis = np.asarray(target_axis,dtype=np.float64)
    if (r.shape != (3,3) or not np.isfinite(r).all()
            or np.max(np.abs(r.T@r-np.eye(3)))>2e-6
            or abs(np.linalg.det(r)-1)>2e-6):
        raise RetargetError("invalid source canonical rotation")
    if (axis.shape!=(3,) or not np.isfinite(axis).all()
            or abs(np.linalg.norm(axis)-1.)>1e-6):
        raise RetargetError("invalid explicit target hinge axis")
    # Compare to the actual pure canonical flex matrix, not an axis guess.
    theta = math.atan2(float(r[2,1]),float(r[1,1]))
    c,s = math.cos(theta),math.sin(theta)
    pure = np.array([[1.,0.,0.],[0.,c,-s],[0.,s,c]])
    if np.max(np.abs(r-pure)) > 1e-6:
        raise RetargetError("source delta is not a pure canonical X hinge")
    if (not isinstance(flex_limits,(tuple,list)) or len(flex_limits)!=2
            or any(type(v) not in (int,float) or not math.isfinite(v) for v in flex_limits)
            or flex_limits[0]>flex_limits[1]):
        raise RetargetError("invalid existing flex ROM")
    angle = math.degrees(theta)
    if not flex_limits[0]<=angle<=flex_limits[1]:
        raise RetargetError("source hinge flex outside existing ROM")
    x,y,z = axis
    cross = np.array([[0.,-z,y],[z,0.,-x],[-y,x,0.]])
    out = c*np.eye(3)+(1-c)*np.outer(axis,axis)+s*cross
    return angle,out


def compare_reference(clip: BvhClip,target_rig,target_bind,target_bone_orient):
    """Scalar source/target analysis; no retarget claim for a missing window."""
    cal, report = source_report(clip)
    validate_target_layout(target_rig)
    if cal is None:
        return {"source":report,"knee_zero":None,"transfer":None,
                "reason":"no stationary reference","actor_retargeted":False}
    names = {j.name:i for i,j in enumerate(clip.joints)}
    baseline = np.zeros((1,clip.channel_count))
    root_count = len(clip.joints[0].channels)
    baseline[0,:root_count] = clip.values[0,:root_count]
    if not np.allclose(clip.values[:,:root_count],baseline[0,:root_count],atol=1e-9,rtol=0):
        raise BvhIntakeError("source outer world frame not constant")
    rest_p,rest_r = evaluate_native_fk(replace(clip,values=baseline))
    p,r = evaluate_native_fk(clip)
    p0,r0 = rest_p[0],rest_r[0]
    sf = _frames(p0,names,True,UP)
    tn = {name:i for i,name in enumerate(target_rig["jointNames"])}
    target = _frames(np.asarray(target_bind),tn,False,np.array([0.,1.,0.]))
    a,b=cal.frames
    knee_report = {}
    selected = report["best_window_contact_candidates"]
    repeat = selected["candidate_same_side_repeat"] if selected else None
    for side in ("left","right"):
        s=side.capitalize()
        u,k,f = [names[s+x] for x in ("UpLeg","Leg","Foot")]
        pname,jname=side+"_leg",side+"_knee"
        gp=r[:,u]@r0[u].T@sf[pname];gj=r[:,k]@r0[k].T@sf[jname]
        delta=(sf[pname].T@sf[jname]).T@(np.swapaxes(gp,-1,-2)@gj)
        xyz=_axis_angles_xyz(delta)
        geometry=signed_knee_geometry(p[:,u],p[:,k],p[:,f],gp[:,:,0])
        zero=float(np.linalg.norm(np.cross((p0[u]-p0[k])/np.linalg.norm(p0[u]-p0[k]),
                                          (p0[k]-p0[f])/np.linalg.norm(p0[k]-p0[f]))))
        axis=target[jname][:,0]
        flex_limits=target_rig["rom"][jname]["flex"]
        pass_mask=np.zeros(len(p),dtype=bool)
        consistency = 0.
        for i,rot in enumerate(delta):
            try: angle,matrix=explicit_anatomical_hinge(rot,axis,flex_limits)
            except RetargetError:continue
            pass_mask[i]=True
            expected=target[jname]@rot@target[jname].T
            consistency=max(consistency,float(np.max(np.abs(matrix-expected))))
        if consistency>2e-6:
            raise RetargetError("declared axis-angle hinge vs geometry transfer disagrees")
        knee_report[side]={"source_neutral_segment_cross_norm":zero,
            "quiet_range_deg":[float(xyz[a:b+1,0].min()),float(xyz[a:b+1,0].max())],
            "quiet_median_deg":float(np.median(xyz[a:b+1,0])),
            "source_full_negative_frames":int(np.sum(xyz[:,0]<0)),
            "geometry_vs_model_signed_max_error_deg":float(np.max(np.abs(geometry-xyz[:,0]))),
            "source_off_axis_max_deg":float(np.max(np.abs(xyz[:,1:]))),
            "target_geometry_axis_deviation_from_world_x_deg":math.degrees(math.acos(float(np.clip(axis@np.array([1.,0,0]),-1,1)))),
            "explicit_anatomical_hinge_math_pass":int(np.sum(pass_mask)),
            "explicit_anatomical_hinge_matrix_error":consistency,
            "existing_flex_ROM":list(flex_limits),"no_zero_offset":True}
        if repeat is not None:
            lo,_,hi=repeat["candidate_onsets"]
            knee_report[side]["explicit_hinge_math_pass_in_candidate_cycle"]=int(np.sum(pass_mask[lo:hi+1]))
    transfer=diagnose_transfer(clip,target_rig,target_bind,target_bone_orient) if repeat else None
    return {"source":report,"knee_zero":knee_report,"transfer":transfer,
            "reason":"full transfer remains HOLD" if transfer else "no geometric/source contact repeat",
            "explicit_anatomical_hinge_is_proposed_math_only":True,
            "actual_weighted_skin_contact_evaluated":False,"actor_retargeted":False}
