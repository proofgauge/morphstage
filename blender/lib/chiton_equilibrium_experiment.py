"""One-pose material-feasibility relaxation for the actual chiton experiment.

No time integration or production caller. A successful geometry must satisfy
both the original sampled contact checks and unchanged strain limit.
"""
from __future__ import annotations

import numpy as np

from .chiton_dynamics_experiment import (
    ChitonCloth, BodyTick, FLOOR, DT, STRETCH, SHEAR, MAX_ACTIVE_STRETCH,
)
from .collide import SEARCH_RADIUS, SurfaceHash

MAX_SWEEPS = 24
# A slightly interior numerical target, never a relaxed acceptance threshold.
LIMIT_TARGET = MAX_ACTIVE_STRETCH - .001


def _limiter_groups(cloth):
    tracked = np.isin(cloth.alpha, [STRETCH / (DT * DT), SHEAR / (DT * DT)])
    return [ids[tracked[ids]] for ids in cloth.groups if np.any(tracked[ids])], tracked


def _limit_extension(cloth, groups):
    """Mass-weighted unilateral extension cap on the original material links."""
    for group in groups:
        i, j = cloth.i[group], cloth.j[group]
        diff = cloth.x[i] - cloth.x[j]
        lengths = np.linalg.norm(diff, axis=1)
        upper = LIMIT_TARGET * cloth.length[group]
        chosen = lengths > upper
        if not np.any(chosen):
            continue
        i, j = i[chosen], j[chosen]
        diff, lengths, upper = diff[chosen], lengths[chosen], upper[chosen]
        weights = cloth.inv[i] + cloth.inv[j]
        delta = diff * ((upper - lengths) / (weights * lengths))[:, None]
        cloth.x[i] += cloth.inv[i, None] * delta
        cloth.x[j] -= cloth.inv[j, None] * delta


def _all_stretch(cloth, tracked):
    return float((np.linalg.norm(cloth.x[cloth.i[tracked]] - cloth.x[cloth.j[tracked]], axis=1)
                  / cloth.length[tracked]).max())


def settle_initial_chiton(rest, indices, pre, pins, frame: BodyTick, checkpoint=None):
    """Resolve one frozen true pose, or return an explicit nonconverged result.

    The material reference stays the original rest pattern. No velocities or
    dynamic lag are inferred. Only the complete original waist rows are fixed
    to the true post-static anchor values. All free vertices begin at pre,
    never the already overstretched static-solver result.
    """
    if frame.tick != 0:
        raise ValueError("Initial feasibility uses the first canonical body pose")
    cloth = ChitonCloth(rest, indices, pre, pins)
    cloth.x[cloth.pins] = frame.anchored_positions
    groups, tracked = _limiter_groups(cloth)
    surface = SurfaceHash(frame.skin_points, frame.skin_normals)
    low = frame.skin_points.min(axis=0) - SEARCH_RADIUS
    high = frame.skin_points.max(axis=0) + SEARCH_RADIUS
    zero_velocity = np.zeros_like(frame.skin_points, dtype=np.float64)
    lambdas = np.zeros(len(cloth.i), dtype=np.float64)
    origin = cloth.x.copy()
    history = []

    def inspect(sweep):
        report = cloth.inspect(frame)
        report["sweep"] = sweep
        report["maximum_all_material_edge_stretch"] = _all_stretch(cloth, tracked)
        report["max_displacement_from_pre_m"] = float(np.linalg.norm(cloth.x - origin, axis=1).max())
        eligible = (report["finite"] and report["pin_error_m"] == 0
                    and report["maximum_all_material_edge_stretch"] <= MAX_ACTIVE_STRETCH
                    and report["maximum_active_edge_stretch"] <= MAX_ACTIVE_STRETCH
                    and report["minimum_triangle_area_m2"] > 1e-8
                    and report["minimum_y_m"] >= FLOOR - 1e-6
                    and report["vertex_bad"] == report["center_bad"] == report["edge_bad"] == 0)
        report["material_body_gate"] = bool(eligible)
        history.append(report)
        if checkpoint is not None:
            checkpoint(report)
        return eligible

    if inspect(0):
        return cloth.x.copy(), history, True
    for sweep in range(1, MAX_SWEEPS + 1):
        # A deterministic constraint pass distributes deformation to adjacent
        # material vertices before the unilateral contact and extension caps.
        cloth._distances(lambdas)
        cloth.last = dict(contacts=0, knee_contacts=0, knee_projection_m=0.0)
        cloth._contact_n.fill(0)
        cloth._contact_v.fill(0)
        cloth._contact_w.fill(0)
        cloth._contacts(cloth.vertex_samples, surface, low, high, zero_velocity, frame.knee_region)
        cloth._contacts(cloth.interior_samples, surface, low, high, zero_velocity, frame.knee_region)
        # Do not hide the conflicting contact and extension constraints:
        # each chosen stopping point measures BOTH after the extension pass.
        _limit_extension(cloth, groups)
        _limit_extension(cloth, groups)
        cloth.x[cloth.free, 1] = np.maximum(cloth.x[cloth.free, 1], FLOOR)
        if sweep % 4 == 0 or sweep == MAX_SWEEPS:
            if inspect(sweep):
                return cloth.x.copy(), history, True
    return cloth.x.copy(), history, False
