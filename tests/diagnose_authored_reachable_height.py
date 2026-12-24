"""Compare authored constant vs continuous reach-derived pelvis height.

Only numeric evidence from exact original planner/goals and verified GNM.
No measured capture, raw poses, assets or generated binaries are exported.
"""
from pathlib import Path
import argparse
import json
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"tools"),str(ROOT/"blender")]
from diagnose_knee_corrective_scope import exporter,prepare_candidate,load_gnm_asset
from lib.gait_cause_audit import _authored_body,metrics,_subset_report


def report(asset,reachable_height):
    b,R,p,labels,d=_authored_body(asset,reachable_height=reachable_height)
    out={"numeric":d}
    if b is not None:
        out.update(full=metrics(b,R,1./120.,p,labels),
                   initial_static=_subset_report(b,R,1./120.,p,labels,0,30),
                   terminal_static=_subset_report(b,R,1./120.,p,labels,210,240))
    return out


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("old_verified_gnm",type=Path)
    p.add_argument("official_weights",type=Path)
    a=p.parse_args()
    old=load_gnm_asset(a.old_verified_gnm)
    src=exporter._load_gnm(a.official_weights);asset=prepare_candidate(old,src);del src
    base=report(asset,False)
    print(json.dumps({"constant_height":base},indent=2,allow_nan=False),flush=True)
    new=report(asset,True)
    print(json.dumps({"reach_height":new},indent=2,allow_nan=False),flush=True)
