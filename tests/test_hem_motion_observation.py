"""Small real-GNM observation gate, not a cloth-dynamics quality test."""
from __future__ import annotations

import base64
import json
import time

import numpy as np

from test_gnm_visual_diagnostic import _meshes, _png, _project
from diagnose_hem_motion import (
    _compare_same_time,
    _make_scene,
    _row,
    _sample,
    _track_sources,
    character,
    plant,
)


def test_collect_sparse_real_hem_observation(monkeypatch, capsys):
    # Five distinct times around the left-knee swing, then a backward seek
    # and repeat at the same time. They are observations, not a simulation
    # step schedule or enough temporal samples to estimate cloth delay.
    ticks = (60, 78, 98, 114, 120)
    times = [tick / 120 for tick in ticks]
    target = ticks.index(98)
    from lib import motion
    scene = _make_scene(24)
    start = time.perf_counter()

    with monkeypatch.context() as patch:
        patch.setattr(character, "_WIND_STATE", {})
        patch.setattr(plant, "_STATE", {})
        # Observe the already accepted normal-walk leg/knee curves while the
        # candidate recovery curves are separately evaluated in their own test.
        patch.setattr(motion, "_WALK_RECOVERY_LEG", motion._WALK_LEG)
        patch.setattr(motion, "_WALK_RECOVERY_KNEE", motion._WALK_KNEE)
        for t in times:
            current = motion.pose_walk(t)
            legacy = motion._gait(t, recovery=False)
            assert current.joints.keys() == legacy.joints.keys()
            for name in current.joints:
                for axis in ("flex", "yaw", "roll"):
                    assert getattr(current.joints[name], axis) == getattr(legacy.joints[name], axis)
            np.testing.assert_array_equal(current.root, legacy.root)
            np.testing.assert_array_equal(current.orient, legacy.orient)
        frames = [_sample(scene, t, patch, retain_visual=True) for t in times]
        common, knee_ids, hem_ids, knee_region, hem_bind_y = _track_sources(frames)
        rows = [_row(frame, knee_ids, hem_ids, knee_region) for frame in frames]
        queries = []
        for label in ("backward_seek", "repeat_same_time"):
            queried = _sample(scene, times[target], patch)
            queries.append(_compare_same_time(frames[target], queried, hem_ids, label))

    report = {
        "status": "real_measurements_only_no_motion_quality_pass",
        "fixture": "verified GNM Body 4.0; Greek chiton, youtube_safe, legacy ordinary-walk leg/knee baseline on integrated current solver, fixed placement, wind input zero",
        "sample_ticks_at_120_hz": ticks, "evaluation_count": 7,
        "elapsed_seconds": time.perf_counter() - start,
        "stable_source_count": int(common.size), "left_knee_source_count": int(knee_ids.size),
        "left_hem_source_count": int(hem_ids.size), "left_hem_bind_y_m": hem_bind_y,
        "samples": rows, "same_time_queries": queries,
        "limits": [
            "Sparse sample times cannot estimate hem lag or establish temporal/FPS invariance.",
            "Candidate contact corrections are not measured impulses or friction.",
            "Sampled gaps and edge ratios are observations, not proof of continuous collision freedom.",
            "Existing complete geometry/cloth acceptance tests remain separate and unchanged.",
        ],
    }
    # Finite, bounded, reproducible observation data are the only acceptance
    # of this collection test. Never interpret it as the motion quality gate.
    encoded = json.dumps(report, allow_nan=False, separators=(",", ":"))
    assert len(encoded) <= 16_384
    # Real sparse side snapshots of the five already evaluated safe outfits,
    # using the same 2 m aperture. Horizontal camera follows the hip; ground Y
    # remains fixed. This is neither dense animation nor a coverage guarantee.
    panels = []
    for frame in frames:
        evaluated = frame["visual"]
        assert evaluated["wardrobe"]["modesty_mode"] == "youtube_safe"
        assert {"chiton", "chiton_fold", "belt"}.issubset({layer["name"] for layer in evaluated["layers"]})
        offset = frame["hip"].copy()
        offset[1] = 0
        meshes = [(label, positions - offset, indices, color)
                  for label, positions, indices, color in _meshes(evaluated)]
        panels.append(_project(meshes, 90))
    png = base64.b64encode(_png(np.concatenate(panels, axis=1))).decode("ascii")
    assert len(png) <= 180_000
    with capsys.disabled():
        print("MORPHSTAGE_HEM_OBSERVATION_SPARSE " + encoded)
        print("MORPHSTAGE_HEM_SIDE_SNAPSHOTS_PNG " + png)
