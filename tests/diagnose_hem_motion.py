"""Opt-in real GNM observation of current knee/hem timing and seek behavior.

Run only after official fixed-hash asset preparation and the pack checker:
  python -m pytest tests/diagnose_hem_motion.py -q -s
  MORPHSTAGE_HEM_FPS=60 python -m pytest tests/diagnose_hem_motion.py -q -s

This is not collected by the normal suite. The default is 13 samples over
0.5–1.0 s at 24 Hz, plus explicit seek/repeat comparisons; 30/60 Hz use the
same time window on a 120-Hz observation lattice. The test does not implement
a cloth integrator. It reports the present solver's measurements, never a
physical lag, penetration, FPS invariance or commercial-quality pass.
"""
from __future__ import annotations

import copy
import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib import character, collide, plant, wardrobe  # noqa: E402
from lib.scene import load_scene  # noqa: E402

OFFICIAL_DIGEST = "262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"


def _chiton(layers):
    return next(layer for layer in layers if layer["name"] == "chiton")


def _sample(scene, t, monkeypatch, *, retain_visual=False):
    captured = []
    original_resolve = character.resolve_garment_collisions

    def observe(body, normals, skin, layers, joints, joint_names):
        before = copy.deepcopy(_chiton(layers))
        resolved = original_resolve(body, normals, skin, layers, joints, joint_names)
        after = _chiton(resolved)
        assert np.array_equal(before["sources"], after["sources"])
        captured.append({
            "body": body.copy(), "normals": normals.copy(), "skin": np.asarray(skin).copy(),
            "pre": before["posed"].copy(), "post": after["posed"].copy(),
            "rest": before["positions"].copy(), "indices": before["indices"].copy(),
            "sources": before["sources"].copy(),
        })
        return resolved

    with monkeypatch.context() as patch:
        patch.setattr(character, "resolve_garment_collisions", observe)
        evaluated = character.evaluate_character(scene, t)
    assert len(captured) == 1
    frame = captured[0]
    names = evaluated["asset"]["manifest"]["jointNames"]
    hip, knee = names.index("hips"), names.index("left_knee")
    # The fixed walk diagnostic has no external rotation or lying orientation.
    assert np.allclose(evaluated["pose"].orient, 0)
    frame.update({
        "time": t, "hip": evaluated["joints"][hip].copy(),
        "rotation": evaluated["rotations"][hip].copy(),
        "knee": evaluated["joints"][knee].copy(),
        "knee_flex": float(evaluated["pose"].joints["left_knee"].flex),
        "wind": evaluated["wind_force"].copy(), "asset": evaluated["asset"],
    })
    if retain_visual:
        frame["visual"] = evaluated
    return frame


def _local(frame, points):
    # Express positions in the posed pelvis frame, removing overall travel
    # and pelvis rotation rather than comparing unrelated world positions.
    return (points - frame["hip"]) @ frame["rotation"]


def _locations(frame, ids):
    mapping = {int(source): i for i, source in enumerate(frame["sources"])}
    return np.array([mapping[int(source)] for source in ids], dtype=np.int64)


def _row(frame, knee_ids, hem_ids, knee_region):
    body, normals, skin = frame["body"], frame["normals"], frame["skin"]
    pre, post, rest, sources = (frame[name] for name in ("pre", "post", "rest", "sources"))
    ki, hi = _locations(frame, knee_ids), _locations(frame, hem_ids)
    source_pre = collide.source_gaps(pre, body, normals, sources)
    source_post = collide.source_gaps(post, body, normals, sources)
    surface = collide.body_surface(body, normals, skin)
    skin_ids = np.flatnonzero(skin)
    contacts = []
    pre_near_gaps = []
    for i in ki:
        hit = surface.nearest(pre[i], collide.SEARCH_RADIUS)
        if hit is None or not knee_region[skin_ids[hit[0]]]:
            continue
        nearest = hit[0]
        signed = collide._signed(pre[i], surface, nearest)
        correction = float(np.dot(post[i] - pre[i], surface.normals[nearest]))
        pre_near_gaps.append(signed)
        # This is only evidence of a frame-local knee-region correction,
        # not an impulse, friction measurement or continuous contact event.
        if signed < collide.BODY_CLEARANCE and correction > 1e-6:
            contacts.append(correction)
    near_inside, near_worst = collide.penetration_stats(post[np.concatenate([ki, hi])], surface, 0.0)
    tris = frame["indices"].reshape(-1, 3)
    edges = np.unique(np.sort(np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]]), axis=1), axis=0)
    rest_length = np.linalg.norm(rest[edges[:, 1]] - rest[edges[:, 0]], axis=1)
    posed_length = np.linalg.norm(post[edges[:, 1]] - post[edges[:, 0]], axis=1)
    valid = rest_length > 1e-8
    stretch = posed_length[valid] / rest_length[valid]

    pre_local = _local(frame, pre)
    post_local = _local(frame, post)
    return {
        "time_s": round(frame["time"], 9), "knee_flex_deg": frame["knee_flex"],
        "knee_local_forward_m": float(_local(frame, frame["knee"])[2]),
        "knee_cloth_pre_forward_m": float(np.median(pre_local[ki, 2])),
        "knee_cloth_post_forward_m": float(np.median(post_local[ki, 2])),
        "hem_pre_forward_m": float(np.median(pre_local[hi, 2])),
        "hem_post_forward_m": float(np.median(post_local[hi, 2])),
        "hem_solver_forward_m": float(np.median(post_local[hi, 2] - pre_local[hi, 2])),
        "knee_nearby_candidates": len(pre_near_gaps),
        "knee_nearby_min_pre_gap_m": min(pre_near_gaps) if pre_near_gaps else None,
        "knee_contact_correction_candidates": len(contacts),
        "knee_contact_mean_normal_correction_m": float(np.mean(contacts)) if contacts else 0.0,
        "min_source_gap_pre_m": float(source_pre.min()),
        "min_source_gap_post_m": float(source_post.min()),
        "source_gap_below_existing_shell_gate": int(np.count_nonzero(source_post < collide.BODY_CLEARANCE - 1e-4)),
        "knee_hem_nearest_negative_count": near_inside,
        "knee_hem_worst_sampled_gap_m": near_worst,
        "edge_length_ratio_max": float(stretch.max()) if stretch.size else None,
        "edge_length_ratio_p95": float(np.percentile(stretch, 95)) if stretch.size else None,
        "degenerate_rest_edges": int(np.count_nonzero(~valid)),
        "wind_force": [float(x) for x in frame["wind"]],
    }


def _timing(rows):
    active = [i for i, row in enumerate(rows) if row["knee_contact_correction_candidates"]]
    contact_peak = max(active, key=lambda i: rows[i]["knee_contact_mean_normal_correction_m"]) if active else None
    result = {
        "first_candidate_contact_s": rows[active[0]]["time_s"] if active else None,
        "candidate_contact_peak_s": rows[contact_peak]["time_s"] if contact_peak is not None else None,
    }
    for name in ("hem_post_forward_m", "hem_solver_forward_m"):
        values = np.asarray([row[name] for row in rows])
        offsets = np.abs(values - values[0])
        peak = int(np.argmax(offsets))
        # A boundary peak, no contact, or no measurable change cannot identify
        # a lag. A finite number here is descriptive correlation, not causality.
        if contact_peak is None or contact_peak in (0, len(rows) - 1) or peak in (0, len(rows) - 1) or offsets[peak] <= 1e-6:
            result[name + "_peak_lag_s"] = None
        else:
            result[name + "_peak_lag_s"] = rows[peak]["time_s"] - rows[contact_peak]["time_s"]
        result[name + "_max_change_m"] = float(offsets.max())
    return result


def _compare_same_time(reference, observed, hem_ids, label):
    shared = np.intersect1d(reference["sources"], observed["sources"])
    assert shared.size
    a, b = _locations(reference, shared), _locations(observed, shared)
    ref_world, obs_world = reference["post"][a], observed["post"][b]
    ref_local, obs_local = _local(reference, ref_world), _local(observed, obs_world)
    tracked = np.intersect1d(shared, hem_ids)
    ah, bh = _locations(reference, tracked), _locations(observed, tracked)
    hem_difference = np.linalg.norm(
        _local(reference, reference["post"][ah]) - _local(observed, observed["post"][bh]), axis=1
    )
    return {
        "query_order": label, "same_source_order": bool(np.array_equal(reference["sources"], observed["sources"])),
        "common_sources": int(shared.size), "common_hem_sources": int(tracked.size),
        "world_bytes_equal": ref_world.tobytes() == obs_world.tobytes(),
        "world_max_difference_m": float(np.linalg.norm(ref_world - obs_world, axis=1).max()),
        "pelvis_local_max_difference_m": float(np.linalg.norm(ref_local - obs_local, axis=1).max()),
        "pelvis_local_hem_max_difference_m": float(hem_difference.max()) if hem_difference.size else None,
        "pelvis_world_difference_m": float(np.linalg.norm(reference["hip"] - observed["hip"])),
        "wind_force_difference": float(np.linalg.norm(reference["wind"] - observed["wind"])),
    }


def _make_scene(fps):
    scene = load_scene(ROOT / "presets" / "studio_turntable.json")
    scene["character"]["outfit"] = "greek_chiton"
    scene["character"]["id"] = "hem-motion-observation"
    scene["character"]["placement"] = {"x": 0, "z": 0, "yaw_deg": 0}
    scene["character"]["wardrobe"] = {
        **(scene["character"].get("wardrobe") or {}),
        "hem_length": 0.88, "modesty_mode": "youtube_safe", "safe_mode": "youtube_safe",
    }
    scene["animation"].update({"clip": "walk", "fps": fps, "sequence": [], "pose_keys": []})
    scene["animation"].pop("motion_source", None)
    scene["wind"] = {"direction_deg": 0, "strength": 0, "gust": 0, "turbulence": 0}
    return scene


def _track_sources(frames):
    asset = frames[0]["asset"]
    manifest = asset["manifest"]
    assert (manifest["vertexCount"], manifest["triangleCount"], manifest["jointCount"]) == (37105, 74000, 64)
    assert manifest.get("sourceWeightsSha256") == OFFICIAL_DIGEST
    bind = asset["positions"]
    knee_bind = asset["joint_bind"][manifest["jointNames"].index("left_knee")]
    knee_region = (bind[:, 0] > 0.015) & (np.linalg.norm(bind - knee_bind, axis=1) <= 0.14) & asset["masks"]["skin"]
    common = frames[0]["sources"]
    for frame in frames[1:]:
        common = np.intersect1d(common, frame["sources"])
    left = common[bind[common, 0] > 0.015]
    knee_ids = left[knee_region[left]]
    assert len(left)
    hem_bind_y = float(bind[left, 1].min())
    hem_ids = left[bind[left, 1] <= hem_bind_y + 0.08]
    assert len(knee_ids) >= 3 and len(hem_ids) >= 3, "Insufficient stable tracked knee or hem source IDs"
    return common, knee_ids, hem_ids, knee_region, hem_bind_y


def test_observe_current_real_hem_motion(monkeypatch, capsys):
    fps = int(os.environ.get("MORPHSTAGE_HEM_FPS", "24"))
    assert fps in (24, 30, 60)
    times = [tick / 120 for tick in range(60, 121, 120 // fps)]
    scene = _make_scene(fps)

    with monkeypatch.context() as patch:
        # Isolate the actual runtime's sampled state for this experiment.
        # Reproduce the legacy source-shell baseline; the actual independent
        # lower cloth has no corresponding leg source IDs and needs its own solver diagnostic.
        patch.setattr(wardrobe, "CHITON_LOWER_EXPERIMENT", False)
        patch.setattr(character, "_WIND_STATE", {})
        patch.setattr(plant, "_STATE", {})
        frames = [_sample(scene, t, patch) for t in times]
        common, knee_ids, hem_ids, knee_region, hem_bind_y = _track_sources(frames)
        rows = [_row(frame, knee_ids, hem_ids, knee_region) for frame in frames]

        target = min(range(len(times)), key=lambda i: abs(times[i] - 0.82))
        t = times[target]
        comparisons = []
        # Actual backward seek from the end of the sample window, then repeat.
        for label in ("backward_seek", "repeat_same_time"):
            comparisons.append(_compare_same_time(frames[target], _sample(scene, t, patch), hem_ids, label))
        character._WIND_STATE.clear()
        plant._STATE.clear()
        comparisons.append(_compare_same_time(frames[target], _sample(scene, t, patch), hem_ids, "reset_direct_seek"))
        character._WIND_STATE.clear()
        plant._STATE.clear()
        _sample(scene, times[0], patch)
        comparisons.append(_compare_same_time(frames[target], _sample(scene, t, patch), hem_ids, "forward_skip_from_window_start"))

    report = {
        "status": "observation_only_no_acceptance_claim",
        "fixture": "official GNM Body 4.0; legacy Greek source-shell baseline, youtube_safe, walk, fixed placement, wind input zero",
        "sample_fps": fps, "seek_target_s": t,
        "stable_source_count": int(common.size), "left_knee_source_count": int(knee_ids.size),
        "left_hem_source_count": int(hem_ids.size), "left_hem_bind_y_m": hem_bind_y,
        "rows": rows, "timing": _timing(rows), "same_time_queries": comparisons,
        "limits": [
            "Source shell corrections are position projections, not measured contact forces.",
            "Current relative wind can be nonzero despite zero wind input.",
            "Peak lag is descriptive only; a null means this window did not identify an interior peak.",
            "Sampled vertex gaps do not prove continuous triangle collision freedom.",
            "Edge ratios use each frame's generated rest mesh, not an integrated cloth state.",
        ],
    }
    with capsys.disabled():
        print("MORPHSTAGE_HEM_MOTION " + json.dumps(report, allow_nan=False, separators=(",", ":")))
