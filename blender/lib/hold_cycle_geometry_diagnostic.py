"""One whole original HOLD 004 cycle geometry/transition diagnostic.

Simulated DS schedule from observed candidate onsets, not empirical
contact, toe joint neutral. Full weighted contact only if complete
kinematic sequence exists. Never production adoption or source replay.
"""
from __future__ import annotations
import math
import numpy as np
from .hold_bvh_intake import reference_id_for_clip
from .hold_gnm_transfer_diagnostic import _yaw_matrix, split_stage_heading
from .hold_constrained_retarget_diagnostic import _source_frames, _partial_pose_frame, SOURCE_WEIGHTS, FLOOR
from .retarget_math_prototype import RetargetError, decode_semantic_angles, validate_target_layout
from .constrained_retarget_prototype import fit_leg_candidates, choose_continuous, rotation_distance
from .rigid_sagittal_roll_prototype import initial_pivot, rigid_sagittal_roll
from .continuous_twist_rom_diagnostic import continuous_twist_diagnostic
from .gnm_io import apply_morphs
from .lbs import linear_blend_skin
from .plant import foot_masks

SIDES=("left","right")
# Fixed candidate onsets already observed in source report, not GRF.
# Synthetic 12-tick double support after next onset (.099996 s).
# No alternative durations searched to obtain a favorable answer.
EVENTS=(("right",2793,2871),("left",2859,2941),
        ("right",2929,3015),("left",3003,3004))
CYCLE=(2859,3003)
DS_TICKS=12

def _event(data,asset,side,first,last,mask):
    pos=asset["positions"].astype(np.float64);ids=np.flatnonzero(mask)
    foot=pos[ids];tn=data["tn"];lookup=data["names"];bind=data["bind"]
    ankle=bind[tn[side+"_foot"]];q=foot-ankle
    heel=data["source_world"][first:last+1,lookup[side.capitalize()+"SoleHeel_Estimated"]]
    toe=data["source_world"][first:last+1,lookup[side.capitalize()+"SoleToe_Estimated"]]
    def yaw(v):
        if np.hypot(v[0],v[2])<1e-8:raise RetargetError("degenerate source foot heading")
        return math.atan2(float(v[0]),float(v[2]))
    neutral=bind[tn[side+"_toe_base"]]-ankle
    R=_yaw_matrix(yaw(toe[0]-heel[0])-yaw(neutral))
    src=data["world"][side+"_foot"][first:last+1]
    rel=R.T@src; pitch=np.unwrap(np.arctan2(rel[:,2,1],rel[:,2,2]))
    pivot=initial_pivot(q,pitch[0]);gid=int(ids[pivot])
    toe_weight=float(asset["skin_weight"][gid][asset["skin_index"][gid]==tn[side+"_toe_base"]].sum())
    low=foot[:,1]<=foot[:,1].min()+.04
    heel_region=bool(low[pivot] and foot[pivot,2]<=np.quantile(foot[low,2],.30))
    if toe_weight>=.8:marker=toe[0].copy();category="toe_preplanned"
    elif heel_region:marker=heel[0].copy();category="heel_preplanned"
    else:raise RetargetError("initial rigid contact is neither declared heel nor toe semantic")
    marker[1]=FLOOR
    roll=rigid_sagittal_roll(q,pitch,R,marker,FLOOR)
    summary={"side":side,"source_samples":[first,last],"initial_pivot_category":category,
             "initial_toe_weight":toe_weight,"source_pitch_deg_range":np.rad2deg([pitch.min(),pitch.max()]).tolist(),
             "fixed_yaw_source_world_rotation_max_deviation_deg":max(math.degrees(rotation_distance(a,b)) for a,b in zip(roll.rotation,src,strict=True)),
             "rigid_roll_floor_max_error_m":roll.floor_error_max_m,"rigid_roll_fixed_subsegment_anchor_error_m":roll.segment_anchor_error_max_m,
             "hull_vertices":roll.hull_vertices,"pivot_switches":roll.pivot_switches,"pitch_breakpoints":roll.pitch_breakpoints}
    return roll,ids,q,summary

def _weighted_cycle(data,asset,plans,events,masks,dt):
    """Weighted diagnostic only; complete actual gait still not approved."""
    first,last=CYCLE;tn=data["tn"];bind=data["bind"];sources=data["source_world"]
    src_ids=np.flatnonzero(masks["left"]|masks["right"])
    remap=np.full(len(asset["positions"]),-1,dtype=np.int64);remap[src_ids]=np.arange(len(src_ids))
    subset={"positions":asset["positions"][src_ids],
            "morphs":{k:v[src_ids] for k,v in asset["morphs"].items()},
            "correctives":{k:v[src_ids] for k,v in asset["correctives"].items()}}
    local_masks={s:masks[s][src_ids] for s in SIDES}
    floor={s:[] for s in SIDES};support_floor={s:[] for s in SIDES};pivot_gap={s:[] for s in SIDES}
    err={s:[] for s in SIDES};slip={s:[] for s in SIDES};previous={s:None for s in SIDES}
    ankles={s:[] for s in SIDES};swings={s:[] for s in SIDES}
    for n,i in enumerate(range(first,last+1)):
        wp,wr,cor=_partial_pose_frame(data,asset,plans,n,i)
        rest=apply_morphs(subset,{},cor)
        sk=linear_blend_skin(rest,asset["joint_bind"],asset["skin_index"][src_ids],
                             asset["skin_weight"][src_ids],wp.astype(np.float32),wr.astype(np.float32))
        if not np.isfinite(sk).all():raise RetargetError("nonfinite full-cycle weighted foot")
        for s in SIDES:
            gap=float(sk[local_masks[s],1].min()-FLOOR)
            floor[s].append(gap);ankles[s].append(wp[tn[s+"_foot"]])
            active=events[s].get(i)
            if active is None:
                swings[s].append(gap);previous[s]=None;continue
            event_id,roll,indices,q,k=active
            pidx=int(roll.pivot[k]);gid=int(indices[pidx])
            measured=sk[remap[gid]].astype(np.float64)
            target=roll.ankle[k]+roll.rotation[k]@q[pidx]
            err[s].append(float(np.linalg.norm(measured-target)))
            support_floor[s].append(abs(gap));pivot_gap[s].append(abs(float(measured[1]-FLOOR)))
            old=previous[s]
            if old is not None and old[0]==event_id and old[1]==gid:
                slip[s].append(float(np.linalg.norm((measured-old[2])[[0,2]])/dt))
            previous[s]=(event_id,gid,measured)
    out={}
    for s in SIDES:
        L=data["lengths"][s];path=np.asarray(ankles[s]);source=sources[first:last+1,data["names"][s.capitalize()+"Foot"]]
        jerk=lambda y:float(np.linalg.norm(np.diff(y,n=3,axis=0),axis=1).max()/dt**3)
        q={"actual_min_floor_m":min(floor[s]),"support_floor_abs_max_m":max(support_floor[s]),
           "actual_fixed_pivot_floor_abs_max_m":max(pivot_gap[s]),"actual_pivot_residual_max_m":max(err[s]),
           "same_material_same_event_slip_pairs":len(slip[s]),"actual_pivot_slip_max_m_s":max(slip[s]) if slip[s] else None,
           "swing_min_floor_m":min(swings[s]) if swings[s] else None,
           "source_ankle_path_deviation_max_m":float(np.linalg.norm(path-source,axis=1).max()),
           "source_ankle_jerk_m_s3":jerk(source),"retarget_ankle_jerk_m_s3":jerk(path)}
        q["partial_numeric_gates"]={"all_floor_nonpenetration":q["actual_min_floor_m"]/L>=-2e-5,
            "support_floor":q["support_floor_abs_max_m"]/L<2e-5,"pivot_floor":q["actual_fixed_pivot_floor_abs_max_m"]/L<2e-5,
            "fixed_pivot_residual":q["actual_pivot_residual_max_m"]/L<=.02,
            "same_material_slip":len(slip[s])>=2 and max(slip[s])/L<=.30,
            "source_relative_jerk":q["retarget_ankle_jerk_m_s3"]<=1.15*q["source_ankle_jerk_m_s3"]}
        out[s]=q
    return out

def diagnose_cycle_geometry(clip,asset):
    if reference_id_for_clip(clip)!="004":raise RetargetError("exact source004 required")
    manifest=asset["manifest"]
    if (manifest.get("sourceWeightsSha256")!=SOURCE_WEIGHTS or
        (manifest.get("vertexCount"),manifest.get("triangleCount"),manifest.get("jointCount"))!=(37105,74000,64)):
        raise RetargetError("verified official neutral pack required")
    validate_target_layout(asset["rig"])
    data=_source_frames(clip,asset);first,last=CYCLE;dt=clip.frame_time_s
    if (data["first"],data["last"])!=CYCLE:raise RetargetError("source timing changed")
    count=last-first+1; masks=dict(zip(SIDES,foot_masks(asset["positions"]),strict=True))
    result={"source_frames":[first,last],"source_dt_s":dt,"frames":count,
            "source_span_s":(count-1)*dt,"source_cycle_displacement_m":float(np.linalg.norm(data["root"][last,[0,2]]-data["root"][first,[0,2]])),
            "simulated_ds_ticks":DS_TICKS,"simulated_ds_span_s":DS_TICKS*dt,
            "contact_schedule_is_simulated_not_source_ground_truth":True,
            "toe_joint_neutral_no_ROM":True,"fixed_source_pelvis_XYZ_and_clock":True,
            "events":[],"actual_weighted_skin_contact_evaluated":False,"whole_gait_adopted":False}
    events={s:{} for s in SIDES}
    for event,(s,a,b) in enumerate(EVENTS):
        try:
            roll,ids,q,summary=_event(data,asset,s,a,b,masks[s])
        except RetargetError as exc:
            result["events"].append({"side":s,"source_samples":[a,b],"rejection":str(exc)})
            continue
        result["events"].append(summary)
        for i in range(max(first,a),min(last,b)+1):
            if i in events[s]:raise RetargetError("overlapping same-side support")
            events[s][i]=(event,roll,ids,q,i-a)
    counts=np.array([sum(i in events[s] for s in SIDES) for i in range(first,last+1)])
    result["simulated_contact_sample_counts"]={"single":int(np.sum(counts==1)),
                                                 "double":int(np.sum(counts==2)),
                                                 "unresolved":int(np.sum(counts==0))}
    if any("rejection" in e for e in result["events"]) or np.any(counts==0):
        result["reason"]="declared simulated support geometry incomplete; no actor or skin"
        return result
    yaw,local=split_stage_heading(data["pelvis"][first:last+1],data["root"][first],data["root"][last])
    pelvis_ok=[]
    rom=asset["rig"]["rom"]
    for r in local:
        try:decode_semantic_angles("hips",r,rom);pelvis_ok.append(True)
        except RetargetError:pelvis_ok.append(False)
    result["pelvis_ROM_pass"]=sum(pelvis_ok)
    tn=data["tn"];bind=data["bind"];sequences={};out={}
    for s in SIDES:
        h,k,a=(bind[tn[s+"_"+j]] for j in ("leg","knee","foot"))
        axis=data["tf"][s+"_knee"][:,0]
        lists=[];reach=[];is_support=[];continuous_checks=[]
        for i in range(first,last+1):
            root=data["root"][i];pelvis=data["pelvis"][i]
            H=root+pelvis@(h-bind[tn["hips"]])
            active=events[s].get(i);is_support.append(active is not None)
            if active is not None:
                _,roll,_,_,j=active
                A,R=roll.ankle[j],roll.rotation[j]
            else:
                A=data["source_world"][i,data["names"][s.capitalize()+"Foot"]]
                R=data["world"][s+"_foot"][i]
            pref=[data["prefs"][s+"_"+j][i] for j in ("leg","knee","foot")]
            cs,rc=fit_leg_candidates(s,k-h,a-k,axis,pelvis,H,A,R,pref,rom)
            lists.append(cs);reach.append(rc>0)
            if rc>0 and not cs and len(continuous_checks)<4:
                continuous_checks.append({"source_frame":i,"continuous_ROM_audit":continuous_twist_diagnostic(s,k-h,a-k,axis,pelvis,H,A,R,pref,rom)})
        support=np.array(is_support);valid=np.array([bool(x) for x in lists]);reach=np.array(reach)
        out[s]={"analytic_reach_frames":int(reach.sum()),"ROM_twist_frames":int(valid.sum()),
                "simulated_support_reach_frames":int(np.sum(reach&support)),"simulated_support_frames":int(support.sum()),
                "simulated_support_ROM_frames":int(np.sum(valid&support)),
                "swing_ROM_frames":int(np.sum(valid&~support)),"assumed_swing_frames":int(np.sum(~support)),
                "unreachable_source_frames":(np.flatnonzero(~reach)+first).tolist(),
                "ROM_search_failed_source_frames":(np.flatnonzero(reach&~valid)+first).tolist(),
                "continuous_ROM_failed_lattice_audits_max_4":continuous_checks}
        if np.all(valid):sequences[s]=choose_continuous(lists,dt)
    result["per_side"]=out
    if len(sequences)!=2 or not all(pelvis_ok):
        result["reason"]="complete source-time exact reach/ROM geometry rejected; no frame dropped, no LBS"
        return result
    result["actual_weighted_skin_contact_evaluated"]=True
    result["weighted_cycle_diagnostic"]=_weighted_cycle(data,asset,sequences,events,masks,dt)
    result["reason"]="complete synthetic schedule geometry only; all-gait, physical contacts, true toe, swing and visible quality HOLD"
    return result
