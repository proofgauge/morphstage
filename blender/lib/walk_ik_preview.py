"""Explicit comparison-only adapter for full GNM skin and wardrobe evaluation."""
from __future__ import annotations

import json
import math
from unittest.mock import patch

import numpy as np

from . import character as character_module
from . import motion
from .gnm_io import apply_morphs
from .lbs import linear_blend_skin
from .walk_ik import FLOOR
from .walk_ik_contact import solve_weighted_contacts
from .walk_ik_gnm import foot_context, calibrate_footprints


def _pitch(rotation):
    return math.degrees(math.atan2(float(rotation[2,1]), float(rotation[2,2])))


def _require_scene(scene, member):
    animation = scene.get("animation") or {}
    if scene.get("characters"):
        raise ValueError("Preview requires exactly one character")
    if animation.get("clip") not in {"walk","walk_cycle"} or any(animation.get(field) for field in ("sequence","pose_keys","motion_source")):
        raise ValueError("Preview accepts a direct ordinary walk only")
    if (member.get("gait") or {}).get("limp_side","none") != "none" or member.get("posture") or member.get("pose"):
        raise ValueError("Preview does not override authored gait, posture or joint controls")
    if any(float(value) != 0 for value in (member.get("placement") or {}).values()):
        raise ValueError("Preview requires an unplaced identity character")


def evaluate_weighted_walk_preview(scene, time, character=None, *, toe_roll_deg=48.):
    """Use the existing body/wardrobe renderer with one experimental leg solve.

    Scoped patches are for this standalone preview process only. No default
    motion or renderer caller is changed by importing this module.
    """
    member = character or scene["character"]
    _require_scene(scene, member)
    asset = character_module.get_asset()
    morphs = member["morphs"]
    setup = foot_context(asset, morphs)
    _, source, subset, parts, _, _ = setup
    legs, flat_reference, side_sources = calibrate_footprints(setup)
    joint_bind = asset["joint_bind"]
    names = asset["manifest"]["jointNames"]
    hips = names.index("hips")
    original_solve = character_module.solve_pose
    captured = {}

    def solve_preview(actual, pose, **kwargs):
        if actual is not asset or pose.support != "walk" or np.any(pose.orient):
            raise ValueError("Unexpected preview pose or actual asset")
        template = motion.clone_pose(pose)
        # The prototype's shared pelvis uses neutral hips. Preserve the other
        # authored upper-body counter-motion; do not leave legs disconnected
        # from an independently rotated pelvis.
        template.joint("hips").flex = 0.
        template.joint("hips").yaw = 0.
        template.joint("hips").roll = 0.
        base_joints, base_rotations, _, _ = original_solve(asset,template,**kwargs)
        if not np.allclose(base_rotations[hips],np.eye(3),atol=1e-6):
            raise ValueError("Preview hips orientation does not match the IK pelvis")

        def evaluate(root, solved):
            delta = (joint_bind[hips] + root - base_joints[hips]).astype(np.float32)
            joints = base_joints + delta
            rotations = base_rotations.copy()
            evaluated_pose = motion.clone_pose(template)
            evaluated_pose.root = root.astype(np.float32)
            for side, q in solved.items():
                _, _, _, ids, _, _, _ = parts[side]
                for index, pos, rot in zip(ids, ("hip","knee","ankle","toe_joint"),
                                           ("upper_rotation","lower_rotation","foot_rotation","toe_rotation"),strict=True):
                    joints[index],rotations[index] = q[pos],q[rot]
                # Only these angle metadata are used by the existing
                # corrective rules. Actual skin transforms are the solved
                # world matrices, not a round-trip through Euler channels.
                evaluated_pose.joint(f"{side}_leg").flex = -_pitch(q["upper_rotation"])
                evaluated_pose.joint(f"{side}_knee").flex = q["knee_flex"]
                evaluated_pose.joint(f"{side}_foot").flex = _pitch(q["lower_rotation"].T @ q["foot_rotation"])
                evaluated_pose.joint(f"{side}_toe_base").flex = math.degrees(q["toe_relative_angle"])
            correctives = motion.pose_corrective_weights(evaluated_pose)
            rest = apply_morphs(subset,morphs,correctives)
            vertices = linear_blend_skin(rest,joint_bind,asset["skin_index"][source],
                                         asset["skin_weight"][source],joints,rotations)
            captured.update(joints=joints,rotations=rotations,pose=evaluated_pose,
                            correctives=correctives,feet=vertices)
            return {side:vertices[indices] for side,indices in side_sources.items()}

        root, solved, _, contacts, info = solve_weighted_contacts(
            legs,float(time),flat_reference,evaluate,toe_roll_deg=toe_roll_deg,
        )
        actual_pose = captured["pose"]
        pose.joints = actual_pose.joints
        pose.root = actual_pose.root.copy()
        pose.expression = dict(actual_pose.expression)
        captured.update(solved=solved,contacts=contacts,info=info)
        local = motion.pose_to_local_eulers(actual_pose,names)
        return captured["joints"],captured["rotations"],local,captured["correctives"]

    def no_second_plant(evaluated):
        # Direct upright preview already has actual-foot contact constraints.
        # Do not translate the already skinned body/garments a second time.
        if np.any(evaluated["pose"].orient):
            raise ValueError("Preview does not support additional root orientation")
        return evaluated

    with patch.object(character_module,"solve_pose",solve_preview), patch.object(
        character_module,"apply_orient_and_plant",no_second_plant
    ):
        result = character_module.evaluate_character(scene,time,member)
    # Verify contact computations and the full-body path skinned the same
    # corrected rest vertices with the same world joint matrices.
    actual = result["body"][source]
    mismatch = float(np.linalg.norm(actual-captured["feet"],axis=1).max())
    if not math.isfinite(mismatch) or mismatch > 1e-6:
        raise ValueError(f"Full-body preview differs from the contact solve: {mismatch} m")
    report = {}
    for side, (mask, heel, fore, ids, _, _, length) in parts.items():
        points = actual[side_sources[side]]
        c = captured["contacts"][side]
        q = captured["solved"][side]
        min_gap = float((points[:,1].min()-FLOOR)/length)
        residual = (None if c["target"] is None else
                    float(np.linalg.norm(points[c["source_index"]]-c["target"])/length))
        ankle_flex = _pitch(q["lower_rotation"].T @ q["foot_rotation"])
        bounds = asset["rig"]["rom"][f"{side}_foot"]["flex"]
        # Hard physical nonpenetration/anchor checks remain active even in a
        # comparison-only render. Artistic/motion-trajectory gates are still
        # separate and unresolved.
        if min_gap < -2e-5 or not bounds[0]-1e-5 <= ankle_flex <= bounds[1]+1e-5:
            raise ValueError(f"Preview floor/ankle ROM violation at {time} {side}: {min_gap}, {ankle_flex}")
        if residual is not None and (residual > .02 or abs(min_gap) >= 2e-5 or
                                    abs(float(points[c["source_index"],1]-FLOOR)/length) >= 2e-5):
            raise ValueError(f"Preview contact violation at {time} {side}: {residual}, {min_gap}")
        report[side] = {
            "contact": c["mode"], "min_gap_L": min_gap, "target_residual_L": residual,
            "heel_rise_L": float((actual[heel,1].min()-actual[fore,1].min())/length),
            "ankle_local_flex_deg": ankle_flex,
            "toe_relative_deg": math.degrees(q["toe_relative_angle"]),
        }
    print("MORPHSTAGE_WEIGHTED_PREVIEW_FRAME " + json.dumps({
        "time":time,"toe_roll_deg":toe_roll_deg,"root":result["pose"].root.tolist(),
        "full_skin_match_max_m":mismatch, "solver":captured["info"],"feet":report,
        "scope":"comparison-only, not motion or wardrobe quality acceptance",
    },allow_nan=False,separators=(",",":")))
    return result
