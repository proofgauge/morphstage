"""Freeze the gated 36-tick solution; test six neighboring samples per side.

Do not optimize the prior interval, change material points, move the source
root, alter source time, infer unknown support, loosen any gate, or stitch a
failed gap. This is a local-only lower-body diagnostic, not a full gait.
"""
from __future__ import annotations
from types import SimpleNamespace
import numpy as np

from .hold_support_roll_diagnostic import (
    diagnose_support_roll, _vectors_for, one_minimum_transfer, _small_so3, _pelvis_rejections)
from .hold_support_transfer_diagnostic import (
    FIRST,LAST,RIGHT_FIRST,SIDES,_source_and_maps,_targets,_fit_lists,explicit_marker_states,
    provisional_foot_vectors)
from .hold_constrained_retarget_diagnostic import (
    FLOOR,FLOOR_TOL_L,ANCHOR_RESIDUAL_L,SLIP_L_S,SOURCE_WEIGHTS,_source_frames,_partial_pose_frame)
from .constrained_retarget_prototype import choose_continuous, rotation_distance
from .retarget_math_prototype import RetargetError
from .gnm_io import apply_morphs
from .plant import foot_masks
from .lbs import linear_blend_skin

N=6
PRE=tuple(range(FIRST-N,FIRST))
POST=tuple(range(LAST+1,LAST+1+N))
BOUNDARY=(FIRST,FIRST+1,FIRST+2,LAST-2,LAST-1,LAST)


def _range(v):
    return [float(np.min(v)),float(np.max(v))]


def _boundary_candidate(data,wr,side):
    """Only the exact emitted core matrices at the seam enter DP cost.

    The fixed core endpoint is not a new solve. This boundary object's
    source-deviation cost is constant, therefore irrelevant to selection.
    """
    tn=data["tn"]
    parent=tn["hips"];r=[]
    for key in ("leg","knee","foot"):
        child=tn[side+"_"+key]
        r.append(wr[parent].astype(np.float64).T@wr[child].astype(np.float64))
        parent=child
    return SimpleNamespace(hip_rotation=r[0],knee_rotation=r[1],foot_rotation=r[2],
                           source_deviation_rad=(0.,0.,0.))


def choose_frozen_neighbor(neighbor_candidates,endpoint,dt,before):
    """Use the existing finite DP with one immutable boundary solution."""
    if not neighbor_candidates or any(not x for x in neighbor_candidates):
        raise RetargetError("infeasible neighbor cannot join core")
    seq=choose_continuous((list(neighbor_candidates)+[[endpoint]]) if before else
                           ([[endpoint]]+list(neighbor_candidates)),dt)
    ix=-1 if before else 0
    if seq[ix] is not endpoint:raise RetargetError("fixed core endpoint was replaced")
    return seq[:-1] if before else seq[1:]


def _recover_stations(data,asset,local,masks):
    """Recreate only fixed geometric stations of exact prior model."""
    ticks=np.arange(FIRST,LAST+1)
    baseline,spec,_=_targets(data,asset,local,masks,ticks)
    v,args=_vectors_for(data,asset,local,spec,ticks)
    ar,L,R=args["right"]
    def interp(a,b,u):
        return provisional_foot_vectors(*ar,_small_so3(L[a],L[b],u),_small_so3(R[a],R[b],u))
    ids,old,station,_,_=spec["right"]
    j,new,alpha,q,roll=one_minimum_transfer(v["right"],old,RIGHT_FIRST-FIRST,
                                            FLOOR_TOL_L*data["lengths"]["right"],interp)
    if (ticks[j-1],ticks[j])!=(2946,2947):
        raise RetargetError("original right roll station changed")
    new_station=station+(q[new]-q[old]);new_station[1]=FLOOR
    if np.linalg.norm((station-q[old])-(new_station-q[new]))>1e-9:
        raise RetargetError("original roll closure changed")
    return dict(spec,right=(ids,new,new_station,int(ticks[j]),LAST)),alpha


def _skin(data,asset,masks,local,wp,wr,corr):
    both=np.flatnonzero(masks["left"]|masks["right"])
    subset={"positions":asset["positions"][both],
            "morphs":{k:v[both] for k,v in asset["morphs"].items()},
            "correctives":{k:v[both] for k,v in asset["correctives"].items()}}
    sk=linear_blend_skin(apply_morphs(subset,{},corr),asset["joint_bind"],asset["skin_index"][both],
                         asset["skin_weight"][both],wp.astype(np.float32),wr.astype(np.float32))
    if not np.isfinite(sk).all():raise RetargetError("nonfinite actual neighbor foot skin")
    return {s:sk[masks[s][both]] for s in SIDES}


def _extension(data,asset,local,masks,stations,frozen,ticks,dt,before):
    associated="left" if before else "right"
    edge=FIRST if before else LAST
    adjacent=list(range(FIRST,FIRST+3)) if before else list(range(LAST-2,LAST+1))
    targets={};tn=data["tn"];sn=data["names"]
    v,_=_vectors_for(data,asset,local,stations,np.array(ticks))
    for s in SIDES:
        src=data["source_world"][list(ticks),sn[s.capitalize()+"Foot"]].copy()
        goal=(stations[s][2]-v[s][:,stations[s][1]]) if s==associated else src.copy()
        targets[s]=(goal,data["world"][s+"_foot"][list(ticks)])
    lists,diag=_fit_lists(data,asset,targets,ticks)
    pelvis_bad=_pelvis_rejections(data,asset,ticks)
    report={"added_frames":[ticks[0],ticks[-1]],"conditional_support_side":associated,
            "preserves_frozen_core":True,"existing_joint_feasibility":diag,
            "pelvis_ROM_rejections":pelvis_bad,
            "all_neighbor_joint_valid":not pelvis_bad and all(diag[s]["all_feasible"] for s in SIDES),
            "actual_weighted_evaluated":False}
    if not report["all_neighbor_joint_valid"]:
        return report
    seq={s:choose_frozen_neighbor(lists[s],_boundary_candidate(data,frozen[edge][1],s),dt,before)
         for s in SIDES}
    # Three exact accepted core-frame callback samples per seam. These
    # float32 matrices are exactly the original LBS inputs, never re-solved.
    all_ticks=list(ticks)+adjacent if before else adjacent+list(ticks)
    floors={s:[] for s in SIDES};trail=[];ankles={s:[] for s in SIDES};orient={s:[] for s in SIDES}
    associated_point=stations[associated][1];station=stations[associated][2]
    bones=0.;added_floor={s:[] for s in SIDES}
    for i in all_ticks:
        is_added=i in ticks
        if is_added:
            wp,wr,corr=_partial_pose_frame(data,asset,seq,i-ticks[0],i)
            for s in SIDES:
                f,t=[tn[s+"_"+key] for key in ("foot","toe_base")]
                wr[t]=wr[f]@local[s][i]
                for a,b in ((tn[s+"_leg"],tn[s+"_knee"]),(tn[s+"_knee"],f),(f,t)):
                    bones=max(bones,abs(float(np.linalg.norm(wp[a]-wp[b])-
                                              np.linalg.norm(data["bind"][a]-data["bind"][b]))))
        else:
            wp,wr,corr=frozen[i]
        skin=_skin(data,asset,masks,local,wp,wr,corr)
        for s in SIDES:
            foot=tn[s+"_foot"]
            ankles[s].append(wp[foot].astype(np.float64))
            if is_added:
                orient[s].append(rotation_distance(wr[foot].astype(np.float64),data["world"][s+"_foot"][i]))
            gap=float(skin[s][:,1].min()-FLOOR)
            floors[s].append(gap)
            if is_added:added_floor[s].append(gap)
        trail.append(skin[associated][associated_point].astype(np.float64))
    report["actual_weighted_evaluated"]=True
    report["added_segment_length_error_m"]=bones
    report["sides"]={}
    def maxjerk(x):
        return float(np.linalg.norm(np.diff(x,n=3,axis=0),axis=1).max()/dt**3)
    for s in SIDES:
        length=data["lengths"][s];arr=np.array(ankles[s])
        src=data["source_world"][all_ticks,sn[s.capitalize()+"Foot"]]
        sj,tj=maxjerk(src),maxjerk(arr)
        report["sides"][s]={
            "actual_added_floor_range_m":_range(added_floor[s]),
            "actual_seam_floor_range_m":_range(floors[s]),
            "floor_rejected_frames":[i for i,v in zip(all_ticks,floors[s],strict=True)
                                     if v/length < -FLOOR_TOL_L],
            "both_added_and_boundary_nonpenetration":min(floors[s])/length>=-FLOOR_TOL_L,
            "max_source_ankle_deviation_m":float(np.linalg.norm(arr-src,axis=1).max()),
            "max_added_source_foot_orientation_error_deg":float(np.rad2deg(max(orient[s]))),
            "source_seam_ankle_jerk_m_s3":sj,"target_seam_ankle_jerk_m_s3":tj,
            "source_seam_jerk_ratio":tj/sj if sj>0 else None,
            "same_ratio_1_15_guard":sj>0 and tj/sj<=1.15}
    phase_mask=np.array([before or i>=stations[associated][3] for i in all_ticks])
    pts=np.asarray(trail)[phase_mask];phase_floors=np.asarray(floors[associated])[phase_mask]
    length=data["lengths"][associated]
    dist=float(np.linalg.norm(pts-station,axis=1).max())
    slip=float(np.linalg.norm(np.diff(pts[:,[0,2]],axis=0),axis=1).max()/dt)
    g=float(np.max(np.abs(pts[:,1]-FLOOR)))
    report["same_material_station_across_boundary"]={
        "point_station_error_max_m":dist,"point_horizontal_slip_max_m_s":slip,
        "point_floor_gap_max_m":g,
        "actual_foot_floor_error_m":float(np.max(np.abs(phase_floors))),
        "evaluated_station_frames":[i for i,m in zip(all_ticks,phase_mask,strict=True) if m],
        "gates":{"fixed_anchor":dist/length<=ANCHOR_RESIDUAL_L,
                 "fixed_slip":slip/length<=SLIP_L_S,"fixed_point_floor":g/length<FLOOR_TOL_L,
                 "stance_floor":bool(np.max(np.abs(phase_floors))/length<FLOOR_TOL_L)}}
    report["conditional_seam_numeric_pass"]=bool(
        all(report["same_material_station_across_boundary"]["gates"].values()) and
        all(x["both_added_and_boundary_nonpenetration"] and x["same_ratio_1_15_guard"]
            for x in report["sides"].values()))
    return report


def diagnose_extension(clip,asset):
    # The original checker must still pass. Read only six exact gated
    # boundary samples, without recomputing or changing the core sequence.
    frozen={}
    def emit(i,seconds,joints,rotations,correctives):
        frozen[i]=(joints,rotations,correctives)
    core=diagnose_support_roll(clip,asset,frame_callback=emit,visual_frames=BOUNDARY)
    if not core["conditional_discrete_and_one_subtick_numeric_pass"] or tuple(frozen)!=BOUNDARY:
        raise RetargetError("cannot extend an ungated core")
    sn,tn,local,meta,votes=_source_and_maps(clip,asset)
    data=_source_frames(clip,asset,"right")
    masks=dict(zip(SIDES,foot_masks(apply_morphs(asset,{})),strict=True))
    stations,alpha=_recover_stations(data,asset,local,masks)
    if abs(alpha-core["geometry_roll"]["subtick_fraction_since_previous_sample"])>1e-12:
        raise RetargetError("original station provenance not recovered")
    if (not np.all(votes[list(PRE),1]>0) or np.any(votes[list(PRE),1]==12) or
        not np.all(votes[list(POST),3]==12)):
        raise RetargetError("neighbor marker evidence changed")
    report={"source_sha256":clip.sha256,"target_weights_sha256":SOURCE_WEIGHTS,
            "original_36_and_subtick_numeric_pass":True,"source_clock_root_ROM_changed":False,
            "marker_uncertainty":explicit_marker_states(votes,PRE[0],POST[-1]),
            "unknown_contact_remains_unknown":True,"upper_body_neutral":True,
            "added_window":[PRE[0],POST[-1]],"six_added_samples_per_boundary":True,
            "left_neighbor":_extension(data,asset,local,masks,stations,frozen,PRE,clip.frame_time_s,True),
            "right_neighbor":_extension(data,asset,local,masks,stations,frozen,POST,clip.frame_time_s,False),
            "full_stride_or_true_support_accepted":False,"true_toe_ROM_validated":False}
    L=report["left_neighbor"];R=report["right_neighbor"]
    report["both_neighbor_numeric_pass"]=bool(L.get("conditional_seam_numeric_pass") and
                                             R.get("conditional_seam_numeric_pass"))
    return report
