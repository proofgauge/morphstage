"""Isolated source-aware contact residual solve, with caller-provided actual skinning."""
from __future__ import annotations

import math
import numpy as np

from .walk_ik import FLOOR, PERIOD, STEP, TOE_OFF, CLEARANCE, plan_foot, solve_walk_targets

SIDES = ("left", "right")
CONTACT_TOLERANCE_M = 1e-6
CONTACT_ITERATIONS = 10


def solve_weighted_contacts(legs, time, flat_reference, evaluate_feet, *,
                            period=PERIOD, step=STEP, floor=FLOOR, clearance=CLEARANCE, toe_roll_deg=20.):
    """Solve lowest actual source per foot against its fixed morphed footprint.

    evaluate_feet(root, solved) returns per-side actual posed vertex arrays in
    immutable source order, including the possible sole vertices. References
    are the corresponding static morphed feet in neutral roll at time zero,
    not the last sampled position. This bounded iteration has no time state.
    """
    ref = {side: np.asarray(flat_reference[side], dtype=np.float64) for side in SIDES}
    for side, points in ref.items():
        if points.ndim != 2 or points.shape[1] != 3 or not len(points) or not np.isfinite(points).all():
            raise ValueError(f"Invalid calibrated footprint: {side}")
    plans = {side: plan_foot(legs[side], time, side, period=period, step=step,
                             floor=floor, clearance=clearance, toe_roll_deg=toe_roll_deg) for side in SIDES}
    ankles = {side: plans[side]["ankle"].copy() for side in SIDES}
    for iteration in range(CONTACT_ITERATIONS + 1):
        root, solved = solve_walk_targets(legs, time, plans, ankles, period=period, step=step)
        posed = evaluate_feet(root, solved)
        correction, contacts = {}, {}
        for side, plan in plans.items():
            points = np.asarray(posed[side], dtype=np.float64)
            if points.shape != ref[side].shape or not np.isfinite(points).all():
                raise ValueError(f"Invalid posed source correspondence: {side}")
            index = int(np.argmin(points[:, 1]))
            actual = points[index]
            if plan["contact"]:
                offset = 0. if side == "left" else 0.5
                cycle = math.floor(time/period + offset + 1e-10)
                target = ref[side][index] + np.array([0., 0., 2*step*(cycle-offset) + step/2])
                target[1] = floor
                correction[side] = target - actual
                contacts[side] = {"mode": plan["contact"], "source_index": index,
                                  "target": target, "actual": actual}
            else:
                u = min(1., max(0., (plan["phase"]-TOE_OFF)/(1-TOE_OFF)))
                desired = floor + clearance * 16*u*u*(1-u)*(1-u)
                correction[side] = np.array([0., max(0., desired-actual[1]), 0.])
                contacts[side] = {"mode": None, "source_index": index, "target": None,
                                  "actual": actual}
        error = max(float(np.linalg.norm(delta)) for delta in correction.values())
        if error <= CONTACT_TOLERANCE_M:
            return root, solved, posed, contacts, {"iterations": iteration, "residual_m": error}
        if iteration < CONTACT_ITERATIONS:
            for side in SIDES:
                ankles[side] += correction[side]
    raise ValueError(f"Weighted sole contact did not converge: residual {error:.9g} m")
