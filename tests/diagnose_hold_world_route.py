"""Run actual HOLD/GNM-to-independent-route coordinate diagnostics offline."""
from pathlib import Path
import argparse
import json
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.hold_bvh_intake import HOLD_REFERENCES, parse_hold_reference
from lib.gnm_io import load_gnm_asset
from lib.hold_world_route_diagnostic import diagnose_route_attachment


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference",type=Path)
    parser.add_argument("verified_gnm",type=Path)
    args=parser.parse_args()
    size=HOLD_REFERENCES["004"][0]
    if args.reference.stat().st_size!=size:
        parser.error("expected original pinned HOLD Take 004")
    with args.reference.open("rb") as f:
        clip=parse_hold_reference(f.read(size+1),"004")
    result=diagnose_route_attachment(clip,load_gnm_asset(args.verified_gnm),
                                    ROOT/"tests/fixtures/world_footfalls_v1.json")
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False))


if __name__=="__main__":
    main()
