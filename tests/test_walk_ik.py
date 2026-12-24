"""Shared synthetic contact/IK contract; never a real human substitute."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib.walk_ik import foot_geometry, plan_foot, solve_two_bone, solve_walk  # noqa: E402

FIXTURE = json.loads((ROOT / "tests/fixtures/walk_ik.json").read_text(encoding="utf-8"))
PERIOD, STEP, FLOOR = (FIXTURE[name] for name in ("period", "step", "floor"))


def _legs():
    return {side: foot_geometry(**FIXTURE[side]) for side in ("left", "right")}


def test_exact_two_bone_and_explicit_unreachable():
    f = FIXTURE["ik"]
    k, flex = solve_two_bone(f["hip"], f["ankle"], f["upper"], f["lower"])
    np.testing.assert_allclose(k, f["expected_knee"], atol=1e-9)
    assert 0 < flex < 150
    with pytest.raises(ValueError, match="Unreachable"):
        solve_two_bone(f["hip"], f["unreachable"], f["upper"], f["lower"])
    with pytest.raises(ValueError, match="Degenerate"):
        solve_two_bone(f["hip"], f["ankle"], f["upper"], f["lower"], pole=(0, -1, 0))
    with pytest.raises(ValueError, match="Unreachable"):
        solve_walk(_legs(), 0, step=2)


def test_phase_anchoring_roll_swing_and_joint_lengths():
    legs = _legs()
    g = legs["left"]
    start = plan_foot(g, 0, "left")
    flat = plan_foot(g, PERIOD*.25, "left")
    late = plan_foot(g, PERIOD*.55, "left")
    swing = plan_foot(g, PERIOD*.8, "left")
    following = plan_foot(g, PERIOD, "left")
    np.testing.assert_allclose(start["target"], [0.1, FLOOR, 0.21], atol=1e-9)
    assert start["contact"] == "heel" and start["landmarks"]["toe"][1] > FLOOR
    np.testing.assert_allclose(flat["landmarks"]["heel"][1], FLOOR, atol=1e-9)
    np.testing.assert_allclose(flat["landmarks"]["toe"][1], FLOOR, atol=1e-9)
    np.testing.assert_allclose(late["target"], [0.1, FLOOR, 0.47], atol=1e-9)
    np.testing.assert_allclose(late["landmarks"]["toe"], late["target"], atol=1e-9)
    assert late["landmarks"]["heel"][1] > FLOOR and late["toe_relative_angle"] < 0
    assert swing["contact"] is None and min(v[1] for v in swing["landmarks"].values()) >= FLOOR+.045-1e-9
    np.testing.assert_allclose(following["target"]-start["target"], [0,0,2*STEP], atol=1e-9)
    _, both = solve_walk(legs, PERIOD*.05)
    assert both["left"]["contact"] == "heel" and both["right"]["contact"] == "toe"
    for u in FIXTURE["phases"]:
        root, solved = solve_walk(legs, PERIOD*u)
        assert np.isfinite(root).all()
        for side, p in solved.items():
            a, b = legs[side]["lengths"]
            assert np.linalg.norm(p["knee"]-p["hip"]) == pytest.approx(a, abs=1e-9)
            assert np.linalg.norm(p["ankle"]-p["knee"]) == pytest.approx(b, abs=1e-9)
            np.testing.assert_allclose(p["upper_rotation"]@(legs[side]["knee"]-legs[side]["hip"]), p["knee"]-p["hip"], atol=1e-8)
            np.testing.assert_allclose(p["lower_rotation"]@(legs[side]["ankle"]-legs[side]["knee"]), p["ankle"]-p["knee"], atol=1e-8)
            if p["contact"]:
                np.testing.assert_allclose(p["landmarks"][p["contact"]], p["target"], atol=1e-9)


def test_scheduled_contact_is_order_independent_and_continuous():
    legs = _legs()
    t = 0.83
    root, solved = solve_walk(legs, t)
    solve_walk(legs, 5.0)
    solve_walk(legs, 0.0)
    repeat, other = solve_walk(legs, t)
    np.testing.assert_array_equal(root, repeat)
    for side in ("left", "right"):
        np.testing.assert_array_equal(solved[side]["ankle"], other[side]["ankle"])
        np.testing.assert_array_equal(solved[side]["knee"], other[side]["knee"])
    for u in (.10, .42, .60, 1.0):
        a = plan_foot(legs["left"], PERIOD*(u-1e-5), "left")
        b = plan_foot(legs["left"], PERIOD*(u+1e-5), "left")
        assert np.linalg.norm(a["ankle"]-b["ankle"]) < 1e-4


def test_weighted_contact_callback_converges_and_keeps_fixed_targets():
    from lib.walk_ik_contact import solve_weighted_contacts
    legs = _legs()
    order = ("heel", "forefoot", "toe")
    # Independent, deterministic measurement perturbations stand in for the
    # sole's real vertex callback, not for a human mesh.
    perturb = np.array([[.003,-.002,0.], [0.,-.0005,0.], [-.002,-.001,0.]])
    reference = {side: np.stack([g["heel"],g["forefoot"],g["toe_tip"]])+perturb
                 for side,g in legs.items()}

    def evaluate(root, solved):
        return {side:np.stack([q["landmarks"][name] for name in order])+perturb
                for side,q in solved.items()}

    for phase in (0., .05, .25, .55, .60, .8, 1.):
        _, _, posed, contacts, info = solve_weighted_contacts(legs, PERIOD*phase, reference,evaluate)
        assert info["residual_m"]<=1e-6
        for side,c in contacts.items():
            assert posed[side][:,1].min()>=FLOOR-1e-6
            if c["mode"]:
                np.testing.assert_allclose(c["actual"],c["target"],atol=1e-6)
    _, first, _, _, _ = solve_weighted_contacts(legs,.8,reference,evaluate)
    solve_weighted_contacts(legs,3.,reference,evaluate)
    _, repeat, _, _, _ = solve_weighted_contacts(legs,.8,reference,evaluate)
    for side in legs:
        np.testing.assert_array_equal(first[side]["ankle"],repeat[side]["ankle"])
    with pytest.raises(ValueError,match="did not converge|Unreachable"):
        solve_weighted_contacts(legs,.25,reference,lambda *_: reference)
