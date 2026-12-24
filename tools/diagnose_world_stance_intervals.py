"""Necessary fixed world ankle reach intervals under measured legacy height.

One straight route, same actual rolled-source offsets and event clocks,
no root-height change or moved old stance. No dynamic/production adoption.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.gnm_io import load_gnm_asset,apply_morphs
from lib.scene import load_scene
from lib.world_ik_bridge_preview import prepare_legs,LEG_END_MARGIN_M
from lib.world_pelvis_roll_preview import support_roll_deg,rolled_attachment
from diagnose_world_ik_bridge import profile_morphs,make_plan
from diagnose_world_roll_reach import legacy_height_band,roll_geometry,LeadingStraightPlan,scheduled_roll


def intersect_station(samples,route_length):
    """Each sample is (center, nonnegative allowed station radius squared).

    Negative squared radius is an individual infeasible instant even with
    free station choice; disjoint intersections are a different failure.
    """
    lo,hi=0.,float(route_length)
    impossible=0
    for center,r2 in samples:
        if not math.isfinite(center) or not math.isfinite(r2):
            raise ValueError("Non-finite station reach input")
        if r2<0:
            impossible+=1
            continue
        radius=math.sqrt(r2)
        lo=max(lo,center-radius);hi=min(hi,center+radius)
    return {"lo_m":lo,"hi_m":hi,"negative_radius_samples":impossible,
            "interval_gap_m":max(0.,lo-hi),"feasible":impossible==0 and lo<=hi}


def stance_intervals(plan,side):
    events=[e for e in plan.record()["events"] if e["side"]==side]
    anchor=plan.record()["initial"][side]
    start=0.
    intervals=[]
    for event in events:
        intervals.append((start,event["lift_time_s"],anchor,False))
        anchor=event["target"];start=event["land_time_s"]
    intervals.append((start,plan.route.duration_s,anchor,True))
    return intervals


def sample_times(start,end,terminal):
    # Include exact touchdown and the one-sided limit immediately before
    # lift. Do not treat the swing after lift as a stance sample.
    last=end if terminal else np.nextafter(end,start)
    if last<start:raise ValueError("Invalid stance interval")
    count=max(1,math.ceil((last-start)*120))
    return [float(t) for t in np.linspace(start,last,count+1)]


def diagnostic(asset,rest,bind,band,route,*,pelvis_roll=False):
    legs=prepare_legs(asset,rest,bind)
    offsets={side:roll_geometry(asset,g,bind) for side,g in legs.items()}
    plan=LeadingStraightPlan(route,legs,offsets)
    per_side={}
    hips=bind[asset["manifest"]["jointNames"].index("hips")]
    attachment_metrics={}
    for side,g in legs.items():
        reports=[]
        cached={}
        y_delta=[];angles=[]
        for start,end,anchor,terminal in stance_intervals(plan,side):
            samples=[];negative_vertical=0;min_radius2=math.inf
            # Preserve actual allocated road lateral station from former
            # leading plan. The only unknown is one fixed Z station.
            x=float(anchor["position"][0])
            for t in sample_times(start,end,terminal):
                root=np.asarray(route.at(t)["position"],np.float64)
                pitch,toe=scheduled_roll(plan,side,t)
                key=(pitch,toe)
                if key not in cached:cached[key]=offsets[side](pitch,toe)[0]
                off=cached[key]
                max_d=sum(g["lengths"])-LEG_END_MARGIN_M
                # Hip above ankle branch: using the lowest allowed pelvis
                # provides largest possible horizontal reach. If that
                # vertical geometry cannot clear, another station cannot fix it.
                angle=support_roll_deg(plan,t) if pelvis_roll else 0.
                hip=rolled_attachment(hips,g["hip"],angle) if pelvis_roll else g["hip"]
                y_delta.append(float(hip[1]-g["hip"][1]));angles.append(angle)
                vertical=float(root[1]+hip[1]+band[0]-off[1])
                if vertical<0:raise ValueError("Hip-above-ground branch invalid")
                if vertical>max_d:negative_vertical+=1
                dx=float(root[0]+hip[0]-x-off[0])
                r2=max_d**2-vertical**2-dx**2
                center=float(root[2]+hip[2]-off[2])
                samples.append((center,r2))
                min_radius2=min(min_radius2,r2)
            result=intersect_station(samples,route.distance_m)
            original=float(anchor["station_m"])
            result.update({"start_s":start,"end_s":end,"terminal":terminal,"samples":len(samples),
                           "negative_vertical_samples":negative_vertical,
                           "min_radius_squared_m2":min_radius2,
                           "original_leading_station_m":original,
                           "original_in_intersection":bool(result["feasible"] and result["lo_m"]<=original<=result["hi_m"]),
                           "suggested_fixed_station_m":float(np.clip(original,result["lo_m"],result["hi_m"])) if result["feasible"] else None})
            reports.append(result)
        per_side[side]=reports
        attachment_metrics[side]={"min_roll_deg":min(angles),"max_roll_deg":max(angles),
                                  "min_attachment_y_delta_m":min(y_delta),"max_attachment_y_delta_m":max(y_delta)}
    total=sum(len(v) for v in per_side.values())
    feasible=sum(r["feasible"] for v in per_side.values() for r in v)
    individually_impossible=sum(r["negative_radius_samples"]>0 for v in per_side.values() for r in v)
    disjoint_only=sum(r["negative_radius_samples"]==0 and not r["feasible"] for v in per_side.values() for r in v)
    # Even all individual intervals would still need coupled two-leg lower
    # reach/knee range, swing/DS span, actual dynamic contact and full gait.
    return {"actual_step_count":plan.record()["total_steps"],"nominal_step_m":plan.preferred,
            "unchanged_legacy_root_offset_band_m":list(band),"total_stance_intervals":total,
            "feasible_stance_intervals":feasible,"individual_instant_impossible_intervals":individually_impossible,
            "disjoint_station_only_intervals":disjoint_only,
            "original_leading_station_valid_count":sum(r["original_in_intersection"] for v in per_side.values() for r in v),
            "all_fixed_stance_intervals_exist":total==feasible,
            "pelvis_roll_enabled":pelvis_roll,"actual_attachment_metrics":attachment_metrics,
            "stance_intervals":per_side,
            "limits":"sampled necessary max reach for one fixed station at constant lateral; no lower knee range/swing/dynamic contact/full gait acceptance"}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--local-only",action="store_true")
    p.add_argument("--bind",choices=["neutral","fitted"],default="neutral")
    p.add_argument("--pelvis-roll",action="store_true",help="Only test actual leg attachment rotation under unchanged root band")
    args=p.parse_args()
    if not args.local_only:p.error("Explicit local-only access required")
    asset=load_gnm_asset()
    if asset["manifest"].get("sourceWeightsSha256")!="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353":
        raise ValueError("Original verified GNM Body v4 required")
    scene=load_scene(ROOT/"presets/studio_turntable.json")
    morphs=profile_morphs(asset,"default",scene["character"]["morphs"])
    rest=apply_morphs(asset,morphs);bind=asset["joint_bind"]
    if args.bind=="fitted":
        from lib.gnm_io import apply_joint_morphs
        if not asset.get("joint_morphs"):raise ValueError("Exact independent joint-aware pack required")
        bind=apply_joint_morphs(asset,morphs)
    fixture=json.loads((ROOT/"tests/fixtures/world_footfalls_v1.json").read_text())
    route=make_plan(fixture,"straight").route
    band=legacy_height_band(asset,morphs,bind,scene)
    result=diagnostic(asset,rest,bind,band,route,pelvis_roll=args.pelvis_roll)
    print("WORLD_STANCE_INTERVALS "+json.dumps({"bind":args.bind,**result},allow_nan=False,separators=(",",":")),flush=True)
    if not result["all_fixed_stance_intervals_exist"]:raise SystemExit(1)


if __name__=="__main__":main()
