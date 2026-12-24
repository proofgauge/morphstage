"""Finite research-only HOLD 004 support-transition attempt on actual GNM.

Marker evidence is not a ground-force state. The one proposed contact path
fixes material IDs in its candidate phases, leaving the intervening phase
unconstrained as to contact. Never modifies the source clock/root/ROM or
production motion. No actual motion arrays are returned or written.
"""
from __future__ import annotations
from dataclasses import replace
import numpy as np

from .hold_bvh_intake import evaluate_native_fk, reference_id_for_clip
from .hold_source_analysis import source_report, SOLE_NAMES
from .hold_constrained_retarget_diagnostic import (
    FLOOR, FLOOR_TOL_L, ANCHOR_RESIDUAL_L, SLIP_L_S, SOURCE_WEIGHTS,
    _source_frames, _partial_pose_frame)
from .hold_toe_uncertainty_diagnostic import marker_votes, _toe_series, fixed_point_bands
from .constrained_retarget_prototype import fit_leg_candidates, choose_continuous, rotation_distance
from .retarget_math_prototype import RetargetError, decode_semantic_angles
from .gnm_io import apply_morphs
from .plant import foot_masks
from .lbs import linear_blend_skin

SIDES = ("left", "right")
FIRST, LAST = 2913, 2948
LEFT_LAST, RIGHT_FIRST = 2919, 2929
RIGHT_HEEL, RIGHT_TOE = (2931, 2934), (2941, 2948)


def _range(v):
    return [float(np.min(v)), float(np.max(v))]


def smooth_transition(ticks, end_left, start_right):
    """One quintic blend, clipped outside the gap. Not a contact decoder."""
    t = np.asarray(ticks, dtype=np.float64)
    if (not np.isfinite(t).all() or not np.isfinite([end_left, start_right]).all()
            or start_right <= end_left):
        raise ValueError("invalid transition span")
    u = np.clip((t-end_left)/(start_right-end_left), 0., 1.)
    return u*u*u*(10.+u*(-15.+6.*u))


def explicit_marker_states(votes, first, last):
    """Keep per-marker unanimous/ambiguous/none, not inferred support."""
    v = np.asarray(votes)
    if (v.ndim != 2 or v.shape[1] != 4 or not 0 <= first <= last < len(v)
            or not np.isfinite(v).all() or np.any((v < 0)|(v > 12))
            or np.any(v != np.floor(v))):
        raise ValueError("invalid marker votes")
    out = v[first:last+1]
    return {
        "all_12_by_marker": {
            s:[int(i+first) for i in np.flatnonzero(out[:,j] == 12)]
            for j,s in enumerate(SOLE_NAMES)},
        "no_marker_votes": [int(i+first) for i in np.flatnonzero(np.all(out == 0,axis=1))],
        "some_but_no_unanimous_marker": [int(i+first) for i in
            np.flatnonzero(np.any(out > 0,axis=1)&np.all(out < 12,axis=1))],
        "not_a_contact_or_flight_decoder": True,
    }


def _source_and_maps(clip, asset):
    if reference_id_for_clip(clip) != "004" or asset["manifest"]["sourceWeightsSha256"] != SOURCE_WEIGHTS:
        raise RetargetError("unexpected source or target identity")
    cal, rep = source_report(clip)
    if cal is None or rep["best_window_contact_candidates"]["candidate_same_side_repeat"][
            "candidate_onsets"] != [2859,2929,3003]:
        raise RetargetError("unexpected reference cycle")
    names = {j.name:i for i,j in enumerate(clip.joints)}
    tn = {s:i for i,s in enumerate(asset["rig"]["jointNames"])}
    p,r = evaluate_native_fk(clip)
    rc = len(clip.joints[0].channels)
    raw = np.zeros((1,clip.channel_count))
    raw[0,:rc] = clip.values[0,:rc]
    if not np.allclose(clip.values[:,:rc],raw[0,:rc],atol=1e-9,rtol=0):
        raise RetargetError("outer root not fixed")
    p0,r0 = evaluate_native_fk(replace(clip,values=raw))
    local = {}; meta = {}
    for s in SIDES:
        local[s], _, meta[s] = _toe_series(clip,asset,r,(p0[0],r0[0]),names,tn,s)
    votes = marker_votes(p[:,[names[n] for n in SOLE_NAMES]],clip.frame_time_s,
                         cal.leg_length_native, cal.stationary_floor_native)
    return names, tn, local, meta, votes


def provisional_foot_vectors(points, toe_weights, ankle, toe, toe_rot, ankle_rot):
    """Pre-IK *geometry seed*, not actual weighted whole-leg skinning.

    Treat non-toe influences rigidly at ankle solely to choose a material
    ID and ankle goal once. Actual subsequent full weights decide acceptance.
    """
    p = np.asarray(points,dtype=np.float64)
    w = np.asarray(toe_weights,dtype=np.float64)
    if (p.ndim != 2 or p.shape[1] != 3 or w.shape != (len(p),)
            or not np.isfinite(p).all() or not np.isfinite(w).all()
            or np.any((w<0)|(w>1.000001))):
        raise ValueError("invalid provisional foot weights")
    local = p+((p-toe)@(toe_rot.T-np.eye(3)))*w[:,None]
    return (local-ankle)@ankle_rot.T


def _targets(data, asset, local, masks, ticks):
    tn = data["tn"]; sn = data["names"]; bind = data["bind"]
    phase = {"left":(FIRST,LEFT_LAST), "right":(RIGHT_FIRST,LAST)}
    transition = smooth_transition(ticks, LEFT_LAST, RIGHT_FIRST)
    base = apply_morphs(asset,{})
    result = {}; spec = {}; seed_report = {}
    for s in SIDES:
        ids = np.flatnonzero(masks[s])
        foot, toe = [tn[s+"_"+j] for j in ("foot","toe_base")]
        w = np.sum(asset["skin_weight"][ids]*(asset["skin_index"][ids]==toe),axis=1)
        src_ankle = data["source_world"][ticks,sn[s.capitalize()+"Foot"]]
        R = data["world"][s+"_foot"][ticks]
        vectors = np.array([provisional_foot_vectors(base[ids],w,bind[foot],bind[toe],local[s][i],R[j])
                            for j,i in enumerate(ticks)])
        lo,hi = phase[s]; sub = slice(lo-FIRST,hi-FIRST+1)
        # The one first lowest geometry seed; never reselect during phase.
        chosen,bands = fixed_point_bands(vectors[sub,:,1],FLOOR_TOL_L*data["lengths"][s])
        # Modeled station from the *first predicted skin position*, not
        # forced equivalence of native BVH sole-marker and material IDs.
        station = src_ankle[lo-FIRST]+vectors[lo-FIRST,chosen]
        station[1] = FLOOR
        fixed_target = station-vectors[:,chosen]
        blend = (1.-transition) if s=="left" else transition
        goals = src_ankle + blend[:,None]*(fixed_target-src_ankle)
        result[s] = (goals,R)
        spec[s] = (ids, chosen, station, lo, hi)
        # Quantify the seed's heel/forefoot identity without clinical claims.
        d = bind[toe]-bind[foot];d[1]=0.;d/=np.linalg.norm(d)
        along = (base[ids].astype(np.float64)-bind[foot])@d
        rear = along <= np.quantile(along,.25)
        hmin = vectors[:,:,1].min(axis=1)
        posterior_gap = vectors[:,rear,1].min(axis=1)-hmin
        sh = data["source_world"][ticks,sn[s.capitalize()+"SoleHeel_Estimated"]]
        st = data["source_world"][ticks,sn[s.capitalize()+"SoleToe_Estimated"]]
        seed_report[s] = {
            "conditional_frames": [lo,hi], "first_point_toe_weight":float(w[chosen]),
            "first_point_in_posterior_bind_quarter":bool(rear[chosen]),
            "geometry_seed_only":bands,
            "source_ankle_displacement_max_m":float(np.linalg.norm(goals-src_ankle,axis=1).max()),
            "source_ankle_y_deviation_m":_range(goals[:,1]-src_ankle[:,1]),
            "posterior_region_gap_in_conditional_phase_m":_range(posterior_gap[sub]),
        }
        if s=="right":
            hs = slice(RIGHT_HEEL[0]-FIRST,RIGHT_HEEL[1]-FIRST+1)
            seed_report[s].update(
                posterior_gap_during_unanimous_heel_frames_m=_range(posterior_gap[hs]),
                source_toe_minus_heel_height_during_unanimous_heel_frames_m=_range((st-sh)[hs,1]))
    return result,spec,seed_report


def _fit_lists(data, asset, targets, ticks):
    bind = data["bind"]; tn = data["tn"]; roots = data["root"]
    pelvis = data["pelvis"]; rom = asset["rig"]["rom"]
    out = {}; report = {}
    for s in SIDES:
        h,k,a = [bind[tn[s+"_"+j]] for j in ("leg","knee","foot")]
        axis = data["tf"][s+"_knee"][:,0]
        goals,R = targets[s]
        cs = []; failed_reach = []; failed_rom = []
        for q,i in enumerate(ticks):
            hip = roots[i]+pelvis[i]@(h-bind[tn["hips"]])
            prefs = [data["prefs"][s+"_"+j][i] for j in ("leg","knee","foot")]
            sol,n = fit_leg_candidates(s,k-h,a-k,axis,pelvis[i],hip,goals[q],R[q],prefs,rom)
            if n == 0:failed_reach.append(int(i))
            elif not sol:failed_rom.append(int(i))
            cs.append(sol)
        report[s] = {"reach_rejected_frames":failed_reach,
                     "existing_ROM_rejected_frames":failed_rom,
                     "all_feasible":not(failed_reach or failed_rom)}
        out[s] = cs
    return out,report


def _runs(mask, first):
    edges=np.flatnonzero(np.diff(np.r_[False,mask,False]))
    return [(int(a+first),int(b-1+first)) for a,b in zip(edges[::2],edges[1::2],strict=True)]


def _measure_block(data,asset,local,spec,block,masks,candidates,dt,sample_origin=FIRST):
    lo,hi=block
    if hi-lo+1<4:  # third differences would not be defined
        return {"frames":list(block),"weighted_evaluated":False,
                "reason":"fewer than four consecutive jointly fit samples"}
    k = slice(lo-sample_origin,hi-sample_origin+1)
    sequences={s:choose_continuous(candidates[s][k],dt) for s in SIDES}
    # _partial_pose_frame only uses provided n, global i and actual positions.
    both_ids=np.flatnonzero(masks["left"]|masks["right"])
    local_masks={s:masks[s][both_ids] for s in SIDES}
    subset={"positions":asset["positions"][both_ids],
            "morphs":{k:v[both_ids] for k,v in asset["morphs"].items()},
            "correctives":{k:v[both_ids] for k,v in asset["correctives"].items()}}
    tn=data["tn"];sn=data["names"]
    floor={s:[] for s in SIDES}; trail={s:[] for s in SIDES}
    ankles={s:[] for s in SIDES}; orientations={s:[] for s in SIDES}
    bones=0.
    pairs=[(tn[s+"_"+a],tn[s+"_"+b]) for s in SIDES for a,b in
            (("leg","knee"),("knee","foot"),("foot","toe_base"))]
    for n,i in enumerate(range(lo,hi+1)):
        wp,wr,cor=_partial_pose_frame(data,asset,sequences,n,i)
        for s in SIDES:
            foot,toe=[tn[s+"_"+j] for j in ("foot","toe_base")]
            wr[toe]=wr[foot]@local[s][i]
            ankles[s].append(wp[foot].copy())
            orientations[s].append(rotation_distance(wr[foot],data["world"][s+"_foot"][i]))
        for a,b in pairs:
            bones=max(bones,abs(float(np.linalg.norm(wp[a]-wp[b])
                                      -np.linalg.norm(data["bind"][a]-data["bind"][b]))))
        rest=apply_morphs(subset,{},cor)
        sk=linear_blend_skin(rest,asset["joint_bind"],asset["skin_index"][both_ids],
                            asset["skin_weight"][both_ids],wp.astype(np.float32),wr.astype(np.float32))
        if not np.isfinite(sk).all():raise RetargetError("nonfinite actual foot skin")
        for s in SIDES:
            points=sk[local_masks[s]]
            floor[s].append(float(points[:,1].min()-FLOOR))
            trail[s].append(points[spec[s][1]].astype(np.float64))
    out={"frames":list(block),"weighted_evaluated":True,
         "max_segment_length_residual_m":bones, "sides":{}}
    def jerk(x):
        return float(np.linalg.norm(np.diff(x,n=3,axis=0),axis=1).max()/dt**3)
    for s in SIDES:
        length=data["lengths"][s]
        pos=np.array(ankles[s]);src=data["source_world"][lo:hi+1,sn[s.capitalize()+"Foot"]]
        sj=jerk(src);tj=jerk(pos)
        side={"foot_min_floor_m":_range(floor[s]),
              "nonpenetration":min(floor[s])/length>=-FLOOR_TOL_L,
              "nonpenetration_rejected_frames":[int(lo+i) for i,v in enumerate(floor[s])
                                               if v/length < -FLOOR_TOL_L],
              "worst_floor_frame":int(lo+np.argmin(floor[s])),
              "source_ankle_max_position_deviation_m":float(np.linalg.norm(pos-src,axis=1).max()),
              "max_source_foot_orientation_deviation_deg":float(np.rad2deg(max(orientations[s]))),
              "source_ankle_third_difference_m_s3":sj,"target_ankle_third_difference_m_s3":tj,
              "source_relative_ankle_jerk_ratio":(tj/sj if sj>0 else None),
              "target_peak_third_difference_end_frame":int(lo+3+np.argmax(
                  np.linalg.norm(np.diff(pos,n=3,axis=0),axis=1))),
              "source_peak_third_difference_end_frame":int(lo+3+np.argmax(
                  np.linalg.norm(np.diff(src,n=3,axis=0),axis=1))),
              "source_relative_ankle_jerk_guard_1_15":sj>0 and tj/sj<=1.15}
        _,_,station,a,b=spec[s]
        aa=max(a,lo);bb=min(b,hi)
        if aa<=bb:
            idx=slice(aa-lo,bb-lo+1)
            pts=np.array(trail[s])[idx];fl=np.array(floor[s])[idx]
            dist=float(np.linalg.norm(pts-station,axis=1).max())
            gap=float(np.max(np.abs(pts[:,1]-FLOOR)))
            slip=(float(np.linalg.norm(np.diff(pts[:,[0,2]],axis=0),axis=1).max()/dt)
                  if len(pts)>1 else None)
            side["conditional_support"]={
                "frames":[aa,bb],"fixed_point_residual_max_m":dist,"fixed_point_gap_max_m":gap,
                "fixed_point_horizontal_speed_max_m_s":slip,"actual_min_floor_m":_range(fl),
                "stance_floor_rejected_frames":[int(aa+i) for i,v in enumerate(fl) if abs(v)/length>=FLOOR_TOL_L],
                "gates":{"fixed_anchor":dist/length<=ANCHOR_RESIDUAL_L,
                         "fixed_slip":slip is not None and slip/length<=SLIP_L_S,
                         "fixed_point_floor":gap/length<FLOOR_TOL_L,
                         "stance_floor":bool(max(map(abs,fl))/length<FLOOR_TOL_L)}}
        out["sides"][s]=side
    return out


def diagnose_support_transfer(clip,asset):
    names,tn,local,meta,votes=_source_and_maps(clip,asset)
    state=explicit_marker_states(votes,FIRST,LAST)
    if (state["no_marker_votes"]!=list(range(2920,2929)) or
        state["all_12_by_marker"]["RightSoleHeel_Estimated"]!=list(range(2931,2935)) or
        state["all_12_by_marker"]["RightSoleToe_Estimated"]!=list(range(2941,LAST+1))):
        raise RetargetError("unexpected exact kinematic evidence sequence")
    data=_source_frames(clip,asset,"right")
    # Evaluate all pelvis frames against existing hip ROM, no clamp.
    from .hold_gnm_transfer_diagnostic import split_stage_heading
    _,rel=split_stage_heading(data["pelvis"][data["first"]:data["last"]+1],
                             data["root"][data["first"]],data["root"][data["last"]])
    pelvis_rejected=[]
    for i in range(FIRST,LAST+1):
        try:decode_semantic_angles("hips",rel[i-data["first"]],asset["rig"]["rom"])
        except RetargetError:pelvis_rejected.append(i)
    masks=dict(zip(SIDES,foot_masks(apply_morphs(asset,{})),strict=True))
    ticks=np.arange(FIRST,LAST+1)
    targets,spec,seed=_targets(data,asset,local,masks,ticks)
    candidates,diagnostics=_fit_lists(data,asset,targets,ticks)
    joint_ok=np.array([bool(candidates["left"][i] and candidates["right"][i])
                       and tick not in pelvis_rejected for i,tick in enumerate(ticks)])
    blocks=_runs(joint_ok,FIRST)
    measured=[_measure_block(data,asset,local,spec,b,masks,candidates,clip.frame_time_s)
              for b in blocks]
    return {"source_sha256":clip.sha256,"target_source_weights_sha256":SOURCE_WEIGHTS,
            "window":[FIRST,LAST],"source_tick_s":clip.frame_time_s,
            "explicit_marker_state":state,
            "conditional_geometry_seed":seed,
            "target_foot_orientation":"direct observed full ankle orientation; no replacement pitch or clamp",
            "unknown_ticks_contact_enforced":False,"source_pelvis_changed":False,
            "source_clock_changed":False,"target_ROM_changed":False,
            "candidate_ik_reach_ROM":diagnostics,
            "pelvis_ROM_rejected_frames":pelvis_rejected,
            "full_window_joint_feasible":bool(joint_ok.all()),
            "joint_feasible_blocks_not_a_stitched_animation":[list(b) for b in blocks],
            "actual_weighted_blocks":measured,"true_toe_ROM_validated":False,
            "physical_support_transfer_accepted":False,"full_walk_accepted":False}
