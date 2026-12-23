from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib.motion import apply_joint_overrides, evaluate_clip  # noqa: E402
from lib.orient import look_height, orient_points, plant_delta  # noqa: E402
from lib.presentation import resolve_presentation  # noqa: E402
from lib.scene import load_scene  # noqa: E402


def test_sleep_supine_lies_down_with_closed_eyes():
    pose = evaluate_clip("sleep_supine", 0.4)
    assert pose.support == "lie"
    assert pose.orient[0] < -80
    assert pose.expression["blink"] == 1.0
    alias = evaluate_clip("sleep", 0.2)
    assert alias.orient[0] == pose.orient[0]


def test_wake_up_rises_from_lie_to_stand():
    start = evaluate_clip("wake_up", 0.0)
    mid = evaluate_clip("wake_up", 4.2)
    end = evaluate_clip("wake_up", 8.0)
    assert start.support == "lie"
    assert abs(start.orient[0]) > 40
    assert mid.support in {"wake", "sit", "lie"}
    assert end.support == "stand"
    assert abs(end.orient[0]) < 8
    assert look_height("wake_up", 0.0) < look_height("wake_up", 8.0)


def test_prayer_variations_and_joint_overrides():
    gassho = evaluate_clip("pray_gassho", 0.3)
    orans = evaluate_clip("orans", 0.3)
    bowed = evaluate_clip("prostrate", 0.3)
    assert gassho.joints["left_elbow"].flex > 90
    assert orans.joints["left_arm"].roll > 70
    assert bowed.support == "prostrate"
    assert bowed.orient[0] < -40
    posed = apply_joint_overrides(evaluate_clip("stand", 0.0), {"left_elbow": {"flex": 88}})
    assert posed.joints["left_elbow"].flex == 88


def test_orient_and_plant_puts_a_lying_body_on_the_ground():
    points = np.array([[0.0, 0.95, 0.0], [0.0, 1.65, 0.05], [0.0, 0.08, 0.02]], dtype=np.float32)
    rotated = orient_points(points, np.array([0.0, 0.95, 0.0], dtype=np.float32), np.array([-88.0, 0.0, 0.0], dtype=np.float32))
    assert rotated[1, 1] < points[1, 1]
    dy = plant_delta([rotated], "lie")
    planted = rotated.copy()
    planted[:, 1] += dy
    assert abs(float(planted[:, 1].min()) - 0.012) < 1e-5


def test_walk_plants_with_heel_strike_and_counter_swing():
    strike = evaluate_clip("walk", 0.0)
    toe_off = evaluate_clip("walk", 1.08 * 0.62)
    assert strike.support == "walk"
    assert strike.joints["left_foot"].flex < -8
    assert toe_off.joints["left_foot"].flex > 10
    assert strike.joints["left_leg"].flex > 12
    mid = evaluate_clip("walk", 0.27)
    assert mid.joints["left_leg"].flex > 0
    assert mid.joints["right_arm"].flex > 0
    assert mid.joints["left_arm"].flex < 0
    later = evaluate_clip("walk", 0.54)
    assert later.root[2] > strike.root[2]
    assert abs(later.root[0]) > 0.01


def test_shadow_and_silhouette_presets_validate():
    shadow = load_scene(ROOT / "presets" / "shadow_only.json")
    silhouette = load_scene(ROOT / "presets" / "backlit_silhouette.json")
    assert resolve_presentation(shadow) == "shadow_only"
    assert resolve_presentation(silhouette) == "silhouette"
    assert silhouette["lighting"]["sun"]["azimuth_deg"] == 180
    sleep = load_scene(ROOT / "presets" / "sleep_supine.json")
    assert sleep["animation"]["clip"] == "sleep_supine"
