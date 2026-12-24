"""Local exact GNM audit: original lattice vs one continuous zero-twist branch."""
from pathlib import Path
import argparse
import json
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"blender"),str(ROOT/"tools")]
from diagnose_knee_corrective_scope import exporter,prepare_candidate,load_gnm_asset
from lib.authored_twist_audit import audit_twist

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("old_verified_gnm",type=Path)
    p.add_argument("official_weights",type=Path)
    a=p.parse_args()
    asset=load_gnm_asset(a.old_verified_gnm)
    src=exporter._load_gnm(a.official_weights);asset=prepare_candidate(asset,src);del src
    for zero in (False,True):
        print(json.dumps(audit_twist(asset,zero),indent=2,allow_nan=False),flush=True)
