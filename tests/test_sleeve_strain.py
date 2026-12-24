"""Shared numerical cases for the bounded post-collision sleeve candidate."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib.sleeve_strain import raised_upper_arm_mobility, relax_sleeve_strain  # noqa: E402


def test_raised_upper_arm_mobility_is_local_and_pose_dependent():
    names = ["hips", "neck", "left_shoulder", "left_arm", "left_elbow", "right_shoulder", "right_arm", "right_elbow"]
    joints = np.array([[0, 1, 0], [0, 2, 0], [.1, 1.8, 0], [.2, 1.8, 0], [.4, 2.3, 0],
                       [-.1, 1.8, 0], [-.2, 1.8, 0], [-.35, 1.3, 0]], dtype=np.float32)
    skin = np.zeros((5, 4), dtype=np.uint16)
    skin[:, 0] = [2, 3, 4, 6, 0]
    weight = np.zeros((5, 4), dtype=np.float32)
    weight[:, 0] = 1
    np.testing.assert_array_equal(raised_upper_arm_mobility(skin, weight, joints, names), [1, 1, 0, 0, 0])
    joints[4] = [.35, 1.3, 0]
    np.testing.assert_array_equal(raised_upper_arm_mobility(skin, weight, joints, names), np.zeros(5))


def _fixture():
    reference = np.array([[0, 1, 0], [.02, 1, 0], [0, 1.02, 0], [.02, 1.02, 0]], dtype=np.float32)
    baseline = reference.copy()
    baseline[1, 2], baseline[3, 2] = .008, .005
    return reference, baseline, np.array([0, 1, 2, 1, 3, 2]), np.array([0, 1, 0, 1], dtype=np.float64)


def test_guarded_sleeve_relief_reduces_bulge_and_preserves_anchor():
    ref, old, tris, mobility = _fixture()
    result = relax_sleeve_strain(ref, old, tris, mobility, lambda *_: True, lambda *_: True)
    assert np.linalg.norm(result - ref) < np.linalg.norm(old - ref)
    assert np.max(np.linalg.norm(result - old, axis=1)) <= .020 + 1e-6
    np.testing.assert_array_equal(result[[0, 2]], old[[0, 2]])
    np.testing.assert_array_equal(old[1], np.array([.02, 1, .008], dtype=np.float32))
    # Same stateless inputs must produce the exact same mesh.
    np.testing.assert_array_equal(result, relax_sleeve_strain(ref, old, tris, mobility, lambda *_: True, lambda *_: True))


def test_rejected_source_or_triangle_sample_keeps_old_safe_mesh():
    ref, old, tris, mobility = _fixture()
    for vertex, sample in ((False, True), (True, False)):
        result = relax_sleeve_strain(ref, old, tris, mobility, lambda *_: vertex, lambda *_: sample)
        np.testing.assert_array_equal(result, old)
    np.testing.assert_array_equal(
        relax_sleeve_strain(ref, old, tris, np.zeros_like(mobility), lambda *_: True, lambda *_: True), old,
    )
