"""Read-only actual source semantic/rig contact diagnostic; no gait adoption."""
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
from lib.lbs import linear_blend_skin
from lib.walk_ik import _rx,foot_geometry
from lib.world_ik_bridge_preview import prepare_legs
from diagnose_world_ik_bridge import profile_morphs


def _minimum(points,mask):
    return float(points[mask,1].min()) if np.any(mask) else None


def _normal_slope(points,mask):
    q=points[mask]
    if len(q)<3:return None
    x=q[:,2]-q[:,2].mean();y=q[:,1]-q[:,1].mean()
    var=float(x@x)
    if var<1e-10:return None
    return math.degrees(math.atan(float(x@y)/var))


def diagnostic(asset,rest,bind):
    legs=prepare_legs(asset,rest,bind)
    result={}
    for side,g in legs.items():
        neutral=np.asarray(asset["positions"][g["ids"]],np.float64)
        low=neutral[:,1]<=float(neutral[:,1].min())+.04
        rear,front=np.quantile(neutral[low,2],(.3,.7))
        heel=low&(neutral[:,2]<=rear)
        middle=low&(neutral[:,2]>rear)&(neutral[:,2]<front)
        fore=low&(neutral[:,2]>=front)
        def lowest(mask):
            ids=np.flatnonzero(mask)
            if not len(ids):raise ValueError("No source region")
            return int(ids[np.argmin(neutral[ids,1])])
        h,m,f=(lowest(mask) for mask in (heel,middle,fore))
        geom=foot_geometry(g["hip"],g["knee"],g["ankle"],g["toe"],g["rest_points"][h],g["rest_points"][m],g["rest_points"][f])
        _,_,ai,ti=g["chain"]
        foot_weight=np.sum(np.where(g["skin_index"]==ai,g["skin_weight"],0.),axis=1)
        toe_weight=np.sum(np.where(g["skin_index"]==ti,g["skin_weight"],0.),axis=1)
        # Anatomical plane uses supplied actual bind toe-base joint, not
        # percentile labels. True source skin support is reported independently.
        z0=float(neutral[low,2].min());z1=float(neutral[low,2].max());length=z1-z0
        rmin=float(g["rest_points"][low,2].min());rmax=float(g["rest_points"][low,2].max())
        if min(length,rmax-rmin)<=1e-6:raise ValueError("Degenerate actual longitudinal foot length")
        distal=low&(g["rest_points"][:,2]>=g["toe"][2])
        toe_weighted=low&(toe_weight>=.5)
        # Counts and normalized locations only; no raw body/source arrays.
        summary={"neutral_low_count":int(low.sum()),"neutral_region_counts":{"heel":int(heel.sum()),"middle":int(middle.sum()),"fore":int(fore.sum())},
                 "actual_distal_low_count":int(distal.sum()),"actual_toe_weighted_low_count":int(toe_weighted.sum()),
                 "neutral_low_length_m":length,"actual_morphed_low_length_m":rmax-rmin,
                 "neutral_fore_cut_fraction":float((front-z0)/length),
                 "actual_toe_base_fraction":float((g["toe"][2]-rmin)/(rmax-rmin)),
                 "actual_flat_pitch_deg":float(math.degrees(geom["flat"])),
                 "actual_ankle_to_toe_horizontal_m":float(g["toe"][2]-g["ankle"][2]),
                 "actual_ankle_to_toe_height_m":float(g["toe"][1]-g["ankle"][1])}
        poses=[]
        for label,pitch_deg,toe_rel_deg in (("flat",0,0),("heel",-12,0),("nominal_toe",20,-20),
                                            ("uncountered_diagnostic",20,0),("partial_counter_diagnostic",20,-10),
                                            ("extra_counter_diagnostic",20,-30)):
            pitch=math.radians(pitch_deg);toe_rel=math.radians(toe_rel_deg)
            r,tr=_rx(geom["flat"]+pitch),_rx(geom["flat"]+pitch+toe_rel)
            joints=bind.astype(np.float32).copy()
            rotations=np.broadcast_to(np.eye(3,dtype=np.float32),(len(bind),3,3)).copy()
            joints[ti]=bind[ai]+r@(bind[ti]-bind[ai])
            rotations[ai]=r;rotations[ti]=tr
            actual=linear_blend_skin(g["rest_points"].astype(np.float32),bind.astype(np.float32),
                 g["skin_index"],g["skin_weight"],joints,rotations).astype(np.float64)
            i=int(np.argmin(actual[:,1]));miny=float(actual[i,1])
            gap=lambda mask:None if _minimum(actual,mask) is None else _minimum(actual,mask)-miny
            region="heel" if heel[i] else "middle" if middle[i] else "fore" if fore[i] else "outside_low"
            # Compare low fixed toe-weighted/distal surfaces: slope is
            # descriptive (curved anatomical sole), never a contact gate.
            near=actual[:,1]<=miny+.002
            poses.append({"case":label,"pitch_deg":pitch_deg,"toe_relative_deg":toe_rel_deg,
                "toe_global_pitch_deg":float(math.degrees(geom["flat"]+pitch+toe_rel)),
                "active_region":region,"active_neutral_fraction":float((neutral[i,2]-z0)/length),
                "active_actual_rest_fraction":float((g["rest_points"][i,2]-rmin)/(rmax-rmin)),
                "active_rest_relative_to_toe_base_m":float(g["rest_points"][i,2]-g["toe"][2]),
                "active_foot_weight":float(foot_weight[i]),"active_toe_weight":float(toe_weight[i]),
                "active_other_weight":float(1-foot_weight[i]-toe_weight[i]),
                "heel_gap_m":gap(heel),"middle_gap_m":gap(middle),"fore_gap_m":gap(fore),
                "distal_gap_m":gap(distal),"toe_weighted_gap_m":gap(toe_weighted),
                "near_2mm_count":int(near.sum()),"near_2mm_distal_count":int((near&distal).sum()),
                "near_2mm_toe_weighted_count":int((near&toe_weighted).sum()),
                "distal_source_slope_deg":_normal_slope(actual,distal),
                "toe_weighted_source_slope_deg":_normal_slope(actual,toe_weighted)})
        summary["static_poses"]=poses;result[side]=summary
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--local-only",action="store_true")
    p.add_argument("--bind",choices=["neutral","fitted"],default="neutral")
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
    print("TOE_REGION_DIAGNOSTIC "+json.dumps({"bind":args.bind,"profile":"default","sides":diagnostic(asset,rest,bind),
          "limits":"static actual weighted source rotations only; no dynamic gait or anatomical contact acceptance"},allow_nan=False,separators=(",",":")),flush=True)


if __name__=="__main__":main()
