"""Local actual-foot counterexample to simply rotating a gait around a road.

The source clock and 36 measured lower-body poses remain untouched. The
independent route/sole planner remains untouched. Two rigid placements
are compared with a time-varying tangent placement; none integrates IK.
A planned sole center is not a measured material point or load state.
"""
from __future__ import annotations
import math
from pathlib import Path
import json
import numpy as np

from .hold_support_roll_diagnostic import diagnose_support_roll
from .hold_constrained_retarget_diagnostic import FLOOR,FLOOR_TOL_L,ANCHOR_RESIDUAL_L,SLIP_L_S,_source_frames
from .hold_support_transfer_diagnostic import FIRST,LAST,SIDES
from .hold_gnm_transfer_diagnostic import _yaw_matrix
from .route_trajectory_prototype import RouteTrajectory
from .world_footfalls_prototype import WorldFootfallPlan
from .retarget_math_prototype import RetargetError


def horizontal_origin(root):
    q=np.asarray(root,dtype=np.float64).copy()
    if q.shape!=(3,) or not np.isfinite(q).all():
        raise ValueError("expected finite source xyz origin")
    q[1]=0.
    return q


def to_route(points,source_origin,source_yaw,route_start,route_yaw,source_distance):
    """One frame's horizontal rigid transform.

    With a constant tangent and route_start advancing exactly source_distance,
    this reduces to one constant SE(2) map for every source timestamp.
    """
    p=np.asarray(points,dtype=np.float64)
    o=horizontal_origin(source_origin)
    dest=np.asarray(route_start,dtype=np.float64)
    if (p.shape[-1:]!=(3,) or not np.isfinite(p).all() or dest.shape!=(3,)
            or abs(dest[1])>1e-12 or not np.isfinite(dest).all() or
            not np.isfinite([source_yaw,route_yaw,source_distance]).all()):
        raise ValueError("invalid horizontal route transform")
    rel=(p-o)@_yaw_matrix(source_yaw)
    rel[...,2]-=source_distance
    return rel@_yaw_matrix(route_yaw).T+dest


def time_for_station(route,s):
    if not math.isfinite(s) or not 0<s<route.distance_m:
        raise ValueError("station must be inside route")
    lo,hi=0.,route.duration_s
    for _ in range(64):
        mid=(lo+hi)/2.
        if route.at(mid)["distance_m"]<s:lo=mid
        else:hi=mid
    t=(lo+hi)/2.
    sample=route.at(t)
    if abs(sample["distance_m"]-s)>1e-8 or sample["state"]!="move":
        raise RetargetError("ambiguous initial planner station/time")
    return t


def route_fixture(path):
    path=Path(path)
    if path.stat().st_size>64_000:raise ValueError("route regression fixture too large")
    obj=json.loads(path.read_text(encoding="utf-8"))
    if obj.get("version")!=1:raise ValueError("unexpected route fixture version")
    cases={q["id"]:q for q in obj["cases"]}
    out={}
    for name in ("straight","rounded"):
        c=cases[name]
        route=RouteTrajectory(c["waypoints"],{**obj["route_settings"],**c.get("route_settings",{})})
        plan=WorldFootfallPlan(route,{**obj["foot_settings"],**c.get("foot_settings",{})})
        out[name]=(route,plan)
    return out


def _norm(a,b):
    return float(np.linalg.norm(np.asarray(a)-np.asarray(b)))


def _distance_xz(a,b):
    a=np.asarray(a);b=np.asarray(b)
    return float(np.linalg.norm(a[[0,2]]-b[[0,2]]))


def _range(v):
    return [float(np.min(v)),float(np.max(v))]


def _measure_transform(trace,root_local,root0,source_yaw,route,s0,dt,lengths,static=False):
    first=route.at_distance(s0)
    root_out=[];floor_error=0.;distance_error=0.;root_y_error=0.;phase_data={}
    whole_floor={s:[] for s in SIDES}; route_center_offsets=[];headings=[]
    constant_equiv=0.
    for n,(i,seconds,root,feet,ankles,state) in enumerate(trace):
        ds=float(root_local[n,2]);station=s0+ds
        sample=route.at_distance(station)
        selected=first if static else sample
        use_delta=0. if static else ds
        def map_(p):
            return to_route(p,root0,source_yaw,selected["position"],selected["heading_rad"],use_delta)
        mapped_root=map_(root);root_out.append(mapped_root)
        headings.append(selected["heading_rad"])
        root_y_error=max(root_y_error,abs(float(mapped_root[1]-root[1])))
        route_center_offsets.append(_distance_xz(mapped_root,sample["position"]))
        for s in SIDES:
            q=map_(feet[s]);a=map_(ankles[s])
            floor_error=max(floor_error,float(np.max(np.abs(q[:,1]-feet[s][:,1]))))
            distance_error=max(distance_error,float(np.max(np.abs(
                np.linalg.norm(q-a,axis=1)-np.linalg.norm(feet[s]-ankles[s],axis=1)))))
            whole_floor[s].append(float(q[:,1].min()-FLOOR))
            const=to_route(feet[s],root0,source_yaw,first["position"],first["heading_rad"],0.)
            constant_equiv=max(constant_equiv,float(np.max(np.linalg.norm(q-const,axis=1))))
        if state is None:continue
        phase,side,point,anchor=state
        placed_station=map_(anchor)
        if phase not in phase_data:
            phase_data[phase]={"source_anchor":anchor.copy(),"station":placed_station.copy(),
                               "side":side,"point":point,"actual":[],"station_trace":[],"frames":[]}
        d=phase_data[phase]
        if d["point"]!=point or not np.array_equal(d["source_anchor"],anchor):
            raise RetargetError("source material station changed")
        d["actual"].append(map_(feet[side][point]));d["station_trace"].append(placed_station)
        d["frames"].append(i)
    phase_report={}
    for key,d in phase_data.items():
        points=np.array(d["actual"]);mapped_station=np.asarray(d["station_trace"])
        L=lengths[d["side"]]
        distance=float(np.linalg.norm(points-d["station"],axis=1).max())
        slip=float(np.linalg.norm(np.diff(points[:,[0,2]],axis=0),axis=1).max()/dt)
        gap=float(np.max(np.abs(points[:,1]-FLOOR)))
        motion=float(np.linalg.norm(mapped_station-d["station"],axis=1).max())
        phase_report[key]={"frames":[d["frames"][0],d["frames"][-1]],
                "fixed_material_station_max_error_m":distance,"material_slip_max_m_s":slip,
                "material_floor_gap_max_m":gap,
                "transformed_source_station_drift_max_m":motion,
                "same_point_gates":{"fixed_anchor":distance/L<=ANCHOR_RESIDUAL_L,
                                    "fixed_slip":slip/L<=SLIP_L_S,
                                    "fixed_point_floor":gap/L<FLOOR_TOL_L}}
    separations={}
    for a,b in (("left_conditional","right_old_conditional"),
                ("right_old_conditional","right_new_conditional")):
        aa,bb=phase_data[a],phase_data[b]
        source=_distance_xz(aa["source_anchor"],bb["source_anchor"])
        placed=_distance_xz(aa["station"],bb["station"])
        separations[a+"__"+b]={"source_material_station_separation_m":source,
                               "placed_material_station_separation_m":placed,
                               "delta_m":placed-source,"not_an_anatomical_stride_measure":True}
    roots=np.array(root_out);root_source=np.array([x[2] for x in trace])
    def arc(x):return float(np.linalg.norm(np.diff(x[:,[0,2]],axis=0),axis=1).sum())
    source_arc=arc(root_source);placed_arc=arc(roots)
    # Same five contact checks: actual per-phase surface floor and both
    # feet nonpenetration as well as the three point-based checks.
    for key,d in phase_data.items():
        values=[whole_floor[d["side"]][i-FIRST] for i in d["frames"]]
        phase_report[key]["same_point_gates"]["stance_floor"]=max(map(abs,values))/lengths[d["side"]]<FLOOR_TOL_L
    return {"unchanged_support_numeric_gates_pass":bool(
                all(all(p["same_point_gates"].values()) for p in phase_report.values()) and
                all(min(whole_floor[ss])/lengths[ss]>=-FLOOR_TOL_L for ss in SIDES)),
            "actual_floor_range_m":{s:_range(whole_floor[s]) for s in SIDES},
            "both_feet_nonpenetration":all(min(whole_floor[s])/lengths[s]>=-FLOOR_TOL_L for s in SIDES),
            "max_height_error_m":floor_error,"max_instantaneous_foot_ankle_distance_error_m":distance_error,
            "root_y_error_m":root_y_error,"actual_source_horizontal_root_arc_m":source_arc,
            "placed_horizontal_root_arc_m":placed_arc,"root_horizontal_arc_delta_m":placed_arc-source_arc,
            "centerline_sample_offset_peak_m":max(route_center_offsets),
            "against_single_constant_map_max_vertex_error_m":constant_equiv,
            "heading_change_deg":math.degrees(headings[-1]-headings[0]),
            "max_imposed_tangent_yaw_rate_rad_s":float(np.max(np.abs(np.diff(headings)))/dt),
            "phases":phase_report,"material_station_separations":separations,
            "no_pose_retarget_or_time_resampling":True}


def _planner_comparison(trace,root_local,root0,source_yaw,route,plan,s0,dt):
    """Separate observed-clock sample from route distance-geometry lookup."""
    t0=time_for_station(route,s0);labels={};discrepancies=[];source_station_speeds=np.diff(root_local[:,2])/dt
    last={};invariance=0.;coincidences={};planner_speeds=[]
    for n,(_,sec,root,feet,ankles,state) in enumerate(trace):
        t=t0+sec
        if t>route.duration_s:raise RetargetError("same source clock runs past planned route")
        planned=plan.at(t); rs=s0+float(root_local[n,2])
        discrepancies.append(rs-planned["distance_m"])
        planner_speeds.append(route.at(t)["speed_mps"])
        label="unknown" if state is None else state[0]
        labels.setdefault(label,{})
        labels[label][planned["support"]]=labels[label].get(planned["support"],0)+1
        for s in SIDES:
            ref=planned["feet"][s]["anchor"]
            if ref is None:continue
            old=last.get(s)
            if old is not None and old["land_time_s"]==ref["land_time_s"]:
                invariance=max(invariance,_distance_xz(old["position"],ref["position"]))
            last[s]=ref
        if state is not None:
            ph,side,idx,anchor=state
            planned_anchor=planned["feet"][side]["anchor"]
            if planned_anchor is not None:
                geom=route.at_distance(rs)
                q=to_route(feet[side][idx],root0,source_yaw,geom["position"],geom["heading_rad"],float(root_local[n,2]))
                coincidences.setdefault(ph,[]).append(_distance_xz(q,planned_anchor["position"]))
    return {"planner_route_time_at_source_start_s":t0,"unchanged_source_elapsed_s":trace[-1][1],
            "source_station_minus_planner_clock_station_m":_range(discrepancies),
            "source_max_projected_forward_speed_m_s":float(np.max(source_station_speeds)),
            "planner_speed_same_elapsed_window_m_s":_range(planner_speeds),
            "planner_labels_by_conditional_source_phase":labels,
            "same_planner_anchor_identity_motion_m":invariance,
            "modeled_skin_point_vs_abstract_sole_center_xz_m_ranges":{k:_range(v) for k,v in coincidences.items()},
            "source_marker_unknown_not_resolved_by_planner":True,
            "sole_center_not_matched_anatomical_landmark":True,
            "phase_or_stride_not_synchronized":True}


def diagnose_route_attachment(clip,asset,fixture_path):
    trace=[]
    def collect(i,seconds,root,feet,ankles,state):
        trace.append((i,seconds,root,feet,ankles,state))
    core=diagnose_support_roll(clip,asset,support_trace_callback=collect)
    if not core["conditional_discrete_and_one_subtick_numeric_pass"] or [r[0] for r in trace]!=list(range(FIRST,LAST+1)):
        raise RetargetError("need exact full gated lower-body source trace")
    data=_source_frames(clip,asset,"right")
    roots=np.array([r[2] for r in trace])
    if np.max(np.abs(roots-data["root"][FIRST:LAST+1]))>1e-9:
        raise RetargetError("source root no longer original")
    root0=horizontal_origin(roots[0])
    srcyaw=data["yaw"];local=(roots-root0)@_yaw_matrix(srcyaw)
    if np.any(np.diff(local[:,2])<=0.) or abs(local[0,2])>1e-9:
        raise RetargetError("no monotonic original longitudinal projection")
    dt=clip.frame_time_s
    cases=route_fixture(fixture_path);report={}
    for name,(route,plan) in cases.items():
        if name=="straight":
            s0=plan.events[0].target.station_m
        else:
            arcs=[p for p in route.primitives if p["kind"]=="arc"]
            if len(arcs)!=1:raise RetargetError("need previously defined finite curve")
            s0=arcs[0]["s0"]
            if s0+local[-1,2]>=arcs[0]["s1"]:
                raise RetargetError("source window does not fit fixed arc")
        if s0+local[-1,2]>route.distance_m:
            raise RetargetError("original station span too long")
        measured=_measure_transform(trace,local,root0,srcyaw,route,s0,dt,data["lengths"],False)
        static=_measure_transform(trace,local,root0,srcyaw,route,s0,dt,data["lengths"],True)
        clocks=_planner_comparison(trace,local,root0,srcyaw,route,plan,s0,dt)
        report[name]={"route_start_station_m":s0,"source_station_end_m":s0+float(local[-1,2]),
                      "route_arc_radius_m":(arcs[0]["radius_m"] if name=="rounded" else None),
                      "independent_plan_step_count":plan.record()["total_steps"],
                      "independent_plan_yaw_cap_rad_s":route.settings["yaw_rate_rad_s"],
                      "moving_tangent_transform":measured,"fixed_initial_rigid_map":static,
                      "independent_planner_clock_comparison":clocks}
    return {"source_sha256":clip.sha256,"window":[FIRST,LAST],
            "source_dt_s":dt,"source_original_root_longitudinal_projection_m":float(local[-1,2]),
            "source_original_lateral_sway_m":_range(local[:,0]),
            "source_root_time_pose_unchanged":True,"actual_original_core_numeric_pass":True,
            "all_actual_transformed_foot_frames_evaluated":len(trace),
            "no_inferred_contact_unknown_frames":sum(r[5] is None for r in trace),
            "upper_body_neutral":True,"actual_route_actor_or_running_accepted":False,
            "cases":report}
