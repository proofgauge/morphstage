"""Regression for seated prayer composing an authored seated and standing pose."""
from pathlib import Path
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib.motion import JointPose, evaluate_animation, evaluate_clip, solve_pose
from lib.scene import load_scene
from lib.character import evaluate_character

TRANSFER = {"left_arm", "right_arm", "left_elbow", "right_elbow", "head"}


@pytest.mark.parametrize("t", [0., .25, .9, 1.7, 3.31, 8.])
def test_seated_prayer_uses_exact_five_gesture_joints_and_seated_support(t):
    seated = evaluate_clip("sit", t)
    standing_prayer = evaluate_clip("pray_gassho", t)
    prayer = evaluate_clip("pray_gassho_sit", t)
    wanted = {**seated.joints, **{k: standing_prayer.joints[k] for k in TRANSFER}}
    assert prayer.joints == wanted
    assert prayer.joints.get("neck", JointPose()) == seated.joints.get("neck", JointPose())
    assert np.array_equal(prayer.root, seated.root)
    assert np.array_equal(prayer.orient, seated.orient)
    assert prayer.support == seated.support == "sit"
    assert prayer.expression == {**seated.expression, "blink": .45}


def test_seated_prayer_retains_neck_override_and_sequence():
    p = {"thoracic_stoop": .35, "lumbar_bend": .15}
    pose = evaluate_animation({"clip": "pray_gassho_sit", "posture": p}, .7)
    seated = evaluate_animation({"clip": "sit", "posture": p}, .7)
    assert pose.joint("neck") == seated.joint("neck")
    explicit = evaluate_animation({"clip": "pray_gassho_sit", "posture": p,
                                   "pose": {"neck": {"flex": 9., "yaw": -4.}}}, .7)
    assert explicit.joint("neck").flex == 9 and explicit.joint("neck").yaw == -4
    sequence = [{"clip": "pray_gassho_sit", "duration": 1.}, {"clip": "sit", "duration": 1.}]
    for t in (0., .83, 1.1, 1.99):
        assert evaluate_animation({"sequence": sequence}, t).support == "sit"


def test_real_gnm_seated_prayer_reaches_character_evaluator():
    scene = load_scene(ROOT / "presets/pray_orans.json")
    scene["animation"]["clip"] = "pray_gassho_sit"
    scene["character"]["outfit"] = "sport_set"
    scene["character"]["pose"] = {"neck": {"flex": 9., "yaw": -4.}}
    for t in (0., 1.25):
        actor = evaluate_character(scene, t)
        assert actor["pose"].support == "sit"
        # The normal solve adds existing spine coupling and anatomical ROM.
        # Compare the final neck to ordinary sitting with the same override,
        # not the pre-solve degrees, which are intentionally coupled.
        seated_animation = {**scene["animation"], "clip": "sit",
                            "posture": scene["character"].get("posture"),
                            "gait": scene["character"].get("gait"),
                            "pose": scene["character"]["pose"]}
        seated = evaluate_animation(seated_animation, t)
        solve_pose(actor["asset"], seated)
        assert actor["pose"].joint("neck") == seated.joint("neck")
        assert actor["body"].shape == (37105, 3)
        assert actor["joints"].shape == (64, 3)
        for x in (actor["body"], actor["normals"], actor["joints"]):
            assert np.isfinite(x).all()
        assert actor["layers"]
        assert all(np.isfinite(layer["posed"]).all() for layer in actor["layers"])
