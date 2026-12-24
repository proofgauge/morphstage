"""Local-only comparison of an explicitly pinned original HOLD human file."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.hold_bvh_intake import MAX_BYTES, HOLD_REFERENCES, parse_hold_reference  # noqa: E402
from lib.hold_reference_comparison import compare_reference  # noqa: E402
from diagnose_hold_gnm_transfer import load_target_joint_metadata  # noqa: E402


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--reference",choices=sorted(HOLD_REFERENCES),required=True)
    parser.add_argument("local_bvh",type=Path)
    parser.add_argument("verified_local_gnm_pack",type=Path)
    args=parser.parse_args()
    with args.local_bvh.open("rb") as f:
        clip=parse_hold_reference(f.read(MAX_BYTES+1),args.reference)
    rig,bind,orientation=load_target_joint_metadata(args.verified_local_gnm_pack)
    print(json.dumps(compare_reference(clip,rig,bind,orientation),indent=2,sort_keys=True,allow_nan=False))


if __name__=="__main__":
    main()
