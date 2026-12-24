"""Ordinary-walk candidate contract and real, paired foot-trajectory gate."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib import motion  # noqa: E402
from lib.gnm_io import apply_morphs, load_gnm_asset  # noqa: E402
from lib.lbs import linear_blend_skin  # noqa: E402
from lib.plant import foot_masks, plant_locomotion, reset_locomotion, shift_xyz, stance_side  # noqa: E402


# These are proposed engineering gates, not population norms. A failed gate
# rejects the experiment; it is not permission to loosen the test.
SAMPLES_PER_CYCLE = 60
FLOOR = 0.012


def test_walk_only_changes_hip_and_knee_curves():
    changed = {f"{side}_{part}" for side in ("left", "right") for part in ("leg", "knee")}
    for i in range(2 * SAMPLES_PER_CYCLE + 1):
        t = motion.WALK_PERIOD * i / SAMPLES_PER_CYCLE
        new = motion.evaluate_clip("walk", t)
        old = motion._gait(t, continuous_contact=True)
        alias = motion.evaluate_clip("walk_cycle", t)
        assert new.joints == alias.joints
        assert new.support == old.support == "walk"
        assert new.continuous_contact and alias.continuous_contact
        np.testing.assert_array_equal(new.root, old.root)
        np.testing.assert_array_equal(new.orient, old.orient)
        assert new.expression == old.expression
        assert set(new.joints) == set(old.joints)
        for joint in set(old.joints) - changed:
            assert new.joints[joint] == old.joints[joint]
        half = motion.evaluate_clip("walk", t + motion.WALK_PERIOD / 2)
        for part in ("leg", "knee", "foot", "toe_base"):
            assert new.joints[f"left_{part}"].flex == pytest.approx(half.joints[f"right_{part}"].flex)


@pytest.mark.parametrize("phase,hip,knee", [(0.48, -8, 12), (0.62, -5, 36), (0.76, 18, 58)])
def test_recovery_profile_and_specialized_walk_contract(phase, hip, knee):
    t = motion.WALK_PERIOD * phase
    normal = motion.evaluate_clip("walk", t)
    old = motion._gait(t)
    assert normal.joints["left_leg"].flex == pytest.approx(hip)
    assert normal.joints["left_knee"].flex == pytest.approx(knee)
    for part in ("leg", "knee", "foot", "toe_base"):
        for side in ("left", "right"):
            # Walking with a cane and an explicitly selected limp retain the
            # previous gait base instead of sharing the new experiment.
            cane = motion.evaluate_clip("walk_cane", t)
            direct = motion.evaluate_clip("walk", t, {"limp_side": "left", "limp_bias": 0.0})
            assert cane.joints[f"{side}_{part}"] == old.joints[f"{side}_{part}"]
            assert direct.joints[f"{side}_{part}"].flex == pytest.approx(old.joints[f"{side}_{part}"].flex)
    limp = motion.evaluate_clip("limp", t, {"limp_side": "left", "limp_bias": 0.5})
    assert limp.joints["left_leg"].flex == pytest.approx(old.joints["left_leg"].flex * (1 - 0.58 * 0.5))
    assert limp.joints["left_knee"].flex == pytest.approx(old.joints["left_knee"].flex * (1 - 0.42 * 0.5))
    run = motion.evaluate_clip("run", motion.RUN_PERIOD * 0.74)
    assert run.joints["left_knee"].flex == pytest.approx(88)
    assert run.joints["left_foot"].flex == pytest.approx(-6)


def test_weight_transfer_is_continuous_and_authored_sequence_is_unchanged():
    for boundary in (0.0, 0.5, 1.0):
        before = motion.evaluate_clip("walk", motion.WALK_PERIOD * (boundary - 1e-5))
        after = motion.evaluate_clip("walk", motion.WALK_PERIOD * (boundary + 1e-5))
        assert abs(float(before.root[0] - after.root[0])) < 1e-4
        assert abs(before.joints["hips"].roll - after.joints["hips"].roll) < 0.01
    t = motion.WALK_PERIOD * 0.62
    sequence = motion.evaluate_animation({"sequence": [{"clip": "walk", "duration": 2.0}]}, t)
    legacy = motion._gait(t)
    assert not sequence.continuous_contact
    for part in ("leg", "knee", "foot", "toe_base"):
        assert sequence.joints[f"left_{part}"] == legacy.joints[f"left_{part}"]


def _trace(asset, morphs, monkeypatch, variant, *, cycles=2, samples_per_cycle=SAMPLES_PER_CYCLE, fps=None, skip=None):
    """Evaluate only the actual foot vertices; no wardrobe or substitute mesh."""
    names = asset["manifest"]["jointNames"]
    assert asset["manifest"]["vertexCount"] == 37105
    assert asset["manifest"]["jointCount"] == 64
    assert asset["manifest"].get("sourceWeightsSha256") == "262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
    joint_bind = asset["joint_bind"]
    foot_source = np.flatnonzero(np.logical_or(*foot_masks(asset["positions"])))
    foot_asset = {
        "positions": asset["positions"][foot_source],
        "morphs": {name: values[foot_source] for name, values in asset["morphs"].items()},
        "correctives": {name: values[foot_source] for name, values in asset["correctives"].items()},
    }
    bind = foot_asset["positions"]
    masks = dict(zip(("left", "right"), foot_masks(bind), strict=True))
    hip = names.index("hips")
    parts = {}
    for side, mask in masks.items():
        knee = names.index(f"{side}_knee")
        ankle = names.index(f"{side}_foot")
        toe = names.index(f"{side}_toe_base")
        upper = names.index(f"{side}_leg")
        length = float(np.linalg.norm(joint_bind[upper] - joint_bind[knee]) +
                       np.linalg.norm(joint_bind[knee] - joint_bind[ankle]))
        assert length > 0.2
        # Fixed low bind-space heel/forefoot regions. These are contact
        # proxies, not motion-capture markers or measurements of pressure.
        low = mask & (bind[:, 1] <= float(bind[mask, 1].min()) + 0.04)
        rear_cut, front_cut = np.quantile(bind[low, 2], (0.30, 0.70))
        heel = low & (bind[:, 2] <= rear_cut)
        forefoot = low & (bind[:, 2] >= front_cut)
        assert heel.any() and forefoot.any() and not np.any(heel & forefoot)
        parts[side] = (mask, heel, forefoot, ankle, toe, length)
    key = f"walk-trajectory-{variant}"
    result = {side: [] for side in parts}
    pelvis = []
    reset_locomotion(key)
    if fps is None:
        times = np.arange(cycles * samples_per_cycle + 1, dtype=np.float64) * motion.WALK_PERIOD / samples_per_cycle
    else:
        times = np.arange(int(np.ceil(cycles * motion.WALK_PERIOD * fps)) + 1, dtype=np.float64) / fps
    if skip is not None:
        times = times[(times <= skip[0]) | (times >= skip[1])]
    try:
        with monkeypatch.context() as patch:
            if variant == "legacy":
                patch.setitem(motion.POSE_FNS, "walk", motion._gait)
            elif variant == "contact_only":
                patch.setitem(motion.POSE_FNS, "walk", lambda t: motion._gait(t, continuous_contact=True))
            for i, time_value in enumerate(times):
                t = float(time_value)
                pose = motion.evaluate_animation({"clip": "walk"}, t)
                joints, rotations, _, correctives = motion.solve_pose(asset, pose)
                assert not np.any(pose.orient)
                rest = apply_morphs(foot_asset, morphs, correctives)
                feet = linear_blend_skin(rest, joint_bind, asset["skin_index"][foot_source],
                                         asset["skin_weight"][foot_source], joints, rotations)
                # The renderer's generic floor shift is canceled by the
                # subsequent stance-sole shift for upright walking. Both
                # remain uniform translations across mesh and joints.
                delta = plant_locomotion(feet, bind, pose.support, t, key, continuous=pose.continuous_contact)
                feet = shift_xyz(feet, delta)
                joints = shift_xyz(joints, delta)
                assert np.isfinite(feet).all() and np.isfinite(joints).all()
                pelvis.append(joints[hip].copy())
                for side, (mask, heel, forefoot, ankle, toe, length) in parts.items():
                    if fps is None and skip is None:
                        phase = ((i + (samples_per_cycle // 2 if side == "right" else 0))
                                 % samples_per_cycle) / samples_per_cycle
                    else:
                        phase = (t / motion.WALK_PERIOD + (0.5 if side == "right" else 0.0)) % 1.0
                    result[side].append([
                        phase,
                        float((joints[ankle, 1] - FLOOR) / length),
                        float((joints[ankle, 2] - joints[hip, 2]) / length),
                        float((joints[toe, 1] - FLOOR) / length),
                        float((feet[mask, 1].min() - FLOOR) / length),
                        float((feet[heel, 1].min() - FLOOR) / length),
                        float((feet[forefoot, 1].min() - FLOOR) / length),
                        pose.joints[f"{side}_knee"].flex,
                        float(stance_side("walk", t) == side),
                        float(feet[heel, 0].mean() / length),
                        float(feet[heel, 2].mean() / length),
                        float(feet[forefoot, 0].mean() / length),
                        float(feet[forefoot, 2].mean() / length),
                        float(joints[ankle, 0] / length),
                        float(joints[ankle, 2] / length),
                    ])
    finally:
        reset_locomotion(key)

    mean_length = (parts["left"][-1] + parts["right"][-1]) / 2
    pelvis = np.asarray(pelvis) / mean_length
    if fps is None and skip is None:
        handoffs = np.arange(samples_per_cycle // 2, len(pelvis), samples_per_cycle // 2)
        strides = np.diff(pelvis[::samples_per_cycle, 2])
    else:
        intervals = np.floor(times / motion.WALK_PERIOD * 2).astype(int)
        handoffs = np.flatnonzero(np.diff(intervals)) + 1
        boundaries = np.arange(int(times[-1] / motion.WALK_PERIOD) + 1) * motion.WALK_PERIOD
        strides = np.diff(np.interp(boundaries, times, pelvis[:, 2]))
    jumps = np.linalg.norm(pelvis[handoffs] - pelvis[handoffs - 1], axis=1)
    global_metrics = {
        "normalized_nominal_speed": motion.WALK_STEP / (motion.WALK_PERIOD * 0.5 * mean_length),
        "stride_min": float(strides.min()),
        "stride_max": float(strides.max()),
        "handoff_jump_max": float(jumps.max()),
    }
    return {side: np.asarray(values) for side, values in result.items()}, global_metrics, pelvis, times


def _metrics(samples):
    (phase, ankle_y, ankle_z, toe_y, sole, heel, forefoot, knee, stance,
     heel_x, heel_z, front_x, front_z, ankle_x, ankle_world_z) = samples.T
    trailing = (phase >= 0.50) & (phase <= 0.82) & (ankle_z < 0)
    swing = (phase >= 0.64) & (phase <= 0.96)
    mid_swing = (phase >= 0.70) & (phase <= 0.84)
    contact = (phase >= 0.35) & (phase <= 0.66) & (np.abs(forefoot) <= 0.02)
    primary_stance = stance > 0.5
    dt = motion.WALK_PERIOD / SAMPLES_PER_CYCLE

    def near_contact_speed(x, z, gap):
        active = primary_stance & (np.abs(gap) <= 0.02)
        paired = active[1:] & active[:-1]
        values = np.linalg.norm(np.diff(np.column_stack((x, z)), axis=0), axis=1) / dt
        return int(paired.sum()), float(values[paired].max()) if paired.any() else None

    heel_pairs, heel_speed = near_contact_speed(heel_x, heel_z, heel)
    front_pairs, front_speed = near_contact_speed(front_x, front_z, forefoot)
    ankle_world = np.column_stack((ankle_x, ankle_y, ankle_world_z))
    ankle_speed = np.linalg.norm(np.diff(ankle_world, axis=0), axis=1) / dt
    # Includes the existing root/plant handoff impulse; not a clinical jerk measure.
    ankle_jerk = np.linalg.norm(np.diff(ankle_world, n=3, axis=0), axis=1) / dt**3
    # A natural heel rise is meaningful only while the front of that same
    # foot remains near the floor; it is not the peak height of a swing.
    return {
        "rear_sample_count": int(trailing.sum()),
        "rear_ankle_peak": float(ankle_y[trailing].max()) if trailing.any() else None,
        "rear_ankle_distance": float((-ankle_z[trailing]).max()) if trailing.any() else None,
        "forefoot_contact_count": int(contact.sum()),
        "heel_rise_on_forefoot": float((heel[contact] - forefoot[contact]).max()) if contact.any() else None,
        "last_forefoot_contact_phase": float(phase[contact].max()) if contact.any() else None,
        "sole_min_non_primary": float(sole[~primary_stance].min()),
        "heel_contact_pairs": heel_pairs,
        "forefoot_contact_pairs": front_pairs,
        "heel_contact_speed_max": heel_speed,
        "forefoot_contact_speed_max": front_speed,
        "ankle_world_speed_max": float(ankle_speed.max()),
        "ankle_world_jerk_max": float(ankle_jerk.max()),
        "sole_min_swing": float(sole[swing].min()),
        "sole_min_mid_swing": float(sole[mid_swing].min()),
        "toe_joint_min_mid_swing": float(toe_y[mid_swing].min()),
        "peak_knee": float(knee.max()),
        "stance_gap_max": float(np.abs(sole[stance > 0.5]).max()),
    }


def test_real_walk_recovery_keeps_roll_and_reduces_rear_lift(monkeypatch, capsys):
    asset = load_gnm_asset()
    # Identical default morphs, no user posture/limp/cane, on the same verified
    # GNM surface; use both sides and two cycles, not one flattering frame.
    morphs = json.loads((ROOT / "schema/morphs.json").read_text(encoding="utf-8"))["defaults"]
    old_trace, old_global, _, _ = _trace(asset, morphs, monkeypatch, "legacy")
    contact_trace, contact_global, _, _ = _trace(asset, morphs, monkeypatch, "contact_only")
    new_trace, new_global, _, _ = _trace(asset, morphs, monkeypatch, "combined")
    old = {side: _metrics(samples) for side, samples in old_trace.items()}
    contact = {side: _metrics(samples) for side, samples in contact_trace.items()}
    new = {side: _metrics(samples) for side, samples in new_trace.items()}
    # Bounded actual time series and summary for independent CI review.
    with capsys.disabled():
        print("MORPHSTAGE_WALK_CONTACT_ONLY " + json.dumps({
            "contact_only": contact, "global": contact_global,
            "samples": {side: np.round(values, 5).tolist() for side, values in contact_trace.items()},
        }, allow_nan=False, separators=(",", ":")))
        print("MORPHSTAGE_WALK_RECOVERY " + json.dumps({
            "old": old, "new": new, "old_global": old_global, "new_global": new_global,
            "columns": ["phase", "ankle_y", "ankle_z_from_hips", "toe_y", "sole_gap",
                        "heel_gap", "forefoot_gap", "knee_deg", "primary_stance",
                        "heel_x", "heel_z", "forefoot_x", "forefoot_z", "ankle_x", "ankle_world_z"],
            "old_samples": {side: np.round(values, 5).tolist() for side, values in old_trace.items()},
            "new_samples": {side: np.round(values, 5).tolist() for side, values in new_trace.items()},
        }, allow_nan=False, separators=(",", ":")))
    for side in ("left", "right"):
        a, b = old[side], new[side]
        # A smaller backward ankle lift is an improvement only if the
        # roll through the forefoot and a clean swing are still present.
        assert min(a["rear_sample_count"], b["rear_sample_count"]) >= 4, (side, a, b)
        assert b["rear_ankle_peak"] <= a["rear_ankle_peak"] - 0.015, (side, a, b)
        assert max(0.02, 0.70 * a["rear_ankle_distance"]) <= b["rear_ankle_distance"] <= a["rear_ankle_distance"] + 0.02, (side, a, b)
        assert min(a["forefoot_contact_count"], b["forefoot_contact_count"]) >= 4, (side, a, b)
        assert b["heel_rise_on_forefoot"] >= max(0.015, a["heel_rise_on_forefoot"] - 0.02), (side, a, b)
        assert b["last_forefoot_contact_phase"] >= max(0.50, a["last_forefoot_contact_phase"] - 0.04), (side, a, b)
        assert b["sole_min_non_primary"] >= max(-0.02, a["sole_min_non_primary"] - 0.01), (side, a, b)
        assert b["sole_min_swing"] >= max(-0.02, a["sole_min_swing"] - 0.01), (side, a, b)
        assert b["sole_min_mid_swing"] > 0.004, (side, a, b)
        assert b["toe_joint_min_mid_swing"] >= a["toe_joint_min_mid_swing"] - 0.02, (side, a, b)
        assert b["stance_gap_max"] < 2e-5, (side, a, b)
        for region in ("heel", "forefoot"):
            pairs = f"{region}_contact_pairs"
            speed = f"{region}_contact_speed_max"
            assert min(a[pairs], b[pairs]) >= 2, (side, region, a, b)
            assert b[speed] <= a[speed] + 0.30, (side, region, a, b)
        assert b["ankle_world_speed_max"] <= 1.15 * a["ankle_world_speed_max"], (side, a, b)
        assert b["ankle_world_jerk_max"] <= 1.15 * a["ankle_world_jerk_max"], (side, a, b)
        assert b["peak_knee"] < a["peak_knee"], (side, a, b)
    # The contact-only variant isolates the new root/anchor method from the
    # previously rejected angular change. Its handoff must materially improve.
    assert contact_global["handoff_jump_max"] <= old_global["handoff_jump_max"] - 0.02
    assert new_global["stride_min"] > 0
    assert new_global["stride_min"] >= 0.90 * old_global["stride_min"]
    assert new_global["stride_max"] <= 1.10 * old_global["stride_max"]
    assert new_global["handoff_jump_max"] <= old_global["handoff_jump_max"] + 0.02


def test_real_rolling_contact_does_not_accumulate_stride_drift(monkeypatch, capsys):
    asset = load_gnm_asset()
    morphs = json.loads((ROOT / "schema/morphs.json").read_text(encoding="utf-8"))["defaults"]
    # Eight complete gait cycles on the same exact phase lattice; 24 samples
    # per cycle are sufficient to expose accumulating horizontal corrections.
    # This is not the 24 FPS test below.
    cycles = 8
    phase_samples = 24
    report = {}
    for variant in ("legacy", "contact_only", "combined"):
        _, globals_, pelvis, _ = _trace(
            asset, morphs, monkeypatch, variant, cycles=cycles, samples_per_cycle=phase_samples,
        )
        phase_path = pelvis[::phase_samples]
        displacement = phase_path - phase_path[0]
        strides = np.diff(displacement[:, 2])
        report[variant] = {
            "strides": strides.tolist(),
            "total": float(displacement[-1, 2]),
            "same_phase_lateral": displacement[:, 0].tolist(),
            "same_phase_height": displacement[:, 1].tolist(),
            **globals_,
        }
    with capsys.disabled():
        print("MORPHSTAGE_WALK_LONG_CYCLES " + json.dumps({
            "cycles": cycles, "phase_samples": phase_samples, "results": report,
        }, allow_nan=False, separators=(",", ":")))
    expected = np.asarray(report["legacy"]["strides"])
    assert expected.shape == (cycles,) and np.all(expected > 0)
    for variant in ("contact_only", "combined"):
        actual = np.asarray(report[variant]["strides"])
        assert actual.shape == (cycles,) and np.all(actual > 0), (variant, report)
        # Preserve each measured legacy stride and total advance within the
        # prior 10% comparison gate; do not normalize away accumulated travel.
        assert np.all(np.abs(actual - expected) <= 0.10 * np.abs(expected)), (variant, report)
        assert abs(report[variant]["total"] - report["legacy"]["total"]) <= 0.10 * report["legacy"]["total"], (variant, report)
        assert max(map(abs, report[variant]["same_phase_lateral"])) <= max(map(abs, report["legacy"]["same_phase_lateral"])) + 0.02, (variant, report)


def _compare_sample_times(a, b, times):
    a_feet, _, a_pelvis, a_times = a
    b_feet, _, b_pelvis, b_times = b
    ia = np.searchsorted(a_times + 1e-9, times)
    ib = np.searchsorted(b_times + 1e-9, times)
    np.testing.assert_allclose(a_times[ia], times, atol=1e-8)
    np.testing.assert_allclose(b_times[ib], times, atol=1e-8)
    metrics = {
        "pelvis_world_max": float(np.linalg.norm(a_pelvis[ia] - b_pelvis[ib], axis=1).max()),
        "samples": len(times),
    }
    for side in ("left", "right"):
        # Columns are world ankle X, Y above fixed ground, and world Z, plus
        # the lowest sole height. Each foot is normalized by its bind leg length.
        ankle_a = a_feet[side][np.ix_(ia, [13, 1, 14])]
        ankle_b = b_feet[side][np.ix_(ib, [13, 1, 14])]
        metrics[f"{side}_ankle_world_max"] = float(np.linalg.norm(ankle_a - ankle_b, axis=1).max())
        metrics[f"{side}_sole_gap_max"] = float(np.abs(a_feet[side][ia, 4] - b_feet[side][ib, 4]).max())
    return metrics


def test_real_rolling_contact_matches_common_playback_times(monkeypatch, capsys):
    asset = load_gnm_asset()
    morphs = json.loads((ROOT / "schema/morphs.json").read_text(encoding="utf-8"))["defaults"]
    # Physical 24/30/60 FPS have common timestamps every 1/6 s (not a
    # resampled pose cache). Two full gait cycles fit in this window.
    common = np.arange(13, dtype=np.float64) / 6.0
    # A short skip straddles a support switch, close enough to the current
    # carry threshold that the rolling method cannot distinguish it from
    # ordinary playback. A correct result must not hide that history effect.
    after_skip = np.asarray([0.6, 2 / 3, 1.0, 1.5, 2.0])
    report = {}
    for variant in ("contact_only", "combined"):
        playback = {fps: _trace(asset, morphs, monkeypatch, variant, fps=fps) for fps in (24, 30, 60)}
        skipped = _trace(asset, morphs, monkeypatch, variant, fps=60, skip=(0.5, 35 / 60))
        report[variant] = {
            "24_vs_60": _compare_sample_times(playback[24], playback[60], common),
            "30_vs_60": _compare_sample_times(playback[30], playback[60], common),
            "short_skip_vs_60": _compare_sample_times(skipped, playback[60], after_skip),
        }
    with capsys.disabled():
        print("MORPHSTAGE_WALK_PLAYBACK_CONSISTENCY " + json.dumps(report, allow_nan=False, separators=(",", ":")))
    for variant, cases in report.items():
        for label, values in cases.items():
            # Proposed engineering tolerances in units of bind leg length;
            # no corrective repositioning or re-alignment is done after sampling.
            assert values["pelvis_world_max"] <= 0.02, (variant, label, values)
            for side in ("left", "right"):
                assert values[f"{side}_ankle_world_max"] <= 0.02, (variant, label, values)
                assert values[f"{side}_sole_gap_max"] <= 0.005, (variant, label, values)
