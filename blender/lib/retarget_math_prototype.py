"""Isolated rotation/constraint math; no captured source, IK or actor integration.

Frames use column vectors and proper rotations. The target is the existing
Morphstage world-aligned-local FK convention, not raw GNM axis-angle inputs.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Mapping

import numpy as np

from .asf_amc_intake import METRES_PER_SOURCE_UNIT
from .lbs import euler_xyz_matrix
from .motion import SIGN

_ROT_TOL = 2e-6  # float32 source boneOrient/round-trip numerical tolerance
_DISABLED_AXIS_TOL = 1e-6  # radians; numerical residual only
_LOWER = (
    ("hips", None),
    ("left_leg", "hips"), ("left_knee", "left_leg"),
    ("left_foot", "left_knee"), ("left_toe_base", "left_foot"),
    ("right_leg", "hips"), ("right_knee", "right_leg"),
    ("right_foot", "right_knee"), ("right_toe_base", "right_foot"),
)
_FIELDS = ("flex", "yaw", "roll")


class RetargetError(ValueError):
    """No proposed pose should be accepted or silently clamped."""


def _rotation(value, label: str) -> np.ndarray:
    r = np.asarray(value, dtype=np.float64)
    if (r.shape != (3, 3) or not np.isfinite(r).all()
            or np.max(np.abs(r.T @ r - np.eye(3))) > _ROT_TOL
            or abs(np.linalg.det(r) - 1.0) > _ROT_TOL):
        raise RetargetError(f"{label}: expected proper orthonormal rotation")
    return r


def _vector(value, label: str) -> np.ndarray:
    v = np.asarray(value, dtype=np.float64)
    if v.shape != (3,) or not np.isfinite(v).all():
        raise RetargetError(f"{label}: expected finite xyz")
    return v


def cmu_root_delta_stage(position_native, reference_position_native,
                         orientation, reference_orientation,
                         source_world_to_stage) -> tuple[np.ndarray, np.ndarray]:
    """Proper basis + documented CMU unit conversion, no floor or scale fitting.

    Source basis must be established separately. Both orientations are global
    source anatomical frames. Output is translation relative to the reference
    root position and world-aligned global root rotation relative to reference.
    No source/target rest displacement, yaw repetition or implicit axis guess.
    """
    b = _rotation(source_world_to_stage, "source world-to-stage basis")
    p = _vector(position_native, "source root")
    p0 = _vector(reference_position_native, "source root reference")
    q = _rotation(orientation, "source root orientation")
    q0 = _rotation(reference_orientation, "source root reference orientation")
    move = (b @ ((p - p0) * METRES_PER_SOURCE_UNIT))
    if not np.isfinite(move).all():
        raise RetargetError("nonfinite root delta")
    return move, _rotation(b @ q @ q0.T @ b.T, "target global root delta")


def transfer_local_rotation(source_parent_rest, source_joint_rest,
                            source_parent_pose, source_joint_pose,
                            target_bone_rest, source_bone_to_target_bone) -> np.ndarray:
    """Neutral-correct relative source rotation in an explicit target basis.

    Source global bone frames Qp/Qj are already decoded/validated upstream;
    we do not interpret ASF Euler order here. L0=Qp0.T@Qj0, L=Qp.T@Qj,
    Ds=L0.T@L. A explicitly aligns homologous source and target canonical
    bone axes. With actual target rest orientation B, output local world-
    aligned rotation is B@A@Ds@A.T@B.T, for existing parent-accumulating FK.
    The parent's global motion cancels from Ds; it is never counted twice.
    """
    p0 = _rotation(source_parent_rest, "source parent rest")
    j0 = _rotation(source_joint_rest, "source joint rest")
    p = _rotation(source_parent_pose, "source parent motion")
    j = _rotation(source_joint_pose, "source joint motion")
    b = _rotation(target_bone_rest, "target bone rest")
    a = _rotation(source_bone_to_target_bone, "explicit joint basis alignment")
    source_delta = (p0.T @ j0).T @ (p.T @ j)
    local = b @ a @ source_delta @ a.T @ b.T
    return _rotation(local, "target local rotation")


@dataclass(frozen=True)
class TargetLayout:
    indices: tuple[tuple[str, int], ...]
    missing_rom: tuple[str, ...]


def _limits(limits: Mapping, name: str) -> tuple[tuple[float, float], ...]:
    joint = limits.get(name)
    if not isinstance(joint, Mapping):
        raise RetargetError(f"{name}: ROM not defined")
    result = []
    for field in _FIELDS:
        pair = joint.get(field)
        if (not isinstance(pair, (tuple, list)) or len(pair) != 2
                or any(type(v) not in (int, float) for v in pair)):
            raise RetargetError(f"{name}: invalid {field} range")
        lo, hi = map(float, pair)
        if not math.isfinite(lo) or not math.isfinite(hi) or lo > hi:
            raise RetargetError(f"{name}: invalid {field} range")
        result.append((lo, hi))
    return tuple(result)


def validate_target_layout(rig: Mapping) -> TargetLayout:
    """Verify named lower chains and actual ROM metadata, not anatomy/pose."""
    if not isinstance(rig, Mapping):
        raise RetargetError("invalid rig metadata")
    names, parents, limits = rig.get("jointNames"), rig.get("parents"), rig.get("rom")
    if (not isinstance(names, list) or not isinstance(parents, list)
            or not 0 < len(names) == len(parents) <= 256
            or not all(isinstance(name, str) and name for name in names)
            or len(set(names)) != len(names) or not isinstance(limits, Mapping)
            or any(type(p) is not int or p < -1 or p >= i for i, p in enumerate(parents))
            or parents.count(-1) != 1):
        raise RetargetError("invalid rig names/parent order/ROM")
    index = {name: i for i, name in enumerate(names)}
    missing = []
    for name, expected_parent in _LOWER:
        if name not in index:
            raise RetargetError(f"{name}: missing target joint")
        i = index[name]
        parent = names[parents[i]] if parents[i] >= 0 else None
        if parent != expected_parent:
            raise RetargetError(f"{name}: unexpected target parent")
        if name not in limits and name.endswith("_toe_base"):
            missing.append(name)  # no invented toe range
        else:
            _limits(limits, name)
    return TargetLayout(tuple((name, index[name]) for name, _ in _LOWER), tuple(missing))


@dataclass(frozen=True)
class SemanticAngles:
    flex: float
    yaw: float
    roll: float
    matrix_roundtrip_error: float


def decode_semantic_angles(name: str, local_rotation, rom: Mapping) -> SemanticAngles:
    """Invert the existing Rz@Ry@Rx and SIGN; reject rather than clamp.

    Principal Euler branch only. Actual yaw ROM is within that branch for
    rated lower joints. Singular frames and unknown axes/ranges are HOLD.
    Knee yaw/roll SIGN=0 cannot be accepted just because a ROM entry exists.
    Toe controls without explicit ROM cannot be certified.
    """
    if name not in {j for j, _ in _LOWER} or not isinstance(rom, Mapping):
        raise RetargetError("unsupported target joint or ROM")
    limits = _limits(rom, name)
    signs = SIGN.get(name)
    if signs is None:
        # Existing pose_to_local_eulers falls back to (1,1,1), but this
        # prototype requires a confirmed explicit semantic-axis contract.
        raise RetargetError(f"{name}: no explicit semantic-axis contract")
    r = _rotation(local_rotation, "local rotation")
    cos_y = math.hypot(float(r[0, 0]), float(r[1, 0]))
    if cos_y <= _ROT_TOL:
        raise RetargetError(f"{name}: singular Euler decomposition")
    xyz = (math.atan2(float(r[2, 1]), float(r[2, 2])),
           math.atan2(float(-r[2, 0]), cos_y),
           math.atan2(float(r[1, 0]), float(r[0, 0])))
    # Check representability first. An unrepresentable rotation may also
    # have an incidental out-of-range component in its Euler decomposition.
    for field, angle, sign in zip(_FIELDS, xyz, signs, strict=True):
        if sign == 0 and abs(angle) > _DISABLED_AXIS_TOL:
            raise RetargetError(f"{name}: {field} not representable by target SIGN")
    semantic = []
    for field, angle, sign, (lo, hi) in zip(_FIELDS, xyz, signs, limits, strict=True):
        if sign == 0:
            value = 0.0
        else:
            value = math.degrees(angle / sign)
        if not lo <= value <= hi:
            raise RetargetError(f"{name}: {field} outside existing ROM")
        semantic.append(value)
    rebuilt = euler_xyz_matrix(*(math.radians(v) * s for v, s in zip(semantic, signs, strict=True)))
    err = float(np.max(np.abs(rebuilt.astype(np.float64) - r)))
    if err > _ROT_TOL:
        raise RetargetError(f"{name}: semantic rotation roundtrip mismatch")
    return SemanticAngles(*semantic, err)


@dataclass(frozen=True)
class ContactResidual:
    max_horizontal_drift_m: float
    max_vertical_drift_m: float
    centroid_horizontal_drift_m: float
    max_support_floor_distance_m: float
    minimum_foot_floor_clearance_m: float


def minimum_floor_clearance(foot_points, floor_m: float) -> float:
    points = np.asarray(foot_points, dtype=np.float64)
    if (points.ndim != 2 or points.shape[1] != 3 or not len(points)
            or not np.isfinite(points).all() or not math.isfinite(floor_m)):
        raise RetargetError("invalid foot sample/floor")
    # Safe finite residual even if a caller supplied huge finite coordinates.
    with np.errstate(over="ignore", invalid="ignore"):
        clearances = points[:, 1] - floor_m
    if not np.isfinite(clearances).all():
        raise RetargetError("nonfinite floor clearance")
    return float(np.min(clearances))


def support_contact_residual(foot_points, material_ids: tuple[int, ...],
                             world_anchor_points, floor_m: float) -> ContactResidual:
    """Measure fixed material correspondence residual; never move the foot.

    Source IDs index the same explicitly declared foot-point table each time;
    caller chooses a genuine heel/toe/flat patch. Reference points must remain
    fixed through its support interval. Per-ID drift catches yaw/slide that
    a moving closest point or centroid alone hides. Not a contact solver,
    GRF inference, threshold relaxation or whole-body floor guarantee.
    """
    points = np.asarray(foot_points, dtype=np.float64)
    clearance = minimum_floor_clearance(points, floor_m)
    if (not isinstance(material_ids, tuple) or not material_ids
            or any(type(i) is not int or not 0 <= i < len(points) for i in material_ids)
            or len(set(material_ids)) != len(material_ids)):
        raise RetargetError("invalid fixed unique material IDs")
    anchor = np.asarray(world_anchor_points, dtype=np.float64)
    if anchor.shape != (len(material_ids), 3) or not np.isfinite(anchor).all():
        raise RetargetError("invalid fixed world anchor")
    patch = points[list(material_ids)]
    with np.errstate(over="ignore", invalid="ignore"):
        delta = patch - anchor
        xz = delta[:, (0, 2)]
        drift = np.linalg.norm(xz, axis=1)
        centroid = float(np.linalg.norm(xz.mean(axis=0)))
        vertical = float(np.abs(delta[:, 1]).max())
        floor_distance = float(np.abs(patch[:, 1] - floor_m).max())
    if (not np.isfinite(delta).all() or not np.isfinite(drift).all()
            or not all(math.isfinite(v) for v in (centroid, vertical, floor_distance))):
        raise RetargetError("nonfinite contact residual")
    return ContactResidual(float(drift.max()), vertical, centroid, floor_distance, clearance)
