"""One source-derived right foot sagittal mapping correction, independent HOLD.

The source estimated heel marker is not a measured heel strike; source
heel-to-toe chord is the observable. Preserve old material stations and
timing, root and pelvis, left leg and upper pose, source leaf articulation
and all prior numerical thresholds. No skin deformation or ground-force
assignment. Exactly one hypothesis, no tuning to pass the floor check.
"""
from __future__ import annotations
import argparse, math, json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hold_bvh_intake import HOLD_REFERENCES,parse_hold_reference
from lib.hold_constrained_retarget_diagnostic import (
    FLOOR,FLOOR_TOL_L,ANCHOR_RESIDUAL_L,SLIP_L_S,_source_frames,_partial_pose_frame)
from lib.hold_support_transfer_diagnostic import (
    FIRST,LAST,LEFT_LAST,RIGHT_FIRST,SIDES,_source_and_maps,_targets,_fit_lists,_runs,
    provisional_foot_vectors,smooth_transition)
from lib.hold_support_roll_diagnostic import (
    diagnose_support_roll,_vectors_for,_small_so3,one_minimum_transfer,constrained_gap_minimum_jerk,
    _pelvis_rejections)
from lib.hold_gnm_transfer_diagnostic import _yaw_matrix
from lib.constrained_retarget_prototype import choose_continuous,axis_rotation,rotation_distance
from lib.retarget_math_prototype import RetargetError
from lib.gnm_io import apply_morphs,load_gnm_asset
from lib.plant import foot_masks
from lib.lbs import linear_blend_skin
from diagnose_plantar_area import PlantarRegionGeometry,official_raw,phase_summary


def elevation(v):
    a=np.asarray(v,dtype=np.float64)
    if a.shape!=(3,) or not np.isfinite(a).all() or np.linalg.norm(a[[0,2]])<1e-8:
        raise RetargetError("degenerate longitudinal chord")
    return math.atan2(float(a[1]),float(np.hypot(a[0],a[2])))


def chord_rotation(v,desired,weight):
    """World pitch about horizontal transverse axis to preserve chord yaw.

    Only rotate (no shear/scale, no angle clipping); the source heel-to-toe
    chord elevation must be finite. The disclosed phase transition weight
    is the existing quintic support-gap function, independent of floor.
    """
    v=np.asarray(v,dtype=np.float64)
    old=elevation(v)
    if (not np.isfinite([desired,weight]).all() or abs(desired)>=math.pi/2 or
        not 0<=weight<=1):raise RetargetError("invalid source pitch/phase")
    delta=desired-old
    if abs(delta)>=math.pi/2:raise RetargetError("ambiguous source pitch")
    heading=v.copy();heading[1]=0.;heading/=np.linalg.norm(heading)
    R=axis_rotation(np.cross(heading,[0.,1.,0.]),float(delta*weight))
    c=R@v
    if abs(elevation(c)-(old+delta*weight))>1e-8:raise RetargetError("pitch oracle mismatch")
    if np.linalg.norm(c[[0,2]]/np.linalg.norm(c[[0,2]])-heading[[0,2]])>1e-8:
        raise RetargetError("longitudinal yaw changed")
    return R,delta*weight


def _range(v):
    return [float(np.min(v)),float(np.max(v))]


def _peaks(v,dt):
    if len(v)<4:raise ValueError("need four consecutive samples")
    return [float(np.linalg.norm(np.diff(v,n=n,axis=0),axis=1).max()/dt**n) for n in (1,2,3)]


def diagnose(clip,asset,raw):
    baseline=diagnose_support_roll(clip,asset)
    if not baseline["conditional_discrete_and_one_subtick_numeric_pass"]:
        return {"accepted":False,"baseline_pass":False,"prior":baseline}
    _,tn,local,meta,votes=_source_and_maps(clip,asset)
    data=_source_frames(clip,asset,"right");dt=clip.frame_time_s
    ticks=np.arange(FIRST,LAST+1);neutral=apply_morphs(asset,{})
    masks=dict(zip(SIDES,foot_masks(neutral),strict=True))
    tg,spec,_=_targets(data,asset,local,masks,ticks)
    vectors,args=_vectors_for(data,asset,local,spec,ticks)
    ar,L,R=args["right"];ids,old,station,_,_=spec["right"]
    def interp(a,b,u):
        return provisional_foot_vectors(*ar,_small_so3(L[a],L[b],u),_small_so3(R[a],R[b],u))
    j,new,alpha,q,_=one_minimum_transfer(vectors["right"],old,RIGHT_FIRST-FIRST,
        FLOOR_TOL_L*data["lengths"]["right"],interp)
    if tuple(ticks[j-1:j+1])!=(2946,2947):raise RetargetError("old support transfer changed")
    second_station=station+q[new]-q[old];second_station[1]=FLOOR
    tg["right"][0][j:]=second_station-vectors["right"][j:,new]
    gap0=LEFT_LAST+1-FIRST;gap1=RIGHT_FIRST-1-FIRST
    def gap(s,goals,vv):
        return constrained_gap_minimum_jerk(goals,gap0,gap1,FLOOR-vv[gap0:gap1+1,:,1].min(axis=1))[0]
    for s in SIDES:tg[s]=(gap(s,tg[s][0],vectors[s]),tg[s][1])
    prev,_=_fit_lists(data,asset,tg,ticks)
    if any(not c for s in SIDES for c in prev[s]) or _pelvis_rejections(data,asset,ticks):
        raise RetargetError("old actual measured solution changed")
    old_seq={s:choose_continuous(prev[s],dt) for s in SIDES}
    g=PlantarRegionGeometry(asset,raw,neutral,"right",masks["right"])
    if not np.array_equal(g.ids,ids):raise RetargetError("fixed material index mismatch")
    # Anatomical proxy fixed before pose: lowest neutral posterior material
    # vertex and lowest neutral distal toe vertex. No framewise re-selection.
    u=g.along; p=raw[ids]
    hidx=np.flatnonzero(u<g.bounds[1]);tidx=np.flatnonzero(u>=g.bounds[3])
    heel=int(hidx[np.argmin(p[hidx,1])]);toe=int(tidx[np.argmin(p[tidx,1])])
    bind=data["bind"];sn=data["names"];src=data["source_world"]
    src_chord=src[ticks,sn["RightSoleToe_Estimated"]]-src[ticks,sn["RightSoleHeel_Estimated"]]
    src_pitch=np.array([elevation(v) for v in src_chord])
    stage_heading=_yaw_matrix(data["yaw"])@np.array([0.,0.,1.])
    ss=src[ticks,sn["RightLeg"]]-src[ticks,sn["RightFoot"]]
    src_shank=np.rad2deg(np.arctan2(ss@stage_heading,ss[:,1]))
    heels=src[ticks,sn["RightSoleHeel_Estimated"],1]-FLOOR
    toes=src[ticks,sn["RightSoleToe_Estimated"],1]-FLOOR
    original_pitch=np.array([elevation(v[toe]-v[heel]) for v in vectors["right"]])
    weights=smooth_transition(ticks,LEFT_LAST,RIGHT_FIRST)
    rnew=[];rdelta=[]
    for k,v in enumerate(vectors["right"]):
        d,th=chord_rotation(v[toe]-v[heel],src_pitch[k],weights[k])
        rnew.append(d@R[k]);rdelta.append(th)
    rnew=np.stack(rnew)
    if not np.array_equal(rnew[:gap0],R[:gap0]):
        raise RetargetError("orientation changed before unknown phase")
    vnew=np.stack([provisional_foot_vectors(*ar,leaf,rr) for leaf,rr in zip(L,rnew,strict=True)])
    pnew=np.array([elevation(v[toe]-v[heel]) for v in vnew])
    if np.max(np.abs(pnew[RIGHT_FIRST-FIRST:]-src_pitch[RIGHT_FIRST-FIRST:]))>1e-8:
        raise RetargetError("full-phase chord alignment failed")
    # Preserve both immutable prior stations, material IDs and exchange
    # fraction. We explicitly do not relabel heel contact or move a station
    # to a new place just because corrected feet would prefer one.
    goal=tg["right"][0].copy();beg=RIGHT_FIRST-FIRST
    goal[beg:j]=station-vnew[beg:j,old];goal[j:]=second_station-vnew[j:,new]
    goal=gap("right",goal,vnew)
    new_targets={"left":tg["left"],"right":(goal,rnew)}
    cand,diag=_fit_lists(data,asset,new_targets,ticks)
    # Earlier right poses pinned exactly; no lookahead-induced lattice change.
    for k in range(gap0):
        if not cand["right"][k]:raise RetargetError("unchanged prephase reach unexpectedly rejected")
        cand["right"][k]=[old_seq["right"][k]]
    valid=np.array([bool(c) for c in cand["right"]]);blocks=_runs(valid,FIRST)
    seq_by_tick={}
    for lo,hi in blocks:
        chosen=choose_continuous(cand["right"][lo-FIRST:hi-FIRST+1],dt)
        seq_by_tick.update({i:c for i,c in zip(range(lo,hi+1),chosen,strict=True)})
    # At the old alpha, test corrected geometry station closure; source
    # interpolant is still only interpolation, not extra measured evidence.
    A=_small_so3(L[j-1],L[j],alpha);B=_small_so3(rnew[j-1],rnew[j],alpha)
    z=provisional_foot_vectors(*ar,A,B)
    closure=float(np.linalg.norm((station-z[old])-(second_station-z[new])))
    heel_window=(ticks>=2931)&(ticks<=2934)
    toe_window=(ticks>=2941)&(ticks<=2948)
    def phase(mask):
        return {"frames":int(mask.sum()),"source_chord_elevation_deg":_range(np.rad2deg(src_pitch[mask])),
            "source_shank_progression_angle_deg":_range(src_shank[mask]),
            "source_toe_minus_heel_height_m":_range((toes-heels)[mask]),
            "source_heel_floor_residual_m":_range(heels[mask]),
            "source_toe_floor_residual_m":_range(toes[mask]),
            "old_provisional_target_chord_elevation_deg":_range(np.rad2deg(original_pitch[mask])),
            "new_provisional_target_chord_elevation_deg":_range(np.rad2deg(pnew[mask])),
            "applied_right_whole_foot_pitch_deg":_range(np.rad2deg(np.asarray(rdelta)[mask]))}
    result={
        "accepted":False,"baseline_pass":True,"source_sha256":clip.sha256,"source_time_unchanged":True,
        "old_36_root_pelvis_unchanged":True,"opposite_leg_pinned":True,"old_stations_ids_exchange_fraction_unchanged":True,
        "source_toe_articulation_unchanged":True,"unknown_contact_not_inferred":True,
        "source_unknown_pitch_positive_ticks":int(np.sum((ticks>LEFT_LAST)&(ticks<RIGHT_FIRST)&(src_pitch>0))),
        "source_unknown_observation":phase((ticks>LEFT_LAST)&(ticks<RIGHT_FIRST)),
        "estimated_heel_marker_phase":phase(heel_window),"estimated_toe_marker_phase":phase(toe_window),
        "heel_material_proxy":g.material(heel),"toe_material_proxy":g.material(toe),
        "right_existing_ROM_witness":diag["right"],"right_valid_consecutive_blocks_not_stitched":blocks,
        "old_exchange_fraction":alpha,"corrected_station_exchange_ankle_position_gap_m":closure,
        "corrected_exchange_old_new_relative_height_difference_m":float(z[new,1]-z[old,1]),
        "candidate_ankle_goal_difference_max_m":float(np.linalg.norm(goal-tg["right"][0],axis=1).max()),
        "candidate_ankle_goal_velocity_acceleration_jerk":_peaks(goal,dt),
        "old_ankle_goal_velocity_acceleration_jerk":_peaks(tg["right"][0],dt),
        "source_ankle_velocity_acceleration_jerk":_peaks(src[ticks,sn["RightFoot"]],dt),
        "clinical_toe_ROM_rated":False,"continuous_full_gait_accepted":False}
    # Actual weighted skin on the previous complete solution and any
    # candidate feasible blocks. Preserve previous left leg, root, upper.
    both=np.flatnonzero(masks["left"]|masks["right"])
    side_masks={s:masks[s][both] for s in SIDES}
    subset={"positions":asset["positions"][both],"morphs":{k:v[both] for k,v in asset["morphs"].items()},
        "correctives":{k:v[both] for k,v in asset["correctives"].items()}}
    chain=[(tn[s+"_"+a],tn[s+"_"+b]) for s in SIDES
           for a,b in (("leg","knee"),("knee","foot"),("foot","toe_base"))]
    nonright=np.ones(len(bind),dtype=bool)
    for kk,name in enumerate(asset["rig"]["jointNames"]):
        if name.startswith("right_") and name[len("right_"):] in ("leg","knee","foot","toe_base"):
            nonright[kk]=False
    def weight_pose(i,rc):
        k=i-FIRST;legs={"left":[old_seq["left"][k]],"right":[rc]}
        wp,wr,cor=_partial_pose_frame(data,asset,legs,0,i)
        for s in SIDES:
            f,t=[tn[s+"_"+j] for j in ("foot","toe_base")]
            wr[t]=wr[f]@local[s][i]
        sk=linear_blend_skin(apply_morphs(subset,{},cor),asset["joint_bind"],asset["skin_index"][both],
            asset["skin_weight"][both],wp.astype(np.float32),wr.astype(np.float32))
        if not np.isfinite(sk).all():raise RetargetError("actual foot surface nonfinite")
        b=max(abs(float(np.linalg.norm(wp[a]-wp[c])-np.linalg.norm(bind[a]-bind[c]))) for a,c in chain)
        return wp,wr,sk,b
    oldposes={int(i):weight_pose(int(i),old_seq["right"][k]) for k,i in enumerate(ticks)}
    actual={}
    for mode,selected in (("old",dict(zip(ticks,old_seq["right"],strict=True))),("candidate",seq_by_tick)):
        rows={};fleft=[];nonr=0.;lsk=0.;bone=0.;ankles={};shank={};joint=[];right_chord={}
        points={}
        for i,c in selected.items():
            i=int(i);wp,wr,sk,b=weight_pose(i,c);ow,orr,osk,_=oldposes[i]
            lsk=max(lsk,float(np.max(np.abs(sk[side_masks["left"]]-osk[side_masks["left"]]))))
            nonr=max(nonr,float(np.max(np.abs(wp[nonright]-ow[nonright]))),
                float(np.max(np.abs(wr[nonright]-orr[nonright]))))
            fleft.append(float(sk[side_masks["left"],1].min()-FLOOR))
            bone=max(bone,b)
            ank=wp[tn["right_foot"]];knee=wp[tn["right_knee"]]
            shank[i]=math.degrees(math.atan2(float((knee-ank)@stage_heading),float(knee[1]-ank[1])))
            ankles[i]=ank.copy()
            joint.append([i,np.array([*c.semantic_hip,c.knee_flex_deg,*c.semantic_foot])])
            right=sk[side_masks["right"]].astype(np.float64);right_chord[i]=math.degrees(elevation(right[toe]-right[heel]))
            row=g.measure(right,FLOOR,FLOOR_TOL_L*data["lengths"]["right"])
            rows[i]=row
            if i>=RIGHT_FIRST:
                old_id,st=(old,station) if i<int(ticks[j]) else (new,second_station)
                points[i]=(right[old_id],st)
        phase_report={}
        for label,a,b in (("heel_marker",2931,2934),("toe_marker",2941,2948),("full_right_conditional",RIGHT_FIRST,LAST)):
            ii=[i for i in range(a,b+1) if i in rows]
            if not ii:continue
            phase_report[label]={"expected_count":b-a+1,
                "actual":phase_summary([rows[i] for i in ii]),
                "actual_chord_elevation_deg":_range([right_chord[i] for i in ii]),
                "actual_shank_progression_angle_deg":_range([shank[i] for i in ii])}
        gates=[]
        for a,b in ((RIGHT_FIRST,int(ticks[j-1])),(int(ticks[j]),LAST)):
            ii=[i for i in range(a,b+1) if i in points]
            if not ii:continue
            p=np.stack([points[i][0] for i in ii]);st=np.stack([points[i][1] for i in ii])
            Lr=data["lengths"]["right"];tol=FLOOR_TOL_L*Lr
            err=float(np.linalg.norm(p-st,axis=1).max());gaps=float(np.max(np.abs(p[:,1]-FLOOR)))
            floors=[rows[i]["actual_min_floor_m"] for i in ii]
            speed=float((np.linalg.norm(np.diff(p[:,[0,2]],axis=0),axis=1)/(np.diff(ii)*dt)).max()) if len(ii)>1 else None
            gates.append({"phase_frames":[a,b],"valid_samples":len(ii),"unchanged_support_station_error_max_m":err,
                "unchanged_support_station_gap_max_m":gaps,"same_material_slip_max_m_s":speed,
                "actual_floor_min_max_m":_range(floors),
                "immutable_floor_gate":bool(max(map(abs,floors))<tol),
                "anchor_gate":err/Lr<=ANCHOR_RESIDUAL_L,"point_height_gate":gaps<tol,
                "slip_gate":bool(speed is not None and speed/Lr<=SLIP_L_S)})
        rec={"actual_samples":len(rows),"opposite_foot_skin_component_difference_max_m":lsk,
            "non_right_leg_pose_component_difference_max":nonr,"bone_length_error_max_m":bone,
            "left_floor_min_m":min(fleft),"right_floor_min_m":min(q["actual_min_floor_m"] for q in rows.values()),
            "both_nonpenetration_gate":min(fleft)/data["lengths"]["left"]>=-FLOOR_TOL_L and
                min(q["actual_min_floor_m"] for q in rows.values())/data["lengths"]["right"]>=-FLOOR_TOL_L,
            "same_support_phase_gates":gates,"anatomic_phase":phase_report}
        if len(rows)==len(ticks):
            rec["actual_right_ankle_velocity_acceleration_jerk"]=_peaks(np.stack([ankles[i] for i in ticks]),dt)
            rec["actual_right_semantic_joint_vector_velocity_acceleration_jerk_deg"]=_peaks(np.stack([x[1] for x in joint]),dt)
            ratio=rec["actual_right_ankle_velocity_acceleration_jerk"][2]/result["source_ankle_velocity_acceleration_jerk"][2]
            rec["source_relative_ankle_jerk_ratio"]=ratio;rec["old_jerk_gate_1_15"]=ratio<=1.15
        actual[mode]=rec
    result["actual_weighted"]=actual
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference_file",type=Path);p.add_argument("verified_gnm_pack",type=Path)
    p.add_argument("official_weights",type=Path);a=p.parse_args()
    size=HOLD_REFERENCES["004"][0]
    if a.reference_file.stat().st_size!=size:p.error("expected pinned HOLD 004")
    with a.reference_file.open("rb") as f:clip=parse_hold_reference(f.read(size+1),"004")
    asset=load_gnm_asset(a.verified_gnm_pack);raw,_=official_raw(a.official_weights,asset)
    print(json.dumps(diagnose(clip,asset,raw),indent=2,allow_nan=False))
if __name__=="__main__":main()
