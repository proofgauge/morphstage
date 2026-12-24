"""Run the local pinned source/target diagnostic; print only aggregate results."""
from pathlib import Path
import argparse
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hold_bvh_intake import HOLD_REFERENCES, parse_hold_reference
from lib.gnm_io import load_gnm_asset
from lib.hold_support_transfer_diagnostic import diagnose_support_transfer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference_file", type=Path)
    parser.add_argument("verified_gnm_pack", type=Path)
    args = parser.parse_args()
    expected_size = HOLD_REFERENCES["004"][0]
    if args.reference_file.stat().st_size != expected_size:
        parser.error("expected original pinned HOLD Take 004")
    with args.reference_file.open("rb") as f:
        clip = parse_hold_reference(f.read(expected_size+1), "004")
    result = diagnose_support_transfer(clip, load_gnm_asset(args.verified_gnm_pack))
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
