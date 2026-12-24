"""Official GNM elbow motion must actually move the real forearm bone."""
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib.gnm_io import load_gnm_asset
from lib.motion import empty_pose, pose_to_local_eulers
from lib.lbs import forward_kinematics


def included(joints, ids):
    a, e, h = joints[ids]
    u, v = e - a, h - e
    return float(np.rad2deg(np.arccos(np.clip(u @ v / (np.linalg.norm(u) * np.linalg.norm(v)), -1., 1.))))


def test_official_elbow_axis_bends_both_forearms_and_preserves_other_mappings():
    a = load_gnm_asset()
    names = a["manifest"]["jointNames"]
    bind, parents, orient = a["joint_bind"], a["joint_parent"], a["bone_orient"]
    lengths = np.linalg.norm(bind[1:] - bind[parents[1:]], axis=1)
    for side in ("left", "right"):
        ids = [names.index(side + "_" + part) for part in ("arm", "elbow", "hand")]
        neutral = included(bind, ids)
        assert 17.0 < neutral < 17.5
        unchanged = np.ones(len(names), bool)
        unchanged[ids[1]] = False
        for flex in (0., 10., 45., 90., 120., 150.):
            pose = empty_pose()
            pose.joint(side + "_elbow").flex = flex
            old = pose_to_local_eulers(pose, names)
            fixed = pose_to_local_eulers(pose, names, bind, orient)
            assert np.array_equal(old[unchanged], fixed[unchanged])
            if not flex:
                assert np.array_equal(old, fixed)
            posed, _ = forward_kinematics(bind, parents, fixed, pose.root)
            assert abs(included(posed, ids) - min(150., neutral + flex)) < .001
            assert np.max(np.abs(np.linalg.norm(posed[1:] - posed[parents[1:]], axis=1) - lengths)) < 5e-7


def test_legacy_explicit_roll_without_elbow_flex_is_preserved():
    a = load_gnm_asset()
    names = a["manifest"]["jointNames"]
    pose = empty_pose()
    pose.joint("left_elbow").roll = 20.
    pose.joint("right_elbow").roll = -20.
    legacy = pose_to_local_eulers(pose, names)
    fixed = pose_to_local_eulers(pose, names, a["joint_bind"], a["bone_orient"])
    np.testing.assert_array_equal(fixed, legacy)
