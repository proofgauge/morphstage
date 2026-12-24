"""Explicit real one-pose contact/strain/hem-preserving relaxation diagnostic."""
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
from lib.chiton_dynamics_experiment import ChitonCloth, BodyTick  # noqa: E402
from lib.chiton_hem_equilibrium_experiment import (  # noqa: E402
    HorizontalRows, coarse_hem_initial, fine_hem_initial, _bilateral_limit,
    _structural, feasibility_report, LOW_TARGET, MIN_HEM_DROP_RATIO,
)
from diagnose_chiton_dynamics import (  # noqa: E402
    _record_actual, _dynamic_result, _coverage, _centered_meshes, _lower,
    _assert_outside_body, _assert_layers, _waist_overlap, _sample_profile,
    _pins, _project, _png,
)


def test_numeric_horizontal_contact_compression_and_hem():
    asset = _sample_profile()
    rest, indices, _, _ = build_chiton_lower(asset, asset["positions"], .12, .4, .02)
    pins = _pins(rest, .9)
    rows = HorizontalRows(rest, indices, rest, pins, rest[pins])
    row = rows.fixed + 2
    i = row * rows.n + 2
    sample = rows.aggregate(np.array([i]), np.array([1.]))
    rows.samples = [sample]
    base = sample[0]
    rows.bound = rows.step_cap = .2
    # Tilted actual gradient reduced to its horizontal component. A pure
    # vertical normal cannot move an XZ-only row and is reported as blocked.
    for normal, expected in (([0, .8, .6], 1), ([0, 1., 0], 0)):
        rows.offset.fill(0)
        surface = collide.SurfaceHash(base[None], np.array([normal], np.float32))
        count, _, _, blocked = rows.project_horizontal(surface, base - 1, base + 1, np.array([False]))
        assert count == expected and blocked == 1 - expected
        assert np.all(rows.offset[:, 1] == 0)
        assert np.all(rows.offset[:rows.fixed] == 0)
        if expected:
            n = surface.normals[0].astype(np.float64)
            n /= np.linalg.norm(n)
            needed = collide.BODY_CLEARANCE - float(np.dot(base - surface.points[0], n))
            np.testing.assert_allclose(rows.offset[row, 2], needed / n[2], rtol=0, atol=1e-10)
    rows.offset.fill(0)
    rows.set_trust({"vertex_worst_m": -.01, "center_worst_m": 0, "edge_worst_m": 0})
    assert rows.bound == 2 * (collide.BODY_CLEARANCE + .01)
    rows._apply(np.array([row]), np.array([[0., 0., 100.]]))
    assert float(np.linalg.norm(rows.offset[row])) <= rows.step_cap + 1e-12
    assert rows.offset[row, 1] == 0

    cloth = ChitonCloth(rest, indices, rest, pins)
    k = next(k for k in np.flatnonzero(_structural(cloth)) if cloth.inv[cloth.i[k]] > 0 and cloth.inv[cloth.j[k]] > 0)
    a, b = cloth.i[k], cloth.j[k]
    cloth.x[b] = cloth.x[a] + (cloth.x[b] - cloth.x[a]) * .5
    before = np.linalg.norm(cloth.x[b] - cloth.x[a]) / cloth.length[k]
    assert before < .92
    _bilateral_limit(cloth, [np.array([k])])
    np.testing.assert_allclose(np.linalg.norm(cloth.x[b] - cloth.x[a]) / cloth.length[k], LOW_TARGET, atol=1e-12)
    np.testing.assert_array_equal(cloth.x[pins], rest[pins])

    # A short hem cannot get a pass just by avoiding the body and remaining
    # finite. Numeric profile only; the surface point is deliberately far.
    cloth = ChitonCloth(rest, indices, rest, pins)
    cloth.x[cloth.hem, 1] += .1
    frame = BodyTick(0, np.array([[9, 9, 9]], np.float32),
                     np.array([[1, 0, 0]], np.float32), np.array([False]),
                     rest[pins], np.zeros(3), np.eye(3))
    report = feasibility_report(cloth, frame, rest)
    assert report["vertex_bad"] == report["center_bad"] == report["edge_bad"] == 0
    assert report["hem_drop_ratio"] < MIN_HEM_DROP_RATIO
    assert not report["material_hem_body_gate"]


def test_actual_frozen_pose_hem_preservation(monkeypatch, capsys):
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
        print("MORPHSTAGE_CHITON_HEM_BODY " + json.dumps(
            {"actual_body_seconds": body_seconds, "pin_shift_m": pin_shift,
             "vertices": len(rest), "pinned": len(pins)}, separators=(",", ":")), flush=True)

    def checkpoint(which):
        def emit(report):
            with capsys.disabled():
                print("MORPHSTAGE_CHITON_HEM_" + which + " " + json.dumps(
                    report, allow_nan=False, separators=(",", ":")), flush=True)
        return emit

    start = time.perf_counter()
    coarse, ch, coarse_ok = coarse_hem_initial(rest, indices, pre, pins, frame, checkpoint("COARSE"))
    coarse_seconds = time.perf_counter() - start
    assert np.isfinite(coarse).all()
    start = time.perf_counter()
    fine, fh, fine_ok = fine_hem_initial(rest, indices, pre, coarse, pins, frame, checkpoint("FINE"))
    fine_seconds = time.perf_counter() - start
    assert np.isfinite(fine).all()
    report = {"coarse_ok": coarse_ok, "fine_ok": fine_ok, "body_seconds": body_seconds,
              "coarse_seconds": coarse_seconds, "fine_seconds": fine_seconds,
              "coarse_final": ch[-1], "fine_final": fh[-1]}
    with capsys.disabled():
        print("MORPHSTAGE_CHITON_HEM_RESULT " + json.dumps(
            report, allow_nan=False, separators=(",", ":")), flush=True)

    shift = np.asarray([frame.hip[0], 0, frame.hip[2]], dtype=np.float32)
    panels = [_project([(2, x.astype(np.float32) - shift, indices, (111, 143, 171))], yaw)
              for x in (pre, old_post, coarse, fine) for yaw in (0, 90)]
    png = base64.b64encode(_png(np.concatenate(panels, axis=1))).decode("ascii")
    assert len(png) <= 180000
    with capsys.disabled():
        print("MORPHSTAGE_CHITON_HEM_CLOTH_ONLY_PNG " + png, flush=True)

    new = _dynamic_result(static, fine)
    gates = {}

    def measure(name, action):
        # Report every independent gate even if another existing pair fails.
        # No failure is ignored for final acceptance.
        try:
            action()
            gates[name] = {"pass": True}
        except AssertionError as exc:
            gates[name] = {"pass": False, "detail": str(exc)}

    measure("baseline_all_body", lambda: _assert_outside_body(static))
    measure("baseline_all_layers", lambda: _assert_layers(static))
    measure("candidate_all_body", lambda: _assert_outside_body(new))
    measure("candidate_all_layers", lambda: _assert_layers(new))
    layers = {layer["name"]: layer for layer in new["layers"]}
    assert {"chiton", "chiton_fold", "belt", "chiton_lower"}.issubset(layers)
    measure("candidate_waist", lambda: _waist_overlap(new["asset"], layers["chiton"],
            layers["chiton_lower"], new["joints"], posed=True))
    coverage = {}
    def coverage_gate():
        retained, contiguous = _coverage(static, new, frame.hip)
        coverage.update(retained=retained, contiguous=contiguous)
        assert min(retained) >= .95 and min(contiguous) >= .95, coverage
    measure("candidate_coverage", coverage_gate)
    gates["candidate_material_body_hem"] = {"pass": bool(fine_ok)}
    with capsys.disabled():
        print("MORPHSTAGE_CHITON_HEM_ALL_GATES " + json.dumps(
            {"gates": gates, "coverage": coverage}, separators=(",", ":")), flush=True)

    assert all(g["pass"] for g in gates.values()), gates
    panels = [_project(_centered_meshes(e, frame.hip), yaw) for e in (static, new) for yaw in (0, 90)]
    safe_png = base64.b64encode(_png(np.concatenate(panels, axis=1))).decode("ascii")
    assert len(safe_png) <= 180000
    with capsys.disabled():
        print("MORPHSTAGE_CHITON_HEM_SAFE_PNG " + safe_png, flush=True)
