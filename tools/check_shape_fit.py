"""Offline, read-only GNM shape-fit preflight; no Blender render or downloads."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib.gnm_io import load_gnm_asset
from lib.shape_fit import INVALID, analyze_scene_shape


def _nonfinite(value):
    raise ValueError(f"Non-finite JSON numeric token: {value}")


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main(argv=None):
    parser = _Parser(description=__doc__)
    parser.add_argument("scene", type=Path, help="Local scene JSON")
    parser.add_argument("--asset-dir", type=Path, help="Use an existing local GNM runtime pack")
    times = parser.add_mutually_exclusive_group()
    times.add_argument("--samples", type=int, default=5, help="Evenly spaced render frame samples (1-120; default 5)")
    times.add_argument("--time", type=float, action="append", help="Exact time in seconds (repeatable; up to 120)")
    try:
        args = parser.parse_args(argv)
        scene = json.loads(args.scene.read_text(encoding="utf-8"), parse_constant=_nonfinite)
        asset = load_gnm_asset(args.asset_dir)
        report = analyze_scene_shape(scene, asset, samples=args.samples, times=args.time)
        output = json.dumps(report, ensure_ascii=False, allow_nan=False)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, IndexError) as exc:
        print(json.dumps({"schema": "morphstage.shape-fit.v1", "status": "preflight_error",
                          "error": str(exc)}, ensure_ascii=False, allow_nan=False))
        return 1
    print(output)
    return 2 if report["status"] == INVALID else 0


if __name__ == "__main__":
    raise SystemExit(main())
