"""Geometric shoulder-elevation proxy, explicit overrides, and existing clip compatibility."""
from __future__ import annotations

import copy
import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib.gnm_io import load_gnm_asset  # noqa: E402
from lib.motion import SIGN, apply_rom, apply_scapulohumeral, evaluate_clip, solve_pose  # noqa: E402
from lib.shoulder_proxy import elevation_rise, shoulder_drive  # noqa: E402

NAMES = ["left_arm", "left_elbow", "right_arm", "right_elbow"]
BIND = np.array([[0.25, 1.3, 0], [0.55, 1.0, 0], [-0.25, 1.3, 0], [-0.55, 1.0, 0]], dtype=np.float32)


@pytest.mark.parametrize("side,neutral", [("left", [1, -1, 0]), ("right", [-1, -1, 0])])
def test_roll_elevation_proxy_is_angle_dependent(side, neutral):
    sign = SIGN[f"{side}_arm"]
    for roll, expected in [(0, 0), (20, 20), (30, 30), (60, 60), (80, 80)]:
        assert elevation_rise((0, 0, roll), sign, neutral) == pytest.approx(expected, abs=1e-6)
        assert shoulder_drive((0, 0, roll), sign, neutral, 30) == pytest.approx(max(0, expected - 30), abs=1e-6)
    assert elevation_rise((0, 0, -20), sign, neutral) == 0
    assert shoulder_drive((80, 0, 0), sign, neutral, 30) >= 50
    assert shoulder_drive((float("nan"), 0, 80), sign, neutral, 30) == pytest.approx(50, abs=1e-6)
    assert shoulder_drive((45, 0, 0), sign, [0, 0, 0], 30) == 15


def test_combined_rotation_and_mirrored_arms():
    left = elevation_rise((40, 17, 65), SIGN["left_arm"], [1, -1, 0])
    right = elevation_rise((40, 17, 65), SIGN["right_arm"], [-1, -1, 0])
    assert left == pytest.approx(right, abs=1e-6)
    assert left != pytest.approx(65, abs=0.1)  # not a sum of authored angles
    assert shoulder_drive((40, 17, 65), SIGN["left_arm"], [1, -1, 0], 30) >= 10


def test_explicit_shoulder_axis_and_rom_remain_authoritative():
    pose = evaluate_clip("stand", 0)
    pose.joint("left_arm").roll = 999
    pose.joint("left_arm").flex = 0
    pose.joint("left_shoulder").roll = 3
    pose.joint("left_shoulder").flex = 2
    rom = {
        "left_arm": {"flex": [-50, 170], "yaw": [-90, 60], "roll": [-80, 80]},
        "left_shoulder": {"flex": [-20, 5], "yaw": [-20, 25], "roll": [-15, 30]},
    }
    apply_scapulohumeral(
        pose, joint_names=NAMES, bind=BIND, rom=rom, overrides={"left_shoulder": {"roll": 3}}
    )
    assert pose.joint("left_shoulder").roll == 3
    assert 2 < pose.joint("left_shoulder").flex < 7
    apply_rom(pose, rom)
    assert pose.joint("left_arm").roll == 80
    assert pose.joint("left_shoulder").flex == 5


def test_actual_gnm_roll_support_and_low_roll_clip_nonregression():
    asset = load_gnm_asset()
    rig = asset["rig"]
    names = asset["manifest"]["jointNames"]
    config = rig["scapulohumeral"]
    # These clips previously use the forward-flex term or low roll. The
    # conservative envelope should preserve their original shoulder response.
    for clip in ("idle", "walk", "run", "reach"):
        for time in (0.0, 0.36, 0.7):
            pose = evaluate_clip(clip, time)
            baseline = apply_scapulohumeral(copy.deepcopy(pose), config["onset_deg"], config["ratio"])
            revised = apply_scapulohumeral(
                pose, config["onset_deg"], config["ratio"],
                joint_names=names, bind=asset["joint_bind"], rom=rig["rom"],
            )
            for side in ("left", "right"):
                shoulder = f"{side}_shoulder"
                assert revised.joint(shoulder).roll == pytest.approx(baseline.joint(shoulder).roll), (clip, time, side)
                assert revised.joint(shoulder).flex == pytest.approx(baseline.joint(shoulder).flex), (clip, time, side)
    pose = evaluate_clip("pray_orans", 0.36)
    initial = {side: pose.joint(f"{side}_shoulder").roll for side in ("left", "right")}
    solve_pose(asset, pose)
    for side in ("left", "right"):
        shoulder = f"{side}_shoulder"
        actual = pose.joint(shoulder)
        assert actual.roll > initial[side]
        assert actual.roll <= rig["rom"][shoulder]["roll"][1]
        assert math.isfinite(actual.flex)
