"""Local-only complete source-cycle diagnostic; no poses or output assets."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.hold_bvh_intake import HOLD_REFERENCES, parse_hold_reference
from lib.gnm_io import load_gnm_asset
from lib.hold_cycle_geometry_diagnostic import diagnose_cycle_geometry

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fit-ds-tail",action="store_true",help="run the recorded finite hypothetical tail-pitch diagnostic")
    p.add_argument("reference_file",type=Path)
    p.add_argument("verified_gnm_pack",type=Path)
    args=p.parse_args()
    size=HOLD_REFERENCES["004"][0]
    if args.reference_file.stat().st_size!=size:p.error("reference size differs from original HOLD004")
    with args.reference_file.open("rb") as f:raw=f.read(size+1)
    clip=parse_hold_reference(raw,"004")
    asset=load_gnm_asset(args.verified_gnm_pack)
    print(json.dumps(diagnose_cycle_geometry(clip,asset,fit_ds_tail=args.fit_ds_tail),allow_nan=False,indent=2))
if __name__=="__main__":main()
