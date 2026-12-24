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
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from diagnose_business_sleeve import (  # noqa: E402
    CLIPS,
    SIDES,
    evaluate_case,
    summarize,
    write_contact_sheet,
)
from lib import collide  # noqa: E402

TIME = 0.36
MAX_JSON_CHARS = 40_000
MAX_PNG_BASE64_CHARS = 180_000


def _verify_local_safety(case, baseline):
    """Independent readback of the delivered geometry, not the fitter's callbacks."""
    final = case["final"]
    body, normals = case["body"], case["normals"]
    asset = case["evaluated"]["asset"]
    top = next(layer for layer in case["evaluated"]["layers"] if layer["name"] == "top")
    sources = top["sources"]
    gaps = collide.source_gaps(final, body, normals, sources)
    assert float(gaps.min()) >= collide.BODY_CLEARANCE - 1e-4
    assert float(final[:, 1].min()) >= .012 - 1e-5
    top_gap = dict(zip(map(int, sources), gaps))
    top_rank = collide.garment_rank("top")
    for layer in case["evaluated"]["layers"]:
        rank = collide.garment_rank(layer["name"])
        inner_sources = layer.get("sources")
        if rank is None or rank == top_rank or inner_sources is None or layer["name"].startswith(("sandal", "boot", "armband", "bracelet")):
            continue
        other_gap = collide.source_gaps(layer["posed"], body, normals, inner_sources)
        for source, other in zip(inner_sources, other_gap):
            index = int(source)
            if index in top_gap:
                difference = float(other - top_gap[index]) if rank > top_rank else float(top_gap[index] - other)
                assert difference >= collide.SHELL_LAYER_CLEARANCE - 1e-4, (layer["name"], index, difference)

    moved = np.linalg.norm(final - baseline, axis=1) > 1e-7
    assert float(np.linalg.norm(final - baseline, axis=1).max()) <= .020 + 1e-6
    surface = collide.body_surface(body, normals, asset["masks"]["skin"])
    def gap(point):
        hit = surface.nearest(point, collide.SEARCH_RADIUS)
        if hit is None:
            return collide.BODY_CLEARANCE
        index = hit[0]
        return float(np.dot(point - surface.points[index], surface.normals[index]))

    def compare(before, after):
        if np.linalg.norm(after - before) > 1e-7:
            assert gap(after) >= min(collide.BODY_CLEARANCE, gap(before)) - 1.1e-5

    for i in np.flatnonzero(moved):
        compare(baseline[i], final[i])
    triangles = case["indices"].reshape(-1, 3)
    # Independent all-edge envelope, not just the selected measurement path.
    edges = np.unique(np.sort(np.concatenate(
        [triangles[:, [0, 1]], triangles[:, [1, 2]], triangles[:, [2, 0]]], axis=0,
    ), axis=1), axis=0)
    a, b = edges[:, 0], edges[:, 1]
    previous = np.linalg.norm(baseline[b]-baseline[a], axis=1)
    reference = np.linalg.norm(case["precollision"][b]-case["precollision"][a], axis=1)
    delivered = np.linalg.norm(final[b]-final[a], axis=1)
    assert np.all(delivered >= np.minimum(previous, .97*reference)-1.1e-5)
    assert np.all(delivered <= np.maximum(previous, 1.03*reference)+1.1e-5)
    names = asset["manifest"]["jointNames"]
    upper = [names.index(f"{side}_{part}") for side in SIDES for part in ("shoulder", "arm")]
    source_weights = np.sum(np.where(np.isin(asset["skin_index"], upper), asset["skin_weight"], 0), axis=1)
    assert np.all(source_weights[sources[moved]] > .5)
    for tri in triangles[np.any(moved[triangles], axis=1)]:
        before, after = baseline[tri], final[tri]
        first = np.cross(before[1]-before[0], before[2]-before[0])
        second = np.cross(after[1]-after[0], after[2]-after[0])
        if np.linalg.norm(first) > 1e-10:
            assert np.dot(first, second) > 0
            assert np.linalg.norm(second) >= .5*np.linalg.norm(first) - 1e-12
        compare(before.mean(axis=0), after.mean(axis=0))
        for i, j in ((0,1),(1,2),(2,0)):
            compare((before[i]+before[j])*.5, (after[i]+after[j])*.5)
    return int(np.count_nonzero(moved))


def _require_dimension_improvement(report, legacy):
    """Predeclared engineering ratchet versus the old solve of the same inputs.

    These are experiment acceptance targets, not physiological tolerances.
    A safe fallback must not be falsely called a successful fitting.
    """
    for side in SIDES:
        for clip in CLIPS:
            stages = report["sides"][side]["poses"][clip]["stages"]
            prior = legacy["sides"][side]["poses"][clip]["stages"]
            new, old, pre = stages["final"], prior["final"], prior["precollision"]
            length = new["track_arc_length_mm"]
            old_length = old["track_arc_length_mm"]
            pre_length = pre["track_arc_length_mm"]
            assert length is not None and old_length is not None and pre_length is not None
            if side == "left" and clip == "pray_orans":
                assert old_length > 1.08*pre_length  # baseline problem is actually present
                assert .98*pre_length <= length <= 1.03*pre_length, (side, clip, "path", pre_length, old_length, length)
                assert length-pre_length <= .6*(old_length-pre_length)
            else:
                assert .98*old_length <= length <= 1.02*old_length, (side, clip, "path")
            for bin_id, width in new["section_widths_mm"].items():
                old_width, pre_width = old["section_widths_mm"][bin_id], pre["section_widths_mm"][bin_id]
                assert width is not None and old_width is not None and pre_width is not None
                for value, before, reference in zip(width, old_width, pre_width):
                    if clip == "pray_orans" and bin_id == "0.2":
                        addition = before-reference
                        assert addition > 0  # the same positive collision expansion
                        cap = reference + min(.10*reference, .60*addition)
                        assert .98*reference <= value <= cap, (side, clip, "root width", reference, before, value, cap)
                    else:
                        assert .98*before <= value <= 1.02*before, (side, clip, bin_id, before, value)


def test_real_gnm_business_sleeve_stage_measurements(tmp_path, capsys):
    # The ordinary loader requires the verified real runtime pack. Do not skip
    # on a missing asset, synthesize a body, or repeat any solver evaluation.
    cases, legacy_cases = {}, {}
    original = collide._fit_business_sleeve
    for clip in CLIPS:
        captured = []
        def capture(layer, baseline, *args):
            captured.append(np.asarray(baseline, dtype=np.float64).copy())
            return original(layer, baseline, *args)
        with patch.object(collide, "_fit_business_sleeve", capture):
            case = evaluate_case(clip, TIME)
        assert len(captured) == 1
        cases[clip] = case
        legacy_cases[clip] = {**case, "final": captured[0]}
    report = summarize(cases, TIME)
    legacy = summarize(legacy_cases, TIME)
    report["strain_comparison"] = {
        side: {
            clip: {
                "legacy_track_arc_length_mm": legacy["sides"][side]["poses"][clip]["stages"]["final"]["track_arc_length_mm"],
                "legacy_section_widths_mm": legacy["sides"][side]["poses"][clip]["stages"]["final"]["section_widths_mm"],
            } for clip in CLIPS
        } for side in SIDES
    }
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

    report["scope"] = "actual business source and bounded collision-strain experiment; not clinical or continuous garment-motion quality"
    report["changed_top_vertices"] = {
        clip: int(np.count_nonzero(np.linalg.norm(cases[clip]["final"]-legacy_cases[clip]["final"], axis=1)>1e-7)) for clip in CLIPS
    }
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

    for clip in CLIPS:
        assert report["per_pose"][clip]["top_source_count"] == 8631
        assert report["per_pose"][clip]["top_edge_count"] == 25585
        moved = _verify_local_safety(cases[clip], legacy_cases[clip]["final"])
        if clip != "pray_orans":
            assert moved == 0
        else:
            assert moved > 0, "An unchanged safety fallback does not meet the fitting goal"
    assert report["sides"]["left"]["fixed_source_track_summary"]["sha256"] == "1ba78809f47a5857d5a95f967f6ad78a1fb23f7d44d89d15d8cfd44064b0b6da"
    assert report["sides"]["right"]["fixed_source_track_summary"]["sha256"] == "7c237ce9f3424e0e00ec49a6aacaaaa0b8d2620f5f469605c61eddfa9c8b129b"
    _require_dimension_improvement(report, legacy)
