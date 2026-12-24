"""Kinematic gates for the explicit arm-only experiment, not visual acceptance."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib import motion  # noqa: E402
from lib.character import get_asset  # noqa: E402
from lib.walk_arm_preview import correct_walk_arms, evaluate_arm_only_preview  # noqa: E402


def _angle(a, b):
    return math.degrees(math.acos(float(np.clip(np.dot(a, b) / np.linalg.norm(a) / np.linalg.norm(b), -1., 1.))))


def test_arm_only_real_bind_and_reciprocal_swing():
    asset = get_asset()
    names = asset["manifest"]["jointNames"]
    parents, bind = asset["joint_parent"], asset["joint_bind"]
    swing = {"left": [], "right": []}
    for t in np.linspace(0., motion.WALK_PERIOD, 25):
        pose = motion.evaluate_clip("walk", float(t))
        joints, rotations, local, _ = motion.solve_pose(asset, pose)
        p, r, info = correct_walk_arms(asset, float(t), joints, rotations, local)
        change = set(info["left"]["indices"]) | set(info["right"]["indices"])
        fixed = [i for i in range(len(names)) if i not in change]
        np.testing.assert_array_equal(p[fixed], joints[fixed])
        np.testing.assert_array_equal(r[fixed], rotations[fixed])
        np.testing.assert_allclose(r @ r.transpose(0, 2, 1), np.broadcast_to(np.eye(3), r.shape), atol=2e-6)
        np.testing.assert_allclose(np.linalg.det(r), 1., atol=2e-6)
        for i in change:
            parent = parents[i]
            assert np.linalg.norm(p[i] - p[parent]) == pytest.approx(np.linalg.norm(bind[i] - bind[parent]), abs=2e-6)
        for side in ("left", "right"):
            shoulder, elbow, wrist = [p[names.index(f"{side}_{name}")] for name in ("arm", "elbow", "hand")]
            upper = rotations[names.index("spine_3")].T @ (elbow - shoulder)
            upper /= np.linalg.norm(upper)
            sagittal = math.degrees(math.atan2(float(upper[2]), -float(upper[1])))
            swing[side].append(sagittal)
            assert math.degrees(math.asin(abs(float(upper[0])))) == pytest.approx(8., abs=1e-4)
            assert sagittal == pytest.approx(info[side]["sagittal_deg"], abs=1e-4)
            assert _angle(elbow - shoulder, wrist - elbow) == pytest.approx(info[side]["elbow_flex_deg"], abs=1e-4)
            # Arm subtree retains local hand/finger geometry; shoulder, elbow,
            # torso, root and legs elsewhere retain exact original transforms.
    assert np.ptp(swing["left"]) == pytest.approx(26., abs=1e-4)
    assert np.ptp(swing["right"]) == pytest.approx(26., abs=1e-4)
    np.testing.assert_allclose(np.asarray(swing["left"]) + np.asarray(swing["right"]), 0., atol=1e-4)
    np.testing.assert_allclose([a[0] for a in swing.values()], [a[-1] for a in swing.values()], atol=1e-4)


@pytest.mark.parametrize("clip", ["run", "turntable", "pray_orans", "walk_cane", "limp"])
def test_arm_preview_rejects_other_clips(clip):
    with pytest.raises(ValueError, match="direct ordinary walk"):
        evaluate_arm_only_preview({"character": {}, "animation": {"clip": clip}})


def test_arm_preview_rejects_authored_overrides():
    with pytest.raises(ValueError, match="authored pose"):
        evaluate_arm_only_preview({"character": {"pose": {"left_arm": {"flex": 80.}}}, "animation": {"clip": "walk"}})
