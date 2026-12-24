"""One bounded actual-GNM stance reach attempt: leading contacts + heel/toe roll.

Necessary geometric condition only; no full avatar, no runner, no production.
Keep measured legacy pelvis height range. No raw geometry output.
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
from lib.gnm_io import load_gnm_asset, apply_morphs
from lib.scene import load_scene
from lib.motion import evaluate_animation, solve_pose
from lib.lbs import linear_blend_skin
from lib.orient import orient_points
from lib.plant import foot_masks, stance_side
from lib.walk_ik import _rx, foot_geometry, MAX_KNEE, FLOOR
from lib.world_footfalls_prototype import WorldFootfallPlan, SoleReference, FootfallPlanError, _distance_to_polyline
from lib.world_ik_bridge_preview import prepare_legs, LEG_END_MARGIN_M
from diagnose_world_ik_bridge import profile_morphs, make_plan


def legacy_height_band(asset,morphs,bind,scene):
    """Exact legacy walk semantic/FK/posed corrective and vertical stance contract."""
    anim={**scene["animation"],"clip":"walk"}
    for k in ("posture","gait","pose"):anim[k]=scene["character"].get(k)
    masks=foot_masks(asset["positions"])
    names=asset["manifest"]["jointNames"];hips=names.index("hips")
    height=[]
    for t in np.linspace(0,1.08,65):
        pose=evaluate_animation(anim,float(t),motion_root=ROOT)
        if np.array_equal(bind,asset["joint_bind"]):
            jj,rr,_,corr=solve_pose(asset,pose)
        else:
            # Only available in independently verified fitted-bind runtime.
            jj,rr,_,corr=solve_pose(asset,pose,bind)
        rest=apply_morphs(asset,morphs,corr)
        mask=masks[0 if stance_side("walk",float(t))=="left" else 1]
        feet=linear_blend_skin(rest[mask],bind,asset["skin_index"][mask],asset["skin_weight"][mask],jj,rr)
        oriented=orient_points(feet,jj[hips],pose.orient)
        # Any prior common vertical shift cancels against final stance plant.
        height.append(float(jj[hips,1]+FLOOR-oriented[:,1].min()))
    return min(height)-float(bind[hips,1]),max(height)-float(bind[hips,1])


def roll_geometry(asset,g,bind,*,include_semantics=False,include_reference=False):
    """Actual neutral source region membership; actual morphed landmarks."""
    neutral=asset["positions"][g["ids"]]
    low=neutral[:,1]<=float(neutral[:,1].min())+.04
    rear,fore=np.quantile(neutral[low,2],(.30,.70))
    regions={"heel":low&(neutral[:,2]<=rear),"mid":low&(neutral[:,2]>rear)&(neutral[:,2]<fore),
             "toe":low&(neutral[:,2]>=fore)}
    indices={}
    for key,mask in regions.items():
        ids=np.flatnonzero(mask)
        if not len(ids):raise ValueError("Missing actual anatomical foot region")
        indices[key]=int(ids[np.argmin(neutral[ids,1])])
    calibrated=foot_geometry(g["hip"],g["knee"],g["ankle"],g["toe"],
                            g["rest_points"][indices["heel"]],g["rest_points"][indices["mid"]],
                            g["rest_points"][indices["toe"]])

    def skin(pitch,toe_relative):
        r,tr=_rx(calibrated["flat"]+pitch),_rx(calibrated["flat"]+pitch+toe_relative)
        joints=bind.astype(np.float32).copy()
        rotations=np.broadcast_to(np.eye(3,dtype=np.float32),(len(bind),3,3)).copy()
        _,_,ai,ti=g["chain"]
        joints[ti]=bind[ai]+r@(bind[ti]-bind[ai]);rotations[ai]=r;rotations[ti]=tr
        return linear_blend_skin(g["rest_points"].astype(np.float32),bind.astype(np.float32),
                                 g["skin_index"],g["skin_weight"],joints,rotations).astype(np.float64)

    flat=skin(0.,0.)
    sole=flat[:,1]<=float(flat[:,1].min())+.016
    base=flat[sole].mean(axis=0);base[1]=flat[:,1].min()

    toe_weight=np.sum(np.where(g["skin_index"]==g["chain"][3],g["skin_weight"],0.),axis=1)
    def ankle_offset(pitch,toe_relative):
        points=skin(pitch,toe_relative)
        i=int(np.argmin(points[:,1]))
        offset=(g["ankle"]-points[i])+(flat[i]-base)
        offset[1]=FLOOR+g["ankle"][1]-points[i,1]
        region=next((key for key,mask in regions.items() if mask[i]),"other")
        if include_semantics:
            return offset,region,{"toe_weight":float(toe_weight[i]),
                                  "actual_distal_to_toe_m":float(g["rest_points"][i,2]-g["toe"][2]),
                                  "fore_gap_m":float(points[regions["toe"],1].min()-points[i,1])}
        return offset,region
    if include_reference:
        return ankle_offset,{"flat_relative":flat-base,"flat_pitch":float(calibrated["flat"]),
                             "neutral_regions":regions,"toe_weight":toe_weight}
    return ankle_offset


class LeadingStraightPlan(WorldFootfallPlan):
    """One bounded morphology-scaled flat-center lead; upright line only."""
    def __init__(self,route,g,offsets):
        if any(q["kind"]!="line" or abs(q["h0"])>1e-9 for q in route.primitives):
            raise ValueError("Only straight +Z diagnostic")
        self.g,self.offsets=g,offsets
        self.preferred=.30*min(sum(v["lengths"]) for v in g.values())
        super().__init__(route,{"foot_corridor_m":.40,"min_step_m":.8*self.preferred,
                               "max_step_m":1.2*self.preferred,"preferred_step_m":self.preferred})

    def _reference(self,side,time_s,s):
        root=self.route.at(time_s)
        if abs(root["distance_m"]-s)>1e-7:
            raise ValueError("Time/distance mismatch")
        g=self.g[side];flat_offset=self.offsets[side](0.,0.)[0]
        # Target ankle centered under hip at start, half a morphology-scaled
        # step ahead at subsequent touchdown. Sole position remains inside route.
        lead=(0. if time_s==0. else .5*self.preferred)+g["hip"][2]-flat_offset[2]
        station=min(self.route.distance_m,max(0.,s+lead))
        center=self.route.at_distance(station)["position"]
        pos=(center[0]+float(g["hip"][0]-flat_offset[0]),0.,center[2])
        if _distance_to_polyline(pos,self.route)+self.settings["foot_margin_m"]>self.settings["foot_corridor_m"]+1e-8:
            raise FootfallPlanError("Morphology-derived leading foot outside authored corridor")
        return SoleReference(pos,0.,station,time_s)


def _smooth(u):
    return u**3*(10+u*(-15+6*u))


def scheduled_roll(plan,side,t):
    events=[e for e in plan.events if e.side==side]
    last=next((e for e in reversed(events) if e.land_time_s<=t),None)
    future=next((e for e in events if e.lift_time_s>t),None)
    if future is None:
        return 0.,0.  # terminal stopped contact remains flat
    start=last.land_time_s if last else 0.
    u=(t-start)/(future.lift_time_s-start)
    if u<=1/6 and last is not None:
        pitch=math.radians(-12)*(1-_smooth(u*6))
        return pitch,0.
    if u<.7:
        return 0.,0.
    pitch=math.radians(20)*_smooth((u-.7)/.3)
    return pitch,-pitch


def necessary_stance_reach(asset,rest,bind,band,route):
    g=prepare_legs(asset,rest,bind)
    offsets={side:roll_geometry(asset,leg,bind) for side,leg in g.items()}
    # Experiment: exact measured legacy band, not lower by extra crouch.
    plan=LeadingStraightPlan(route,g,offsets)
    roll_metrics={}
    for side,leg in g.items():
        roll_metrics[side]={}
        for label,pitch,toe in (("heel",-12.,0.),("flat",0.,0.),("toe",20.,-20.)):
            off,region=offsets[side](math.radians(pitch),math.radians(toe))
            v=leg["hip"][1]+band[0]-off[1]
            d=sum(leg["lengths"])-LEG_END_MARGIN_M
            roll_metrics[side][label]={"actual_lowest_region":region,"ankle_height_m":float(off[1]),
                                       "horizontal_budget_m":math.sqrt(max(0.,d*d-v*v)),
                                       "vertical_exceeds_length":bool(v>d)}
    times=sorted(set([i/60 for i in range(math.floor(route.duration_s*60)+1)]
                     +[route.duration_s]+[e.land_time_s for e in plan.events]))
    failed=0;horizontal_failed=0;max_extra=0.;examples=[];mode_counts={"heel":0,"flat":0,"toe":0,"other":0}
    for t in times:
        sample=plan.at(t)
        root=np.asarray(route.at(t)["position"],np.float64)
        lo,hi=band
        possible=True;horizontal=False
        for side in ("left","right"):
            foot=sample["feet"][side]
            if foot["state"]!="stance":continue
            pitch,toe=scheduled_roll(plan,side,t)
            off,region=offsets[side](pitch,toe)
            mode_counts[region if region in mode_counts else "flat" if region=="mid" else "other"]+=1
            ankle=np.asarray(foot["anchor"]["position"])+off
            d=g[side]["hip"]+root-ankle
            h2=float(d[0]**2+d[2]**2)
            a,b=g[side]["lengths"]
            max_d=a+b-LEG_END_MARGIN_M
            min_d2=a*a+b*b+2*a*b*math.cos(math.radians(MAX_KNEE))
            if h2>max_d**2:
                possible=False;horizontal=True
                continue
            lo=max(lo,-d[1]+math.sqrt(max(0.,min_d2-h2)))
            hi=min(hi,-d[1]+math.sqrt(max(0.,max_d**2-h2)))
        if lo>hi:possible=False
        if not possible:
            failed+=1;horizontal_failed+=int(horizontal)
            max_extra=max(max_extra,lo-hi if not horizontal else 0.)
            if len(examples)<12:examples.append({"time_s":t,"support":sample["support"],"horizontal_fail":horizontal,
                                                  "additional_interval_deficit_m":max(0.,lo-hi)})
    return {"step_count":plan.record()["total_steps"],"nominal_step_m":plan.preferred,"samples":len(times),
            "failed_stance_reach":failed,"horizontal_failures":horizontal_failed,
            "max_additional_root_interval_deficit_m":max_extra,
            "unchanged_legacy_root_offset_band_m":list(band),"roll_static_metrics":roll_metrics,
            "actual_region_counts":mode_counts,"first_failures":examples,
            "conditional_necessary_pass":failed==0,
            "limits":"stance-only necessary reach using real weighted rolled foot in static calibration; no swing/weighted dynamic contact/full actor/cloth/gait acceptance"}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--local-only",action="store_true")
    p.add_argument("--bind",choices=["neutral","fitted"],default="neutral")
    args=p.parse_args()
    if not args.local_only:p.error("Explicit local-only access required")
    asset=load_gnm_asset()
    if asset["manifest"].get("sourceWeightsSha256")!="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353":
        raise ValueError("Official verified pack required")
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
    result=necessary_stance_reach(asset,rest,bind,band,route)
    print("WORLD_ROLL_REACH "+json.dumps({"bind":args.bind,**result},allow_nan=False,separators=(",",":")),flush=True)
    if not result["conditional_necessary_pass"]:raise SystemExit(1)


if __name__=="__main__":main()
