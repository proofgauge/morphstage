"""Predeclared independent HOLD Take 002 generalization audit.

The primary independently best forward cycle may have no unanimous marker
support. Audit all original forward windows with the SAME marker rules;
only one complete high-evidence run is selected by existing geometric
ranking, before any IK result. No searching for a passing solver interval,
retiming, support relabeling or threshold adjustment.
"""
from __future__ import annotations
from dataclasses import replace
import numpy as np

from .hold_bvh_intake import evaluate_native_fk,reference_id_for_clip
from .hold_source_analysis import (
    source_report,SOLE_NAMES,UP,_runs,_gradient,_unit_horizontal,_geometric_candidates)
from .hold_toe_uncertainty_diagnostic import marker_votes,_toe_series,fixed_point_bands
from .hold_gnm_transfer_diagnostic import _frames,split_stage_heading,_yaw_matrix
from .hold_constrained_retarget_diagnostic import FLOOR,FLOOR_TOL_L,SOURCE_WEIGHTS
from .hold_support_transfer_diagnostic import (
    SIDES,_fit_lists,_measure_block,_runs as valid_blocks,explicit_marker_states,provisional_foot_vectors)
from .hold_world_route_diagnostic import route_fixture,to_route,horizontal_origin
from .retarget_math_prototype import RetargetError,decode_semantic_angles
from .gnm_io import apply_morphs
from .plant import foot_masks

MIN_SOURCE_SPAN_S=.06


def eligible_complete_run(windows,votes,dt):
    """Rank complete unanimous marker runs before any target computation.

    No truncation of an observed run to a conveniently feasible sub-window.
    Use the existing geometric selector's exact ranking order.
    """
    v=np.asarray(votes)
    if (v.ndim!=2 or v.shape[1]!=4 or not np.isfinite(v).all() or
            np.any((v<0)|(v>12)) or np.any(v!=np.floor(v)) or not np.isfinite(dt) or dt<=0):
        raise ValueError("invalid source marker evidence")
    full=[(m,a,b) for m in range(4) for a,b in _runs(v[:,m]==12,dt,MIN_SOURCE_SPAN_S)]
    eligible=[];partial=0
    for w in windows:
        a,b=w["frames"]
        if not 0<=a<=b<len(v):raise ValueError("invalid geometric window")
        if any(_runs(v[a:b+1,m]==12,dt,MIN_SOURCE_SPAN_S) for m in range(4)):
            partial+=1
        runs=[r for r in full if a<=r[1]<=r[2]<=b]
        if runs:eligible.append((w,runs))
    eligible.sort(key=lambda x:(-x[0]["chord_arc_ratio"],-x[0]["forward_median"],x[0]["frames"][0]))
    if not eligible:return None,{"whole_geometric_windows":len(windows),"partially_eligible":partial,
                                  "complete_eligible":0,"one_fixed_selection":True}
    chosen,rs=eligible[0]
    ranked=sorted(rs,key=lambda r:(-(r[2]-r[1]),r[1],r[0]))
    return (chosen,ranked[0]),{"whole_geometric_windows":len(windows),"partially_eligible":partial,
                    "complete_eligible":len(eligible),"one_fixed_selection":True,
                    "preselected_geometric_window":chosen["frames"],
                    "preselected_window_chord_arc_ratio":float(chosen["chord_arc_ratio"]),
                    "preselected_window_forward_median":float(chosen["forward_median"]),
                    "preselected_window_heading_span_degrees":float(chosen["heading_span_degrees"]),
                    "selected_complete_run_marker":SOLE_NAMES[ranked[0][0]],
                    "selected_complete_run_frames":list(ranked[0][1:])}


def _audit_source(clip):
    if reference_id_for_clip(clip)!="002":
        raise RetargetError("independent audit accepts original 002 only")
    cal,report=source_report(clip)
    if cal is None:raise RetargetError("original source quiet reference unavailable")
    p,r=evaluate_native_fk(clip)
    names={j.name:i for i,j in enumerate(clip.joints)}
    sole=p[:,[names[s] for s in SOLE_NAMES]]
    votes=marker_votes(sole,clip.frame_time_s,cal.leg_length_native,cal.stationary_floor_native)
    vel=_gradient(p[:,names["Hips"],:2],clip.frame_time_s,6)
    speed=np.linalg.norm(vel,axis=1)
    lateral=_unit_horizontal(p[:,names["LeftUpLeg"]]-p[:,names["RightUpLeg"]])
    forward=_unit_horizontal(np.cross(lateral,UP))
    heading=np.unwrap(np.arctan2(forward[:,1],forward[:,0]))
    align=np.divide(np.sum(vel*forward[:,:2],axis=1),speed,out=np.zeros(len(p)),where=speed>1e-8)
    windows=_geometric_candidates(p[:,names["Hips"]],speed,align,heading,
                                  clip.frame_time_s,cal.leg_length_native)
    if len(windows)!=report["geometric_forward_window_count"]:
        raise RetargetError("independent geometric selector changed")
    best=report["best_window_contact_candidates"]["candidate_same_side_repeat"]
    a,mid,b=best["candidate_onsets"]
    selected,audit=eligible_complete_run(windows,votes,clip.frame_time_s)
    q=votes[a:b+1]
    audit.update(primary_prior_best_cycle=[a,mid,b],
                 primary_cycle_samples=len(q),
                 primary_cycle_no_unanimous_marker_frames=int(np.sum(np.all(q!=12,axis=1))),
                 primary_cycle_no_condition_marker_frames=int(np.sum(np.all(q==0,axis=1))),
                 primary_cycle_no_forced_contact=bool(not np.any(q==12)),
                 quiet_stationary_frames=list(cal.frames),quiet_floor_native=cal.stationary_floor_native)
    return cal,p,r,names,votes,selected,audit


def _map_source(clip,asset,cal,p,r,names,window):
    """Identical measured-source frame/bind-axis conventions to 004."""
    tn={name:i for i,name in enumerate(asset["rig"]["jointNames"])}
    rc=len(clip.joints[0].channels)
    raw=np.zeros((1,clip.channel_count));raw[0,:rc]=clip.values[0,:rc]
    if not np.allclose(clip.values[:,:rc],raw[0,:rc],atol=1e-9,rtol=0):
        raise RetargetError("source outer root is not fixed")
    p0,r0=evaluate_native_fk(replace(clip,values=raw))
    sf=_frames(p0[0],names,True,UP)
    bind=asset["joint_bind"].astype(np.float64)
    tf=_frames(bind,tn,False,np.array([0.,1.,0.]))
    mapping={"hips":"Hips"};parents={}
    for s in SIDES:
        prev="hips"
        for j,k in (("leg","UpLeg"),("knee","Leg"),("foot","Foot")):
            name=s+"_"+j;mapping[name]=s.capitalize()+k;parents[name]=prev;prev=name
    frames={}
    for name,rest in sf.items():
        i=names[mapping[name]]
        frames[name]=r[:,i]@r0[0,i].T@rest
    prefs={};world={}
    for name,parent in parents.items():
        delta=(sf[parent].T@sf[name]).T@(frames[parent].swapaxes(-1,-2)@frames[name])
        prefs[name]=tf[name]@delta@tf[name].T
        world[name]=cal.source_to_stage@frames[name]@tf[name].T
    pelvis=cal.source_to_stage@frames["hips"]@tf["hips"].T
    lengths={}
    for s in SIDES:
        h,k,a=(bind[tn[s+"_"+j]] for j in ("leg","knee","foot"))
        lengths[s]=float(np.linalg.norm(k-h)+np.linalg.norm(a-k))
    scale=cal.morphology_scale(sum(lengths.values())/2.)
    sw=(p-cal.origin_native)@cal.source_to_stage.T*scale
    sw[:,:,1]+=FLOOR
    first,last=window["frames"]
    root=sw[:,names["Hips"]]
    yaw,local_pelvis=split_stage_heading(pelvis[first:last+1],root[first],root[last])
    local={};meta={}
    for s in SIDES:
        local[s],_,meta[s]=_toe_series(clip,asset,r,(p0[0],r0[0]),names,tn,s)
    return dict(names=names,tn=tn,bind=bind,tf=tf,prefs=prefs,world=world,
                source_world=sw,pelvis=pelvis,root=root,yaw=yaw,lengths=lengths),local,meta,local_pelvis


def _fixed_world(data,route,plan,ticks):
    """Same constant straight coordinate placement, no route clock sync."""
    start=route.at_distance(plan.events[0].target.station_m)
    origin=horizontal_origin(data["root"][ticks[0]])
    yaw=data["yaw"];R=_yaw_matrix(start["heading_rad"]-yaw)
    def map_(p):return to_route(p,origin,yaw,start["position"],start["heading_rad"],0.)
    d=dict(data,root=map_(data["root"]),source_world=map_(data["source_world"]),
           pelvis=R@data["pelvis"],world={k:R@v for k,v in data["world"].items()})
    orig=data["root"][ticks];m=d["root"][ticks]
    def arc(x):return float(np.linalg.norm(np.diff(x[:,[0,2]],axis=0),axis=1).sum())
    if abs(arc(orig)-arc(m))>1e-10 or not np.array_equal(orig[:,1],m[:,1]):
        raise RetargetError("constant route placement altered source root motion")
    return d,{"source_root_horizontal_arc_m":arc(orig),"placed_root_horizontal_arc_m":arc(m),
              "source_root_height_unchanged":True,"source_clock_unchanged":True,
              "planner_clock_or_sole_center_not_forced":True}


def diagnose_cross_source(clip,asset,fixture_path,detail_callback=None):
    if asset["manifest"]["sourceWeightsSha256"]!=SOURCE_WEIGHTS:
        raise RetargetError("unexpected verified GNM identity")
    cal,p,r,names,votes,selected,audit=_audit_source(clip)
    report={"source_sha256":clip.sha256,"target_source_weights_sha256":SOURCE_WEIGHTS,
            "source_id":"002","source_marker_audit":audit,"unknown_support_not_inferred":True,
            "upper_body_neutral":True,"physical_contact_or_full_gait_accepted":False,
            "clinical_target_toe_ROM_verified":False,"numeric_candidate_attempted":False}
    if selected is None:return report
    w,(marker,lo,hi)=selected
    side="left" if marker<2 else "right"
    if marker not in (1,3):
        report["held_reason"]="selected marker is not a toe run"
        return report
    # One fixed preselected source run; never seek another on failure.
    if (w["frames"],marker,lo,hi)!=([546,691],3,609,643):
        raise RetargetError("unexpected pinned source selection")
    report["selected_marker_state"]=explicit_marker_states(votes,lo,hi)
    report["source_dt_s"]=clip.frame_time_s
    report["selected_expected_ticks"]=hi-lo+1
    d,local,meta,pelvis_local=_map_source(clip,asset,cal,p,r,names,w)
    ticks=np.arange(lo,hi+1);route,plan=route_fixture(fixture_path)["straight"]
    d,placement=_fixed_world(d,route,plan,ticks)
    report["rigid_world_placement"]=placement
    report["target_toe_axis_diagnostic"]=meta
    masks=dict(zip(SIDES,foot_masks(apply_morphs(asset,{})),strict=True))
    tn=d["tn"];bind=d["bind"];base=apply_morphs(asset,{})
    targets={};spec={}
    for s in SIDES:
        ids=np.flatnonzero(masks[s])
        f,t=[tn[s+"_"+k] for k in ("foot","toe_base")]
        foot_w=(asset["skin_weight"][ids]*(asset["skin_index"][ids]==t)).sum(axis=1)
        R=d["world"][s+"_foot"][ticks]
        src=d["source_world"][ticks,names[s.capitalize()+"Foot"]]
        if s==side:
            vec=np.array([provisional_foot_vectors(base[ids],foot_w,bind[f],bind[t],local[s][i],R[n])
                          for n,i in enumerate(ticks)])
            chosen,bands=fixed_point_bands(vec[:,:,1],FLOOR_TOL_L*d["lengths"][s])
            station=src[0]+vec[0,chosen];station[1]=FLOOR
            goal=station-vec[:,chosen]
            report["fixed_material_geometry_seed"]={**bands,"chosen_point_toe_weight":float(foot_w[chosen]),
                         "source_station_reference_is_first_predicted_point":True}
            spec[s]=(ids,chosen,station,lo,hi)
        else:
            goal=src.copy()
            # No stance gate/label for opposite foot; just surface floor
            # and temporal checks. Unclassified is not flight.
            spec[s]=(ids,0,np.zeros(3),hi+1,hi+1)
        targets[s]=(goal,R)
    report["numeric_candidate_attempted"]=True
    pelvis_bad=[]
    for i in ticks:
        try:decode_semantic_angles("hips",pelvis_local[i-w["frames"][0]],asset["rig"]["rom"])
        except RetargetError:pelvis_bad.append(int(i))
    candidates,diag=_fit_lists(d,asset,targets,ticks)
    ok=np.array([bool(candidates["left"][n] and candidates["right"][n]) and i not in pelvis_bad
                 for n,i in enumerate(ticks)])
    blocks=valid_blocks(ok,lo);measured=[]
    for block in blocks:
        measured.append(_measure_block(d,asset,local,spec,block,masks,candidates,clip.frame_time_s,
                                       sample_origin=lo))
    report.update(pelvis_ROM_rejected_frames=pelvis_bad,existing_leg_feasibility=diag,
            full_selected_run_joints_valid=bool(ok.all()),valid_blocks_not_stitched=[list(b) for b in blocks],
            actual_weighted_blocks=measured)
    report["conditional_complete_selected_run_numeric_pass"]=bool(ok.all() and len(blocks)==1 and
        measured[0].get("weighted_evaluated") and all(
            ss["nonpenetration"] and ss["source_relative_ankle_jerk_guard_1_15"] and
            all(ss.get("conditional_support",{}).get("gates",{}).values())
            for ss in measured[0]["sides"].values()))
    if detail_callback is not None and ok.all():
        # In-process diagnostic only, after the same unmodified solve.
        # Do not return or serialize these private sample arrays.
        detail_callback(d,local,targets,spec,masks,candidates,ticks)
    return report
