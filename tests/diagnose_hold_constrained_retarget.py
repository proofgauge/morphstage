"""Explicit local-only actual diagnostic; no raw data or poses emitted."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.hold_bvh_intake import HOLD_REFERENCES, parse_hold_reference
from lib.gnm_io import load_gnm_asset
from lib.hold_constrained_retarget_diagnostic import diagnose_constrained_hold

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--support",choices=("left","right"),default="left")
    p.add_argument("--mode",choices=("flat","observed_right_pitch","fitted_right_pitch"),default="flat")
    p.add_argument("reference_file",type=Path)
    p.add_argument("verified_gnm_pack",type=Path)
    args=p.parse_args()
    if args.reference_file.stat().st_size!=HOLD_REFERENCES["004"][0]:
        p.error("reference size differs from pinned original HOLD 004")
    with args.reference_file.open("rb") as f:
        raw=f.read(HOLD_REFERENCES["004"][0]+1)
    clip=parse_hold_reference(raw,"004")
    asset=load_gnm_asset(args.verified_gnm_pack)
    print(json.dumps(diagnose_constrained_hold(clip,asset,args.support,support_mode=args.mode),allow_nan=False,indent=2))

if __name__=="__main__":
    main()
