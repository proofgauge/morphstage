"""Private matched actual GNM rest-arm stills; no source motion series.

The reference determines four static arm rotations only. Same fixed old
and candidate 0, 150, 240 tick geometry/clock/camera, no sound or animation
acceptance. Optional CPU Blender output only outside the source checkout.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"tests"),str(ROOT/"tools"),str(ROOT/"blender")]
from diagnose_authored_rest_arm_probe import prepare,derive_rest_arm_pose,TICKS
from diagnose_knee_corrective_scope import prepare_candidate,exporter
from lib.gnm_io import load_gnm_asset
from lib.hold_bvh_intake import parse_hold_reference
from render_authored_gait_comparison import render_stills,CAMERAS


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("verified_old_runtime",type=Path)
    p.add_argument("official_weights",type=Path)
    p.add_argument("verified_004",type=Path)
    p.add_argument("--out-dir",type=Path)
    p.add_argument("--threads",type=int,choices=range(1,9),default=2)
    a=p.parse_args()
    asset=prepare_candidate(load_gnm_asset(a.verified_old_runtime),exporter._load_gnm(a.official_weights))
    pose,ref=derive_rest_arm_pose(parse_hold_reference(a.verified_004.read_bytes(),"004"),asset)
    num0,orig=prepare(asset);num1,rest=prepare(asset,pose)
    if num0["sides"]!=num1["sides"]:
        raise ValueError("old/new lower gate reports not exact")
    frames={i:{"old":orig[i]["body"],"new":rest[i]["body"]} for i in TICKS}
    info={"ticks":list(TICKS),"time_s":[i/120. for i in TICKS],
          "finite_mesh_pairs":len(frames),"original_lower_numeric_gate":[num0["partial_kinematic_gate"],num1["partial_kinematic_gate"]],
          "same_clock_and_camera":CAMERAS["full"],"strict_lower_material_source_unchanged":ref["lower_contract"]["strict_lower_material_source_unchanged"],
          "static_arm_reference_only":True,"whole_gait_or_arm_swing_accepted":False}
    if a.out_dir:
        info["local_pngs"]=render_stills(frames,asset,CAMERAS["full"],a.out_dir,a.threads)
    print(json.dumps(info,indent=2,allow_nan=False))


if __name__=="__main__":main()
