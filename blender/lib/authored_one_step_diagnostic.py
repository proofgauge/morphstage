"""One authored, low-speed, stop-to-step-to-stop bridge to actual GNM.

No captured data, no actor wiring, no production animation acceptance.
Flat neutral toe/foot orientations only. The default planner's time, XZ
root path and immutable world references are unchanged. The explicit HOLD
lateral-transfer research option changes only pelvis X relative to the
route, and recomputes constrained height; the route station and goals stay. Existing rated-leg IK and
weighted-foot gates decide the bounded kinematic result.
"""
from __future__ import annotations

import math
import numpy as np

from .route_trajectory_prototype import RouteTrajectory
from .world_footfalls_prototype import WorldFootfallPlan
from .hold_gnm_transfer_diagnostic import _frames
from .hold_constrained_retarget_diagnostic import (
    FLOOR, FLOOR_TOL_L, ANCHOR_RESIDUAL_L, SLIP_L_S, SOURCE_WEIGHTS, _partial_pose_frame)
from .constrained_retarget_prototype import fit_leg_candidates, choose_continuous, rotation_distance
from .retarget_math_prototype import RetargetError, decode_semantic_angles, validate_target_layout, _limits
from .motion import SIGN
from .gnm_io import apply_morphs
from .plant import foot_masks
from .lbs import linear_blend_skin

SIDES = ("left", "right")
RATE = 120
DT = 1. / RATE
DISTANCE = .25
SPEED = .25
ACCEL = .5
HOLD = .25
LIFT = .035
ROOT_LOWERING = .05
# This is the existing solver's exact ankle reconstruction residual limit.
IK_RESIDUAL = 2e-8


def one_step_plan():
    """All timing and dimensions are ours, specified before actual fit."""
    route = RouteTrajectory(
        [{"x": 0., "z": 0., "speed_mps": SPEED, "hold_s": HOLD},
         {"x": 0., "z": DISTANCE, "speed_mps": SPEED, "hold_s": HOLD}],
        {"accel_mps2": ACCEL, "decel_mps2": ACCEL, "yaw_rate_rad_s": 1.5,
         "lateral_accel_mps2": 1.5})
    plan = WorldFootfallPlan(route, {"foot_corridor_m": .30, "lead_foot": "left"})
    if len(plan.events) != 1 or plan.events[0].side != "left":
        raise RetargetError("expected one unchanged left footfall event")
    ticks = np.arange(round(route.duration_s * RATE) + 1)
    times = ticks.astype(np.float64) / RATE
    event = plan.events[0]
    if (abs(times[-1] - route.duration_s) > 1e-12 or
            any(abs(t * RATE - round(t * RATE)) > 1e-10 for t in
                (event.lift_time_s,event.land_time_s))):
        raise RetargetError("authored event boundaries must lie on explicit test grid")
    return route,plan,times


def authored_swing(u):
    """C2 at each boundary; no source imitation or contact inference."""
    if not math.isfinite(u) or not 0. <= u <= 1.:
        raise ValueError("invalid swing progress")
    return u**3 * (10. + u * (-15. + 6. * u)), LIFT * 64. * u**3 * (1.-u)**3


def material_reference(foot, ankle):
    """Fixed neutral lowest vertex is the planner's one material reference.

    All nearby (<=4 mm) material vertices are checked too. Their offsets
    are retained, not independently assigned to the floor.
    """
    f=np.asarray(foot,dtype=np.float64); a=np.asarray(ankle,dtype=np.float64)
    if (f.ndim!=2 or f.shape[1]!=3 or len(f)<3 or a.shape!=(3,) or
            not np.isfinite(f).all() or not np.isfinite(a).all()):
        raise ValueError("invalid neutral foot geometry")
    low=int(np.argmin(f[:,1])); patch=np.flatnonzero(f[:,1]<=f[low,1]+.004)
    if len(patch)<3:raise RetargetError("no finite neutral near-floor patch")
    return low,patch,a-f[low],f[patch]-f[low]


def _targets(plan,times,refs):
    result={s:[] for s in SIDES}
    contacts={s:[] for s in SIDES}
    supports=[]
    for t in times:
        sample=plan.at(float(t)); supports.append(sample["support"])
        for s in SIDES:
            foot=sample["feet"][s]
            if foot["state"]=="stance":
                p=np.asarray(foot["anchor"]["position"],dtype=np.float64)
                contacts[s].append(foot["anchor"]["station_m"])
            elif foot["state"]=="swing":
                a=np.asarray(foot["from"]["position"],dtype=np.float64)
                b=np.asarray(foot["target"]["position"],dtype=np.float64)
                u,h=authored_swing(foot["progress"])
                p=a+(b-a)*u; p[1]+=h
                contacts[s].append(None)
            else:
                raise RetargetError("unknown planner support state")
            p=p.copy(); p[1]+=FLOOR
            result[s].append(p+refs[s][2])
    return {s:np.array(result[s]) for s in SIDES},contacts,supports


def _derivative(x,n):
    return float(np.linalg.norm(np.diff(x,n=n,axis=0),axis=-1).max()/DT**n)


def _range(x):
    return [float(np.min(x)),float(np.max(x))]


def diagnose_authored_one_step(asset, *, sample_observer=None, reachable_height=False,
                               zero_twist_branch=False, selection_observer=None,
                               visual_observer=None, visual_ticks=(), lateral_transfer=False):
    if (type(reachable_height) is not bool or type(zero_twist_branch) is not bool or
            (zero_twist_branch and not reachable_height) or type(lateral_transfer) is not bool or
            (lateral_transfer and not (reachable_height and zero_twist_branch))):
        raise ValueError('declare the original height or one fixed analytic twist branch')
    if selection_observer is not None and not callable(selection_observer):
        raise ValueError('invalid selection observer')
    selected=tuple(visual_ticks)
    if (len(selected)>25 or any(type(i) is not int or not 0<=i<=240 for i in selected)
            or len(set(selected))!=len(selected) or bool(selected)!=(visual_observer is not None)
            or (visual_observer is not None and not callable(visual_observer))):
        raise ValueError('invalid bounded local visual observer')
    selected=set(selected)
    if sample_observer is not None and not callable(sample_observer):
        raise ValueError('invalid optional in-process sample observer')
    manifest=asset["manifest"]
    if (manifest.get("sourceWeightsSha256")!=SOURCE_WEIGHTS or
            (manifest.get("vertexCount"),manifest.get("triangleCount"),manifest.get("jointCount"))!=(37105,74000,64)):
        raise RetargetError("wrong official neutral GNM asset")
    layout=validate_target_layout(asset["rig"])
    if set(layout.missing_rom)!={"left_toe_base","right_toe_base"}:
        raise RetargetError("unexpected toe ROM metadata")
    route,plan,times=one_step_plan()
    bind=asset["joint_bind"].astype(np.float64); positions=apply_morphs(asset,{})
    tn={s:i for i,s in enumerate(asset["rig"]["jointNames"])}
    tf=_frames(bind,tn,False,np.array([0.,1.,0.]))
    lengths={}
    masks=dict(zip(SIDES,foot_masks(positions),strict=True))
    refs={}
    for s in SIDES:
        h,k,f=[bind[tn[s+"_"+j]] for j in ("leg","knee","foot")]
        lengths[s]=float(np.linalg.norm(k-h)+np.linalg.norm(f-k))
        refs[s]=material_reference(positions[masks[s]],f)
    goals,contacts,supports=_targets(plan,times,refs)
    roots=np.array([route.at(float(t))["position"] for t in times])
    route_roots=roots.copy()
    if lateral_transfer:
        from .authored_lateral_transfer import lateral_offset
        roots[:,0]+=lateral_offset(route,plan,times)
    floor_bind=float(np.mean([positions[masks[s],1].min() for s in SIDES]))
    rom=asset["rig"]["rom"]
    height_evidence=None
    if reachable_height:
        from .authored_root_height import derive_reachable_height
        roots[:,1],height_evidence=derive_reachable_height(route,plan,times,bind,tn,tf,refs,goals,rom,
                                                        floor=FLOOR,lift=LIFT,lateral_transfer=lateral_transfer)
    else:
        roots[:,1]=bind[tn["hips"],1]+FLOOR-floor_bind-ROOT_LOWERING
    I=np.eye(3); pelvis=np.repeat(I[None],len(times),axis=0)
    decode_semantic_angles("hips",I,rom)
    # The lower solver is unchanged. Neutral is an authored preference,
    # not a measured source. No branch changes, angle clipping or root repair.
    data=dict(tn=tn,bind=bind,root=roots,pelvis=pelvis,lengths=lengths)
    seq={}
    report={
        "ours_only_no_capture_data":True, "frame_count":len(times),"sample_rate_hz":RATE,
        "route_duration_s":route.duration_s,"route_distance_m":route.distance_m,
        "actual_event":plan.record()["events"][0],
        "support_samples":{s:supports.count(s) for s in ("double","left","right")},
        "planner_unchanged":True,"route_root_xz_exact":not lateral_transfer,
        "root_y_m":float(roots[0,1]),"authored_root_lowering_m":None if reachable_height else ROOT_LOWERING,
        "reachable_height_research":reachable_height,"reachable_height_evidence":height_evidence,
        "fixed_zero_twist_research":zero_twist_branch,
        "root_height_range_m":_range(roots[:,1]),
        "root_y_speed_peak_m_s":_derivative(roots[:,[1]],1),
        "root_y_jerk_peak_m_s3":_derivative(roots[:,[1]],3),
        "root_peak_speed_m_s":_derivative(roots,1),"root_third_difference_m_s3":_derivative(roots,3),
        "root_acceleration_discontinuity":True,
        "swing_lift_m":LIFT,"upper_body_neutral":True,
        "toe_ROM_unknown_neutral_only":True,"sides":{}}
    if lateral_transfer:
        report.update(lateral_transfer_research=True,route_root_z_exact=bool(np.array_equal(roots[:,2],route_roots[:,2])),
                      pelvis_route_relative_X_range_m=_range(roots[:,0]-route_roots[:,0]),
                      pelvis_route_relative_X_endpoints_m=[float(roots[0,0]-route_roots[0,0]),float(roots[-1,0]-route_roots[-1,0])],
                      pelvis_route_relative_X_speed_peak_m_s=_derivative(roots[:,[0]],1),
                      pelvis_route_relative_X_jerk_peak_m_s3=_derivative(roots[:,[0]],3),
                      pelvis_route_offset_is_not_path_transformation=True)
    for s in SIDES:
        h,k,f=[bind[tn[s+"_"+j]] for j in ("leg","knee","foot")]
        lists=[];cache={};fail_reach=[];fail_rom=[];root_counts=[];grid_counts=[];zero_reject=[]
        for i in range(len(times)):
            hip=roots[i]+(h-bind[tn["hips"]])
            key=(hip.tobytes(),goals[s][i].tobytes())
            if key not in cache:
                cache[key]=fit_leg_candidates(s,k-h,f-k,tf[s+"_knee"][:,0],I,hip,
                    goals[s][i],I,(I,I,I),rom)
            cs,n=cache[key];root_counts.append(n);grid_counts.append(len(cs))
            if n==0:fail_reach.append(i)
            elif not cs:fail_rom.append(i)
            if zero_twist_branch:
                fixed=[c for c in cs if abs(c.twist_rad)<1e-14]
                if n!=1 or len(fixed)!=1:
                    zero_reject.append(i);fixed=[]
                cs=fixed
            lists.append(cs)
        report["sides"][s]={"reach_rejected_ticks":fail_reach,"ROM_rejected_ticks":fail_rom,
                             "joint_feasible_ticks":sum(bool(x) for x in lists),
                             "analytic_root_count_range":[min(root_counts),max(root_counts)],
                             "original_grid_candidate_count_range":[min(grid_counts),max(grid_counts)],
                             "fixed_zero_branch_rejected_ticks":zero_reject}
        if all(lists):
            seq[s]=tuple(x[0] for x in lists) if zero_twist_branch else choose_continuous(lists,DT)
            if selection_observer is not None:
                # Callback receives local data in process only. The
                # selected matrices remain unchanged by this observer.
                ids=[next(j for j,c in enumerate(li) if c is selected)
                     for li,selected in zip(lists,seq[s],strict=True)]
                hips=roots+(h-bind[tn["hips"]])
                selection_observer(s,seq[s],ids,root_counts,hips.copy(),goals[s].copy(),
                                   (k-h).copy(),(f-k).copy(),tf[s+"_knee"][:,0].copy(),
                                   dict(height_evidence) if height_evidence else None)
    report["all_rated_lower_IK_feasible"]=len(seq)==2
    if len(seq)!=2:
        report.update(weighted_evaluated=False,partial_kinematic_gate=False,
                      full_dynamic_gait_accepted=False)
        return report
    ids=np.flatnonzero(masks["left"]|masks["right"])
    subset={"positions":asset["positions"][ids],
            "morphs":{k:v[ids] for k,v in asset["morphs"].items()},
            "correctives":{k:v[ids] for k,v in asset["correctives"].items()}}
    lm={s:masks[s][ids] for s in SIDES}
    paths={s:[] for s in SIDES}; ankle={s:[] for s in SIDES}; floors={s:[] for s in SIDES}
    orientations={s:[] for s in SIDES}; bone=0.
    pairs=[(tn[s+"_"+a],tn[s+"_"+b]) for s in SIDES for a,b in
           (("leg","knee"),("knee","foot"),("foot","toe_base"))]
    unexpected_neutral_rom=[]
    # Existing lower decoder intentionally does not accept upper joints.
    # Upper rotations are exactly identity, semantic zero under explicit
    # existing SIGN. Verify zero is in all three stored ROM limits; this
    # is not an upper anatomical motion or a clinical certification.
    for name in rom:
        if name not in {"hips",*(s+"_"+j for s in SIDES for j in ("leg","knee","foot"))}:
            if name not in SIGN or not all(lo<=0.<=hi for lo,hi in _limits(rom,name)):
                unexpected_neutral_rom.append(name)
    report["other_neutral_rated_ROM_rejections"]=unexpected_neutral_rom
    report["other_neutral_rated_ROM_method"]="identity with explicit SIGN and zero in each stored range"
    global_low={s:int(np.flatnonzero(masks[s])[refs[s][0]]) for s in SIDES}
    correction_range={s:[] for s in SIDES}
    correction_formula_error={s:[] for s in SIDES}
    for s in SIDES:
        gid=global_low[s];ank=tn[s+"_foot"]
        weight=float(np.sum(asset["skin_weight"][gid][asset["skin_index"][gid]==ank]))
        if weight!=1.:
            raise RetargetError("neutral bearing point is not fully weighted to ankle")
        report["sides"][s]["fixed_lowest_point_ankle_weight"]=weight
        report["sides"][s]["fixed_lowest_point_nonzero_corrective_Y_m"]={
            k:float(v[gid,1]) for k,v in asset["correctives"].items() if abs(v[gid,1])>1e-9}
    root_patch_outside_count=0; root_patch_outside_max=0.
    for i in range(len(times)):
        wp,wr,cor=_partial_pose_frame(data,asset,seq,i,i)
        if i in selected:
            visual_observer(i,float(times[i]),wp.copy(),wr.copy(),dict(cor))
        for a,b in pairs:
            bone=max(bone,abs(float(np.linalg.norm(wp[a]-wp[b])-np.linalg.norm(bind[a]-bind[b]))))
        rest=apply_morphs(subset,{},cor)
        sk=linear_blend_skin(rest,asset["joint_bind"],asset["skin_index"][ids],
                    asset["skin_weight"][ids],wp.astype(np.float32),wr.astype(np.float32))
        if not np.isfinite(sk).all():raise RetargetError("nonfinite actual weighted foot")
        if sample_observer is not None:
            sample_observer(i,float(times[i]),wp.copy(),wr.copy(),
                            {s:sk[lm[s]].copy() for s in SIDES})
        for s in SIDES:
            f=tn[s+"_foot"]
            p=sk[lm[s]]
            ankle[s].append(wp[f].copy());orientations[s].append(rotation_distance(wr[f],I))
            paths[s].append(p[refs[s][1]].astype(np.float64));floors[s].append(float(p[:,1].min()-FLOOR))
            # Diagnostic only: the chosen neutral point is exactly 100%
            # ankle-weighted, so its corrected skin displacement has this
            # explicit linear formula with the existing corrective weights.
            gid=global_low[s]
            shift=sum((float(cor.get(k,0.))*v[gid].astype(np.float64)
                       for k,v in asset["correctives"].items()),start=np.zeros(3))
            correction_range[s].append(shift[1])
            expected=(goals[s][i]-refs[s][2])+shift
            correction_formula_error[s].append(float(np.linalg.norm(p[refs[s][0]]-expected)))
        # Exact XZ root point vs bounding box of actual support patch.
        # If outside even bbox, it's outside hull; not COM, COP or force.
        if supports[i] in SIDES:
            pp=paths[supports[i]][-1][:,[0,2]]
            xz=roots[i,[0,2]]
            d=np.maximum(np.maximum(pp.min(0)-xz,xz-pp.max(0)),0.)
            dist=float(np.linalg.norm(d))
            if dist>0.:root_patch_outside_count+=1
            root_patch_outside_max=max(root_patch_outside_max,dist)
    report["weighted_evaluated"]=True
    report["bone_length_max_residual_m"]=bone
    report["root_projection_outside_single_support_patch_bbox_count"]=root_patch_outside_count
    report["root_projection_outside_single_support_patch_bbox_max_m"]=root_patch_outside_max
    report["root_projection_is_not_COM_or_dynamic_balance"]=True
    for s in SIDES:
        p=np.asarray(paths[s]);q=np.asarray(ankle[s]);fl=np.asarray(floors[s]);length=lengths[s]
        low,patch,off,offsets=refs[s]
        lowest_in_patch=int(np.flatnonzero(patch==low)[0])
        m=report["sides"][s]
        m["fixed_lowest_point_corrective_Y_range_m"]=_range(correction_range[s])
        m["corrective_formula_point_max_residual_m"]=float(max(correction_formula_error[s]))
        m.update(actual_foot_floor_range_m=_range(fl),fixed_patch_vertices=len(patch),
                 max_ankle_reconstruction_error_m=float(np.linalg.norm(q-goals[s],axis=1).max()),
                 max_world_foot_orientation_error_deg=float(np.rad2deg(max(orientations[s]))),
                 knee_flex_deg_range=_range([c.knee_flex_deg for c in seq[s]]))
        m["nonpenetration"]=bool(fl.min()/length>=-FLOOR_TOL_L)
        m["ankle_goal_jerk_m_s3"]=_derivative(goals[s],3)
        m["actual_ankle_jerk_m_s3"]=_derivative(q,3)
        m["ankle_jerk_residual_m_s3"]=_derivative(q-goals[s],3)
        # Existing 1.15 relative numerical gate; immobile reference is zero
        # exactly, so only finite difference amplification of the *existing*
        # per-sample FK numerical residual is allowed, not arbitrary ratio.
        if np.array_equal(goals[s],np.broadcast_to(goals[s][0],goals[s].shape)):
            m["ankle_jerk_ratio"]=None
            m["zero_jerk_numeric_limit_m_s3"]=8.*IK_RESIDUAL/DT**3
            m["ankle_jerk_gate"]=m["actual_ankle_jerk_m_s3"]<=m["zero_jerk_numeric_limit_m_s3"]
        else:
            m["ankle_jerk_ratio"]=m["actual_ankle_jerk_m_s3"]/m["ankle_goal_jerk_m_s3"]
            m["ankle_jerk_gate"]=m["ankle_jerk_ratio"]<=1.15
        m["local_joint_peak_rate_deg_s"]=[
            float(np.rad2deg(max(rotation_distance(x,y) for x,y in zip(
                [getattr(c,j) for c in seq[s][:-1]],[getattr(c,j) for c in seq[s][1:]],strict=True)))/DT)
            for j in ("hip_rotation","knee_rotation","foot_rotation")]
        m["stance_intervals"]=[]
        for station in sorted(set(x for x in contacts[s] if x is not None)):
            jj=np.array([i for i,x in enumerate(contacts[s]) if x==station])
            if not len(jj) or not np.array_equal(jj,np.arange(jj[0],jj[-1]+1)):
                raise RetargetError("support reference reused nonconsecutively")
            # Anchor the full material patch relative to the lowest vertex
            # prescribed by the immutable event. Never anchor after skinning.
            anchor=goals[s][jj[0]]-off+offsets
            residual=float(np.linalg.norm(p[jj]-anchor,axis=2).max())
            slip=_derivative(p[jj,:][:,:,[0,2]],1)
            gap=float(np.max(np.abs(p[jj,lowest_in_patch,1]-FLOOR)))
            lowfloor=float(np.max(np.abs(fl[jj])))
            # For patches with an extra vertex axis, norm then max is already
            # per-material horizontal speed, not centroid speed.
            gates={"fixed_anchor":residual/length<=ANCHOR_RESIDUAL_L,
                "fixed_slip":slip/length<=SLIP_L_S,"fixed_lowest_floor":gap/length<FLOOR_TOL_L,
                "stance_floor":lowfloor/length<FLOOR_TOL_L}
            m["stance_intervals"].append(dict(station_m=station,ticks=[int(jj[0]),int(jj[-1])],
                fixed_anchor_residual_m=residual,fixed_slip_m_s=slip,
                fixed_lowest_gap_m=gap,actual_lowest_floor_abs_m=lowfloor,gates=gates))
    report["partial_kinematic_gate"]=bool(not unexpected_neutral_rom and bone<=IK_RESIDUAL and
        all(m["nonpenetration"] and m["ankle_jerk_gate"] and
            m["max_ankle_reconstruction_error_m"]<=IK_RESIDUAL and
            all(all(q["gates"].values()) for q in m["stance_intervals"])
            for m in report["sides"].values()))
    report["full_dynamic_gait_accepted"]=False
    return report
