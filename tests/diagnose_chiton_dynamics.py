"""Explicit-only actual GNM continuous-chiton dynamics diagnostic.

Not collected by normal pytest. Prepare the official fixed-hash GNM pack first.
Run a one-step budget check before the 60-tick complete experiment:
  MORPHSTAGE_CHITON_DYNAMICS_TICKS=1 python -m pytest tests/diagnose_chiton_dynamics.py -q -s
  python -m pytest tests/diagnose_chiton_dynamics.py -q -s
"""
from __future__ import annotations

import base64
import copy
import json
import os
from pathlib import Path
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib import character, collide, plant  # noqa: E402
from lib.chiton_lower import SPEC, build_chiton_lower  # noqa: E402
from lib.chiton_dynamics_experiment import (  # noqa: E402
    BodyTick, ChitonCloth, ChitonReplay, FLOOR, MAX_ACTIVE_STRETCH, STEP_HZ,
)
from test_chiton_lower import (  # noqa: E402
    _contiguous_profile, _fixture, _garment_mask, _sample_profile, _waist_overlap,
)
from test_cloth_collision import _assert_layers, _assert_outside_body  # noqa: E402
from test_gnm_visual_diagnostic import _meshes, _png, _project  # noqa: E402

ORIGIN_S = .55
COMPLETE_TICKS = 60
OFFICIAL_SHA = "262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"


def _lower(evaluated):
    return next(layer for layer in evaluated["layers"] if layer["name"] == "chiton_lower")


def _pins(rest, hip_bind):
    rows = rest.reshape(SPEC["stacks"] + 1, SPEC["segments"], 3)
    # Every complete row within the existing overlapping waist is supported.
    # The other rows are free and are never overwritten from static skinning.
    supported = rows[:, :, 1].min(axis=1) >= hip_bind - SPEC["upper_overlap_m"]
    supported[0] = True
    prefix = 1
    while prefix < len(supported) and supported[prefix]:
        prefix += 1
    assert prefix < len(supported)
    return np.arange(prefix * SPEC["segments"], dtype=np.int64)


def _record_actual(monkeypatch, max_ticks, selected):
    scene = _fixture("walk")
    scene["character"]["id"] = "actual-chiton-dynamics-replay"
    scene["character"]["placement"] = {"x": 0, "z": 0, "yaw_deg": 0}
    scene["animation"].update({"fps": STEP_HZ, "sequence": [], "pose_keys": []})
    scene["animation"].pop("motion_source", None)
    frames, baseline = [], {}
    original = character.resolve_garment_collisions
    captured = []

    def observe(body, normals, skin, layers, joints, names):
        # Exactly the real evaluator's pre-collision inputs, including its
        # skin collision normals, orientation and planted stance.
        captured.append((body.copy(), normals.copy(), np.asarray(skin).copy()))
        return original(body, normals, skin, layers, joints, names)

    with monkeypatch.context() as patch:
        patch.setattr(character, "_WIND_STATE", {})
        patch.setattr(plant, "_STATE", {})
        patch.setattr(character, "resolve_garment_collisions", observe)
        # This diagnostic owns a canonical interval beginning at 0.55s:
        # no other animation context or render request may sample it.
        for tick in range(max_ticks + 1):
            captured.clear()
            result = character.evaluate_character(scene, ORIGIN_S + tick / STEP_HZ)
            assert len(captured) == 1
            body, normals, skin = captured[0]
            skin = skin.astype(bool)
            np.testing.assert_array_equal(result["body"], body)
            asset = result["asset"]
            names = asset["manifest"]["jointNames"]
            hips = names.index("hips")
            layer = _lower(result)
            assert result["wardrobe"]["modesty_mode"] == "youtube_safe"
            if tick == 0:
                assert asset["manifest"].get("sourceWeightsSha256") == OFFICIAL_SHA
                assert (asset["manifest"]["vertexCount"], asset["manifest"]["triangleCount"],
                        asset["manifest"]["jointCount"]) == (37105, 74000, 64)
                rest, indices, initial = (layer[key].copy() for key in ("positions", "indices", "posed"))
                pins = _pins(rest, float(asset["joint_bind"][hips, 1]))
                bind = asset["positions"]
                knee_mask = np.zeros(len(bind), dtype=bool)
                for name in ("left_knee", "right_knee"):
                    knee_bind = asset["joint_bind"][names.index(name)]
                    knee_mask |= np.linalg.norm(bind - knee_bind, axis=1) <= .14
                knee_mask = knee_mask[skin]
                assert int(knee_mask.sum()) > 12
                source_mask = skin.copy()
            np.testing.assert_array_equal(source_mask, skin)
            np.testing.assert_array_equal(indices, layer["indices"])
            assert layer["positions"].shape == rest.shape
            # Only the complete supported rows are fed to the dynamic solver.
            # Actual free-hem static positions are retained solely in the
            # baseline full-safe geometry selected for matched observations.
            frames.append(BodyTick(
                tick, body[skin].copy(), normals[skin].copy(), knee_mask,
                layer["posed"][pins].copy(), result["joints"][hips].copy(),
                result["rotations"][hips].copy(),
            ))
            if tick in selected:
                baseline[tick] = result
    return (rest, indices, initial, pins), frames, baseline


def _dynamic_result(baseline, positions):
    out = {**baseline, "layers": [
        {**layer, "posed": positions.astype(np.float32, copy=True)}
        if layer["name"] == "chiton_lower" else dict(layer)
        for layer in baseline["layers"]
    ]}
    np.testing.assert_array_equal(out["body"], baseline["body"])
    for old, new in zip(baseline["layers"], out["layers"], strict=True):
        assert old["name"] == new["name"]
        if old["name"] != "chiton_lower":
            np.testing.assert_array_equal(old["posed"], new["posed"])
        np.testing.assert_array_equal(old["indices"], new["indices"])
    return out


def _centered_meshes(evaluated, hip):
    shift = np.asarray([hip[0], 0, hip[2]], dtype=np.float32)
    return [(kind, pts - shift, idx, color) for kind, pts, idx, color in _meshes(evaluated)]


def _coverage(old, new, hip):
    shift = np.asarray([hip[0], 0, hip[2]], dtype=np.float32)
    a, b = _lower(old), _lower(new)
    retained, contiguous = [], []
    for yaw in (0, 90):
        x, y = [_garment_mask(_project([(2, layer["posed"] - shift, layer["indices"],
                                        (111, 143, 171))], yaw)) for layer in (a, b)]
        retained.append(float(np.count_nonzero(x & y)) / int(np.count_nonzero(x)))
        contiguous.append(_contiguous_profile(y))
    return retained, contiguous


def test_numeric_annulus_mass_contact_and_replay():
    # Numeric profile fixture only, not an official model or a human surrogate.
    asset = _sample_profile()
    rest, indices, _si, _sw = build_chiton_lower(asset, asset["positions"], .12, .4, .02)
    pins = _pins(rest, .9)
    # A single inert surface point is far from the cloth. The anchored annulus
    # advances from persistent state under gravity, with no rigged free hem.
    frames = []
    for tick in range(21):
        anchors = rest[pins].copy()
        anchors[:, 2] += .005 * tick / 20
        frames.append(BodyTick(tick, np.array([[9, 9, 9]], np.float32),
                               np.array([[1, 0, 0]], np.float32), np.array([False]),
                               anchors, np.zeros(3), np.eye(3)))
    inputs = (rest, indices, rest, pins)
    replay = ChitonReplay(*inputs, frames)
    expected = replay.at(20)
    assert np.isfinite(expected).all()
    np.testing.assert_array_equal(expected[pins], frames[20].anchored_positions)
    assert not np.array_equal(expected[replay.cloth.free], rest[replay.cloth.free])
    for group in replay.cloth.groups:
        used = np.concatenate((replay.cloth.i[group], replay.cloth.j[group]))
        assert len(np.unique(used)) == len(used)
    each = ChitonReplay(*inputs, frames)
    for tick in range(0, 21, 4):
        out = each.at(tick)
    assert out.tobytes() == expected.tobytes()
    each.at(5)
    assert each.at(20).tobytes() == expected.tobytes()
    out = each.at(20)
    out.fill(-123)
    assert each.at(20).tobytes() == expected.tobytes()

    # Exact one-vertex signed-distance projection against a moving-surface
    # point, separately verifying the knee-ablation diagnostic switch.
    for ignore in (False, True):
        cloth = ChitonCloth(*inputs, ignore_knees=ignore)
        idx = int(cloth.free[0])
        start = cloth.x[idx].copy()
        surface = collide.SurfaceHash(start[None, :], np.array([[0, 0, 1]], np.float32))
        count = cloth._contacts([(np.array([idx]), np.array([1.]))], surface,
                               start - 1, start + 1, np.zeros((1, 3)), np.array([True]))
        assert count == (0 if ignore else 1)
        np.testing.assert_allclose(cloth.x[idx] - start, [0, 0, 0 if ignore else collide.BODY_CLEARANCE],
                                   atol=1e-7, rtol=0)


def test_actual_chiton_dynamics_replay_and_coverage(monkeypatch, capsys):
    max_ticks = int(os.environ.get("MORPHSTAGE_CHITON_DYNAMICS_TICKS", "60"))
    assert max_ticks in (1, 20, COMPLETE_TICKS), "1/20 smoke only; 60 is the complete observation"
    selected = sorted({0, max_ticks // 3, 2 * max_ticks // 3, max_ticks})
    started = time.perf_counter()
    inputs, frames, baseline = _record_actual(monkeypatch, max_ticks, selected)
    body_seconds = time.perf_counter() - started
    selected_positions = {}
    replay = ChitonReplay(*inputs, frames)
    # Counterfactual removes only knee-region contacts. Its body penetrations
    # are never rendered or accepted; all other anchors and physics match.
    control = ChitonReplay(*inputs, frames, ignore_knees=True)
    rows, response = [], []
    solver_start = time.perf_counter()
    for tick, frame in enumerate(frames):
        positions = replay.at(tick)
        off = control.at(tick)
        row = replay.cloth.inspect(frame)
        rows.append(row)
        control_local = (off[control.cloth.hem] - frame.hip) @ frame.hip_rotation
        response.append(row["hem_forward_m"] - float(control_local[:, 2].mean()))
        if tick in selected or tick == 20:
            selected_positions[tick] = positions
    solver_seconds = time.perf_counter() - solver_start
    peaks = [row["knee_projection_m"] for row in rows]
    active = [i for i, row in enumerate(rows) if row["knee_contacts"] > 0]
    contact_peak = int(np.argmax(peaks)) if active else None
    hem_peak = int(np.argmax(np.abs(response)))
    identified = (contact_peak is not None and 0 < contact_peak < max_ticks
                  and 0 < hem_peak < max_ticks and abs(response[hem_peak]) > 1e-6)
    lag = hem_peak - contact_peak if identified else None
    precontact = max((abs(v) for v in response[:active[0]]), default=0.) if active else max(map(abs, response))
    # Bound the public diagnostic: full tick trace consists only of scalar
    # contact/response/stretch data, never the official model arrays.
    report = {
        "status": "unverified_actual_experiment" if max_ticks == COMPLETE_TICKS else "smoke_only",
        "origin_s": ORIGIN_S, "step_hz": STEP_HZ, "ticks": max_ticks,
        "pinned_vertices": len(inputs[3]), "vertices": len(inputs[0]),
        "actual_body_sampling_seconds": body_seconds,
        "contact_and_control_seconds": solver_seconds,
        "cached_input_array_bytes": int(sum(frame.skin_points.nbytes + frame.skin_normals.nbytes +
                                            frame.anchored_positions.nbytes for frame in frames)),
        "maximum_vertex_bad": max(row["vertex_bad"] for row in rows),
        "maximum_center_bad": max(row["center_bad"] for row in rows),
        "maximum_edge_bad": max(row["edge_bad"] for row in rows),
        "worst_sampled_gap_m": min(min(row["vertex_worst_m"], row["center_worst_m"],
                                       row["edge_worst_m"]) for row in rows),
        "maximum_pin_error_m": max(row["pin_error_m"] for row in rows),
        "maximum_active_edge_stretch": max(row["maximum_active_edge_stretch"] for row in rows),
        "minimum_triangle_area_m2": min(row["minimum_triangle_area_m2"] for row in rows),
        "first_knee_contact_tick": active[0] if active else None,
        "knee_projection_peak_tick": contact_peak,
        "hem_response_peak_tick": hem_peak if identified else None,
        "peak_abs_hem_response_m": float(max(map(abs, response))),
        "pre_knee_contact_difference_m": float(precontact),
        "peak_lag_ticks": lag,
        "trace_columns": ["tick", "knee_projection_m", "hem_response_m", "body_bad", "stretch"],
        "trace": [[row["tick"], round(row["knee_projection_m"], 8), round(val, 8),
                   row["vertex_bad"] + row["center_bad"] + row["edge_bad"],
                   round(row["maximum_active_edge_stretch"], 7)] for row, val in zip(rows, response, strict=True)],
    }
    try:
        import resource
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        report["process_peak_rss_bytes"] = int(rss if sys.platform == "darwin" else rss * 1024)
    except ImportError:
        report["process_peak_rss_bytes"] = None
    payload = json.dumps(report, allow_nan=False, separators=(",", ":"))
    assert len(payload) <= 16000
    with capsys.disabled():
        print("MORPHSTAGE_ACTUAL_CHITON_DYNAMICS " + payload)

    assert all(row["finite"] for row in rows)
    assert report["maximum_pin_error_m"] == 0
    assert report["maximum_active_edge_stretch"] <= MAX_ACTIVE_STRETCH
    assert report["minimum_triangle_area_m2"] > 1e-8
    assert all(row["minimum_y_m"] >= FLOOR - 1e-6 for row in rows)
    assert report["maximum_vertex_bad"] == report["maximum_center_bad"] == report["maximum_edge_bad"] == 0

    # Non-destructive full safe scene gate. No control/failed coverage image.
    before_panels, after_panels, coverage = [], [], []
    for tick in selected:
        old = baseline[tick]
        new = _dynamic_result(old, selected_positions[tick])
        _assert_outside_body(new)
        _assert_layers(new)
        layers = {layer["name"]: layer for layer in new["layers"]}
        assert {"chiton", "chiton_fold", "belt", "chiton_lower"}.issubset(layers)
        _waist_overlap(new["asset"], layers["chiton"], layers["chiton_lower"], new["joints"], posed=True)
        kept, contiguous = _coverage(old, new, frames[tick].hip)
        coverage.append({"tick": tick, "old_lower_retained": kept, "new_contiguous": contiguous})
        assert min(kept) >= .95 and min(contiguous) >= .95, coverage[-1]
        before_panels.append(_project(_centered_meshes(old, frames[tick].hip), 90))
        after_panels.append(_project(_centered_meshes(new, frames[tick].hip), 90))
    png = base64.b64encode(_png(np.concatenate((np.concatenate(before_panels, axis=1),
                                               np.concatenate(after_panels, axis=1)), axis=0))).decode("ascii")
    assert len(png) <= 180000
    with capsys.disabled():
        print("MORPHSTAGE_ACTUAL_CHITON_COVERAGE " + json.dumps(coverage, separators=(",", ":")))
        print("MORPHSTAGE_ACTUAL_CHITON_COMPARISON_PNG " + png)

    if max_ticks != COMPLETE_TICKS:
        return  # clearly labeled smoke; not an acceptance decision
    replay_start = time.perf_counter()
    expected = selected_positions[20].tobytes()
    for fps in (24, 30, 60):
        other = ChitonReplay(*inputs, frames)
        for tick in range(0, 21, STEP_HZ // fps):
            snapshot = other.at(tick)
        assert snapshot.tobytes() == expected
    assert replay.at(20).tobytes() == expected  # backward from full trace
    repeated = replay.at(20)
    repeated.fill(-123)
    assert replay.at(20).tobytes() == expected
    with capsys.disabled():
        print("MORPHSTAGE_ACTUAL_CHITON_REPLAY " + json.dumps(
            {"target_tick": 20, "rates": [24, 30, 60], "same_bytes": True,
             "replay_seconds": time.perf_counter() - replay_start}))
    assert active, "No actual knee contact; cannot infer delayed hem response"
    assert precontact <= .0002
    assert max(map(abs, response)) >= .006
    assert lag is not None and 2 <= lag <= 18, "Actual knee-projection/hem response peak delay not identified within target"
