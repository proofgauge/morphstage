"""Synthetic rotation/skin samples only; no measured walk or GNM anatomy."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib import motion  # noqa: E402
from lib.lbs import forward_kinematics, linear_blend_skin, euler_xyz_matrix  # noqa: E402
from lib.retarget_math_prototype import (  # noqa: E402
    RetargetError, cmu_root_delta_stage, decode_semantic_angles,
    minimum_floor_clearance, support_contact_residual, transfer_local_rotation,
    validate_target_layout,
)


I = np.eye(3)
FLOOR = .012


def rx(d):
    c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def ry(d):
    c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rz(d):
    c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def _rig():
    # An invented 9-joint lower-only structure, not the real 64-joint asset.
    names = ["hips", "left_leg", "left_knee", "left_foot", "left_toe_base",
             "right_leg", "right_knee", "right_foot", "right_toe_base"]
    limits = {"hips": {"flex": [-25, 80], "yaw": [-40, 40], "roll": [-25, 25]}}
    for side in ("left", "right"):
        limits[side + "_leg"] = {
            "flex": [-20, 120], "yaw": [-35, 40] if side == "left" else [-40, 35],
            "roll": [-30, 40] if side == "left" else [-40, 30]}
        limits[side + "_knee"] = {"flex": [0, 150], "yaw": [-5, 5], "roll": [-8, 8]}
        limits[side + "_foot"] = {"flex": [-40, 30], "yaw": [-20, 20], "roll": [-15, 15]}
    return {"jointNames": names, "parents": [-1, 0, 1, 2, 3, 0, 5, 6, 7], "rom": limits}


def test_root_unit_basis_and_reference_heading():
    # Explicit synthetic X-forward/Y-up/Z-right basis, not an ASF assertion.
    b = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float)
    q0 = rz(31)
    move, rot = cmu_root_delta_stage([5, 7, 9], [2, 3, 4], rx(22) @ q0, q0, b)
    assert move == pytest.approx(np.array([-5, 4, 3]) * .0254 / .45)
    assert rot == pytest.approx(rz(22), abs=1e-12)
    stationary, identity = cmu_root_delta_stage([2, 3, 4], [2, 3, 4], q0, q0, b)
    assert stationary == pytest.approx([0, 0, 0])
    assert identity == pytest.approx(I, abs=1e-12)


def test_source_parent_motion_cancels_and_axis_alignment_is_explicit():
    p0 = ry(17); l0 = rz(31); j0 = p0 @ l0
    p = rx(-20) @ p0
    # Source local x -> target bone y -> target world z.
    a, b = rz(90), rx(90)
    neutral = transfer_local_rotation(p0, j0, p, p @ l0, b, a)
    assert neutral == pytest.approx(I, abs=1e-12)
    moved = transfer_local_rotation(p0, j0, p, p @ l0 @ rx(28), b, a)
    assert moved == pytest.approx(rz(28), abs=1e-12)
    # Changing global source parent heading cannot change the local answer.
    w = ry(73)
    assert transfer_local_rotation(p0, j0, w @ p, w @ p @ l0 @ rx(28), b, a) == pytest.approx(moved, abs=1e-12)


@pytest.mark.parametrize("bad", [
    np.diag([-1., 1., 1.]), np.zeros((3, 3)), np.diag([2., 1., .5]),
    np.full((3, 3), np.nan), np.eye(4),
])
def test_improper_bases_rejected(bad):
    with pytest.raises(RetargetError):
        transfer_local_rotation(I, I, I, I, I, bad)
    with pytest.raises(RetargetError):
        cmu_root_delta_stage([0, 0, 0], [0, 0, 0], I, I, bad)


def test_target_layout_and_unrated_toes():
    rig = _rig()
    layout = validate_target_layout(rig)
    assert len(layout.indices) == 9
    assert layout.missing_rom == ("left_toe_base", "right_toe_base")
    rig["parents"][3] = 0
    with pytest.raises(RetargetError, match="unexpected target parent"):
        validate_target_layout(rig)
    rig = _rig()
    del rig["rom"]["left_knee"]
    with pytest.raises(RetargetError, match="ROM not defined"):
        validate_target_layout(rig)


@pytest.mark.parametrize("name,wanted,rotation", [
    ("hips", (13, -7, 9), rz(9) @ ry(-7) @ rx(13)),
    ("left_leg", (32, 9, 4), rz(-4) @ ry(-9) @ rx(-32)),
    ("right_leg", (32, 9, 4), rz(4) @ ry(9) @ rx(-32)),
    ("left_knee", (45, 0, 0), rx(45)),
    ("right_knee", (45, 0, 0), rx(45)),
    ("left_foot", (-12, 7, -4), rz(4) @ ry(-7) @ rx(-12)),
    ("right_foot", (-12, 7, -4), rz(-4) @ ry(7) @ rx(-12)),
])
def test_target_semantics_inverse_agrees_with_production(name, wanted, rotation):
    rig = _rig()
    angles = decode_semantic_angles(name, rotation, rig["rom"])
    assert (angles.flex, angles.yaw, angles.roll) == pytest.approx(wanted, abs=1e-10)
    assert angles.matrix_roundtrip_error < 2e-7
    pose = motion.empty_pose()
    pose.joints[name] = motion.JointPose(angles.flex, angles.yaw, angles.roll)
    # Existing production mapping + ROM must not change the accepted tuple.
    motion.apply_rom(pose, rig["rom"])
    assert (pose.joints[name].flex, pose.joints[name].yaw, pose.joints[name].roll) == pytest.approx(wanted)
    local = motion.pose_to_local_eulers(pose, rig["jointNames"])
    assert euler_xyz_matrix(*local[rig["jointNames"].index(name)]) == pytest.approx(rotation, abs=2e-7)


@pytest.mark.parametrize("name,rotation,reason", [
    ("left_knee", ry(1) @ rx(30), "yaw not representable"),
    ("left_knee", ry(1) @ rx(-2), "yaw not representable"),
    ("right_knee", rz(1) @ rx(30), "roll not representable"),
    ("left_knee", rx(-2), "flex outside"),
    ("right_leg", rx(-121), "flex outside"),
    ("left_foot", rx(31), "flex outside"),
    ("hips", ry(45), "yaw outside"),
    ("left_leg", ry(90), "singular"),
    ("left_toe_base", rx(-15), "ROM not defined"),
    ("right_toe_base", I, "ROM not defined"),
])
def test_unrepresentable_or_outside_rom_not_clipped(name, rotation, reason):
    with pytest.raises(RetargetError, match=reason):
        decode_semantic_angles(name, rotation, _rig()["rom"])


def test_chain_math_uses_single_parent_accumulation_and_lengths():
    # Three invented source global frames; root yaw, hip and knee flex.
    p0 = rz(10); h0 = p0 @ ry(7); k0 = h0 @ rz(-11)
    p = ry(18) @ p0
    h = p @ (p0.T @ h0) @ rx(-20)
    k = h @ (h0.T @ k0) @ rx(40)
    rh = transfer_local_rotation(p0, h0, p, h, I, I)
    rk = transfer_local_rotation(h0, k0, h, k, I, I)
    assert rh == pytest.approx(rx(-20), abs=1e-12)
    assert rk == pytest.approx(rx(40), abs=1e-12)
    angles = [decode_semantic_angles(name, rot, _rig()["rom"])
              for name, rot in [("hips", ry(18)), ("left_leg", rh), ("left_knee", rk)]]
    pose = motion.empty_pose()
    names = ["hips", "left_leg", "left_knee", "left_foot"]
    for name, angle in zip(names, angles):
        pose.joints[name] = motion.JointPose(angle.flex, angle.yaw, angle.roll)
    bind = np.array([[0, 1.1, 0], [.1, 1, 0], [.1, .55, 0], [.1, .1, 0]], np.float32)
    parents = np.array([-1, 0, 1, 2], dtype=np.int32)
    local = motion.pose_to_local_eulers(pose, names)
    positions, rotations = forward_kinematics(bind, parents, local, np.zeros(3, np.float32))
    assert rotations[2] == pytest.approx(ry(18) @ rx(-20) @ rx(40), abs=2e-7)
    for j in range(1, 4):
        assert np.linalg.norm(positions[j] - positions[parents[j]]) == pytest.approx(
            np.linalg.norm(bind[j] - bind[parents[j]]), abs=2e-7)


def _synthetic_foot():
    # A few invented sole points, rigid foot/toe source IDs. No GNM surface.
    bind = np.array([[0, .14, 0], [0, .08, .16]], np.float32)
    pts = np.array([[-.05, FLOOR, -.06], [.05, FLOOR, -.06],
                    [-.04, FLOOR, .19], [.04, FLOOR, .19]], np.float32)
    skin = np.array([[0, 0, 0, 0], [0, 0, 0, 0],
                     [1, 0, 0, 0], [1, 0, 0, 0]], np.uint16)
    weights = np.zeros((4, 4), np.float32); weights[:, 0] = 1
    return bind, pts, skin, weights


def test_fixed_patch_contact_drift_from_existing_fk_and_lbs():
    bind, pts, skin, weights = _synthetic_foot()
    parents = np.array([-1, 0])
    local = np.zeros((2, 3), np.float32)
    def posed(move):
        j, r = forward_kinematics(bind, parents, local, np.asarray(move, np.float32))
        return linear_blend_skin(pts, bind, skin, weights, j, r)
    neutral = posed([0, 0, 0])
    good = support_contact_residual(neutral, (0, 1), pts[:2], FLOOR)
    assert good.max_horizontal_drift_m == pytest.approx(0, abs=1e-7)
    assert good.max_support_floor_distance_m == pytest.approx(0, abs=1e-7)
    moved = support_contact_residual(posed([.02, -.01, .03]), (0, 1), pts[:2], FLOOR)
    assert moved.max_horizontal_drift_m == pytest.approx(math.hypot(.02, .03), abs=1e-7)
    assert moved.max_vertical_drift_m == pytest.approx(.01, abs=1e-7)
    assert moved.minimum_foot_floor_clearance_m == pytest.approx(-.01, abs=1e-7)
    assert minimum_floor_clearance(posed([0, .04, 0]), FLOOR) == pytest.approx(.04, abs=1e-7)


def test_centroid_only_would_hide_false_contact_and_floor_violation():
    anchor = np.array([[-.1, FLOOR, .1], [.1, FLOOR, .1]])
    center = anchor.mean(axis=0)
    current = (anchor - center) @ ry(90).T + center
    pts = np.vstack([current, [0, FLOOR-.02, -.1]])
    residual = support_contact_residual(pts, (0, 1), anchor, FLOOR)
    assert residual.centroid_horizontal_drift_m == pytest.approx(0, abs=1e-12)
    assert residual.max_horizontal_drift_m == pytest.approx(math.sqrt(.02))
    assert residual.max_support_floor_distance_m == 0
    assert residual.minimum_foot_floor_clearance_m == pytest.approx(-.02)


@pytest.mark.parametrize("ids", [(), (0, 0), (-1,), (99,), (True,)])
def test_contact_ids_must_be_fixed_valid_unique(ids):
    with pytest.raises(RetargetError):
        support_contact_residual(np.zeros((2, 3)), ids, np.zeros((len(ids), 3)), FLOOR)

def test_nonfinite_and_overflowing_contact_rejected():
    with pytest.raises(RetargetError):
        minimum_floor_clearance([[0, -1e308, 0]], 1e308)
    with pytest.raises(RetargetError):
        support_contact_residual([[1e308, 0, 0]], (0,), [[-1e308, 0, 0]], FLOOR)
    with pytest.raises(RetargetError):
        minimum_floor_clearance([[0, np.nan, 0]], FLOOR)
