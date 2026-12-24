"""Explicit local-only authentic HOLD diagnostic. Not pytest auto-collected.

Usage: python -B tests/diagnose_hold_source.py /private/local/Walk_Random_Take_004.bvh
The script prints aggregate metrics only; it never downloads or writes.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib.hold_bvh_intake import MAX_BYTES, parse_hold_reference  # noqa: E402
from lib.hold_source_analysis import source_report  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("local_bvh", type=Path)
    args=parser.parse_args()
    with args.local_bvh.open("rb") as f:
        raw=f.read(MAX_BYTES+1)
    _, report=source_report(parse_hold_reference(raw))
    print(json.dumps(report,sort_keys=True,indent=2,allow_nan=False))


if __name__ == "__main__":
    main()
