"""Opt-in arm-only geometry experiment for an unplaced ordinary walk."""
from __future__ import annotations

import math
from contextlib import nullcontext
from unittest.mock import patch

import numpy as np

from . import character as character_module
from . import motion
from .lbs import euler_xyz_matrix


def _unit(v):
    n = float(np.linalg.norm(v))
    if not math.isfinite(n) or n < 1e-8:
        raise ValueError("Degenerate arm basis")
    return v / n


def _basis(primary, plane):
    a = _unit(primary)
    b = _unit(plane - a * np.dot(a, plane))
    return np.column_stack((a, b, np.cross(a, b)))


def _arm_frame(bind, arm, elbow, hand):
    return _basis(bind[elbow] - bind[arm], bind[hand] - bind[elbow])


def correct_walk_arms(asset, time, joints, rotations, local, *, splay_deg=8.):
    """Replace only the arm subtrees, in the actual moving thorax frame.

    The rig's bind arm points approximately 44 degrees outward from down.
    Its legacy semantic flex mapping applies only 15% of the shoulder
    command and maps elbow flex to zero. Do not globally change SIGN.
    """
    if not math.isfinite(time) or time < 0 or not math.isfinite(splay_deg) or not 0 <= splay_deg <= 25:
        raise ValueError("Invalid ordinary walk arm comparison setting")
    p = joints.copy()
    r = rotations.copy()
    bind = asset["joint_bind"].astype(np.float64)
    parents = asset["joint_parent"]
    names = asset["manifest"]["jointNames"]
    thorax = rotations[names.index("spine_3")].astype(np.float64)
    phase = float(time) / motion.WALK_PERIOD
    results = {}
    for side, sign in (("left", 1.), ("right", -1.)):
        arm, elbow, hand = (names.index(f"{side}_{part}") for part in ("arm", "elbow", "hand"))
        # Contralateral sagittal rhythm: ipsilateral heel strike -> arm back.
        # This is a nominal, modest 26-degree excursion, not fitted mocap.
        swing = -sign * math.cos(2. * math.pi * phase)
        sagittal = math.radians(13. * swing)
        splay = math.radians(splay_deg)
        upper = np.array((sign * math.sin(splay),
                          -math.cos(splay) * math.cos(sagittal),
                          math.cos(splay) * math.sin(sagittal)))
        target = _basis(upper, np.array((0., 0., 1.)))
        rest = _arm_frame(bind, arm, elbow, hand)
        upper_world = thorax @ target @ rest.T
        r[arm] = upper_world
        p[elbow] = p[arm] + r[arm] @ (bind[elbow] - bind[arm])
        # Bend in the arm's sagittal-forward plane, including the actual
        # nonzero flexion already modeled in the GNM bind forearm.
        bend = 20. + 5. * swing
        bend_rad = math.radians(bend)
        fore = target[:, 0] * math.cos(bend_rad) + target[:, 1] * math.sin(bend_rad)
        fore_target = _basis(fore, -target[:, 0])
        fore_rest = _basis(bind[hand] - bind[elbow], -(bind[elbow] - bind[arm]))
        r[elbow] = thorax @ fore_target @ fore_rest.T
        p[hand] = p[elbow] + r[elbow] @ (bind[hand] - bind[elbow])
        r[hand] = r[elbow] @ euler_xyz_matrix(*local[hand])
        # Preserve existing relative wrist/finger controls in the reposed
        # arm, including the actual bind lengths. Nothing else is re-solved.
        subtree = {arm, elbow, hand}
        for i in range(hand + 1, len(names)):
            parent = int(parents[i])
            if parent not in subtree:
                continue
            subtree.add(i)
            p[i] = p[parent] + r[parent] @ (bind[i] - bind[parent])
            r[i] = r[parent] @ euler_xyz_matrix(*local[i])
        results[side] = {"sagittal_deg": math.degrees(sagittal), "splay_deg": splay_deg,
                         "elbow_flex_deg": bend, "indices": sorted(subtree)}
    return p, r, results


def evaluate_arm_only_preview(scene, time=0., character=None, *, splay_deg=8., shoulder_corrective=False):
    member = character or scene["character"]
    animation = scene.get("animation") or {}
    if scene.get("characters") or animation.get("clip") not in {"walk", "walk_cycle"} or any(
        animation.get(field) for field in ("sequence", "pose_keys", "motion_source", "morph_keys")
    ):
        raise ValueError("Arm comparison accepts a single direct ordinary walk only")
    if (member.get("gait") or {}).get("limp_side", "none") != "none" or member.get("pose") or member.get("posture"):
        raise ValueError("Arm comparison cannot override authored pose, posture or limp")
    if any(float(value) != 0 for value in (member.get("placement") or {}).values()):
        raise ValueError("Arm comparison accepts an unplaced identity actor")
    original_solve = character_module.solve_pose
    captured = {}

    def arm_solve(asset, pose, **kwargs):
        joints, rotations, local, correctives = original_solve(asset, pose, **kwargs)
        if pose.support != "walk" or np.any(pose.orient):
            raise ValueError("Unexpected ordinary walk pose")
        corrected_joints, corrected_rotations, report = correct_walk_arms(
            asset, time, joints, rotations, local, splay_deg=splay_deg,
        )
        changed = set(report["left"]["indices"]) | set(report["right"]["indices"])
        fixed = [i for i in range(len(joints)) if i not in changed]
        if not np.array_equal(joints[fixed], corrected_joints[fixed]) or not np.array_equal(
            rotations[fixed], corrected_rotations[fixed]
        ):
            raise RuntimeError("Arm-only solve changed a non-arm transform")
        # Corrective morphs must correspond to the new geometry rather than
        # the legacy semantic shoulder raise and effectively frozen elbow.
        correctives = dict(correctives)
        for side, suffix in (("left", "l"), ("right", "r")):
            correctives[f"raise_arm_{suffix}"] = 0.
            correctives[f"flex_elbow_{suffix}"] = report[side]["elbow_flex_deg"] / 140.
        captured.update(report=report, asset=asset, joints=corrected_joints, rotations=corrected_rotations)
        return corrected_joints, corrected_rotations, local, correctives

    if shoulder_corrective:
        from .walk_shoulder_corrective import shoulder_corrective_context
        context = shoulder_corrective_context(captured)
    else:
        context = nullcontext()
    with patch.object(character_module, "solve_pose", arm_solve), context:
        result = character_module.evaluate_character(scene, time, member)
    if shoulder_corrective:
        hips = captured["asset"]["manifest"]["jointNames"].index("hips")
        translation = result["joints"][hips]-captured["joints"][hips]
        expected = captured["body_predicted"]+translation
        error = float(np.linalg.norm(result["body"]-expected,axis=1).max())
        if error > 1e-6 or not math.isfinite(error):
            raise ValueError(f"Rendered body differs from shared shoulder corrective: {error:.9g} m")
        captured["shoulder_report"]["full_body_match_m"] = error
        result["shoulder_comparison"] = captured["shoulder_report"]
    result["arm_comparison"] = captured["report"]
    return result
