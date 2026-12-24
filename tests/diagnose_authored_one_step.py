"""Run local authored-step diagnostic. Print only aggregate scalar evidence."""
from pathlib import Path
import argparse
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.gnm_io import load_gnm_asset
from lib.authored_one_step_diagnostic import diagnose_authored_one_step

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("verified_gnm_pack",type=Path)
    args=parser.parse_args()
    print(json.dumps(diagnose_authored_one_step(load_gnm_asset(args.verified_gnm_pack)),
                     indent=2,sort_keys=True,allow_nan=False))
