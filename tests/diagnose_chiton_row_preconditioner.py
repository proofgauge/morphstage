"""Explicit numeric and single-real-pose coarse-to-fine initialization trial."""
from __future__ import annotations

import base64
import json
from pathlib import Path
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib import character, collide  # noqa: E402
from lib.chiton_lower import build_chiton_lower  # noqa: E402
from lib.chiton_equilibrium_experiment import _all_stretch, settle_initial_chiton  # noqa: E402
from lib.chiton_row_preconditioner import ChitonRowPreconditioner, coarse_initial_chiton  # noqa: E402
from diagnose_chiton_dynamics import (  # noqa: E402
    _record_actual, _dynamic_result, _coverage, _centered_meshes, _lower,
    _assert_outside_body, _assert_layers, _waist_overlap, _sample_profile,
    _pins, _project, _png,
)


def test_numeric_row_mass_contact_and_extension():
    # Existing numeric profile, not a body asset or replacement GNM.
    asset = _sample_profile()
    rest, indices, _, _ = build_chiton_lower(asset, asset["positions"], .12, .4, .02)
    pins = _pins(rest, .9)
    row = ChitonRowPreconditioner(rest, indices, rest, pins, rest[pins])
    r = row.fixed + 2
    i, j = r * row.n + 3, (r + 1) * row.n + 3
    for ids, weights in ((np.array([i]), np.array([1.])), (np.array([i, j]), np.array([.5, .5]))):
        row.offset.fill(0)
        base, rows, coeff, mass, denom = row.aggregate(ids, weights)
        surface = collide.SurfaceHash(base[None], np.array([[0, 0, 1]], np.float32))
        count, _, _ = row.project_contacts([(base, rows, coeff, mass, denom)], surface,
                                          base - 1, base + 1, np.array([False]))
        assert count == 1
        initial_gap = float(base[2] - surface.points[0, 2])
        expected = mass * coeff * (collide.BODY_CLEARANCE - initial_gap) / denom
        np.testing.assert_allclose(row.offset[rows, 2], expected, rtol=0, atol=1e-10)
        assert np.all(row.offset[:row.fixed] == 0)
        x = row.positions()
        np.testing.assert_allclose(x - row.base, row.offset[row.row_of], rtol=0, atol=1e-14)
        rings, old_rings = x.reshape(row.rows, row.n, 3), row.base.reshape(row.rows, row.n, 3)
        np.testing.assert_allclose(
            np.linalg.norm(rings - np.roll(rings, 1, axis=1), axis=2),
            np.linalg.norm(old_rings - np.roll(old_rings, 1, axis=1), axis=2), rtol=0, atol=1e-12)
    row.offset.fill(0)
    row.offset[r, 2] += .12
    row.cloth.x = row.positions()
    before = _all_stretch(row.cloth, row.tracked)
    assert before > 1.08
    for _ in range(6):
        row.limit_extension()
        row.limit_extension(reverse=True)
    row.cloth.x = row.positions()
    assert _all_stretch(row.cloth, row.tracked) < before
    assert np.all(row.offset[:row.fixed] == 0)


def test_actual_frozen_pose_coarse_then_fine(monkeypatch, capsys):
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
    rest, indices, old_post, pins = inputs
    np.testing.assert_array_equal(material, rest)
    np.testing.assert_array_equal(pre_indices, indices)
    static, frame = baseline[0], frames[0]
    pin_shift = float(np.linalg.norm(pre[pins] - frame.anchored_positions, axis=1).max())
    with capsys.disabled():
        print("MORPHSTAGE_CHITON_ROW_BODY " + json.dumps(
            {"actual_body_seconds": body_seconds, "pin_shift_m": pin_shift,
             "vertices": len(rest), "pinned": len(pins)}, separators=(",", ":")), flush=True)

    def checkpoint(which):
        def emit(report):
            with capsys.disabled():
                print("MORPHSTAGE_CHITON_ROW_" + which + " " + json.dumps(
                    report, allow_nan=False, separators=(",", ":")), flush=True)
        return emit

    start = time.perf_counter()
    coarse, ch, coarse_ok = coarse_initial_chiton(rest, indices, pre, pins, frame, checkpoint("COARSE"))
    coarse_seconds = time.perf_counter() - start
    assert np.isfinite(coarse).all(), "Nonfinite coarse preconditioner"
    start = time.perf_counter()
    # The original REST is still passed; the coarse result is only a starting
    # position guess. The fine solver may move every free vertex independently.
    fine, fh, fine_ok = settle_initial_chiton(rest, indices, coarse, pins, frame, checkpoint("FINE"))
    fine_seconds = time.perf_counter() - start
    report = {
        "coarse_ok": coarse_ok, "fine_ok": fine_ok,
        "body_seconds": body_seconds, "coarse_seconds": coarse_seconds, "fine_seconds": fine_seconds,
        "coarse_final": ch[-1], "fine_final": fh[-1],
        "coarse_max_displacement_from_original_pre_m": float(np.linalg.norm(coarse - pre, axis=1).max()),
        "fine_max_displacement_from_original_pre_m": float(np.linalg.norm(fine - pre, axis=1).max()),
    }
    with capsys.disabled():
        print("MORPHSTAGE_CHITON_ROW_RESULT " + json.dumps(report, allow_nan=False, separators=(",", ":")), flush=True)

    shift = np.asarray([frame.hip[0], 0, frame.hip[2]], dtype=np.float32)
    panels = [_project([(2, x.astype(np.float32) - shift, indices, (111, 143, 171))], yaw)
              for x in (pre, old_post, coarse, fine) for yaw in (0, 90)]
    cloth_png = base64.b64encode(_png(np.concatenate(panels, axis=1))).decode("ascii")
    assert len(cloth_png) <= 180000
    with capsys.disabled():
        print("MORPHSTAGE_CHITON_ROW_CLOTH_ONLY_PNG " + cloth_png, flush=True)
    assert fine_ok, "The bounded coarse-to-fine solver failed joint material/contact feasibility"

    new = _dynamic_result(static, fine)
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
        print("MORPHSTAGE_CHITON_ROW_COVERAGE " + json.dumps(
            {"retained": retained, "contiguous": contiguous}, separators=(",", ":")), flush=True)
        print("MORPHSTAGE_CHITON_ROW_SAFE_PNG " + safe_png, flush=True)
