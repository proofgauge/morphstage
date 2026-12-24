"""Contact-driven coarse ring translation for frozen-pose cloth feasibility.

An isolated initialization preconditioner, not a rigid-row dynamic cloth model.
"""
from __future__ import annotations

import numpy as np

from .chiton_dynamics_experiment import ChitonCloth, BodyTick, FLOOR, MAX_ACTIVE_STRETCH
from .chiton_equilibrium_experiment import LIMIT_TARGET, _limiter_groups, _all_stretch
from .collide import BODY_CLEARANCE, SEARCH_RADIUS, SurfaceHash

COARSE_SWEEPS = 24
SMOOTHING_GAIN = .25


class ChitonRowPreconditioner:
    def __init__(self, rest, indices, pre, pins, anchors):
        self.cloth = ChitonCloth(rest, indices, pre, pins)
        self.n = self.cloth.n
        self.rows = self.cloth.stacks + 1
        self.fixed = len(self.cloth.pins) // self.n
        if (self.fixed < 1 or self.fixed >= self.rows or
                len(self.cloth.pins) != self.fixed * self.n or
                not np.array_equal(self.cloth.pins, np.arange(self.fixed * self.n))):
            raise ValueError("Require complete consecutive waist rows")
        if anchors.shape != (len(self.cloth.pins), 3):
            raise ValueError("Missing actual waist anchors")
        self.base = self.cloth.x.copy()
        self.base[self.cloth.pins] = anchors
        self.row_of = np.arange(len(self.base)) // self.n
        self.offset = np.zeros((self.rows, 3), dtype=np.float64)
        # Rigid row translation's effective mass is the sum of its genuine
        # lumped relative vertex masses. Supported rows have inverse mass zero.
        self.inverse = np.zeros(self.rows, dtype=np.float64)
        for row in range(self.fixed, self.rows):
            inv = self.cloth.inv[row * self.n:(row + 1) * self.n]
            if np.any(inv <= 0):
                raise ValueError("Nonfree vertex in a free row")
            self.inverse[row] = 1.0 / np.sum(1.0 / inv)
        _, self.tracked = _limiter_groups(self.cloth)
        self.cross = []
        for i, j, length in zip(self.cloth.i[self.tracked], self.cloth.j[self.tracked],
                                self.cloth.length[self.tracked], strict=True):
            a, b = self.row_of[i], self.row_of[j]
            denom = self.inverse[a] + self.inverse[b]
            if a != b and denom > 0:
                self.cross.append((a, b, self.base[i] - self.base[j], LIMIT_TARGET * length, denom))
        self.samples = [self.aggregate(ids, weights)
                        for ids, weights in self.cloth.vertex_samples + self.cloth.interior_samples]
        self.samples = [q for q in self.samples if q[-1] > 0]

    def aggregate(self, ids, weights):
        rows, remap = np.unique(self.row_of[ids], return_inverse=True)
        coeff = np.zeros(len(rows), dtype=np.float64)
        np.add.at(coeff, remap, weights)
        base_point = weights @ self.base[ids]
        mass = self.inverse[rows]
        denom = float(np.dot(mass * coeff, coeff))
        return base_point, rows, coeff, mass, denom

    def positions(self):
        return self.base + self.offset[self.row_of]

    def project_contacts(self, samples, surface, low, high, knee_mask):
        count = knees = 0
        projection = 0.
        for base, rows, coeff, mass, denom in samples:
            if denom <= 1e-12:
                continue
            point = base + coeff @ self.offset[rows]
            if np.any(point < low) or np.any(point > high):
                continue
            hit = surface.nearest(point, SEARCH_RADIUS)
            if hit is None:
                continue
            idx = hit[0]
            normal = surface.normals[idx].astype(np.float64)
            norm = float(np.linalg.norm(normal))
            if norm <= 1e-12:
                continue
            normal /= norm
            gap = float(np.dot(point - surface.points[idx], normal))
            if gap >= BODY_CLEARANCE:
                continue
            needed = BODY_CLEARANCE - gap
            self.offset[rows] += (mass * coeff * (needed / denom))[:, None] * normal
            count += 1
            if knee_mask[idx]:
                knees += 1
                projection += needed
        return count, knees, projection

    def limit_extension(self, reverse=False):
        # Every original structural/shear link across rows remains constrained
        # by its unchanged material reference. Same-row link lengths cannot
        # change under translation. No rest-length inflation or visual target.
        for a, b, base, upper, denom in reversed(self.cross) if reverse else self.cross:
            diff = base + self.offset[a] - self.offset[b]
            length = float(np.linalg.norm(diff))
            if length <= upper:
                continue
            delta = diff * ((upper - length) / (length * denom))
            self.offset[a] += self.inverse[a] * delta
            self.offset[b] -= self.inverse[b] * delta

    def regularize_offset(self):
        # Translation-field second difference is a coarse numerical
        # preconditioner only, not a calibrated fabric bending energy.
        for middle in range(1, self.rows - 1):
            a, b = middle - 1, middle + 1
            wa, wm, wb = self.inverse[a], self.inverse[middle], self.inverse[b]
            denom = wa + 4 * wm + wb
            if denom <= 0:
                continue
            diff = self.offset[a] - 2 * self.offset[middle] + self.offset[b]
            delta = -SMOOTHING_GAIN * diff / denom
            self.offset[a] += wa * delta
            self.offset[middle] -= 2 * wm * delta
            self.offset[b] += wb * delta

    def floor(self):
        for row in range(self.fixed, self.rows):
            low = self.base[row * self.n:(row + 1) * self.n, 1].min() + self.offset[row, 1]
            self.offset[row, 1] += max(0., FLOOR - low)

    def report(self, frame):
        self.cloth.x = self.positions()
        out = self.cloth.inspect(frame)
        out["maximum_all_material_edge_stretch"] = _all_stretch(self.cloth, self.tracked)
        out["maximum_row_displacement_m"] = float(np.linalg.norm(self.offset, axis=1).max())
        same = self.tracked & (self.row_of[self.cloth.i] == self.row_of[self.cloth.j])
        before = np.linalg.norm(self.base[self.cloth.i[same]] - self.base[self.cloth.j[same]], axis=1)
        after = np.linalg.norm(self.cloth.x[self.cloth.i[same]] - self.cloth.x[self.cloth.j[same]], axis=1)
        out["max_same_row_length_delta_m"] = float(np.max(np.abs(after - before)))
        return out


def coarse_initial_chiton(rest, indices, pre, pins, frame: BodyTick, checkpoint=None):
    if frame.tick != 0:
        raise ValueError("Frozen initial pose only")
    coarse = ChitonRowPreconditioner(rest, indices, pre, pins, frame.anchored_positions)
    surface = SurfaceHash(frame.skin_points, frame.skin_normals)
    low = frame.skin_points.min(axis=0) - SEARCH_RADIUS
    high = frame.skin_points.max(axis=0) + SEARCH_RADIUS
    history = []

    def inspect(sweep):
        out = coarse.report(frame)
        out["sweep"] = sweep
        feasible = (out["finite"] and out["pin_error_m"] == 0 and out["max_same_row_length_delta_m"] <= 1e-12
                    and out["maximum_active_edge_stretch"] <= MAX_ACTIVE_STRETCH
                    and out["maximum_all_material_edge_stretch"] <= MAX_ACTIVE_STRETCH
                    and out["minimum_triangle_area_m2"] > 1e-8
                    and out["minimum_y_m"] >= FLOOR - 1e-6
                    and out["vertex_bad"] == out["center_bad"] == out["edge_bad"] == 0)
        out["material_body_gate"] = bool(feasible)
        history.append(out)
        if checkpoint is not None:
            checkpoint(out)
        return feasible

    if inspect(0):
        return coarse.positions(), history, True
    for sweep in range(1, COARSE_SWEEPS + 1):
        coarse.regularize_offset()
        count, knees, projection = coarse.project_contacts(coarse.samples, surface, low, high, frame.knee_region)
        coarse.cloth.last = dict(contacts=count, knee_contacts=knees, knee_projection_m=projection)
        coarse.limit_extension()
        coarse.limit_extension(reverse=True)
        coarse.floor()
        if sweep % 4 == 0 or sweep == COARSE_SWEEPS:
            if inspect(sweep):
                return coarse.positions(), history, True
    return coarse.positions(), history, False
