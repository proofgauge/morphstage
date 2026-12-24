"""Shared experimental GNM footprint preparation (real geometry only)."""
from __future__ import annotations

import numpy as np

from .gnm_io import apply_morphs
from .lbs import linear_blend_skin
from .plant import foot_masks
from .walk_ik import _rx, foot_geometry

SIDES = ("left", "right")


def foot_context(asset, morphs):
    manifest = asset["manifest"]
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
    return asset, source, subset, parts, legs, morphs


def calibrate_footprints(setup):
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

