"""Explicit local-only real GNM scalar world-contact diagnostic, no images/assets."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
import time

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.gnm_io import apply_morphs, load_gnm_asset, BIPOLAR
from lib.scene import load_scene
from lib.route_trajectory_prototype import RouteTrajectory
from lib.world_footfalls_prototype import WorldFootfallPlan
from lib.world_ik_bridge_preview import prepare_legs, solve_world_feet

FLOOR_TOL=2e-5  # existing authentic walk IK floor threshold
TARGET_TOL=.02  # existing target residual scale, here stronger patch XZ
SLIP_TOL=.30  # existing actual regional contact speed limit, now fixed patch
MID_SWING_MIN=.004


def profile_morphs(asset,profile,base):
    if profile=="neutral":
        return {name:.5 if name in BIPOLAR else 0 for name in asset["morphs"]}
    elif profile=="default":
        return base.copy()
    elif profile=="short_heavy":
        return {**base,"height":.08,"weight":.95,"belly":.95,"hip":.9,"waist_hip_ratio":.9,
                "chest_volume":.75,"shoulder":.7,"muscle":.35,"limb_length":.2}
    elif profile=="tall_feminine":
        return {**base,"height":.95,"weight":.18,"gender":.95,"shoulder":.12,"hip":.95,
                "bust_size":.95,"chest_volume":.95,"limb_length":.95,"muscle":.2}
    elif profile=="broad_muscular":
        return {**base,"height":.9,"weight":.85,"muscle":.95,"gender":.05,"shoulder":.95,
                "chest_volume":.9,"pectoral_definition":.95,"ribcage_width":.95,
                "limb_length":.1,"waist_hip_ratio":.15}
    raise ValueError("Unknown profile")


def make_plan(fixture,name):
    case=next(c for c in fixture["cases"] if c["id"]==name)
    route=RouteTrajectory(case["waypoints"],{**fixture["route_settings"],**case.get("route_settings",{})})
    return WorldFootfallPlan(route,{**fixture["foot_settings"],**case.get("foot_settings",{})})


def diagnostic(asset,rest,bind,plan):
    """Read-only actual weighted foot source data. Returns only scalar summaries."""
    g=prepare_legs(asset,rest,bind)
    # Match regular 60 FPS contact-speed checks. Event midpoints and exact
    # boundaries are additional reach/clearance probes, not velocity pairs.
    regular=[i/60 for i in range(math.floor(plan.route.duration_s*60)+1)]
    times=sorted(set(regular+[plan.route.duration_s]+[t for e in plan.events for t in (e.lift_time_s,(e.lift_time_s+e.land_time_s)/2,e.land_time_s)]))
    regset=set(regular)
    errors=[];frames=[];last_regular=None
    metrics={side:{"stance_count":0,"swing_count":0,"mid_swing_count":0,"floor_min_m":math.inf,
                   "stance_floor_abs_max_m":0.,"stance_patch_xz_max_m":0.,"stance_patch_speed_max_mps":0.,
                   "mid_swing_floor_min_m":math.inf,"same_anchor_pairs":0,"knee_flex_max_deg":0.}
             for side in ("left","right")}
    max_iter=0;max_error=0.
    started=time.perf_counter()
    for t in times:
        try:
            frame=solve_world_feet(plan,t,g,bind)
        except ValueError as error:
            if len(errors)<12: errors.append({"time_s":t,"error":str(error)})
            # Track every failure; never hide by retaining previous frame.
            frames.append(None)
            if t in regset: last_regular=None
            continue
        frames.append(float(frame["root"][1]))
        max_iter=max(max_iter,frame["iterations"]);max_error=max(max_error,frame["residual_m"])
        for side in ("left","right"):
            m=frame["metrics"][side];out=metrics[side]
            out["floor_min_m"]=min(out["floor_min_m"],m["min_floor_gap_m"])
            out["knee_flex_max_deg"]=max(out["knee_flex_max_deg"],m["knee_flex_deg"])
            if m["state"]=="stance":
                out["stance_count"]+=1
                out["stance_floor_abs_max_m"]=max(out["stance_floor_abs_max_m"],abs(m["min_floor_gap_m"]))
                out["stance_patch_xz_max_m"]=max(out["stance_patch_xz_max_m"],m["fixed_patch_xz_max_m"])
            else:
                out["swing_count"]+=1
                u=frame["state"]["feet"][side]["progress"]
                if .35<=u<=.65:
                    out["mid_swing_count"]+=1
                    out["mid_swing_floor_min_m"]=min(out["mid_swing_floor_min_m"],m["min_floor_gap_m"])
        if t in regset:
            if last_regular is not None:
                old_t,old=last_regular
                dt=t-old_t
                if .5/60<=dt<=1.5/60:
                    for side in ("left","right"):
                        a,b=old["state"]["feet"][side],frame["state"]["feet"][side]
                        if a["state"]==b["state"]=="stance" and a["anchor"]==b["anchor"]:
                            diff=frame["source_patch_positions"][side]-old["source_patch_positions"][side]
                            speed=float(np.linalg.norm(diff[:,[0,2]],axis=1).max()/dt)
                            metrics[side]["stance_patch_speed_max_mps"]=max(metrics[side]["stance_patch_speed_max_mps"],speed)
                            metrics[side]["same_anchor_pairs"]+=1
            last_regular=t,frame
    succeeded=[x for x in frames if x is not None]
    failed=len(frames)-len(succeeded)
    gates={"all_frames_reachable_and_converged":failed==0}
    for side,m in metrics.items():
        gates[side+"_sample_support"]=m["stance_count"]>=4 and m["mid_swing_count"]>=4 and m["same_anchor_pairs"]>=2
        gates[side+"_floor"]=m["floor_min_m"]>=-FLOOR_TOL and m["stance_floor_abs_max_m"]<FLOOR_TOL
        gates[side+"_fixed_patch"]=m["stance_patch_xz_max_m"]<=TARGET_TOL and m["stance_patch_speed_max_mps"]<=SLIP_TOL
        gates[side+"_mid_swing"]=m["mid_swing_floor_min_m"]>MID_SWING_MIN
        for k,v in m.items():
            if isinstance(v,float) and not math.isfinite(v):m[k]=None
    return {"duration_s":plan.route.duration_s,"samples":len(times),"failed_frames":failed,"first_errors":errors,
            "actual_foot_source_counts":{s:len(g[s]["ids"]) for s in g},
            "actual_fixed_patch_counts":{s:int(g[s]["sole_patch"].sum()) for s in g},
            "actual_leg_lengths_m":{s:list(g[s]["lengths"]) for s in g},
            "max_iterations":max_iter,"max_active_residual_m":max_error,
            "root_y_min_m":min(succeeded) if succeeded else None,"root_y_max_m":max(succeeded) if succeeded else None,
            "root_y_range_m":max(succeeded)-min(succeeded) if succeeded else None,
            "metrics":metrics,"conditional_flat_bridge_gates":gates,
            "conditional_flat_bridge_pass":all(gates.values()),"seconds":time.perf_counter()-started,
            "limits":"only actual weighted foot-source contact, no heel/toe roll, natural pelvis, upper body, collision, cloth or gait acceptance"}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--local-only",action="store_true")
    p.add_argument("--profile",choices=["neutral","default","short_heavy","tall_feminine","broad_muscular"],default="default")
    p.add_argument("--route",choices=["straight","stop_restart","sharp_turn","rounded","uturn","self_cross"],default="straight")
    p.add_argument("--bind",choices=["neutral","fitted"],default="neutral")
    args=p.parse_args()
    if not args.local_only:p.error("Explicit local-only access required")
    asset=load_gnm_asset()
    if asset["manifest"].get("sourceWeightsSha256")!="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353" or asset["manifest"].get("vertexCount")!=37105:
        raise ValueError("Verified original official GNM Body v4 pack required")
    base=load_scene(ROOT/"presets/studio_turntable.json")["character"]["morphs"]
    morphs=profile_morphs(asset,args.profile,base)
    rest=apply_morphs(asset,morphs)
    bind=asset["joint_bind"]
    if args.bind=="fitted":
        # Deliberately not a replacement fitting method. Requires separately
        # verified independent joint-aware pack/runtime; never fake fallback.
        from lib.gnm_io import apply_joint_morphs
        if not asset.get("joint_morphs"):
            raise ValueError("Requires exact independent official joint-aware pack")
        bind=apply_joint_morphs(asset,morphs)
    fixture=json.loads((ROOT/"tests/fixtures/world_footfalls_v1.json").read_text())
    result=diagnostic(asset,rest,bind,make_plan(fixture,args.route))
    report={"profile":args.profile,"bind":args.bind,"route":args.route,**result}
    print("WORLD_IK_BRIDGE_REAL "+json.dumps(report,allow_nan=False,separators=(",",":")),flush=True)
    if not result["conditional_flat_bridge_pass"]:
        raise SystemExit(1)


if __name__=="__main__":
    main()
