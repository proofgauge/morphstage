"""Isolated frozen-pose contact/strain/hem feasibility experiment.

Horizontal coarse trust region, then gravity-biased fine projection.
No dynamic clock, rest-length redefinition or production caller.
"""
from __future__ import annotations

import numpy as np

from .chiton_dynamics_experiment import (
    ChitonCloth, BodyTick, DT, FLOOR, STRETCH, MAX_ACTIVE_STRETCH,
)
from .chiton_equilibrium_experiment import LIMIT_TARGET, _limiter_groups, _all_stretch
from .chiton_row_preconditioner import ChitonRowPreconditioner
from .collide import BODY_CLEARANCE, SEARCH_RADIUS, SurfaceHash

COARSE_SWEEPS = 24
FINE_SWEEPS = 24
MIN_STRUCTURAL_STRETCH = .92
LOW_TARGET = .921
MIN_HEM_DROP_RATIO = .95
RETURN_GAIN = .02
GRAVITY_DESCENT_M = 9.81 * DT * DT


def _structural(cloth):
    return cloth.alpha == STRETCH / (DT * DT)


def feasibility_report(cloth, frame, pre):
    _, tracked = _limiter_groups(cloth)
    structural = _structural(cloth)
    length = np.linalg.norm(cloth.x[cloth.i[structural]] - cloth.x[cloth.j[structural]], axis=1)
    out = cloth.inspect(frame)
    out["maximum_all_material_edge_stretch"] = _all_stretch(cloth, tracked)
    out["minimum_structural_edge_ratio"] = float((length / cloth.length[structural]).min())
    waist = float(frame.anchored_positions[:, 1].mean())
    before = waist - float(np.median(pre[cloth.hem, 1]))
    after = waist - float(np.median(cloth.x[cloth.hem, 1]))
    if before <= 1e-9:
        raise ValueError("Invalid intended waist-to-hem drop")
    out["reference_hem_drop_m"] = before
    out["hem_drop_m"] = after
    out["hem_drop_ratio"] = after / before
    out["max_displacement_from_original_pre_m"] = float(np.linalg.norm(cloth.x - pre, axis=1).max())
    out["material_hem_body_gate"] = bool(
        out["finite"] and out["pin_error_m"] == 0
        and out["maximum_active_edge_stretch"] <= MAX_ACTIVE_STRETCH
        and out["maximum_all_material_edge_stretch"] <= MAX_ACTIVE_STRETCH
        and out["minimum_structural_edge_ratio"] >= MIN_STRUCTURAL_STRETCH
        and out["hem_drop_ratio"] >= MIN_HEM_DROP_RATIO
        and out["minimum_triangle_area_m2"] > 1e-8
        and out["minimum_y_m"] >= FLOOR - 1e-6
        and out["vertex_bad"] == out["center_bad"] == out["edge_bad"] == 0)
    return out


class HorizontalRows(ChitonRowPreconditioner):
    """Coarse contact gradients restricted to XZ, with an input-scaled trust region."""
    def __init__(self, rest, indices, pre, pins, anchors):
        super().__init__(rest, indices, pre, pins, anchors)
        self.bound = self.step_cap = 0.
        structural = _structural(self.cloth)
        self.cross_bounds = []
        for k in np.flatnonzero(self.tracked):
            i, j = self.cloth.i[k], self.cloth.j[k]
            a, b = self.row_of[i], self.row_of[j]
            denom = self.inverse[a] + self.inverse[b]
            if a != b and denom > 0:
                length = self.cloth.length[k]
                self.cross_bounds.append((a, b, self.base[i] - self.base[j],
                                          LOW_TARGET * length if structural[k] else 0.,
                                          LIMIT_TARGET * length, denom))

    def set_trust(self, initial):
        # Numerical trust region derived from the measured initial deficit;
        # not a quality tolerance or a replacement for actual contact gates.
        worst = min(initial["vertex_worst_m"], initial["center_worst_m"], initial["edge_worst_m"])
        deficit = max(BODY_CLEARANCE, BODY_CLEARANCE - worst)
        self.bound = 2 * deficit
        self.step_cap = .5 * deficit

    def _apply(self, rows, update):
        # Bound each correction, then each accumulated horizontal displacement.
        largest = float(np.linalg.norm(update, axis=1).max())
        if largest > self.step_cap:
            update *= self.step_cap / largest
        self.offset[rows] += update
        length = np.linalg.norm(self.offset[rows], axis=1)
        chosen = length > self.bound
        if np.any(chosen):
            self.offset[rows[chosen]] *= (self.bound / length[chosen])[:, None]
        self.offset[:self.fixed] = 0
        self.offset[:, 1] = 0

    def project_horizontal(self, surface, low, high, knee_mask):
        count = knees = blocked = 0
        projection = 0.
        for base, rows, coeff, mass, denom in self.samples:
            point = base + coeff @ self.offset[rows]
            if np.any(point < low) or np.any(point > high):
                continue
            hit = surface.nearest(point, SEARCH_RADIUS)
            if hit is None:
                continue
            idx = hit[0]
            normal = surface.normals[idx].astype(np.float64)
            size = float(np.linalg.norm(normal))
            if size <= 1e-12:
                continue
            normal /= size
            gap = float(np.dot(point - surface.points[idx], normal))
            if gap >= BODY_CLEARANCE:
                continue
            grad = normal.copy()
            grad[1] = 0
            grad2 = float(np.dot(grad, grad))
            if denom * grad2 <= 1e-10:
                blocked += 1
                continue
            needed = BODY_CLEARANCE - gap
            correction = (mass * coeff * (needed / (denom * grad2)))[:, None] * grad
            self._apply(rows, correction)
            count += 1
            if knee_mask[idx]:
                knees += 1
                projection += needed
        return count, knees, projection, blocked

    def limit_horizontal(self, reverse=False):
        for a, b, base, lower, upper, denom in reversed(self.cross_bounds) if reverse else self.cross_bounds:
            diff = base + self.offset[a] - self.offset[b]
            length = float(np.linalg.norm(diff))
            if lower <= length <= upper or length <= 1e-12:
                continue
            target = min(upper, max(lower, length))
            grad = diff / length
            grad = grad.copy()
            grad[1] = 0
            grad2 = float(np.dot(grad, grad))
            if denom * grad2 <= 1e-10:
                continue
            delta = grad * ((target - length) / (denom * grad2))
            self._apply(np.array([a, b]), np.stack((self.inverse[a] * delta, -self.inverse[b] * delta)))


def coarse_hem_initial(rest, indices, pre, pins, frame: BodyTick, checkpoint=None):
    if frame.tick != 0:
        raise ValueError("Frozen pose only")
    rows = HorizontalRows(rest, indices, pre, pins, frame.anchored_positions)
    surface = SurfaceHash(frame.skin_points, frame.skin_normals)
    low = frame.skin_points.min(axis=0) - SEARCH_RADIUS
    high = frame.skin_points.max(axis=0) + SEARCH_RADIUS
    rows.cloth.x = rows.positions()
    initial = feasibility_report(rows.cloth, frame, pre)
    rows.set_trust(initial)
    history = []
    blocked = 0

    def inspect(sweep):
        rows.cloth.x = rows.positions()
        out = feasibility_report(rows.cloth, frame, pre)
        same = rows.tracked & (rows.row_of[rows.cloth.i] == rows.row_of[rows.cloth.j])
        before = np.linalg.norm(rows.base[rows.cloth.i[same]] - rows.base[rows.cloth.j[same]], axis=1)
        after = np.linalg.norm(rows.cloth.x[rows.cloth.i[same]] - rows.cloth.x[rows.cloth.j[same]], axis=1)
        out.update(sweep=sweep, trust_bound_m=rows.bound, contact_step_cap_m=rows.step_cap,
                   blocked_horizontal_contacts=blocked,
                   maximum_row_offset_m=float(np.linalg.norm(rows.offset, axis=1).max()),
                   maximum_row_vertical_offset_m=float(np.abs(rows.offset[:, 1]).max()),
                   max_same_row_length_delta_m=float(np.max(np.abs(after - before))))
        out["coarse_trust_gate"] = bool(out["maximum_row_offset_m"] <= rows.bound + 1e-12
                                        and out["maximum_row_vertical_offset_m"] == 0
                                        and out["max_same_row_length_delta_m"] <= 1e-12)
        history.append(out)
        if checkpoint:
            checkpoint(out)
        return out["material_hem_body_gate"] and out["coarse_trust_gate"]

    if inspect(0):
        return rows.positions(), history, True
    for sweep in range(1, COARSE_SWEEPS + 1):
        rows.offset *= 1 - RETURN_GAIN
        rows.regularize_offset()
        free_rows = np.arange(rows.fixed, rows.rows)
        rows._apply(free_rows, np.zeros((len(free_rows), 3), dtype=np.float64))
        count, knees, projection, blocked = rows.project_horizontal(surface, low, high, frame.knee_region)
        rows.cloth.last = dict(contacts=count, knee_contacts=knees, knee_projection_m=projection)
        rows.limit_horizontal()
        rows.limit_horizontal(reverse=True)
        if sweep % 4 == 0 or sweep == COARSE_SWEEPS:
            if inspect(sweep):
                return rows.positions(), history, True
    return rows.positions(), history, False


def _bilateral_limit(cloth, groups):
    structural = _structural(cloth)
    for group in groups:
        i, j = cloth.i[group], cloth.j[group]
        diff = cloth.x[i] - cloth.x[j]
        lengths = np.linalg.norm(diff, axis=1)
        lower = np.where(structural[group], LOW_TARGET * cloth.length[group], 0.)
        upper = LIMIT_TARGET * cloth.length[group]
        desired = np.minimum(upper, np.maximum(lower, lengths))
        chosen = (lengths > 1e-12) & (desired != lengths)
        if not np.any(chosen):
            continue
        i, j, diff = i[chosen], j[chosen], diff[chosen]
        weights = cloth.inv[i] + cloth.inv[j]
        delta = diff * ((desired[chosen] - lengths[chosen]) / (weights * lengths[chosen]))[:, None]
        cloth.x[i] += cloth.inv[i, None] * delta
        cloth.x[j] -= cloth.inv[j, None] * delta


def fine_hem_initial(rest, indices, pre, coarse, pins, frame: BodyTick, checkpoint=None):
    if frame.tick != 0:
        raise ValueError("Frozen pose only")
    cloth = ChitonCloth(rest, indices, coarse, pins)
    cloth.x[cloth.pins] = frame.anchored_positions
    groups, _ = _limiter_groups(cloth)
    surface = SurfaceHash(frame.skin_points, frame.skin_normals)
    low = frame.skin_points.min(axis=0) - SEARCH_RADIUS
    high = frame.skin_points.max(axis=0) + SEARCH_RADIUS
    zero_velocity = np.zeros_like(frame.skin_points, dtype=np.float64)
    lambdas = np.zeros(len(cloth.i), dtype=np.float64)
    history = []

    def inspect(sweep):
        out = feasibility_report(cloth, frame, pre)
        out["sweep"] = sweep
        history.append(out)
        if checkpoint:
            checkpoint(out)
        return out["material_hem_body_gate"]

    inspect(0)
    for sweep in range(1, FINE_SWEEPS + 1):
        # A small deterministic pre-shape proximity and downward gravitational
        # descent objective at a frozen body pose; this is not time integration
        # or a measured force, and the true rest is never replaced by coarse.
        cloth.x[cloth.free] += RETURN_GAIN * (pre[cloth.free] - cloth.x[cloth.free])
        cloth.x[cloth.free, 1] -= GRAVITY_DESCENT_M
        cloth._distances(lambdas)
        cloth.last = dict(contacts=0, knee_contacts=0, knee_projection_m=0.0)
        cloth._contact_n.fill(0)
        cloth._contact_v.fill(0)
        cloth._contact_w.fill(0)
        cloth._contacts(cloth.vertex_samples, surface, low, high, zero_velocity, frame.knee_region)
        cloth._contacts(cloth.interior_samples, surface, low, high, zero_velocity, frame.knee_region)
        _bilateral_limit(cloth, groups)
        _bilateral_limit(cloth, groups)
        cloth.x[cloth.free, 1] = np.maximum(cloth.x[cloth.free, 1], FLOOR)
        if sweep % 4 == 0 or sweep == FINE_SWEEPS:
            if inspect(sweep):
                return cloth.x.copy(), history, True
    return cloth.x.copy(), history, False
