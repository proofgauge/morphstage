"""Opt-in integration-candidate wrapper for the real GNM sleeve diagnostic.

This checks that the measurements and bounded contact sheet can be produced.
It is not an anatomical, garment-quality, or clinical acceptance test.
"""
from __future__ import annotations

import base64
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from diagnose_business_sleeve import (  # noqa: E402
    CLIPS,
    SIDES,
    evaluate_case,
    summarize,
    write_contact_sheet,
)

TIME = 0.36
MAX_JSON_CHARS = 40_000
MAX_PNG_BASE64_CHARS = 180_000


def test_real_gnm_business_sleeve_stage_measurements(tmp_path, capsys):
    # The ordinary loader requires the verified real runtime pack. Do not skip
    # on a missing asset, synthesize a body, or repeat any solver evaluation.
    cases = {clip: evaluate_case(clip, TIME) for clip in CLIPS}
    report = summarize(cases, TIME)
    assert tuple(report["per_pose"]) == CLIPS
    assert report["common_top_source_count"] > 0
    for clip in CLIPS:
        assert report["per_pose"][clip]["top_source_count"] > 0

    for side in SIDES:
        arm = report["sides"][side]
        # Null unavailable geometric bins/tracks are valid observations. The
        # output must distinguish them from measured zero, not invent a result.
        assert tuple(arm["poses"]) == CLIPS
        for clip in CLIPS:
            assert set(arm["poses"][clip]["stages"]) == {
                "rest", "skinned", "precollision", "final",
            }
        path = arm.pop("fixed_source_track")
        # Keep the path's identity and size, not an unbounded list of IDs.
        arm["fixed_source_track_summary"] = None if path is None else {
            "count": len(path),
            "first_source": path[0],
            "last_source": path[-1],
            "sha256": hashlib.sha256(",".join(map(str, path)).encode("ascii")).hexdigest(),
        }

    report["scope"] = "actual stable source and hand exclusion acceptance; dimensional observations do not establish anatomical or garment-motion quality"
    encoded_json = json.dumps(report, separators=(",", ":"), allow_nan=False)
    assert len(encoded_json) <= MAX_JSON_CHARS, "Sleeve diagnostic JSON exceeded its log budget"

    # Use exactly those three evaluated meshes for the six same-scale panels.
    sheet = tmp_path / "business-sleeve.png"
    write_contact_sheet(cases, sheet)
    png = sheet.read_bytes()
    assert png.startswith(b"\x89PNG\r\n\x1a\n")
    encoded_png = base64.b64encode(png).decode("ascii")
    assert len(encoded_png) <= MAX_PNG_BASE64_CHARS, "Sleeve diagnostic PNG exceeded its log budget"
    with capsys.disabled():
        print("MORPHSTAGE_BUSINESS_SLEEVE_DIAGNOSTIC_JSON " + encoded_json, flush=True)
        print("MORPHSTAGE_BUSINESS_SLEEVE_DIAGNOSTIC_PNG " + encoded_png, flush=True)
    # Limited source/topology acceptance only; keep actual dimensions visible
    # for a separate independent judgment and later strain/temporal gates.
    assert report["source_ids_equal_across_all_poses"] and report["source_edges_equal_across_all_poses"]
    for side in SIDES:
        arm = report["sides"][side]
        for clip in CLIPS:
            assert arm["poses"][clip]["hand_dominant_top_sources"] == 0
            assert arm["poses"][clip]["finger_dominant_top_sources"] == 0
        assert arm["fixed_source_track_summary"] is not None
        assert arm["fixed_source_track_summary"]["count"] > 1
