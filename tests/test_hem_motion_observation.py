"""Small real-GNM observation gate, not a cloth-dynamics quality test."""
from __future__ import annotations

import json
import time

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
    scene = _make_scene(24)
    start = time.perf_counter()

    with monkeypatch.context() as patch:
        patch.setattr(character, "_WIND_STATE", {})
        patch.setattr(plant, "_STATE", {})
        frames = [_sample(scene, t, patch) for t in times]
        common, knee_ids, hem_ids, knee_region, hem_bind_y = _track_sources(frames)
        rows = [_row(frame, knee_ids, hem_ids, knee_region) for frame in frames]
        queries = []
        for label in ("backward_seek", "repeat_same_time"):
            queried = _sample(scene, times[target], patch)
            queries.append(_compare_same_time(frames[target], queried, hem_ids, label))

    report = {
        "status": "real_measurements_only_no_motion_quality_pass",
        "fixture": "verified GNM Body 4.0; Greek chiton, youtube_safe, walk, fixed placement, wind input zero",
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
    with capsys.disabled():
        print("MORPHSTAGE_HEM_OBSERVATION_SPARSE " + json.dumps(report, allow_nan=False, separators=(",", ":")))
