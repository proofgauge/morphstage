"""One finite-curvature actual GNM IK experiment with world-fixed stations.

R=1.5 m illustrative geometry (ours). Preserve measured time, longitudinal
root projection, lateral sway, height, direct ankle/leaf orientations in
route frame, original material identities, and existing ROM/contact limits.
No unknown contact inference or gait/run/production activation.
"""
from __future__ import annotations
import math
import numpy as np

from .hold_world_route_diagnostic import to_route,horizontal_origin
from .hold_support_roll_diagnostic import (
    diagnose_support_roll,_vectors_for,one_minimum_transfer,_small_so3,
    constrained_gap_minimum_jerk)
from .hold_support_transfer_diagnostic import (
    FIRST,LAST,LEFT_LAST,RIGHT_FIRST,SIDES,_source_and_maps,_targets,_fit_lists,_measure_block,_runs,
    provisional_foot_vectors)
from .hold_constrained_retarget_diagnostic import (
    FLOOR,FLOOR_TOL_L,ANCHOR_RESIDUAL_L,SLIP_L_S,SOURCE_WEIGHTS,
    _source_frames,_partial_pose_frame)
from .hold_gnm_transfer_diagnostic import _yaw_matrix
from .constrained_retarget_prototype import (
    fit_leg_candidates,choose_continuous,rotation_distance)
from .route_trajectory_prototype import RouteTrajectory
from .retarget_math_prototype import RetargetError,decode_semantic_angles
from .gnm_io import apply_morphs
from .plant import foot_masks
from .lbs import linear_blend_skin

RADIUS=1.5
CLEAR_RIGHT=(2941,2948)


def _norm(a,b):
    return float(np.linalg.norm(np.asarray(a)-np.asarray(b)))


def _range(v):
    return [float(np.min(v)),float(np.max(v))]


def illustrative_curve(turn=1):
    if type(turn) is not int or turn not in (-1,1):
        raise ValueError("expected one declared road-turn direction")
    # Ours, not a surveyed road or a planner cadence adjustment. The 5 m
    # straight approach/exit and .5 m centerline allowance permit the
    # explicitly requested 1.5 m fillet under existing RouteTrajectory.
    route=RouteTrajectory([{"x":0,"z":0,"speed_mps":1.4},
        {"x":0,"z":5,"speed_mps":1.4,"round_radius_m":RADIUS},
        {"x":turn*5,"z":5,"speed_mps":1.4}],{"corridor_m":.5,
          "yaw_rate_rad_s":1.5,"lateral_accel_mps2":1.5})
    arcs=[q for q in route.primitives if q["kind"]=="arc"]
    if len(arcs)!=1 or abs(arcs[0]["radius_m"]-RADIUS)>1e-12:
        raise RetargetError("expected one declared finite curve")
    return route,arcs[0]


def fixed_station_goal(station,foot_vectors,point):
    """A fixed material-point ankle target, not a global foot translation."""
    s=np.asarray(station,dtype=np.float64); q=np.asarray(foot_vectors,dtype=np.float64)
    if (s.shape!=(3,) or q.ndim!=2 or q.shape[1]!=3 or not 0<=point<len(q)
            or not np.isfinite(s).all() or not np.isfinite(q).all()):
        raise ValueError("invalid point station")
    return s-q[point]


def _map_context(data,ticks,route,arc,dt):
    original=data["root"][ticks]
    origin=horizontal_origin(original[0]);yaw=data["yaw"]
    local=(original-origin)@_yaw_matrix(yaw);span=local[:,2]
    if abs(span[0])>1e-9 or np.any(np.diff(span)<=0.) or arc["s0"]+span[-1]>=arc["s1"]:
        raise RetargetError("source station projection not valid for declared arc")
    station=arc["s0"]+span
    samples=[route.at_distance(float(s)) for s in station]
    angles=np.array([s["heading_rad"] for s in samples])
    delta=[_yaw_matrix(h-yaw) for h in angles]
    rate=float(np.max(np.abs(np.diff(angles)))/dt)
    speed=float(np.max(np.diff(span))/dt)
    if (rate>route.settings["yaw_rate_rad_s"]+1e-12 or speed>arc["cap"]+1e-12):
        raise RetargetError("preserved source speed exceeds declared route geometry limit")
    def map_(points,n):
        m=samples[n]
        return to_route(points,origin,yaw,m["position"],m["heading_rad"],float(span[n]))
    curve=dict(data,root=data["root"].copy(),pelvis=data["pelvis"].copy(),
               source_world=data["source_world"].copy(),world={k:v.copy() for k,v in data["world"].items()})
    for n,i in enumerate(ticks):
        curve["root"][i]=map_(data["root"][i],n)
        curve["pelvis"][i]=delta[n]@data["pelvis"][i]
        curve["source_world"][i]=map_(data["source_world"][i],n)
        for k in curve["world"]:
            curve["world"][k][i]=delta[n]@data["world"][k][i]
    source_arc=float(np.linalg.norm(np.diff(original[:,[0,2]],axis=0),axis=1).sum())
    mapped_arc=float(np.linalg.norm(np.diff(curve["root"][ticks][:,[0,2]],axis=0),axis=1).sum())
    return curve,map_,origin,yaw,local,angles,np.asarray(delta),{
        "radius_m_ours":arc["radius_m"],"longitudinal_span_m":float(span[-1]-span[0]),
        "source_max_forward_projected_speed_m_s":speed,"curve_speed_cap_m_s":arc["cap"],
        "required_max_yaw_rate_rad_s":rate,"existing_yaw_cap_rad_s":route.settings["yaw_rate_rad_s"],
        "yaw_change_deg":float(np.rad2deg(angles[-1]-angles[0])),
        "source_horizontal_root_arc_m":source_arc,"placed_horizontal_root_arc_m":mapped_arc,
        "root_arc_delta_due_to_coordinate_bending_m":mapped_arc-source_arc,
        "original_lateral_sway_m":_range(local[:,0]),
        "speed_or_yaw_clipped":False,"source_height_error_m":float(
            np.max(np.abs(curve["root"][ticks,1]-original[:,1])))}


def _prepare_targets(data,curve,asset,local,masks,ticks,trace,map_,delta,route,arc,origin,yaw,dt):
    # Recompute the prior source-geometry point exchange without changing
    # its IDs or cross fraction, and place its two stations in world.
    _,spec,_=_targets(data,asset,local,masks,ticks)
    v,args=_vectors_for(data,asset,local,spec,ticks)
    ar,L,R=args["right"]
    def interpolate(a,b,u):
        return provisional_foot_vectors(*ar,_small_so3(L[a],L[b],u),_small_so3(R[a],R[b],u))
    ids,old,source_station,_,_=spec["right"]
    j,new,alpha,q,cross=one_minimum_transfer(v["right"],old,RIGHT_FIRST-FIRST,
                     FLOOR_TOL_L*data["lengths"]["right"],interpolate)
    if (ticks[j-1],ticks[j])!=(2946,2947):
        raise RetargetError("original exchange changed")
    left=spec["left"]
    left_world=map_(left[2],0)
    right_old_world=map_(source_station,RIGHT_FIRST-FIRST)
    # Source interpolation is explicitly not a new measured sample.
    source_root_cross=(1.-alpha)*data["root"][ticks[j-1]]+alpha*data["root"][ticks[j]]
    ds_cross=float(((source_root_cross-origin)@_yaw_matrix(yaw))[2])
    rs=route.at_distance(arc["s0"]+ds_cross)
    cross_delta=_yaw_matrix(rs["heading_rad"]-yaw)
    qworld=q@cross_delta.T
    right_new_world=right_old_world+qworld[new]-qworld[old]
    right_new_world[1]=FLOOR
    closure=_norm(right_old_world-qworld[old],right_new_world-qworld[new])
    if closure>1e-9:raise RetargetError("curved world exchange is discontinuous")
    oo=dict(spec,left=(left[0],left[1],left_world,FIRST,LEFT_LAST),
                   right=(ids,old,right_old_world,RIGHT_FIRST,int(ticks[j-1])))
    nn=dict(oo,right=(ids,new,right_new_world,int(ticks[j]),LAST))
    # Confirm the source trace retained exactly the source identities.
    for n,record in enumerate(trace):
        state=record[5]
        if state is None:
            if not LEFT_LAST<record[0]<RIGHT_FIRST:raise RetargetError("unknown range changed")
        else:
            ph,side,idx,st=state
            wanted=(left[1] if side=="left" else (old if record[0]<ticks[j] else new))
            if idx!=wanted:raise RetargetError("material identity differs from original")
    vectors={s:np.einsum("nij,nvj->nvi",delta,v[s]) for s in SIDES}
    targets={}
    for s in SIDES:
        # Preserve the previously checked source's swing/unknown goals in
        # curve coordinates before applying one deterministic gap solve.
        pos=np.array([map_(rec[4][s],n) for n,rec in enumerate(trace)])
        targets[s]=(pos,curve["world"][s+"_foot"][ticks])
    for ss,specs in (("left",[oo["left"]]),("right",[oo["right"],nn["right"]])):
        for _,idx,station,lo,hi in specs:
            for i in range(lo,hi+1):
                n=i-FIRST
                targets[ss][0][n]=fixed_station_goal(station,vectors[ss][n],idx)
    gap={}
    a=LEFT_LAST+1-FIRST;b=RIGHT_FIRST-1-FIRST
    for s in SIDES:
        lo=FLOOR-vectors[s][a:b+1,:,1].min(axis=1)
        pos,diag=constrained_gap_minimum_jerk(targets[s][0],a,b,lo)
        targets[s]=(pos,targets[s][1]);gap[s]=diag
    def xz(a,b):return float(np.linalg.norm((np.asarray(a)-np.asarray(b))[[0,2]]))
    crossmeta={"frames":[int(ticks[j-1]),int(ticks[j])],"prior_cross_fraction":alpha,
               "world_geometric_ankle_closure_m":closure,
               "right_stations_separation_m":xz(right_old_world,right_new_world),
               "original_right_stations_separation_m":float(np.linalg.norm((q[new]-q[old])[[0,2]])),
               "left_right_first_station_separation_m":xz(left_world,right_old_world),
               "original_left_right_first_station_separation_m":xz(left[2],source_station),
               "not_a_stride_or_pressure_measure":True}
    for s in SIDES:
        crossmeta[s+"_maximum_ankle_goal_change_from_original_tangent_placement_m"]=float(
            np.linalg.norm(targets[s][0]-np.array([map_(rec[4][s],n) for n,rec in enumerate(trace)]),axis=1).max())
    return targets,oo,nn,gap,(j,alpha,source_root_cross,rs,cross_delta,qworld),crossmeta


def _curve_subtick(data,curve,asset,local,targets,oo,nn,ticks,cross,seq,masks,origin,yaw):
    j,a,src_root,rs,D,q=cross
    i0,i1=int(ticks[j-1]),int(ticks[j])
    ds=float(((src_root-origin)@_yaw_matrix(yaw))[2])
    root=to_route(src_root,origin,yaw,rs["position"],rs["heading_rad"],ds)
    pelvis=D@_small_so3(data["pelvis"][i0],data["pelvis"][i1],a)
    try:decode_semantic_angles("hips",_yaw_matrix(rs["heading_rad"]).T@pelvis,asset["rig"]["rom"])
    except RetargetError:return {"actual_weighted":False,"pelvis_ROM_valid":False}
    tn=data["tn"];bind=data["bind"];rom=asset["rig"]["rom"];ss={};leaf={}
    for s in SIDES:
        h,k,f=[bind[tn[s+"_"+name]] for name in ("leg","knee","foot")]
        hip=root+pelvis@(h-bind[tn["hips"]])
        R=D@_small_so3(data["world"][s+"_foot"][i0],data["world"][s+"_foot"][i1],a)
        leaf[s]=_small_so3(local[s][i0],local[s][i1],a)
        pos=targets[s][0]
        ankle=(1-a)*pos[j-1]+a*pos[j]
        if s=="right":ankle=oo[s][2]-q[oo[s][1]]
        prefs=[_small_so3(data["prefs"][s+"_"+key][i0],data["prefs"][s+"_"+key][i1],a)
                 for key in ("leg","knee","foot")]
        sol,count=fit_leg_candidates(s,k-h,f-k,data["tf"][s+"_knee"][:,0],pelvis,hip,ankle,R,prefs,rom)
        if not sol:return {"actual_weighted":False,"side_rejected":s,"reach_exists":bool(count)}
        def dist(c,p):
            return sum(rotation_distance(x,y) for x,y in zip(
                (c.hip_rotation,c.knee_rotation,c.foot_rotation),
                (p.hip_rotation,p.knee_rotation,p.foot_rotation),strict=True))
        ss[s]=[min(sol,key=lambda c:dist(c,seq[s][j-1])+dist(c,seq[s][j]))]
    d=dict(curve,root=root[None],pelvis=pelvis[None])
    wp,wr,cor=_partial_pose_frame(d,asset,ss,0,0)
    for s in SIDES:
        f,t=[tn[s+"_"+key] for key in ("foot","toe_base")]
        wr[t]=wr[f]@leaf[s]
    both=np.flatnonzero(masks["left"]|masks["right"])
    sub={"positions":asset["positions"][both],
         "morphs":{k:v[both] for k,v in asset["morphs"].items()},
         "correctives":{k:v[both] for k,v in asset["correctives"].items()}}
    sk=linear_blend_skin(apply_morphs(sub,{},cor),asset["joint_bind"],asset["skin_index"][both],
                         asset["skin_weight"][both],wp.astype(np.float32),wr.astype(np.float32))
    if not np.isfinite(sk).all():raise RetargetError("nonfinite curve exchange")
    right=sk[masks["right"][both]];left=sk[masks["left"][both]]
    stations=(oo["right"],nn["right"])
    error=[_norm(right[x[1]],x[2]) for x in stations]
    floor=[float(abs(right[x[1],1]-FLOOR)) for x in stations]
    rr=float(right[:,1].min()-FLOOR);ll=float(left[:,1].min()-FLOOR)
    L=data["lengths"]["right"]
    return {"actual_weighted":True,"interpolated_not_measured":True,
            "rated_leg_ROM_and_reach":True,"old_new_anchor_errors_m":error,
            "old_new_floor_gaps_m":floor,"right_left_floor_min_m":[rr,ll],
            "both_points_anchor_floor":max(error)/L<=ANCHOR_RESIDUAL_L and max(floor)/L<FLOOR_TOL_L,
            "stance_floor":abs(rr)/L<FLOOR_TOL_L,
            "both_nonpenetration":rr/L>=-FLOOR_TOL_L and ll/data["lengths"]["left"]>=-FLOOR_TOL_L}


def _original_jerk_guards(block,data,dt):
    if not block["weighted_evaluated"]:return False
    lo,hi=block["frames"]
    for s,side in block["sides"].items():
        src=data["source_world"][lo:hi+1,data["names"][s.capitalize()+"Foot"]]
        j=float(np.linalg.norm(np.diff(src,n=3,axis=0),axis=1).max()/dt**3)
        tj=side["target_ankle_third_difference_m_s3"]
        side["original_unbent_source_ankle_jerk_m_s3"]=j
        side["ratio_to_original_unbent_source_jerk"]=tj/j if j>0 else None
        side["original_unbent_jerk_guard_1_15"]=j>0 and tj/j<=1.15
    return True


def _block_pass(block):
    return block.get("weighted_evaluated",False) and all(
        s["nonpenetration"] and s["source_relative_ankle_jerk_guard_1_15"] and
        s["original_unbent_jerk_guard_1_15"] and all(s.get("conditional_support",{}).get("gates",{}).values())
        for s in block["sides"].values())


def diagnose_curve_ik(clip,asset,turn=1,geometry_factory=None):
    trace=[]
    core=diagnose_support_roll(clip,asset,support_trace_callback=lambda *x:trace.append(x))
    if not core["conditional_discrete_and_one_subtick_numeric_pass"] or [r[0] for r in trace]!=list(range(FIRST,LAST+1)):
        raise RetargetError("need prior exact original numeric pass")
    sn,tn,local,meta,votes=_source_and_maps(clip,asset)
    if not np.all(votes[CLEAR_RIGHT[0]:CLEAR_RIGHT[1]+1,3]==12):
        raise RetargetError("right robust-marker interval changed")
    data=_source_frames(clip,asset,"right")
    ticks=np.arange(FIRST,LAST+1);dt=clip.frame_time_s
    masks=dict(zip(SIDES,foot_masks(apply_morphs(asset,{})),strict=True))
    route,arc=illustrative_curve(turn) if geometry_factory is None else geometry_factory()
    curve,map_,origin,yaw,root_local,heading,delta,speed=_map_context(data,ticks,route,arc,dt)
    targets,oo,nn,gap,cross,crossmeta=_prepare_targets(data,curve,asset,local,masks,ticks,
                                                        trace,map_,delta,route,arc,origin,yaw,dt)
    if abs(cross[1]-core["geometry_roll"]["subtick_fraction_since_previous_sample"])>1e-12:
        raise RetargetError("prior exchange time mismatch")
    # Check source pelvis local to each route tangent, no artificial global
    # turn counted as anatomical twist.
    pelvis_bad=[]
    for n,i in enumerate(ticks):
        try:decode_semantic_angles("hips",_yaw_matrix(heading[n]).T@curve["pelvis"][i],asset["rig"]["rom"])
        except RetargetError:pelvis_bad.append(int(i))
    lists,diag=_fit_lists(curve,asset,targets,ticks)
    good=np.array([bool(lists["left"][n] and lists["right"][n]) and i not in pelvis_bad
                  for n,i in enumerate(ticks)])
    blocks=_runs(good,FIRST)
    report={"source_sha256":clip.sha256,"target_source_weights_sha256":SOURCE_WEIGHTS,"window":[FIRST,LAST],
            "original_numeric_pass_repeated":True,"route_ours":{**speed,"road_turn_direction_ours":turn},"world_fixed_exchange_geometry":crossmeta,
            "gap_nonpenetration_without_contact":gap,"unknown_support_ticks":list(range(2920,2929)),
            "left_phase_only_ambiguous_hypothesis":True,"right_unanimous_marker_not_force":list(CLEAR_RIGHT),
            "same_original_source_clock_ROM_and_length":True,"upper_body_neutral":True,
            "existing_joint_feasibility":diag,"pelvis_ROM_rejected_frames":pelvis_bad,
            "full_window_joint_valid":bool(good.all()),"valid_blocks_never_stitched":[list(b) for b in blocks],
            "actual_blocks":[],"right_clear_marker_subset_numeric_pass":False,
            "left_to_right_unknown_bridge_local_numeric_pass":False,
            "physical_support_transfer_cycle_or_running_accepted":False}
    for block in blocks:
        lo,hi=block
        if hi-lo+1<4:continue
        sl=slice(lo-FIRST,hi-FIRST+1)
        block_seq={s:choose_continuous(lists[s][sl],dt) for s in SIDES}
        frozen={s:list(lists[s]) for s in SIDES}
        for s in SIDES:
            frozen[s][sl]=[[c] for c in block_seq[s]]
        before=_measure_block(curve,asset,local,oo,block,masks,frozen,dt)
        after=_measure_block(curve,asset,local,nn,block,masks,frozen,dt)
        for result in (before,after):_original_jerk_guards(result,data,dt)
        entry={"old_phase":before,"new_phase":after,"unchanged_numeric_gates":_block_pass(before) and _block_pass(after)}
        if lo<=CLEAR_RIGHT[0] and hi>=CLEAR_RIGHT[1]:
            subset=CLEAR_RIGHT
            sub1=_measure_block(curve,asset,local,oo,subset,masks,frozen,dt)
            sub2=_measure_block(curve,asset,local,nn,subset,masks,frozen,dt)
            for result in (sub1,sub2):_original_jerk_guards(result,data,dt)
            entry["right_clear_marker_subset"]={"old_phase":sub1,"new_phase":sub2}
            report["right_clear_marker_subset_numeric_pass"]=_block_pass(sub1) and _block_pass(sub2)
        # Separate local guard across both boundaries of the unknown
        # 2920–2928 interval; no large remote source jerk hides this seam,
        # and no support label is assigned within it.
        bridge=(LEFT_LAST-2,RIGHT_FIRST+3)
        if lo<=bridge[0] and hi>=bridge[1]:
            seam=_measure_block(curve,asset,local,oo,bridge,masks,frozen,dt)
            _original_jerk_guards(seam,data,dt)
            entry["left_to_right_unknown_bridge_local"]=seam
            report["left_to_right_unknown_bridge_local_numeric_pass"]=_block_pass(seam)
        report["actual_blocks"].append(entry)
    if good.all():
        seq={s:choose_continuous(lists[s],dt) for s in SIDES}
        sub=_curve_subtick(data,curve,asset,local,targets,oo,nn,ticks,cross,seq,masks,origin,yaw)
        report["right_exchange_actual_interpolated_subtick"]=sub
        exchange=bool(sub.get("actual_weighted") and sub.get("rated_leg_ROM_and_reach") and
                      sub.get("both_points_anchor_floor") and sub.get("stance_floor") and sub.get("both_nonpenetration"))
        report["right_exchange_conditional_numeric_pass"]=exchange
        report["whole_conditional_36_numeric_pass"]=bool(exchange and report["left_to_right_unknown_bridge_local_numeric_pass"] and report["right_clear_marker_subset_numeric_pass"] and
            all(x["unchanged_numeric_gates"] for x in report["actual_blocks"]))
    return report
