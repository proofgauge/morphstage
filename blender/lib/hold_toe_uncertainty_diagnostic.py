"""Local-only, data-free diagnostic for the original HOLD 004 and GNM pack.

The ensemble classifies *marker evidence*, never contact, force or flight.
The toe map is an explicit kinematic hypothesis, not a clinical MTP axis/ROM.
No scene changes, network, serialized poses or geometry.
"""
from __future__ import annotations

from dataclasses import replace
import numpy as np

from .hold_bvh_intake import evaluate_native_fk, reference_id_for_clip
from .hold_source_analysis import source_report, SOLE_NAMES, _gradient, _runs
from .hold_constrained_retarget_diagnostic import (
    FLOOR, FLOOR_TOL_L, ANCHOR_RESIDUAL_L, SLIP_L_S, SOURCE_WEIGHTS,
    diagnose_constrained_hold, _source_frames, _source_pitch_toe_pivot)
from .retarget_math_prototype import RetargetError
from .gnm_io import apply_morphs
from .plant import foot_masks
from .lbs import linear_blend_skin

CYCLE = (2859, 3003)
WINDOW = (2941, 2971)


def marker_votes(points, dt, leg, floor_est):
    """Per-marker count out of 12 fixed conditions. 0 is not proof of flight."""
    p = np.asarray(points, dtype=np.float64)
    if (p.ndim != 3 or p.shape[1:] != (4, 3) or not 2 <= len(p) <= 20_000
            or not np.isfinite(p).all() or not np.isfinite([dt, leg, floor_est]).all()
            or dt <= 0 or leg <= 0):
        raise ValueError("invalid source marker set")
    speed = np.linalg.norm(_gradient(p, dt), axis=2) / leg
    votes = np.zeros(p.shape[:2], dtype=np.uint8)
    for floor in (0., floor_est):
        h = np.abs(p[:, :, 2] - floor) / leg
        for hlim in (.01, .02, .03):
            for vlim in (.03, .06):
                votes += (h <= hlim) & (speed <= vlim)
    return votes


def _unit(x):
    x = np.asarray(x, dtype=np.float64)
    length = np.linalg.norm(x)
    if x.shape != (3,) or not np.isfinite(length) or length < 1e-8:
        raise ValueError("degenerate anatomical axis")
    return x / length


def _frame(lateral, up0, direction):
    """Side sign follows leftward neutral axis, never mirrored as a guess."""
    up0 = _unit(up0)
    z = _unit(direction)
    lr = _unit(lateral - up0 * np.dot(lateral, up0))
    x = _unit(lr - z * np.dot(lr, z))
    y = np.cross(z, x)
    if np.dot(y, up0) < .6 or np.dot(z, np.cross(lr, up0)) < .6:
        raise ValueError("toe axis not forward/upright in declared frame")
    return np.column_stack((x, y, z))


def _proper(R):
    R = np.asarray(R, dtype=np.float64)
    if (R.ndim < 2 or R.shape[-2:] != (3, 3) or not R.size
            or not np.isfinite(R).all()
            or np.max(np.abs(R.swapaxes(-1, -2) @ R - np.eye(3))) > 2e-6
            or np.max(np.abs(np.linalg.det(R) - 1)) > 2e-6):
        raise ValueError("invalid proper orientation")
    return R


def geometry_to_native(delta, geometry, bone):
    """Express signed canonical motion through native B, rather than using B.x."""
    D = _proper(delta); T = _proper(geometry); B = _proper(bone)
    if T.shape != (3, 3) or B.shape != (3, 3):
        raise ValueError("expected fixed bind frames")
    A = B.T @ T
    native = A @ D @ A.T
    direct = T @ D @ T.T
    residual = float(np.max(np.abs(B @ native @ B.T - direct)))
    if residual > 2e-6:
        raise ValueError("target basis oracle mismatch")
    return direct, residual


def _toe_series(clip, asset, current, neutral, source_names, target_names, side):
    p0, r0 = neutral
    foot, toe = [source_names[side.capitalize()+j] for j in ("Foot", "ToeBase")]
    joint = clip.joints[toe]
    if joint.parent != foot or len(joint.end_offsets) != 1:
        raise RetargetError("source toe does not have expected explicit end site")
    source_lr = p0[source_names["LeftUpLeg"]] - p0[source_names["RightUpLeg"]]
    S = _frame(source_lr, np.array([0., 0., 1.]), r0[toe] @ np.array(joint.end_offsets[0]))
    rest_relative = r0[foot].T @ r0[toe]
    moving_relative = current[:, foot].swapaxes(-1, -2) @ current[:, toe]
    D = S.T @ r0[toe] @ rest_relative.T @ moving_relative @ r0[toe].T @ S
    angles = np.arctan2(D[:, 2, 1], D[:, 1, 1])
    Rx = np.zeros_like(D)
    Rx[:, 0, 0] = 1.; Rx[:, 1, 1] = Rx[:, 2, 2] = np.cos(angles)
    Rx[:, 2, 1] = np.sin(angles); Rx[:, 1, 2] = -np.sin(angles)
    residual = float(np.max(np.abs(Rx-D)))
    if residual > 1e-6:
        raise RetargetError("source is not a pure sagittal toe hinge")

    bind = asset["joint_bind"].astype(np.float64)
    foot, toe = [target_names[side+"_"+j] for j in ("foot", "toe_base")]
    if asset["joint_parent"][toe] != foot or np.any(asset["joint_parent"] == toe):
        raise RetargetError("target is not the expected leaf toe")
    weights = (asset["skin_weight"] * (asset["skin_index"] == toe)).sum(axis=1)
    strong = asset["positions"][weights >= .8].astype(np.float64)
    if len(strong) < 10:
        raise RetargetError("insufficient dominant toe surface")
    # Cap chosen ONCE in bind geometry, ranked along horizontal ankle->toe.
    # No per-pose surface selection or inferred clinical axis from a leaf.
    heading = bind[toe] - bind[foot]
    heading[1] = 0.
    rank = strong @ _unit(heading)
    cap = strong[rank >= np.quantile(rank, .8)]
    tgt_lr = bind[target_names["left_leg"]] - bind[target_names["right_leg"]]
    T = _frame(tgt_lr, np.array([0., 1., 0.]), cap.mean(axis=0)-bind[toe])
    B = asset["bone_orient"][toe].astype(np.float64)
    local, error = geometry_to_native(D, T, B)
    return local, angles, {
        "target_dominant_vertices": len(strong), "target_distal_cap_vertices": len(cap),
        "source_pure_hinge_matrix_max_error": residual,
        "native_vs_direct_matrix_max_error": error,
        "native_B_coordinates_of_hypothetical_hinge": (B.T @ T[:, 0]).tolist(),
        "target_has_declared_toe_ROM": side+"_toe_base" in asset["rig"]["rom"],
    }


def _range(x):
    return [float(np.min(x)), float(np.max(x))]


def _selection(votes, dt):
    lo, hi = CYCLE
    v = votes[lo:hi+1]
    if v.shape != (hi-lo+1, 4):
        raise RetargetError("expected full candidate cycle")
    unknown = np.all(v == 0, axis=1)
    return {
        "frames_inclusive": [lo, hi], "source_samples": len(v),
        "no_marker_passes_all_12_frames": int(np.sum(np.all(v != 12, axis=1))),
        "no_marker_passes_any_condition_frames": int(unknown.sum()),
        "no_marker_passes_any_ranges": [[a+lo, b+lo] for a, b in _runs(unknown, dt)],
        "by_marker_all_12_frames": dict(zip(SOLE_NAMES, (v == 12).sum(axis=0).tolist(), strict=True)),
    }


def diagnose_toe_transition(clip, asset):
    if reference_id_for_clip(clip) != "004" or asset["manifest"]["sourceWeightsSha256"] != SOURCE_WEIGHTS:
        raise RetargetError("unexpected source/target provenance")
    cal, source = source_report(clip)
    repeat = source["best_window_contact_candidates"]["candidate_same_side_repeat"]
    if cal is None or repeat["candidate_onsets"] != [2859, 2929, 3003]:
        raise RetargetError("pinned source cycle differs")
    sn = {j.name:i for i, j in enumerate(clip.joints)}
    tn = {s:i for i, s in enumerate(asset["rig"]["jointNames"])}
    p, r = evaluate_native_fk(clip)
    rc = len(clip.joints[0].channels)
    raw = np.zeros((1, clip.channel_count)); raw[0, :rc] = clip.values[0, :rc]
    if not np.allclose(clip.values[:, :rc], raw[0, :rc], atol=1e-9, rtol=0):
        raise RetargetError("source outer root is not fixed")
    p0, r0 = evaluate_native_fk(replace(clip, values=raw))
    sole = p[:, [sn[s] for s in SOLE_NAMES]]
    votes = marker_votes(sole, clip.frame_time_s, cal.leg_length_native, cal.stationary_floor_native)
    first, last = WINDOW
    w = slice(first, last+1); cycle = slice(CYCLE[0], CYCLE[1]+1)
    if np.any(votes[w, 3] != 12):
        raise RetargetError("bounded right toe window lacks robust kinematic evidence")
    report = {"source_sha256": clip.sha256, "target_source_weights_sha256": SOURCE_WEIGHTS,
              "source_marker_evidence": _selection(votes, clip.frame_time_s),
              "measured_ground_reaction_forces": False, "full_gait_accepted": False,
              "clinical_axis_or_target_toe_ROM_validated": False, "production_changed": False,
              "window": {"frames_inclusive": [first, last], "span_s": (last-first)*clip.frame_time_s,
                         "right_heel_rise_native": float(sole[last, 2, 2]-sole[first, 2, 2]),
                         "right_toe_max_horizontal_drift_native": float(np.linalg.norm(
                             sole[w, 3, :2]-sole[first, 3, :2], axis=1).max())}}
    mapped = {}; report["toe_basis"] = {}
    for s in ("left", "right"):
        mapped[s], ang, status = _toe_series(clip, asset, r, (p0[0], r0[0]), sn, tn, s)
        status.update(source_cycle_angle_deg=_range(np.rad2deg(ang[cycle])),
                      source_window_angle_deg=_range(np.rad2deg(ang[w])))
        report["toe_basis"][s] = status
    # Reuse the exact previously gated right heel-off solve and its fixed
    # material ID/station; do not fit a new pivot or translate the root.
    data = _source_frames(clip, asset, "right")
    neutral = apply_morphs(asset, {})
    masks = dict(zip(("left", "right"), foot_masks(neutral), strict=True))
    _, _, ids, patch, anchors, _ = _source_pitch_toe_pivot(
        data, asset, neutral, "right", masks["right"], clip.frame_time_s, fit_pitch=True)
    if len(patch) != 1:
        raise RetargetError("baseline no longer has one prespecified pivot")
    pivot = patch[0]
    foot = tn["right_foot"]; toe = tn["right_toe_base"]
    skin_indices = asset["skin_index"][ids]; weights = asset["skin_weight"][ids]
    subset = {"positions": asset["positions"][ids],
              "morphs": {k:v[ids] for k,v in asset["morphs"].items()},
              "correctives": {k:v[ids] for k,v in asset["correctives"].items()}}
    trails = {mode: [] for mode in ("neutral", "source_angle")}
    floors = {mode: [] for mode in trails}; ticks = []
    def measure(i, seconds, joints, rotations, correctives):
        if not first <= i <= last:
            return
        rest = apply_morphs(subset, {}, correctives)
        ticks.append(i)
        for mode in trails:
            wr = rotations.copy()
            if mode == "source_angle":
                wr[toe] = rotations[foot].astype(np.float64) @ mapped["right"][i]
            sk = linear_blend_skin(rest, asset["joint_bind"], skin_indices, weights, joints, wr)
            if not np.isfinite(sk).all():
                raise RetargetError("nonfinite weighted target surface")
            floors[mode].append(float(sk[:, 1].min()-FLOOR)); trails[mode].append(sk[pivot].astype(np.float64))
    baseline = diagnose_constrained_hold(clip, asset, "right", frame_callback=measure,
                                          support_mode="fitted_right_pitch")
    if not baseline["local_partial_frame_callback_emitted"] or ticks != list(range(first, last+1)):
        raise RetargetError("baseline 39-frame solve/guard or callback coverage failed")
    length = data["lengths"]["right"]
    result = {}
    for mode in trails:
        points = np.array(trails[mode])
        err = np.linalg.norm(points-anchors[0], axis=1)
        slip = np.linalg.norm(np.diff(points[:, [0, 2]], axis=0), axis=1)/clip.frame_time_s
        gap = float(np.max(np.abs(points[:, 1]-FLOOR)))
        envelope = np.asarray(floors[mode])
        jerk = np.linalg.norm(np.diff(points, n=3, axis=0), axis=1)/clip.frame_time_s**3
        # No uniform vertical translation of this same posed surface can
        # meet both floor bands when pivot-to-min separation > 2*tolerance.
        # This does not rule out another pivot, orientation or coupled IK.
        separation = points[:, 1] - FLOOR - envelope
        result[mode] = {"old_pivot_above_current_lowest_m": _range(separation),
                        "frames_without_any_pure_translation_meeting_both_floor_bands":
                            int(np.sum(separation > 2*FLOOR_TOL_L*length)),
                        "same_fixed_point_error_max_m": float(err.max()),
                        "same_fixed_point_horizontal_slip_max_m_s": float(slip.max()),
                        "same_fixed_point_floor_gap_abs_max_m": gap,
                        "same_fixed_point_third_difference_max_m_s3": float(jerk.max()),
                        "stance_weighted_min_floor_m": _range(envelope),
                        "unchanged_stance_gates": {
                            "fixed_point": bool(err.max()/length <= ANCHOR_RESIDUAL_L),
                            "fixed_point_horizontal_slip": bool(slip.max()/length <= SLIP_L_S),
                            "fixed_point_floor": bool(gap/length < FLOOR_TOL_L),
                            "stance_floor": bool(np.max(np.abs(envelope))/length < FLOOR_TOL_L)
                        }}
    if not all(result["neutral"]["unchanged_stance_gates"].values()):
        raise RetargetError("neutral control no longer passes")
    report["same_ankle_same_pivot_actual_weighted_target"] = result
    report["toe_pose_accepted"] = False  # no declared rated ROM for target toe
    return report
