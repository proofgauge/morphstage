"""One bounded, explicitly simulated flat-support retarget diagnostic.

Uses actual original HOLD 004 and official GNM neutral pack. No exported
poses, new source, production solve_pose path or whole-walk claim.
"""
from __future__ import annotations
from dataclasses import replace
import math
import numpy as np
from .hold_bvh_intake import evaluate_native_fk, reference_id_for_clip
from .hold_source_analysis import source_report, UP
from .hold_gnm_transfer_diagnostic import _frames, split_stage_heading, _yaw_matrix
from .retarget_math_prototype import (RetargetError, validate_target_layout,
    decode_semantic_angles, support_contact_residual)
from .constrained_retarget_prototype import (fit_leg_candidates, choose_continuous,
    rotation_distance, TWIST_STEP_DEG, smooth_nonnegative_envelope, axis_rotation, fit_observed_pitch)
from .gnm_io import apply_morphs
from .lbs import linear_blend_skin
from .plant import foot_masks
from . import motion

FLOOR=.012
SIDES=("left","right")
# Prior unchanged actual walk test limits, length normalized.
ANCHOR_RESIDUAL_L=.02
FLOOR_TOL_L=2e-5
SLIP_L_S=.30
SOURCE_WEIGHTS="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"

def fixed_support_interval(report,support_side="left"):
    """Prespecified source004 moderate heel AND toe estimate intersection.

    Not contact truth: heuristic estimates and a proposed flat sole pose.
    Choose first same-side repeat support, not a successful solver window.
    """
    best=report.get("best_window_contact_candidates")
    if best is None:raise RetargetError("no source contact estimate")
    repeat=best.get("candidate_same_side_repeat")
    if repeat is None:raise RetargetError("no source repeated candidate")
    first,mid,last=repeat["candidate_onsets"]
    if repeat["side"]!="left" or support_side not in SIDES or (first,mid,last)!=(2859,2929,3003):
        raise RetargetError("unexpected source004 window identity")
    side=support_side
    interval_begin,interval_end=(first,mid) if side=="left" else (mid,last)
    moderate=best["contact_thresholds"][1]
    if (moderate["height_limit_L"],moderate["speed_limit_L_s"]) != (.02,.06):
        raise RetargetError("source contact method changed")
    names=[side.capitalize()+"Sole"+kind+"_Estimated" for kind in ("Heel","Toe")]
    runs=moderate["sole_candidate_drift_L"]
    intervals=[]
    for h in runs[names[0]]:
        for t in runs[names[1]]:
            a=max(interval_begin,h["frames"][0],t["frames"][0])
            b=min(interval_end-1,h["frames"][1],t["frames"][1])
            if a<=b:intervals.append((a,b))
    if intervals!=([(2862,2893)] if side=="left" else [(2933,2971)]):
        raise RetargetError("unexpected prespecified overlap")
    return side,intervals[0],(first,mid,last)

def _source_frames(clip,asset,support_side="left"):
    cal,report=source_report(clip)
    if cal is None:raise RetargetError("no source calibration")
    side,(lo,hi),(first,mid,last)=fixed_support_interval(report,support_side)
    source_names={j.name:i for i,j in enumerate(clip.joints)}
    target_names={n:i for i,n in enumerate(asset["rig"]["jointNames"])}
    raw=np.zeros((1,clip.channel_count))
    root_channels=len(clip.joints[0].channels)
    raw[0,:root_channels]=clip.values[0,:root_channels]
    if not np.allclose(clip.values[:,:root_channels],raw[0,:root_channels],atol=1e-9,rtol=0):
        raise RetargetError("source outer frame not constant")
    p0,r0=evaluate_native_fk(replace(clip,values=raw))
    p,r=evaluate_native_fk(clip)
    sf=_frames(p0[0],source_names,True,UP)
    bind=asset["joint_bind"].astype(np.float64)
    tf=_frames(bind,target_names,False,np.array([0.,1.,0.]))
    mapping={"hips":"Hips"}; parents={}
    for s in SIDES:
        prev="hips"
        for j,k in (("leg","UpLeg"),("knee","Leg"),("foot","Foot")):
            name=s+"_"+j;mapping[name]=s.capitalize()+k;parents[name]=prev;prev=name
    frames={}
    for name,rest in sf.items():
        i=source_names[mapping[name]]
        frames[name]=r[:,i]@r0[0,i].T@rest
    prefs={};world={}
    for name in parents:
        parent=parents[name]
        delta=(sf[parent].T@sf[name]).T@(np.swapaxes(frames[parent],-1,-2)@frames[name])
        prefs[name]=tf[name]@delta@tf[name].T
        world[name]=cal.source_to_stage@frames[name]@tf[name].T
    pelvis=cal.source_to_stage@frames["hips"]@tf["hips"].T
    leg_lengths={}
    for s in SIDES:
        h,k,a=(bind[target_names[s+"_"+j]] for j in ("leg","knee","foot"))
        leg_lengths[s]=float(np.linalg.norm(k-h)+np.linalg.norm(a-k))
    scale=cal.morphology_scale(sum(leg_lengths.values())/2.)
    source_world=(p-cal.origin_native)@cal.source_to_stage.T*scale
    source_world[:,:,1]+=FLOOR
    root=source_world[:,source_names["Hips"]]
    yaw,local=split_stage_heading(pelvis[first:last+1],root[first],root[last])
    local_pelvis=local[lo-first:hi-first+1]
    return dict(cal=cal,side=side,lo=lo,hi=hi,first=first,mid=mid,last=last,
                names=source_names,tn=target_names,bind=bind,tf=tf,prefs=prefs,
                world=world,source_world=source_world,pelvis=pelvis,local_pelvis=local_pelvis,
                root=root,yaw=yaw,lengths=leg_lengths,scale=scale)

def _support_goal(data,positions,side,mask):
    """Constant world foot pose; rigid reference patch fixed by material IDs.

    Actual source estimated heel gives horizontal station (median over the
    declared interval); heel->toe projected direction determines yaw once.
    Vertical position derives from actual target neutral sole envelope, not
    source floor penetration. This simulated flat-foot support is not a
    measurement of physical source stance or target skin contact.
    """
    lo,hi=data["lo"],data["hi"]
    lookup=data["names"]; tn=data["tn"]; bind=data["bind"]
    pts=data["source_world"][lo:hi+1]
    h=pts[:,lookup[side.capitalize()+"SoleHeel_Estimated"]]
    t=pts[:,lookup[side.capitalize()+"SoleToe_Estimated"]]
    direction=np.median(t-h,axis=0)
    neutral=bind[tn[side+"_toe_base"]]-bind[tn[side+"_foot"]]
    def yaw(x):
        if np.hypot(x[0],x[2])<1e-8:raise RetargetError("invalid sole heading")
        return math.atan2(float(x[0]),float(x[2]))
    R=_yaw_matrix(yaw(direction)-yaw(neutral))
    indices=np.flatnonzero(mask)
    foot=positions[indices]
    low=foot[:,1]<=foot[:,1].min()+.04
    heel=low & (foot[:,2]<=np.quantile(foot[low,2],.30))
    heel_ids=np.flatnonzero(heel)
    if not len(heel_ids):raise RetargetError("missing target heel region")
    hh=foot[heel_ids[np.argmin(foot[heel_ids,1])]]
    ankle=bind[tn[side+"_foot"]]
    rigid=(foot-ankle)@R.T
    goal=np.median(h,axis=0)-R@(hh-ankle)
    goal[1]=FLOOR-rigid[:,1].min()
    # Fixed near-floor patch, not a moving closest point or centroid.
    patch=np.flatnonzero(rigid[:,1]<=rigid[:,1].min()+.004)
    if len(patch)<3:raise RetargetError("insufficient fixed material patch")
    anchors=rigid[patch]+goal
    return goal,R,indices,tuple(map(int,patch)),anchors

def _source_pitch_toe_pivot(data,asset,positions,side,mask,dt,fit_pitch=False):
    """Use observed right sagittal pitch and one fixed actual toe pivot.

    Source estimated toe horizontal median gives simulated contact station.
    Target rigid neutral toes, no toe ROM/articulation. Fixed support point
    chosen at first declared orientation by actual lowest vertex; must
    already belong to toe-base semantic region. No later reassignment.
    Source roll/yaw are not copied here; orientation deviations reported.
    """
    if side!="right":raise RetargetError("only observed right heel-off supported")
    _,flat,indices,_,_=_support_goal(data,positions,side,mask)
    lo,hi=data["lo"],data["hi"];source=data["world"][side+"_foot"][lo:hi+1]
    rel=flat.T@source
    pitch=np.arctan2(rel[:,2,1],rel[:,2,2])
    if not np.isfinite(pitch).all() or np.min(pitch)<=0:
        raise RetargetError("source interval lacks declared positive heel-off")
    chosen=fit_observed_pitch(pitch,dt) if fit_pitch else pitch
    foot_rot=np.array([flat@axis_rotation([1.,0.,0.],float(a)) for a in chosen])
    foot=positions[indices]
    ankle=data["bind"][data["tn"][side+"_foot"]]
    rigid=(foot-ankle)@foot_rot[0].T
    pivot=int(np.argmin(rigid[:,1]))
    global_id=int(indices[pivot])
    joint=data["tn"][side+"_toe_base"]
    weight=float(asset["skin_weight"][global_id][asset["skin_index"][global_id]==joint].sum())
    if weight<.8:raise RetargetError("first lowest target material point is not toe-base semantic")
    toe=data["source_world"][lo:hi+1,data["names"]["RightSoleToe_Estimated"]]
    anchor=np.median(toe,axis=0);anchor[1]=FLOOR
    goal=anchor-np.einsum("nij,j->ni",foot_rot,foot[pivot]-ankle)
    # Check true rigid sole envelope relative to fixed pivot, later actual
    # weighted test remains decisive. No source-dependent pivot reselection.
    rigid_min=[]
    for r,g in zip(foot_rot,goal,strict=True):
        rigid_min.append(float(np.min(((foot-ankle)@r.T+g)[:,1]-FLOOR)))
    info={"measured_source_pitch_deg_range":np.rad2deg([pitch.min(),pitch.max()]).tolist(),
          "pitch_fit_enabled":fit_pitch,"pitch_fit_max_source_deviation_deg":float(np.rad2deg(np.max(np.abs(chosen-pitch)))),
          "pitch_fit_endpoints_unchanged":bool(np.array_equal(chosen[[0,-1]],pitch[[0,-1]])),
          "fixed_pivot_toe_base_weight":weight,
          "actual_rigid_sole_minimum_m_range":[min(rigid_min),max(rigid_min)],
          "source_world_foot_orientation_deviation_max_deg":max(math.degrees(rotation_distance(a,b)) for a,b in zip(foot_rot,source,strict=True)),
          "simulated_fixed_toe_pivot":True,"no_toe_articulation":True}
    return goal,foot_rot,indices,(pivot,),anchor[None],info

def _fit_sequences(data,rom,anchor,foot_r,lifts,dt):
    lo,hi=data["lo"],data["hi"]
    tn=data["tn"];bind=data["bind"];roots=data["root"];pelvis=data["pelvis"];side=data["side"]
    sequences={};diagnostics={}
    for s in SIDES:
        h,k,a=(bind[tn[s+"_"+j]] for j in ("leg","knee","foot"))
        axes=data["tf"][s+"_knee"][:,0]
        lists=[];nroots=[];distance=[]
        for n,i in enumerate(range(lo,hi+1)):
            worldh=roots[i]+pelvis[i]@(h-bind[tn["hips"]])
            if s==side:
                worlda,worldr=(anchor[n].copy(),foot_r[n]) if anchor.ndim==2 else (anchor.copy(),foot_r)
            else:
                worlda=data["source_world"][i,data["names"][s.capitalize()+"Foot"]].copy()
                worldr=data["world"][s+"_foot"][i]
            worlda[1]+=lifts[s][n]
            prefs=[data["prefs"][s+"_"+j][i] for j in ("leg","knee","foot")]
            cs,rc=fit_leg_candidates(s,k-h,a-k,axes,pelvis[i],worldh,worlda,worldr,prefs,rom)
            lists.append(cs);nroots.append(rc);distance.append(float(np.linalg.norm(worlda-worldh)))
        valid=[bool(x) for x in lists]
        diagnostic={"analytic_reach_frames":sum(x>0 for x in nroots),"bounded_twist_frames":sum(valid),
            "failed_reach_count":sum(x==0 for x in nroots),
            "failed_ROM_twist_count":sum(x>0 and not v for x,v in zip(nroots,valid,strict=True)),
            "failed_frames":[lo+i for i,v in enumerate(valid) if not v],
            "reach_distance_m_range":[min(distance),max(distance)],"target_bone_length_sum_m":data["lengths"][s],
            "minimum_candidate_count":min(map(len,lists)),"maximum_candidate_count":max(map(len,lists))}
        diagnostics[s]=diagnostic
        if all(valid):
            seq=choose_continuous(lists,dt);sequences[s]=seq
            err=np.rad2deg([c.source_deviation_rad for c in seq])
            step=np.rad2deg([[rotation_distance(r1,r2) for r1,r2 in zip(
                (a.hip_rotation,a.knee_rotation,a.foot_rotation),
                (b.hip_rotation,b.knee_rotation,b.foot_rotation),strict=True)]
                for a,b in zip(seq,seq[1:])])/dt
            diagnostic.update(source_local_rotation_dev_rms_deg=np.sqrt(np.mean(err**2,axis=0)).tolist(),
                source_local_rotation_dev_max_deg=err.max(axis=0).tolist(),
                max_local_angular_speed_deg_s=step.max(axis=0).tolist(),
                knee_flex_deg_range=[min(c.knee_flex_deg for c in seq),max(c.knee_flex_deg for c in seq)],
                maximum_ankle_reconstruction_error_m=max(c.ankle_error_m for c in seq))
    return sequences,diagnostics

def _partial_pose_frame(data,asset,sequences,n,i):
    """Exact same matrix-aware lower pose used by weighted diagnostic.
    
    Neutral toes/upper body. Does not call production balance or plant.
    Returns local in-process data, never serialized by this module.
    """
    bind=data["bind"];tn=data["tn"];pelvis=data["pelvis"];roots=data["root"]
    parent=asset["joint_parent"]
    all_rot=np.repeat(np.eye(3)[None],len(bind),axis=0)
    local=all_rot.copy();local[tn["hips"]]=pelvis[i]
    pose=motion.empty_pose()
    for s in SIDES:
        c=sequences[s][n]
        for j,R in zip(("leg","knee","foot"),(c.hip_rotation,c.knee_rotation,c.foot_rotation),strict=True):
            local[tn[s+"_"+j]]=R
        pose.joint(s+"_knee").flex=c.knee_flex_deg
        pose.joint(s+"_leg").flex=c.semantic_hip[0]
    wr=np.empty_like(local);wp=np.empty_like(bind)
    for j,par in enumerate(parent):
        if par<0:wr[j]=local[j];wp[j]=roots[i]
        else:
            wr[j]=wr[par]@local[j];wp[j]=wp[par]+wr[par]@(bind[j]-bind[par])
    return wp,wr,motion.pose_corrective_weights(pose)

def _measure_weighted(data,asset,sequences,masks,patch,anchor_points,dt):
    lo,hi=data["lo"],data["hi"];side=data["side"];bind=data["bind"];tn=data["tn"]
    roots=data["root"];pelvis=data["pelvis"]
    src_ids=np.flatnonzero(masks["left"]|masks["right"])
    subset={"positions":asset["positions"][src_ids],
            "morphs":{k:v[src_ids] for k,v in asset["morphs"].items()},
            "correctives":{k:v[src_ids] for k,v in asset["correctives"].items()}}
    local_masks={s:masks[s][src_ids] for s in SIDES}
    traces=[];floors={s:[] for s in SIDES};material=[];ankle_paths={s:[] for s in SIDES}
    # A fixed pivot is only a point; independently report actual near-floor
    # triangle area, not physical force/contact area or a moving anchor.
    tri=np.asarray(asset["indices"]).reshape(-1,3)
    foot_tri=tri[np.all(masks[side][tri],axis=1)]
    remap=np.full(len(asset["positions"]),-1,dtype=np.int64)
    remap[src_ids]=np.arange(len(src_ids))
    near_tri=remap[foot_tri]
    toe_idx=tn[side+"_toe_base"]
    toe_w=np.sum(asset["skin_weight"][src_ids]*(asset["skin_index"][src_ids]==toe_idx),axis=1)
    sem_toe=np.all(toe_w[near_tri]>=.8,axis=1)
    near_area=[];near_toe_area=[];near_triangle_count=[]
    max_bone_error=0.
    for n,i in enumerate(range(lo,hi+1)):
        wp,wr,cor=_partial_pose_frame(data,asset,sequences,n,i)
        for s in SIDES:
            h,k,a=[tn[s+"_"+j] for j in ("leg","knee","foot")]
            ankle_paths[s].append(wp[a].copy())
            for j,q in ((h,k),(k,a)):
                max_bone_error=max(max_bone_error,abs(float(np.linalg.norm(wp[j]-wp[q])
                                                          -np.linalg.norm(bind[j]-bind[q]))))
        rest=apply_morphs(subset,{},cor)
        sk=linear_blend_skin(rest,asset["joint_bind"],asset["skin_index"][src_ids],
                            asset["skin_weight"][src_ids],wp.astype(np.float32),wr.astype(np.float32))
        if not np.isfinite(sk).all():raise RetargetError("nonfinite actual weighted foot")
        fm=sk[near_tri].astype(np.float64)
        near=np.all(np.abs(fm[:,:,1]-FLOOR)<=.004,axis=1)
        areas=.5*np.linalg.norm(np.cross(fm[:,1]-fm[:,0],fm[:,2]-fm[:,0]),axis=1)
        near_area.append(float(areas[near].sum()));near_toe_area.append(float(areas[near&sem_toe].sum()))
        near_triangle_count.append(int(np.sum(near)))
        measured=sk[local_masks[side]]
        residual=support_contact_residual(measured,patch,anchor_points,FLOOR)
        traces.append(residual)
        material.append(measured[list(patch)].astype(np.float64))
        for s in SIDES:floors[s].append(float(sk[local_masks[s],1].min()-FLOOR))
    length=data["lengths"][side]; floor_len={s:data["lengths"][s] for s in SIDES}
    lowest=int(np.argmin(anchor_points[:,1]))
    mat=np.asarray(material)
    lowest_gap=float(np.max(np.abs(mat[:,lowest,1]-FLOOR)))
    slip=float(np.linalg.norm(np.diff(mat[:,:,[0,2]],axis=0),axis=2).max()/dt)
    patch_dx=max(x.max_horizontal_drift_m for x in traces)
    patch_dy=max(x.max_vertical_drift_m for x in traces)
    max_eucl=float(np.linalg.norm(mat-anchor_points[None],axis=2).max())
    gates={"fixed_material_anchor":max_eucl/length<=ANCHOR_RESIDUAL_L,
           "fixed_material_slip":slip/length<=SLIP_L_S,
           "fixed_lowest_point_floor_touch":lowest_gap/length<FLOOR_TOL_L,
           "stance_min_floor_touch":max(abs(x) for x in floors[side])/length<FLOOR_TOL_L,
           "both_feet_nonpenetration":all(min(floors[s])/floor_len[s]>=-FLOOR_TOL_L for s in SIDES)}
    swing="right" if side=="left" else "left"
    source_ankle=data["source_world"][lo:hi+1,data["names"][swing.capitalize()+"Foot"]]
    ankle=np.array(ankle_paths[swing])
    source_stance=data["source_world"][lo:hi+1,data["names"][side.capitalize()+"Foot"]]
    stance_path=np.array(ankle_paths[side])
    def derivative_max(x,order):return float(np.linalg.norm(np.diff(x,n=order,axis=0),axis=1).max()/dt**order)
    metrics={"material_anchor_max_euclidean_m":max_eucl,
             "material_anchor_max_horizontal_m":patch_dx,"material_anchor_max_vertical_m":patch_dy,
             "material_patch_slip_max_m_s":slip,"lowest_fixed_point_gap_abs_m":lowest_gap,
             "actual_floor_range_m":{s:[min(floors[s]),max(floors[s])] for s in SIDES},
             "bone_length_max_error_m":max_bone_error,
             "actual_near_floor_surface_band_m":.004,
             "actual_near_floor_surface_area_m2_range":[min(near_area),max(near_area)],
             "actual_near_floor_toe_semantic_area_m2_range":[min(near_toe_area),max(near_toe_area)],
             "actual_near_floor_triangle_count_range":[min(near_triangle_count),max(near_triangle_count)],
             "source_stance_ankle_deviation_max_m":float(np.linalg.norm(stance_path-source_stance,axis=1).max()),
             "source_stance_ankle_speed_max_m_s":derivative_max(source_stance,1),
             "target_stance_ankle_speed_max_m_s":derivative_max(stance_path,1),
             "source_stance_ankle_third_difference_max_m_s3":derivative_max(source_stance,3),
             "target_stance_ankle_third_difference_max_m_s3":derivative_max(stance_path,3),
             "source_swing_ankle_deviation_max_m":float(np.linalg.norm(ankle-source_ankle,axis=1).max()),
             "source_swing_ankle_speed_max_m_s":derivative_max(source_ankle,1),
             "target_swing_ankle_speed_max_m_s":derivative_max(ankle,1),
             "source_swing_ankle_third_difference_max_m_s3":derivative_max(source_ankle,3),
             "target_swing_ankle_third_difference_max_m_s3":derivative_max(ankle,3),
             "partial_gates":gates}
    return metrics,{s:np.asarray(floors[s]) for s in SIDES}

def update_vertical_goals(lifts,floor_residual,stance):
    """One explicit numerical correction to pre-FK ankle targets.

    Source root, timestamps, foot world XZ and orientation remain fixed.
    Stance chooses touch; swing elevation is nonnegative relative to the
    source ankle, and only corrects measured floor inequality. No pose or
    vertices are shifted after FK. This bounded iterative rule is not a
    proof of globally minimal source deviation or contact dynamics.
    """
    if stance not in SIDES:raise RetargetError("invalid support side")
    result={}
    for s in SIDES:
        old=np.asarray(lifts[s],dtype=np.float64)
        gap=np.asarray(floor_residual[s],dtype=np.float64)
        if old.ndim!=1 or old.shape!=gap.shape or not np.isfinite(old).all() or not np.isfinite(gap).all():
            raise RetargetError("invalid weighted floor correction")
        new=old-gap
        result[s]=new if s==stance else np.maximum(0.,new)
    return result

def diagnose_constrained_hold(clip,asset,support_side="left",frame_callback=None,support_mode="flat"):
    """Scalar report. Optional local callback only after partial numeric pass.

    Callback gets (source frame index, relative seconds, exact posed joints,
    exact posed matrices, pose-corrective weights) in memory. No source
    data files or output rendering. It must not label this a complete gait.
    """
    if frame_callback is not None and not callable(frame_callback):
        raise RetargetError("invalid local frame callback")
    if reference_id_for_clip(clip)!="004":raise RetargetError("only declared source004 interval supported")
    manifest=asset["manifest"]
    if (manifest.get("sourceWeightsSha256")!=SOURCE_WEIGHTS
        or (manifest.get("vertexCount"),manifest.get("triangleCount"),manifest.get("jointCount"))!=(37105,74000,64)):
        raise RetargetError("wrong official neutral GNM asset")
    layout=validate_target_layout(asset["rig"])
    if set(layout.missing_rom)!={"left_toe_base","right_toe_base"}:
        raise RetargetError("expected explicit missing toe-ROM condition changed")
    data=_source_frames(clip,asset,support_side);lo,hi=data["lo"],data["hi"]; first,last=data["first"],data["last"]
    bind=data["bind"];tn=data["tn"];side=data["side"]; rom=asset["rig"]["rom"]
    roots=data["root"];pelvis=data["pelvis"];dt=clip.frame_time_s
    positions=asset["positions"].astype(np.float64)
    masks=dict(zip(SIDES,foot_masks(positions),strict=True))
    support_info={}
    if support_mode=="flat":
        anchor,foot_r,_,patch,anchor_points=_support_goal(data,positions,side,masks[side])
    elif support_mode in ("observed_right_pitch","fitted_right_pitch"):
        anchor,foot_r,_,patch,anchor_points,support_info=_source_pitch_toe_pivot(data,asset,positions,side,masks[side],dt,support_mode=="fitted_right_pitch")
    else:raise RetargetError("unknown diagnostic support hypothesis")
    count=hi-lo+1
    result={"source_sha256":clip.sha256,"source_interval":[lo,hi],"frames":count,"span_s":(count-1)*dt,
        "source_cycle":[first,last],"cycle_span_s":(last-first)*dt,
        "source_reference_samples_unchanged":True,"source_reference_flat_support_is_simulated":support_mode=="flat","source_reference_support_is_simulated":True,"support_hypothesis":support_mode,"support_details":support_info,
        "support_side":side,"fixed_toe_neutral_no_toe_ROM":True,
        "target_pos_scale_m_per_native":data["scale"],"pelvis_path_fixed":True,
        "source_cycle_displacement_m":float(np.linalg.norm(roots[last,[0,2]]-roots[first,[0,2]])),
        "diagnostic_displacement_m":float(np.linalg.norm(roots[hi,[0,2]]-roots[lo,[0,2]])),
        "root_height_m_range":[float(roots[lo:hi+1,1].min()),float(roots[lo:hi+1,1].max())],
        "fixed_material_support_points":len(patch),"twist_grid_deg":TWIST_STEP_DEG,
        "actual_weighted_skin_contact_evaluated":False,"actor_retargeted":False,
        "whole_gait_adopted":False}
    # Exact measured source pelvis local articulation, no root rebalancing.
    pelvis_pass=[]
    for local in data["local_pelvis"]:
        try:decode_semantic_angles("hips",local,rom);pelvis_pass.append(True)
        except RetargetError:pelvis_pass.append(False)
    result["pelvis_ROM_pass"]=sum(pelvis_pass)
    lifts={s:np.zeros(count) for s in SIDES}
    if not all(pelvis_pass):
        result["reason"]="measured pelvis ROM rejected";return result
    # Preserve the uncorrected comparison and at most four pre-FK
    # residual correction iterations. No threshold or source clock is fitted.
    history=[]
    for round_no in range(5):
        sequences,diagnostics=_fit_sequences(data,rom,anchor,foot_r,lifts,dt)
        entry={"round":round_no,"per_side":diagnostics,
               "ankle_vertical_departure_m_range":{s:[float(lifts[s].min()),float(lifts[s].max())] for s in SIDES}}
        history.append(entry)
        if len(sequences)!=2:
            entry["reason"]="prespecified ankle targets and existing ROM rejected"
            break
        metrics,floors=_measure_weighted(data,asset,sequences,masks,patch,anchor_points,dt)
        entry["actual_weighted_contact"]=metrics
        result["actual_weighted_skin_contact_evaluated"]=True
        if all(metrics["partial_gates"].values()):
            entry["reason"]="partial fixed-support numeric constraints satisfied"
            break
        if round_no<4:lifts=update_vertical_goals(lifts,floors,side)
    result["rounds"]=history
    result["partial_numeric_gate_pass_at_last_pointwise_round"]=bool(history[-1].get("actual_weighted_contact") and
        all(history[-1]["actual_weighted_contact"]["partial_gates"].values()))
    # Distinct comparison motivated by the sharp pointwise floor envelope.
    # Source ankle deviations and temporal derivative metrics stay explicit.
    # 0.05 s smoothing scale is a proposed diagnostic, not clinical tuning.
    if history[-1].get("actual_weighted_contact"):
        swing="right" if side=="left" else "left"
        lower=update_vertical_goals(lifts,floors,side)
        smooth={side:lower[side],swing:smooth_nonnegative_envelope(lower[swing],dt)}
        sm=[]
        for n in range(3):
            seq,diags=_fit_sequences(data,rom,anchor,foot_r,smooth,dt)
            record={"round":n,"per_side":diags,
                    "ankle_vertical_departure_m_range":{s:[float(smooth[s].min()),float(smooth[s].max())] for s in SIDES}}
            sm.append(record)
            if len(seq)!=2:
                record["reason"]="smoothed required ankle targets and existing ROM rejected"
                break
            met,gaps=_measure_weighted(data,asset,seq,masks,patch,anchor_points,dt)
            record["actual_weighted_contact"]=met
            # Additional continuity comparison only, not a gait acceptance
            # gate. Retains previous existing numerical contact limits.
            record["swing_ankle_jerk_relative_to_source"]=met["target_swing_ankle_third_difference_max_m_s3"]/met["source_swing_ankle_third_difference_max_m_s3"]
            record["stance_ankle_jerk_relative_to_source"]=met["target_stance_ankle_third_difference_max_m_s3"]/met["source_stance_ankle_third_difference_max_m_s3"]
            if all(met["partial_gates"].values()):
                break
            if n<2:
                lower=update_vertical_goals(smooth,gaps,side)
                smooth={side:lower[side],swing:smooth_nonnegative_envelope(lower[swing],dt)}
        result["smooth_comparison"]={"time_scale_s":.05,"rounds":sm,
            "partial_numeric_gate_pass":bool(sm[-1].get("actual_weighted_contact") and
                all(sm[-1]["actual_weighted_contact"]["partial_gates"].values())),
            "source_relative_jerk_guard_1_15":bool(sm[-1].get("swing_ankle_jerk_relative_to_source",math.inf)<=1.15),
            "stance_source_relative_jerk_guard_1_15":bool(sm[-1].get("stance_ankle_jerk_relative_to_source",math.inf)<=1.15)}
    # Rendering is separately caller-controlled and only available for the
    # exact smoothed limited pass. Never hand failed/pointwise poses to it.
    result["local_partial_frame_callback_emitted"]=False
    sm_gate=result.get("smooth_comparison",{})
    if (frame_callback is not None and sm_gate.get("partial_numeric_gate_pass")
            and sm_gate.get("source_relative_jerk_guard_1_15")
            and sm_gate.get("stance_source_relative_jerk_guard_1_15")):
        for n,i in enumerate(range(lo,hi+1)):
            wp,wr,cor=_partial_pose_frame(data,asset,seq,n,i)
            # Read-only copies match the float32 LBS measurement inputs.
            p=wp.astype(np.float32);r=wr.astype(np.float32)
            p.flags.writeable=False;r.flags.writeable=False
            frame_callback(i,n*dt,p,r,dict(cor))
        result["local_partial_frame_callback_emitted"]=True
    result["reason"]="bounded short simulated-support diagnostic; toe ROM, true swing/mid-swing, upper body, all-gait continuity, stride, dynamics, body collision and appearance remain HOLD"
    return result
