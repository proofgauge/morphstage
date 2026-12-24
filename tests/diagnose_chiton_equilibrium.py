"""Explicit one-pose material-feasibility diagnostic; not ordinary CI."""
from __future__ import annotations

import base64
import json
import time
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib import character
from lib.chiton_dynamics_experiment import ChitonCloth, MAX_ACTIVE_STRETCH
from lib.chiton_equilibrium_experiment import settle_initial_chiton, _limit_extension, _limiter_groups, _all_stretch
from diagnose_chiton_dynamics import (
    _record_actual, _dynamic_result, _coverage, _centered_meshes, _lower,
    _assert_outside_body, _assert_layers, _waist_overlap, _sample_profile,
    _pins, _project, _png,
)
from lib.chiton_lower import build_chiton_lower


def test_numeric_extension_limiter():
    asset = _sample_profile()
    rest, indices, _, _ = build_chiton_lower(asset, asset["positions"], .12, .4, .02)
    pins = _pins(rest, .9)
    cloth = ChitonCloth(rest, indices, rest, pins)
    groups, tracked = _limiter_groups(cloth)
    initial_pins = cloth.x[pins].copy()
    cloth.x[cloth.free[len(cloth.free) // 2], 2] += .08
    before = _all_stretch(cloth, tracked)
    assert before > MAX_ACTIVE_STRETCH
    for _ in range(4):
        _limit_extension(cloth, groups)
    assert _all_stretch(cloth, tracked) < before
    np.testing.assert_array_equal(cloth.x[pins], initial_pins)


def test_actual_frozen_pose_equilibrium(monkeypatch, capsys):
    """One actual full body evaluation, no temporal loop or render bypass."""
    captured = []
    original = character.resolve_garment_collisions

    def observe(body, normals, skin, layers, joints, names):
        pre = next(layer for layer in layers if layer["name"] == "chiton_lower")
        captured.append((pre["posed"].copy(), pre["positions"].copy(), pre["indices"].copy()))
        return original(body, normals, skin, layers, joints, names)

    start = time.perf_counter()
    with monkeypatch.context() as patch:
        patch.setattr(character, "resolve_garment_collisions", observe)
        inputs, frames, baseline = _record_actual(patch, 0, {0})
    body_seconds = time.perf_counter() - start
    assert len(captured) == 1
    pre, material, pre_indices = captured[0]
    rest, indices, _distorted_post, pins = inputs
    np.testing.assert_array_equal(material, rest)
    np.testing.assert_array_equal(pre_indices, indices)
    static = baseline[0]
    frame = frames[0]
    pin_shift = float(np.linalg.norm(pre[pins] - frame.anchored_positions, axis=1).max())
    with capsys.disabled():
        print("MORPHSTAGE_CHITON_EQUILIBRIUM_BODY " + json.dumps(
            {"actual_body_seconds": body_seconds, "pin_shift_m": pin_shift,
             "vertices": len(rest), "pinned": len(pins)}, separators=(",", ":")), flush=True)

    def checkpoint(row):
        with capsys.disabled():
            print("MORPHSTAGE_CHITON_EQUILIBRIUM_CHECKPOINT " + json.dumps(
                row, allow_nan=False, separators=(",", ":")), flush=True)

    start = time.perf_counter()
    positions, history, feasible = settle_initial_chiton(rest, indices, pre, pins, frame, checkpoint)
    seconds = time.perf_counter() - start
    final = history[-1]
    with capsys.disabled():
        print("MORPHSTAGE_CHITON_EQUILIBRIUM_RESULT " + json.dumps(
            {"feasible": feasible, "equilibrium_seconds": seconds,
             "body_seconds": body_seconds, "sweeps": final["sweep"], "final": final},
            allow_nan=False, separators=(",", ":")), flush=True)

    # Lower garment only, never the penetrated pre-state/control on a person.
    shift = np.asarray([frame.hip[0], 0, frame.hip[2]], dtype=np.float32)
    static_positions = _lower(static)["posed"]
    panels = [_project([(2, x.astype(np.float32) - shift, indices, (111, 143, 171))], yaw)
              for x in (pre, static_positions, positions) for yaw in (0, 90)]
    png = base64.b64encode(_png(np.concatenate(panels, axis=1))).decode("ascii")
    assert len(png) <= 180000
    with capsys.disabled():
        print("MORPHSTAGE_CHITON_EQUILIBRIUM_CLOTH_ONLY_PNG " + png, flush=True)
    assert feasible, "Material strain and actual sampled body contacts are not jointly feasible under this bounded relaxation"

    # Only after BOTH material and body tests are satisfied, compare all
    # existing full safe garment gates at that exact same real pose.
    new = _dynamic_result(static, positions)
    _assert_outside_body(new)
    _assert_layers(new)
    layers = {layer["name"]: layer for layer in new["layers"]}
    assert {"chiton", "chiton_fold", "belt", "chiton_lower"}.issubset(layers)
    _waist_overlap(new["asset"], layers["chiton"], layers["chiton_lower"], new["joints"], posed=True)
    retained, contiguous = _coverage(static, new, frame.hip)
    assert min(retained) >= .95 and min(contiguous) >= .95, (retained, contiguous)
    panels = [_project(_centered_meshes(e, frame.hip), yaw) for e in (static, new) for yaw in (0, 90)]
    safe_png = base64.b64encode(_png(np.concatenate(panels, axis=1))).decode("ascii")
    assert len(safe_png) <= 180000
    with capsys.disabled():
        print("MORPHSTAGE_CHITON_EQUILIBRIUM_COVERAGE " + json.dumps(
            {"retained": retained, "contiguous": contiguous}, separators=(",", ":")), flush=True)
        print("MORPHSTAGE_CHITON_EQUILIBRIUM_SAFE_PNG " + safe_png, flush=True)
