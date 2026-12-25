"""Binocular authoring on a posed skeleton. No model loader or render state."""

import numpy as np

EYES = ("left_eye", "right_eye")


def fixation(target, head_rotation, left_eye, right_eye, *, axes=None):
    """Solve both eye overrides in FK space, before placement and planting.

    Inputs are the target, parent head rotation, and two posed eye pivots.
    Optional axes map eye names to bind-pivot-to-neutral-pupil vectors.
    Limits are staging choices, not clinical measurements.
    """
    head = np.asarray(head_rotation, dtype=np.float64)
    point = np.asarray(target, dtype=np.float64)
    pivots = np.asarray([left_eye, right_eye], dtype=np.float64)
    if point.shape != (3,) or pivots.shape != (2, 3) or head.shape != (3, 3):
        raise ValueError("expected three points and one 3x3 rotation")
    if not (np.isfinite(head).all() and np.isfinite(pivots).all() and np.isfinite(point).all()):
        raise ValueError("nonfinite gaze geometry")
    if (not np.allclose(head.T @ head, np.eye(3), atol=2e-5, rtol=0)
            or abs(np.linalg.det(head) - 1) > 2e-5):
        raise ValueError("invalid head rotation")
    # Row vectors in the rotating head frame. Left is +X and forward is +Z.
    local = (point - pivots) @ head
    if local[1, 0] - local[0, 0] <= 1e-5 or np.min(local[:, 2]) <= 1e-5:
        raise ValueError("check pivot ordering and target depth")
    initial = np.array([[0., 0., 1.], [0., 0., 1.]])
    if axes is not None:
        initial = np.asarray([axes[eye] for eye in EYES], dtype=np.float64)
    if initial.shape != (2, 3) or not np.isfinite(initial).all() or np.min(initial[:, 2]) <= 1e-8:
        raise ValueError("invalid pupil direction")

    # Invert Ry(yaw) Rx(flex) with zero roll. Retain the forward solution.
    a, b, c = (initial / np.hypot.reduce(initial, axis=1, keepdims=True)).T
    x, y, z = (local / np.hypot.reduce(local, axis=1, keepdims=True)).T
    radius = np.hypot(b, c)
    if np.any(np.abs(y) >= radius):
        raise ValueError("unreachable fixation")
    pitch = np.degrees(np.arctan2(b, c) - np.arcsin(y / radius))
    depth = np.sqrt(radius**2 - y**2)
    yaw = np.degrees(np.arctan2(x, z) - np.arctan2(a, depth))
    if not (np.all(np.abs(pitch) <= 28) and np.all(np.abs(yaw) <= 32)):
        raise ValueError("turn the head or re-stage the target")
    return {eye: {"flex": float(pitch[i]), "yaw": float(yaw[i]), "roll": 0.0}
            for i, eye in enumerate(EYES)}


def fixation_from_fk(target, names, joints, rotations, *, axes=None):
    """Adapt solve_pose output. Re-evaluate a fresh pose with the overrides."""
    if any(names.count(k) != 1 for k in ("head", *EYES)):
        raise ValueError("expected one head and one of each eye")
    return fixation(target, rotations[names.index("head")],
                    joints[names.index("left_eye")], joints[names.index("right_eye")], axes=axes)

def focus_frame(asset, animation, time, target, *, axes=None):
    """Overlay fixation on a fresh frame, retaining the source clip and posture.

    Supply an actor-specific asset and the same animation dict passed to
    evaluate_animation (including pose and posture). A callable target receives
    a joint-name to position mapping in pre-plant FK metres. This function
    returns an animation dictionary for that instant, not a replacement clip.
    """
    from .motion import evaluate_animation, solve_pose

    if animation.get("motion_source"):
        raise ValueError("resolve external motion before authoring focus")
    raw = evaluate_animation(animation, time)
    if raw.support in ("lie", "sleep"):
        raise ValueError("skip fixation for a sleeping pose")
    joints, rotations, _, _ = solve_pose(asset, raw)
    names = asset["manifest"]["jointNames"]
    if callable(target):
        target = target(dict(zip(names, joints.copy(), strict=True)))
    eyes = fixation_from_fk(target, names, joints, rotations, axes=axes)
    return {**animation, "pose": {**(animation.get("pose") or {}), **eyes}}
