"""Local-only root-cause decomposition of the unchanged failed HOLD 002 support audit."""
from pathlib import Path
import argparse
import json
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.hold_bvh_intake import HOLD_REFERENCES,parse_hold_reference
from lib.gnm_io import load_gnm_asset
from lib.hold_cross_source_jerk import diagnose_cross_source_jerk


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference",type=Path)
    p.add_argument("verified_gnm",type=Path)
    args=p.parse_args()
    size=HOLD_REFERENCES["002"][0]
    if args.reference.stat().st_size!=size:p.error("expected original pinned HOLD Take 002")
    with args.reference.open("rb") as f:
        clip=parse_hold_reference(f.read(size+1),"002")
    result=diagnose_cross_source_jerk(clip,load_gnm_asset(args.verified_gnm),
                              ROOT/"tests/fixtures/world_footfalls_v1.json")
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False))


if __name__=="__main__":
    main()
