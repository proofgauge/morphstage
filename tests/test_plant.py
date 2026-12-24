"""Stance geometry on independent synthetic points, not a GNM asset substitute."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib.orient import apply_orient_and_plant  # noqa: E402
from lib.plant import plant_locomotion, shift_xyz  # noqa: E402


# Two low vertex sets and one non-foot vertex. No body mesh or imported asset.
BIND = np.array([
    [0.10, 0.02, 0.00], [0.12, 0.03, 0.04], [0.11, 0.11, 0.02],
    [-0.10, 0.02, 0.00], [-0.12, 0.03, 0.04], [-0.11, 0.11, 0.02],
    [0.2, 0.90, 0.0],
], dtype=np.float32)


@pytest.mark.parametrize(("support", "start", "first", "translation"), [
    ("walk", 0.0, 0, -0.5),
    ("walk", 0.6, 3, 0.5),
    ("run", 0.0, 0, -0.5),
    ("run", 0.4, 3, 0.5),
])
def test_stance_membership_is_bind_space_but_contact_is_posed(support, start, first, translation):
    key = f"synthetic-{support}-{first}"
    # Both foot sets cross the centerline and rise above the bind Y cutoff.
    # A non-foot point is lower than the true stance sole.
    posed = BIND + np.array([translation, 0.23, 0.6], dtype=np.float32)
    posed[6] = (0.1, 0.005, 10.0)
    original = posed.copy()
    delta = plant_locomotion(posed, BIND, support, start, key)
    np.testing.assert_allclose(delta, (0, 0.012 - 0.25, 0), atol=1e-6)
    planted = shift_xyz(posed, delta)
    np.testing.assert_allclose(planted[first, 1], 0.012, atol=1e-6)

    moved = posed.copy()
    moved[first:first + 3] += np.array([0.07, 0.04, 0.13], dtype=np.float32)
    opposite = 3 - first
    moved[opposite:opposite + 3] += np.array([10, -2, 5], dtype=np.float32)
    moved[6] = (-0.1, -3.0, -10.0)
    correction = plant_locomotion(moved, BIND, support, start + 0.1, key)
    np.testing.assert_allclose(correction, (-0.07, 0.012 - 0.29, -0.13), atol=1e-6)
    now = shift_xyz(moved, correction)
    # Both sole samples (within 16 mm of posed minimum Y) keep their XZ
    # coordinates; the global correction reaches joints/clothes via shift_xyz.
    np.testing.assert_allclose(now[first:first + 2], planted[first:first + 2], atol=1e-6)
    np.testing.assert_array_equal(posed, original)


def test_missing_stance_candidates_do_not_invent_or_reuse_a_contact():
    key = "synthetic-missing-stance"
    plant_locomotion(BIND, BIND, "walk", 0.0, key)
    no_left = BIND[3:].copy()
    assert plant_locomotion(no_left, no_left, "walk", 0.1, key) == (0.0, 0.0, 0.0)
    moved = BIND + np.array([0.4, 0.0, 0.3], dtype=np.float32)
    np.testing.assert_allclose(plant_locomotion(moved, BIND, "walk", 0.2, key), (0, -0.008, 0), atol=1e-6)

    empty = np.empty((0, 3), dtype=np.float32)
    assert plant_locomotion(empty, empty, "walk", 0.3, key) == (0.0, 0.0, 0.0)
    np.testing.assert_allclose(plant_locomotion(BIND, BIND, "walk", 0.4, key), (0, -0.008, 0), atol=1e-6)


def test_stance_requires_corresponding_vertices():
    with pytest.raises(ValueError, match="vertices must match"):
        plant_locomotion(BIND, BIND[:3], "walk", 0.0, "mismatch")


@pytest.mark.parametrize(("support", "period"), [("walk", 1.08), ("run", 0.70)])
def test_forward_seek_into_same_side_does_not_reuse_previous_stride(support, period):
    key = f"synthetic-seek-{support}"
    plant_locomotion(BIND, BIND, support, 0.0, key)
    moving = shift_xyz(BIND, (0.2, 0, 0.3))
    np.testing.assert_allclose(plant_locomotion(moving, BIND, support, 0.1, key), (-0.2, -0.008, -0.3), atol=1e-6)
    # The same side in a later stride is not the same support interval.
    seek = shift_xyz(BIND, (0.5, 0, 0.9))
    np.testing.assert_allclose(plant_locomotion(seek, BIND, support, period + 0.1, key), (0, -0.008, 0), atol=1e-6)
    next_pose = shift_xyz(seek, (0.1, 0, 0.2))
    np.testing.assert_allclose(plant_locomotion(next_pose, BIND, support, period + 0.2, key), (-0.1, -0.008, -0.2), atol=1e-6)
    np.testing.assert_allclose(plant_locomotion(moving, BIND, support, 0.1, key), (0, -0.008, 0), atol=1e-6)


def test_blender_nonwalking_frame_clears_only_its_own_stance_anchor():
    # Run the actual orientation/plant adapter on independent points and
    # triangles. The other character's state must remain planted.
    def frame(body, support, time, key):
        evaluated = {
            "pose": SimpleNamespace(support=support, orient=np.zeros(3)),
            "asset": {
                "manifest": {"jointNames": ["hips"]},
                "positions": BIND,
                "indices": np.array([0, 1, 2, 3, 4, 5], dtype=np.int32),
            },
            "joints": np.array([[0, 0.9, 0]], dtype=np.float32),
            "body": body,
            "hair": np.empty((0, 3), dtype=np.float32),
            "beard": np.empty((0, 3), dtype=np.float32),
            "layers": [],
            "id": key,
            "time": time,
        }
        return apply_orient_and_plant(evaluated)["body"]

    first = frame(BIND, "walk", 0.0, "synthetic-reset-A")
    frame(BIND, "walk", 0.0, "synthetic-reset-B")
    moved = shift_xyz(BIND, (0.4, 0, 0.3))
    np.testing.assert_allclose(frame(moved, "stand", 0.1, "synthetic-reset-A"), moved, atol=1e-6)
    resumed = frame(moved, "walk", 0.2, "synthetic-reset-A")
    np.testing.assert_allclose(resumed, shift_xyz(moved, (0, -0.008, 0)), atol=1e-6)
    np.testing.assert_allclose(frame(moved, "walk", 0.2, "synthetic-reset-B"), first, atol=1e-6)


def test_rolling_walk_uses_same_source_contact_at_heel_to_forefoot_handoff():
    bind = np.array([
        [0.1, 0.02, 0.0], [0.1, 0.05, 0.2],
        [-0.1, 0.02, 0.0], [-0.1, 0.05, 0.2],
    ], dtype=np.float32)
    key = "rolling-walk-synthetic"
    plant_locomotion(bind, bind, "walk", 0.50, key, continuous=True)
    rolled = shift_xyz(bind, (0.0, 0.0, 0.3))
    rolled[0, 1] = 0.06
    rolled[1, 1] = 0.012
    # Forefoot's own reference z is 0.2, not the old heel's z=0.
    delta = plant_locomotion(rolled, bind, "walk", 0.53, key, continuous=True)
    np.testing.assert_allclose(delta, (0, 0, -0.3), atol=1e-6)
    handed = shift_xyz(bind, (0.0, 0.0, 0.31))
    carry = plant_locomotion(handed, bind, "walk", 0.54, key, continuous=True)
    np.testing.assert_allclose(carry, (0, -0.008, -0.3), atol=1e-6)
    # A long seek, even within this support interval, starts a new reference.
    seek = plant_locomotion(shift_xyz(bind, (0, 0, 0.9)), bind, "walk", 0.90, key, continuous=True)
    np.testing.assert_allclose(seek, (0, -0.008, 0), atol=1e-6)
    # The existing fixed-anchor mode is still the default and a separate state.
    fixed = plant_locomotion(handed, bind, "walk", 0.91, key)
    np.testing.assert_allclose(fixed, (0, -0.008, 0), atol=1e-6)
    plant_locomotion(bind, bind, "stand", 1.0, key)
