"""Use only local pinned HOLD 004 + verified official GNM; aggregate JSON."""
from pathlib import Path
import argparse
import json
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"blender"),str(ROOT/"tools")]
from diagnose_knee_corrective_scope import exporter,prepare_candidate,load_gnm_asset
from lib.hold_bvh_intake import HOLD_REFERENCES,parse_hold_reference
from lib.gait_cause_audit import audit_gait_cause

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference004",type=Path)
    p.add_argument("verified_old_gnm",type=Path)
    p.add_argument("official_weights",type=Path)
    a=p.parse_args()
    size=HOLD_REFERENCES["004"][0]
    if a.reference004.stat().st_size!=size:p.error("expected exact original HOLD Take 004")
    with a.reference004.open("rb") as f:clip=parse_hold_reference(f.read(size+1),"004")
    old=load_gnm_asset(a.verified_old_gnm)
    source=exporter._load_gnm(a.official_weights);new=prepare_candidate(old,source);del source
    print(json.dumps(audit_gait_cause(clip,new),indent=2,allow_nan=False))
