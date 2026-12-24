"""Actual GNM foot-vertex comparison for isolated IK; not full-avatar rendering."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib import motion  # noqa: E402
from lib.gnm_io import apply_morphs, load_gnm_asset  # noqa: E402
from lib.lbs import linear_blend_skin  # noqa: E402
from lib.plant import foot_masks, plant_locomotion, reset_locomotion, shift_xyz, stance_side  # noqa: E402
from lib.walk_ik import FLOOR, PERIOD, TOE_OFF, _rx, foot_geometry, solve_walk  # noqa: E402
from lib.walk_ik_contact import solve_weighted_contacts  # noqa: E402

SAMPLES_PER_CYCLE = 60
SIDES = ("left", "right")


def _setup():
    asset = load_gnm_asset()
    manifest = asset["manifest"]
    assert (manifest["vertexCount"], manifest["triangleCount"], manifest["jointCount"]) == (37105, 74000, 64)
    assert manifest.get("sourceWeightsSha256") == "262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
    names = manifest["jointNames"]
    joint_bind = asset["joint_bind"]
    source = np.flatnonzero(np.logical_or(*foot_masks(asset["positions"])))
    subset = {
        "positions": asset["positions"][source],
        "morphs": {k: v[source] for k, v in asset["morphs"].items()},
        "correctives": {k: v[source] for k, v in asset["correctives"].items()},
    }
    bind = subset["positions"]
    parts, legs = {}, {}
    for side, mask in zip(SIDES, foot_masks(bind), strict=True):
        indices = [names.index(f"{side}_{part}") for part in ("leg", "knee", "foot", "toe_base")]
        h, k, a, t = (joint_bind[index] for index in indices)
        low = mask & (bind[:, 1] <= float(bind[mask, 1].min()) + 0.04)
        rear_cut, front_cut = np.quantile(bind[low, 2], (0.30, 0.70))
        heel = low & (bind[:, 2] <= rear_cut)
        fore = low & (bind[:, 2] >= front_cut)
        mid = low & (bind[:, 2] > rear_cut) & (bind[:, 2] < front_cut)
        assert heel.any() and fore.any() and mid.any()
        def lowest(region):
            ids = np.flatnonzero(region)
            return int(ids[np.argmin(bind[ids, 1])])
        heel_id, toe_id, mid_id = lowest(heel), lowest(fore), lowest(mid)
        legs[side] = foot_geometry(h, k, a, t, bind[heel_id], bind[mid_id], bind[toe_id])
        parts[side] = (mask, heel, fore, indices, heel_id, toe_id, sum(legs[side]["lengths"]))
    morphs = json.loads((ROOT / "schema/morphs.json").read_text(encoding="utf-8"))["defaults"]
    return asset, source, subset, parts, legs, morphs


def _calibrate(setup):
    asset, source, subset, parts, legs, morphs = setup
    bind, joint_bind = subset["positions"], asset["joint_bind"]
    rest = apply_morphs(subset, morphs)
    calibrated, flat_reference, side_sources = {}, {}, {}
    for side, (mask, heel, fore, ids, heel_id, toe_id, length) in parts.items():
        low = mask & (bind[:,1] <= float(bind[mask,1].min()) + .04)
        lo, hi = np.quantile(bind[low,2], (.3,.7))
        mid = np.flatnonzero(low & (bind[:,2] > lo) & (bind[:,2] < hi))
        mid_id = int(mid[np.argmin(bind[mid,1])])
        g = legs[side]
        calibrated[side] = foot_geometry(g["hip"],g["knee"],g["ankle"],g["toe"],
                                        rest[heel_id],rest[mid_id],rest[toe_id])
        # Fixed neutral morphed footprint, including the actual source weights.
        # Future dynamic correctives are evaluated in the callback, never used
        # to move this scheduled world reference.
        jj = joint_bind.copy()
        rr = np.repeat(np.eye(3,dtype=np.float32)[None],len(joint_bind),axis=0)
        foot, toe = ids[2:]
        rotation = _rx(calibrated[side]["flat"])
        rr[foot] = rr[toe] = rotation
        jj[toe] = joint_bind[foot] + rotation @ (joint_bind[toe]-joint_bind[foot])
        flat = linear_blend_skin(rest,joint_bind,asset["skin_index"][source],asset["skin_weight"][source],jj,rr)
        side_sources[side] = np.flatnonzero(mask)
        flat_reference[side] = flat[side_sources[side]]
    return calibrated, flat_reference, side_sources


def _trace(setup, times, use_ik, *, weighted=False):
    asset, source, subset, parts, legs, morphs = setup
    names, bind, joint_bind = asset["manifest"]["jointNames"], subset["positions"], asset["joint_bind"]
    hip = names.index("hips")
    records = {side: [] for side in SIDES}
    contacts = {side: [] for side in SIDES}
    pelvis = []
    key = "isolated-ik-legacy"
    if weighted:
        legs, flat_reference, side_sources = _calibrate(setup)
    reset_locomotion(key)
    try:
        for sample_index, t0 in enumerate(times):
            t = float(t0)
            plans = None
            selected = None
            info = {"iterations":0,"residual_m":0.}
            if use_ik:
                captured = {}

                def evaluate(root, solved):
                    # Actual GNM leg/foot global transforms; unresolved upper
                    # body is neutral. All weighted foot sources are evaluated.
                    jj = (joint_bind + root).astype(np.float32)
                    rr = np.repeat(np.eye(3, dtype=np.float32)[None], len(names), axis=0)
                    pose = motion.empty_pose()
                    for side in SIDES:
                        _, _, _, ids, _, _, _ = parts[side]
                        q = solved[side]
                        for i, key_pos, key_rot in zip(ids, ("hip", "knee", "ankle", "toe_joint"),
                                                       ("upper_rotation", "lower_rotation", "foot_rotation", "toe_rotation"), strict=True):
                            jj[i], rr[i] = q[key_pos], q[key_rot]
                        pose.joint(f"{side}_knee").flex = q["knee_flex"]
                        a, b = legs[side]["lengths"]
                        assert abs(np.linalg.norm(q["knee"]-q["hip"])-a) < 1e-7
                        assert abs(np.linalg.norm(q["ankle"]-q["knee"])-b) < 1e-7
                    rest = apply_morphs(subset,morphs,motion.pose_corrective_weights(pose))
                    feet = linear_blend_skin(rest,joint_bind,asset["skin_index"][source],
                                             asset["skin_weight"][source],jj,rr)
                    captured.update(joints=jj, pose=pose, feet=feet)
                    return {side:feet[side_sources[side]] for side in SIDES} if weighted else {}

                try:
                    if weighted:
                        _, plans, _, selected, info = solve_weighted_contacts(legs,t,flat_reference,evaluate)
                    else:
                        root, plans = solve_walk(legs, t)
                        evaluate(root, plans)
                except ValueError as err:
                    print("MORPHSTAGE_WALK_IK_UNREACHABLE " + json.dumps({"time": t, "reason": str(err), "weighted":weighted}))
                    raise
                joints, pose, feet = (captured[name] for name in ("joints","pose","feet"))
            else:
                pose = motion.evaluate_animation({"clip": "walk"}, t)
                joints, rotations, _, correctives = motion.solve_pose(asset, pose)
                rest = apply_morphs(subset, morphs, correctives)
                feet = linear_blend_skin(rest, joint_bind, asset["skin_index"][source],
                                         asset["skin_weight"][source], joints, rotations)
                d = plant_locomotion(feet, bind, pose.support, t, key)
                feet = shift_xyz(feet, d)
                joints = shift_xyz(joints, d)
            assert np.isfinite(feet).all() and np.isfinite(joints).all()
            pelvis.append(joints[hip].copy())
            for side, (mask, heel, fore, ids, heel_id, toe_id, length) in parts.items():
                _, _, ankle, toe = ids
                if len(times) == 2*SAMPLES_PER_CYCLE+1:
                    phase = ((sample_index + (SAMPLES_PER_CYCLE//2 if side == "right" else 0)) % SAMPLES_PER_CYCLE)/SAMPLES_PER_CYCLE
                else:
                    phase = (t/PERIOD + (0.5 if side == "right" else 0.0)) % 1.0
                records[side].append([
                    phase, float((joints[ankle, 1]-FLOOR)/length),
                    float((joints[ankle, 2]-joints[hip, 2])/length),
                    float((joints[toe, 1]-FLOOR)/length),
                    float((feet[mask, 1].min()-FLOOR)/length),
                    float((feet[heel, 1].min()-FLOOR)/length),
                    float((feet[fore, 1].min()-FLOOR)/length),
                    pose.joints[f"{side}_knee"].flex, float(stance_side("walk",t)==side),
                    float(feet[heel,0].mean()/length), float(feet[heel,2].mean()/length),
                    float(feet[fore,0].mean()/length), float(feet[fore,2].mean()/length),
                    float(joints[ankle,0]/length), float(joints[ankle,2]/length),
                ])
                if plans is not None:
                    q = plans[side]
                    local = q["lower_rotation"].T @ q["foot_rotation"]
                    ankle_flex = float(np.degrees(np.arctan2(local[2,1],local[2,2])))
                    toe_flex = float(np.degrees(q["toe_relative_angle"]))
                    marker = q["contact"]
                    if marker is None:
                        contacts[side].append([0.,0.,0.,0.,1.,-1.,ankle_flex,toe_flex,info["residual_m"]])
                    else:
                        if weighted:
                            index = int(side_sources[side][selected[side]["source_index"]])
                            target = selected[side]["target"]
                        else:
                            index = heel_id if marker == "heel" else toe_id
                            target = q["target"]
                        gap = (feet[index] - target)/length
                        # Anatomical-region check is based on authored foot
                        # pitch and fixed bind weights/position, not on gap.
                        # Near-flat roll allows either region; heel/toe rolls
                        # require their respective rear/front component.
                        physical = source[index]
                        tilt = float(np.degrees(q["foot_angle"] - legs[side]["flat"]))
                        fw = float(asset["skin_weight"][physical][asset["skin_index"][physical] == ids[2]].sum())
                        tw = float(asset["skin_weight"][physical][asset["skin_index"][physical] == ids[3]].sum())
                        z = float(bind[index,2])
                        region_ok = True
                        if tilt < -2:
                            region_ok = fw >= .5 and z < joint_bind[ids[3],2]
                        elif tilt > 2:
                            region_ok = tw >= .5 or z >= joint_bind[ids[3],2]-.03
                        contacts[side].append([1. if marker == "heel" else 2., *map(float,gap),
                                               float(region_ok),float(physical),ankle_flex,toe_flex,info["residual_m"]])
    finally:
        reset_locomotion(key)
    average_length = sum(parts[side][-1] for side in SIDES)/2
    return {side: np.asarray(v) for side,v in records.items()}, {side: np.asarray(v) for side,v in contacts.items()}, np.asarray(pelvis)/average_length


def _metrics(samples):
    (phase, ankle_y, ankle_z, toe_y, sole, heel, forefoot, knee, stance,
     heel_x, heel_z, front_x, front_z, ankle_x, ankle_world_z) = samples.T
    trailing = (phase >= 0.50) & (phase <= 0.82) & (ankle_z < 0)
    swing = (phase >= 0.64) & (phase <= 0.96)
    mid_swing = (phase >= 0.70) & (phase <= 0.84)
    contact = (phase >= 0.35) & (phase <= 0.66) & (np.abs(forefoot) <= 0.02)
    primary_stance = stance > 0.5
    dt = motion.WALK_PERIOD / SAMPLES_PER_CYCLE

    def near_contact_speed(x, z, gap):
        active = primary_stance & (np.abs(gap) <= 0.02)
        paired = active[1:] & active[:-1]
        values = np.linalg.norm(np.diff(np.column_stack((x, z)), axis=0), axis=1) / dt
        return int(paired.sum()), float(values[paired].max()) if paired.any() else None

    heel_pairs, heel_speed = near_contact_speed(heel_x, heel_z, heel)
    front_pairs, front_speed = near_contact_speed(front_x, front_z, forefoot)
    ankle_world = np.column_stack((ankle_x, ankle_y, ankle_world_z))
    ankle_speed = np.linalg.norm(np.diff(ankle_world, axis=0), axis=1) / dt
    # Includes the existing root/plant handoff impulse; not a clinical jerk measure.
    ankle_jerk = np.linalg.norm(np.diff(ankle_world, n=3, axis=0), axis=1) / dt**3
    # A natural heel rise is meaningful only while the front of that same
    # foot remains near the floor; it is not the peak height of a swing.
    return {
        "rear_sample_count": int(trailing.sum()),
        "rear_ankle_peak": float(ankle_y[trailing].max()) if trailing.any() else None,
        "rear_ankle_distance": float((-ankle_z[trailing]).max()) if trailing.any() else None,
        "forefoot_contact_count": int(contact.sum()),
        "heel_rise_on_forefoot": float((heel[contact] - forefoot[contact]).max()) if contact.any() else None,
        "last_forefoot_contact_phase": float(phase[contact].max()) if contact.any() else None,
        "sole_min_non_primary": float(sole[~primary_stance].min()),
        "heel_contact_pairs": heel_pairs,
        "forefoot_contact_pairs": front_pairs,
        "heel_contact_speed_max": heel_speed,
        "forefoot_contact_speed_max": front_speed,
        "ankle_world_speed_max": float(ankle_speed.max()),
        "ankle_world_jerk_max": float(ankle_jerk.max()),
        "sole_min_swing": float(sole[swing].min()),
        "sole_min_mid_swing": float(sole[mid_swing].min()),
        "toe_joint_min_mid_swing": float(toe_y[mid_swing].min()),
        "peak_knee": float(knee.max()),
        "stance_gap_max": float(np.abs(sole[stance > 0.5]).max()),
    }



def _true_contact_metrics(samples, contact):
    active = contact[:, 0] > 0
    swing = ~active
    mid = swing & (samples[:, 0] >= .70) & (samples[:, 0] <= .84)
    same_source = contact[1:,5] == contact[:-1,5]
    heel_pairs = (contact[1:, 0] == 1) & (contact[:-1, 0] == 1) & same_source
    toe_pairs = (contact[1:, 0] == 2) & (contact[:-1, 0] == 2) & same_source
    same = heel_pairs | toe_pairs
    # Anchor world target is constant through each planned heel/toe interval.
    # Changes in residual XZ in consecutive samples measure actual skin slip.
    slip = np.linalg.norm(np.diff(contact[:, [1, 3]], axis=0), axis=1)/(PERIOD/SAMPLES_PER_CYCLE)
    # Missing planned samples are explicit unavailable values, never invented
    # zero errors or evidence of a stationary foot. The gate checks counts.
    return {
        "contact_count": int(active.sum()),
        "heel_count": int(np.count_nonzero(contact[:, 0] == 1)),
        "toe_count": int(np.count_nonzero(contact[:, 0] == 2)),
        "true_swing_count": int(swing.sum()),
        "mid_swing_count": int(mid.sum()),
        "heel_contact_pairs": int(heel_pairs.sum()),
        "toe_contact_pairs": int(toe_pairs.sum()),
        "target_residual_max": float(np.linalg.norm(contact[active, 1:4], axis=1).max()) if active.any() else None,
        "anchor_floor_gap_abs_max": float(np.abs(contact[active, 2]).max()) if active.any() else None,
        "stance_sole_gap_abs_max": float(np.abs(samples[active, 4]).max()) if active.any() else None,
        "contact_slip_max": float(slip[same].max()) if same.any() else None,
        "heel_contact_slip_max": float(slip[heel_pairs].max()) if heel_pairs.any() else None,
        "toe_contact_slip_max": float(slip[toe_pairs].max()) if toe_pairs.any() else None,
        "min_floor_all": float(samples[:, 4].min()),
        "min_true_swing": float(samples[swing, 4].min()) if swing.any() else None,
        "min_mid_swing": float(samples[mid, 4].min()) if mid.any() else None,
        "wrong_region_count": int(np.count_nonzero(active & (contact[:,4] == 0))),
        "local_ankle_flex_min": float(contact[:,6].min()),
        "local_ankle_flex_max": float(contact[:,6].max()),
        "local_toe_flex_min": float(contact[:,7].min()),
        "local_toe_flex_max": float(contact[:,7].max()),
        "max_solver_residual_m": float(contact[:,8].max()),
    }


def test_real_gnm_deterministic_ik_contact_and_legacy_comparison(capsys):
    setup = _setup()
    times = np.arange(2*SAMPLES_PER_CYCLE+1)*PERIOD/SAMPLES_PER_CYCLE
    old, _, old_root = _trace(setup, times, False)
    prior, prior_contact, _ = _trace(setup, times, True)
    new, contact, new_root = _trace(setup, times, True, weighted=True)
    a = {side: _metrics(old[side]) for side in SIDES}
    b = {side: _metrics(new[side]) for side in SIDES}
    previous = {side: _true_contact_metrics(prior[side], prior_contact[side]) for side in SIDES}
    actual = {side: _true_contact_metrics(new[side], contact[side]) for side in SIDES}
    dual = (contact["left"][:,0]>0) & (contact["right"][:,0]>0)
    dual_count = int(dual.sum())
    dual_error = max(float(np.linalg.norm(contact[side][dual,1:4],axis=1).max()) for side in SIDES) if dual_count else None
    dual_anchor_y = max(float(np.abs(contact[side][dual,2]).max()) for side in SIDES) if dual_count else None
    dual_floor = max(float(np.abs(new[side][dual,4]).max()) for side in SIDES) if dual_count else None
    handoff = np.arange(SAMPLES_PER_CYCLE//2,len(times),SAMPLES_PER_CYCLE//2)
    old_jump = float(np.linalg.norm(old_root[handoff]-old_root[handoff-1],axis=1).max())
    new_jump = float(np.linalg.norm(new_root[handoff]-new_root[handoff-1],axis=1).max())
    # Preserve the former single-primary metric as an explicit comparison
    # rather than interpreting genuine secondary support as airborne swing.
    with capsys.disabled():
        print("MORPHSTAGE_WALK_IK_REAL " + json.dumps({
            "old":a,"ik":b,"prior_rigid_contact":previous,"true_contact":actual,"double_support_samples":dual_count,
            "double_support_target_residual_max":dual_error,
            "double_support_anchor_floor_gap_abs_max":dual_anchor_y,
            "double_support_sole_gap_abs_max":dual_floor,
            "old_handoff":old_jump,"ik_handoff":new_jump,
            "old_samples":{side:np.round(old[side],5).tolist() for side in SIDES},
            "ik_samples":{side:np.round(new[side],5).tolist() for side in SIDES},
            "ik_contact_columns":["mode_0swing_1heel_2toe","x_residual","y_residual","z_residual","region_eligible","source_id","ankle_local_flex","toe_local_flex","solver_residual_m"],
            "ik_contacts":{side:np.round(contact[side],5).tolist() for side in SIDES},
        }, allow_nan=False,separators=(",",":")))
    assert dual_count >= 4
    assert dual_error <= 0.02 and dual_anchor_y < 2e-5 and dual_floor < 2e-5, (dual_error, dual_anchor_y, dual_floor)
    for side in SIDES:
        legacy, ik, real = a[side], b[side], actual[side]
        assert min(real["heel_count"], real["toe_count"], real["true_swing_count"], real["mid_swing_count"]) >= 4, (side, real)
        assert min(real["heel_contact_pairs"], real["toe_contact_pairs"]) >= 2, (side, real)
        assert real["min_floor_all"] >= -2e-5, (side, real)
        assert real["min_true_swing"] >= -2e-5 and real["min_mid_swing"] > .004, (side, real)
        assert real["target_residual_max"] <= .02, (side, real)
        # All scheduled contacts, including the secondary foot, must actually
        # touch the plane. A target within 2% length alone could hover.
        assert real["anchor_floor_gap_abs_max"] < 2e-5 and real["stance_sole_gap_abs_max"] < 2e-5, (side, real)
        assert real["heel_contact_slip_max"] <= .30 and real["toe_contact_slip_max"] <= .30, (side, real)
        assert real["wrong_region_count"] == 0, (side, real)
        limits = setup[0]["rig"]["rom"][f"{side}_foot"]["flex"]
        assert limits[0]-1e-5 <= real["local_ankle_flex_min"] <= real["local_ankle_flex_max"] <= limits[1]+1e-5, (side, real)
        assert min(legacy["rear_sample_count"],ik["rear_sample_count"]) >= 4
        assert ik["rear_ankle_peak"] <= legacy["rear_ankle_peak"]-.015
        assert max(.02,.70*legacy["rear_ankle_distance"]) <= ik["rear_ankle_distance"] <= legacy["rear_ankle_distance"]+.02
        assert min(legacy["forefoot_contact_count"],ik["forefoot_contact_count"]) >= 4
        assert ik["heel_rise_on_forefoot"] >= max(.015,legacy["heel_rise_on_forefoot"]-.02)
        assert ik["last_forefoot_contact_phase"] >= max(.50,legacy["last_forefoot_contact_phase"]-.04)
        assert ik["sole_min_swing"] >= max(0.,legacy["sole_min_swing"]-.01)
        assert ik["toe_joint_min_mid_swing"] >= legacy["toe_joint_min_mid_swing"]-.02
        assert ik["peak_knee"] < legacy["peak_knee"], (side, legacy, ik)
        # Retain the comparable old near-floor primary foot region proxies in
        # addition to the physically scheduled contact checks above. The
        # scheduled heel/toe samples are never selected by this proxy.
        for region in ("heel", "forefoot"):
            pairs = f"{region}_contact_pairs"
            speed = f"{region}_contact_speed_max"
            assert min(legacy[pairs], ik[pairs]) >= 2, (side, region, legacy, ik)
            assert ik[speed] <= legacy[speed] + .30, (side, region, legacy, ik)
        assert ik["ankle_world_speed_max"] <= 1.15*legacy["ankle_world_speed_max"]
        assert ik["ankle_world_jerk_max"] <= 1.15*legacy["ankle_world_jerk_max"]
    assert new_jump <= old_jump+.02


def test_real_gnm_ik_long_stride_and_playback_order(capsys):
    setup = _setup()
    long_times = np.arange(8*24+1)*PERIOD/24
    _, _, a = _trace(setup,long_times,False)
    _, _, b = _trace(setup,long_times,True,weighted=True)
    old_stride = np.diff(a[::24,2])
    new_stride = np.diff(b[::24,2])
    common = np.arange(13)/6
    rate = {}
    for fps in (24,30,60):
        ticks = np.arange(int(np.ceil(2*PERIOD*fps))+1)/fps
        feet, _, pelvis = _trace(setup,ticks,True,weighted=True)
        ids = np.arange(len(common))*(fps//6)
        np.testing.assert_allclose(ticks[ids],common,atol=1e-9)
        rate[fps]=(pelvis[ids],{side:feet[side][ids] for side in SIDES})
    # Same requested times in a different order, without integration state.
    scrambled = common[::-1]
    feet, _, pelvis = _trace(setup,scrambled,True,weighted=True)
    rate["seek"]=(pelvis[::-1],{side:feet[side][::-1] for side in SIDES})
    ref_p,ref_feet=rate[60]
    errors={}
    for label,(points,samples) in rate.items():
        error={"pelvis":float(np.linalg.norm(points-ref_p,axis=1).max())}
        for side in SIDES:
            error[f"{side}_ankle"]=float(np.linalg.norm(samples[side][:,[13,1,14]]-ref_feet[side][:,[13,1,14]],axis=1).max())
            error[f"{side}_sole"]=float(np.abs(samples[side][:,4]-ref_feet[side][:,4]).max())
        errors[str(label)]=error
    lateral_a=float(np.abs(a[::24,0]-a[0,0]).max())
    lateral_b=float(np.abs(b[::24,0]-b[0,0]).max())
    with capsys.disabled():
        print("MORPHSTAGE_WALK_IK_RATE " + json.dumps({
            "old_strides":old_stride.tolist(),"ik_strides":new_stride.tolist(),
            "old_total":float(old_stride.sum()),"ik_total":float(new_stride.sum()),
            "lateral_old":lateral_a,"lateral_ik":lateral_b,"playback":errors,
        },allow_nan=False,separators=(",",":")))
    assert np.all(old_stride>0) and np.all(new_stride>0)
    assert np.all(np.abs(new_stride-old_stride)<=.10*np.abs(old_stride))
    assert abs(new_stride.sum()-old_stride.sum())<=.10*old_stride.sum()
    assert lateral_b<=lateral_a+.02
    for error in errors.values():
        assert error["pelvis"]<=.02
        for side in SIDES:
            assert error[f"{side}_ankle"]<=.02 and error[f"{side}_sole"]<=.005
