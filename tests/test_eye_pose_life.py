"""Explicit gaze controls must be applied before FK, including zero-valued axes."""

from copy import deepcopy
import math
from pathlib import Path
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib.motion import evaluate_animation, sample_pose_keys, apply_life, apply_posture
from lib.scene import load_scene
from lib.character import evaluate_character


@pytest.mark.parametrize("t", [0., .6, 3.31, 12.0])
def test_eye_overrides_are_independent_axes_and_leave_other_life_unchanged(t):
    life = {"blink": True, "saccade": True, "breath": True}
    base_anim = {"clip": "walk", "life": life, "jaw_open": .42}
    auto = evaluate_animation(base_anim, t)
    assert auto.joint("left_eye").yaw == 6.0 * (math.sin(t * .37) * .55 + math.sin(t * 1.13) * .25)
    assert auto.joint("left_eye").flex == 4.0 * (math.sin(t * .29 + 1.2) * .2)
    for pose in ({"left_eye": {"yaw": 0., "roll": 1.}, "right_eye": {"flex": 3.}},
                 {"left_eye": {"flex": -4.}, "right_eye": {"yaw": 5., "roll": 2.}}):
        snap = deepcopy(pose)
        manual = evaluate_animation({**base_anim, "pose": pose}, t)
        for name in ("left_eye", "right_eye"):
            for axis in ("yaw", "flex", "roll"):
                assert getattr(manual.joint(name), axis) == pose.get(name, {}).get(axis, getattr(auto.joint(name), axis))
        assert pose == snap
        assert np.array_equal(manual.root, auto.root)
        assert np.array_equal(manual.orient, auto.orient)
        assert manual.expression == auto.expression and manual.support == auto.support
        assert {k: v for k, v in manual.joints.items() if k not in ("left_eye", "right_eye")} == {
            k: v for k, v in auto.joints.items() if k not in ("left_eye", "right_eye")}


def test_unset_empty_roll_only_and_disabled_saccades_keep_existing_behavior():
    a = {"clip": "idle"}
    t = .8
    auto = evaluate_animation(a, t)
    for overrides in ({}, {"left_eye": {}}, {"left_eye": {"roll": 2.}}, {"neck": {"yaw": 4.}}):
        out = evaluate_animation({**a, "pose": overrides}, t)
        assert [out.joint(n).yaw for n in ("left_eye", "right_eye")] == [auto.joint(n).yaw for n in ("left_eye", "right_eye")]
        assert [out.joint(n).flex for n in ("left_eye", "right_eye")] == [auto.joint(n).flex for n in ("left_eye", "right_eye")]
    off = evaluate_animation({**a, "life": {"saccade": False}, "pose": {"left_eye": {"yaw": 5.}}}, t)
    assert off.joint("left_eye").yaw == 5 and off.joint("left_eye").flex == 0
    assert off.joint("right_eye").yaw == 0
    sleep = evaluate_animation({"clip": "sleep_supine", "pose": {"left_eye": {"yaw": 5.}}}, t)
    assert sleep.support == "lie" and sleep.joint("left_eye").yaw == 5
    assert sleep.joint("left_eye").flex == 0 and sleep.expression["blink"] == 1


def test_pose_key_interpolation_and_non_eye_controls_are_preserved():
    keys = [{"t": 0., "joints": {"left_eye": {"yaw": -8., "roll": 1.}, "head": {"yaw": 4.}}},
            {"t": 2., "joints": {"left_eye": {"yaw": 9., "roll": 3.}, "head": {"yaw": 10.}}}]
    t = .5
    reference = apply_life(apply_posture(sample_pose_keys(keys, t), None), t)
    pose = evaluate_animation({"clip": "idle", "pose_keys": keys, "pose": {"left_eye": {"yaw": 5.}}}, t)
    assert pose.joint("left_eye").yaw == 5
    assert pose.joint("left_eye").flex == reference.joint("left_eye").flex
    assert pose.joint("left_eye").roll == reference.joint("left_eye").roll
    assert pose.joint("head") == reference.joint("head")
    assert np.array_equal(pose.root, reference.root)
    assert pose.expression == reference.expression
    # Without a static override, key-driven playback (including its existing
    # life pass) is unchanged.
    auto = evaluate_animation({"clip": "idle", "pose_keys": keys}, t)
    assert auto.joints == reference.joints
    assert auto.expression == reference.expression


def test_real_actor_default_life_preserves_fixed_eye_gaze():
    scene = load_scene(ROOT / "presets/athletic_walk.json")
    scene["animation"].update({"clip": "idle", "life": {"saccade": True}})
    scene["character"]["pose"] = {
        name: {"yaw": 5., "flex": 3.} for name in ("left_eye", "right_eye")
    }
    active = evaluate_character(scene, 0.)
    scene["animation"]["life"]["saccade"] = False
    disabled = evaluate_character(scene, 0.)
    for eye in ("left_eye", "right_eye"):
        actual = active["pose"].joint(eye)
        assert actual.yaw == 5 and actual.flex == 3
    assert np.array_equal(active["joints"], disabled["joints"])
    assert np.array_equal(active["body"], disabled["body"])
