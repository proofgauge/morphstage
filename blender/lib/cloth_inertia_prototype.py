"""Isolated CPU cloth-strip dynamics experiment; not a GNM garment renderer."""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

SPEC = json.loads((Path(__file__).resolve().parents[2] / "schema" / "cloth-inertia-prototype.json").read_text(encoding="utf-8"))


def _closest_triangle(p, a, b, c):
    """Closest point and barycentric weights, including degenerate edge cases."""
    ab, ac, ap = b - a, c - a, p - a
    d00, d01, d11 = float(ab @ ab), float(ab @ ac), float(ac @ ac)
    d20, d21 = float(ap @ ab), float(ap @ ac)
    denom = d00 * d11 - d01 * d01
    if denom > 1e-24:
        v = (d11 * d20 - d01 * d21) / denom
        w = (d00 * d21 - d01 * d20) / denom
        u = 1.0 - v - w
        if min(u, v, w) >= 0.0:
            return a * u + b * v + c * w, (u, v, w)
    vertices = (a, b, c)
    best_d2 = math.inf
    best = a
    weights = (1.0, 0.0, 0.0)
    for i, j in ((0, 1), (1, 2), (2, 0)):
        direction = vertices[j] - vertices[i]
        d2 = float(direction @ direction)
        u = min(1.0, max(0.0, float((p - vertices[i]) @ direction) / d2)) if d2 > 1e-24 else 0.0
        candidate = vertices[i] + direction * u
        delta = candidate - p
        distance2 = float(delta @ delta)
        if distance2 < best_d2:
            best_d2, best = distance2, candidate
            bary = [0.0, 0.0, 0.0]
            bary[i], bary[j] = 1.0 - u, u
            weights = tuple(bary)
    return best, weights


@dataclass(frozen=True)
class StripFrame:
    tick: int
    positions: np.ndarray
    contact_corrections: int
    minimum_triangle_gap_m: float | None
    maximum_stretch_ratio: float
    minimum_triangle_area_m2: float


class ClothStrip:
    """Pinned rectangular sheet, inertial vertices, compliant distances and
    triangle contacts against one moving spherical collision proxy.

    Independent numeric geometry only. The extra three-point constraints are a
    curvature proxy, not a calibrated textile or self-contact model.
    """

    def __init__(self, pulse_ticks: int = SPEC["pulse_ticks"][0], *, contact_enabled: bool = True):
        if pulse_ticks not in SPEC["pulse_ticks"]:
            raise ValueError("Unsupported prototype pulse duration")
        self.pulse_ticks = pulse_ticks
        self.contact_enabled = contact_enabled
        self.dt = 1.0 / SPEC["step_hz"]
        self.radius = SPEC["pusher_radius_m"] + SPEC["clearance_m"]
        rows, cols = SPEC["rows"], SPEC["columns"]
        self.rest = np.array([
            [(col / (cols - 1) - 0.5) * SPEC["width_m"],
             SPEC["top_y_m"] - row / (rows - 1) * SPEC["length_m"], 0.0]
            for row in range(rows) for col in range(cols)
        ], dtype=np.float64)
        self.inv_mass = np.ones(len(self.rest), dtype=np.float64)
        self.inv_mass[:cols] = 0.0
        self.pins = np.arange(cols)
        self.hem = np.arange((rows - 1) * cols + 1, rows * cols - 1)
        self.triangles = np.array([
            tri for row in range(rows - 1) for col in range(cols - 1)
            for tri in ((row * cols + col, (row + 1) * cols + col, row * cols + col + 1),
                        (row * cols + col + 1, (row + 1) * cols + col, (row + 1) * cols + col + 1))
        ], dtype=np.int32)
        self.constraints = []
        self.stretch_edges = []

        def edge(i, j, compliance, stretch):
            rest_length = float(np.linalg.norm(self.rest[i] - self.rest[j]))
            self.constraints.append((i, j, rest_length, compliance, None))
            if stretch:
                self.stretch_edges.append((i, j, rest_length))

        def curvature(i, middle, j):
            # Uniform lattice second difference: zero for a straight rest
            # strip, translation/rotation invariant norm, first-order bend
            # response rather than the quadratic chord-length change.
            diff = self.rest[i] + self.rest[j] - 2.0 * self.rest[middle]
            rest_length = float(np.linalg.norm(diff))
            self.constraints.append((i, j, rest_length, SPEC["bend_compliance"], middle))

        for row in range(rows):
            for col in range(cols):
                i = row * cols + col
                if col + 1 < cols:
                    edge(i, i + 1, SPEC["stretch_compliance"], True)
                if row + 1 < rows:
                    edge(i, i + cols, SPEC["stretch_compliance"], True)
                if row + 1 < rows and col + 1 < cols:
                    edge(i, i + cols + 1, SPEC["shear_compliance"], True)
                    edge(i + 1, i + cols, SPEC["shear_compliance"], True)
                if col + 2 < cols:
                    curvature(i, i + 1, i + 2)
                if row + 2 < rows:
                    curvature(i, i + cols, i + 2 * cols)
        self._reset()

    def _reset(self):
        self.tick = 0
        self.positions = self.rest.copy()
        self.velocities = np.zeros_like(self.positions)
        self.contacts = 0

    def pusher_center(self, tick: int) -> np.ndarray:
        u = (tick - SPEC["pulse_start_tick"]) / self.pulse_ticks
        pulse = math.sin(math.pi * u) ** 2 if 0.0 < u < 1.0 else 0.0
        return np.array([0.0, SPEC["pusher_y_m"],
                         SPEC["pusher_base_z_m"] + SPEC["pusher_travel_m"] * pulse], dtype=np.float64)

    def _distances(self, lambdas):
        for k, (i, j, rest_length, compliance, middle) in enumerate(self.constraints):
            if middle is not None:
                weight_i, weight_j, weight_m = self.inv_mass[i], self.inv_mass[j], self.inv_mass[middle]
                diff = self.positions[i] + self.positions[j] - 2.0 * self.positions[middle]
                length = float(np.linalg.norm(diff))
                denominator = weight_i + weight_j + 4.0 * weight_m
                if length <= 1e-12 or denominator == 0:
                    continue
                alpha = compliance / (self.dt * self.dt)
                change = (-(length - rest_length) - alpha * lambdas[k]) / (denominator + alpha)
                lambdas[k] += change
                delta = diff * (change / length)
                self.positions[i] += weight_i * delta
                self.positions[j] += weight_j * delta
                self.positions[middle] -= 2.0 * weight_m * delta
                continue
            weight_i, weight_j = self.inv_mass[i], self.inv_mass[j]
            if weight_i + weight_j == 0:
                continue
            diff = self.positions[i] - self.positions[j]
            length = float(np.linalg.norm(diff))
            if length <= 1e-12:
                continue
            alpha = compliance / (self.dt * self.dt)
            change = (-(length - rest_length) - alpha * lambdas[k]) / (weight_i + weight_j + alpha)
            lambdas[k] += change
            delta = diff * (change / length)
            self.positions[i] += weight_i * delta
            self.positions[j] -= weight_j * delta

    def _contact(self, center, normals):
        count = 0
        radius = self.radius
        low, high = center - radius, center + radius
        for tri in self.triangles:
            corners = self.positions[tri]
            if np.any(corners.min(axis=0) > high) or np.any(corners.max(axis=0) < low):
                continue
            closest, bary = _closest_triangle(center, *corners)
            diff = closest - center
            distance = float(np.linalg.norm(diff))
            if distance >= radius:
                continue
            normal = diff / distance if distance > 1e-12 else np.array([0.0, 0.0, 1.0])
            mass = self.inv_mass[tri]
            weights = np.asarray(bary)
            denominator = float((mass * weights) @ weights)
            if denominator <= 1e-12:
                continue
            multiplier = (radius - distance) / denominator
            for idx, inv, weight in zip(tri, mass, weights, strict=True):
                if inv * weight == 0:
                    continue
                correction = normal * (inv * weight * multiplier)
                self.positions[idx] += correction
                normals[idx] += correction
            count += 1
        return count

    def _step(self):
        dt = self.dt
        before = self.positions.copy()
        center = self.pusher_center(self.tick + 1)
        sphere_velocity = (center - self.pusher_center(self.tick)) / dt
        self.velocities[self.inv_mass > 0, 1] -= SPEC["gravity_m_s2"] * dt
        self.velocities *= math.exp(-SPEC["damping_per_s"] * dt)
        self.positions += self.velocities * dt
        self.positions[self.pins] = self.rest[self.pins]
        lambdas = np.zeros(len(self.constraints), dtype=np.float64)
        contact_normals = np.zeros_like(self.positions)
        self.contacts = 0
        for _ in range(SPEC["iterations"]):
            self._distances(lambdas)
            if self.contact_enabled:
                self.contacts += self._contact(center, contact_normals)
        if self.contact_enabled:
            for _ in range(SPEC["contact_cleanup_iterations"]):
                count = self._contact(center, contact_normals)
                self.contacts += count
                if not count:
                    break
        self.velocities = (self.positions - before) / dt
        # Local dissipative contact approximation: remove inward relative
        # velocity and damp the tangent at corrected points. Not exact
        # Coulomb friction or a measured fabric parameter.
        for i, accumulated in enumerate(contact_normals):
            length = float(np.linalg.norm(accumulated))
            if length <= 1e-12:
                continue
            normal = accumulated / length
            relative = self.velocities[i] - sphere_velocity
            speed_normal = float(relative @ normal)
            tangent = relative - normal * speed_normal
            self.velocities[i] -= normal * min(0.0, speed_normal)
            self.velocities[i] -= SPEC["contact_tangent_damping"] * tangent
        self.velocities[self.pins] = 0
        self.tick += 1

    def _snapshot(self):
        center = self.pusher_center(self.tick)
        gaps = []
        areas = []
        for tri in self.triangles:
            a, b, c = self.positions[tri]
            if self.contact_enabled:
                point, _weights = _closest_triangle(center, a, b, c)
                gaps.append(float(np.linalg.norm(point - center)) - self.radius)
            areas.append(0.5 * float(np.linalg.norm(np.cross(b - a, c - a))))
        ratio = max(float(np.linalg.norm(self.positions[i] - self.positions[j])) / rest
                    for i, j, rest in self.stretch_edges)
        return StripFrame(self.tick, self.positions.copy(), self.contacts,
                          min(gaps) if gaps else None, ratio, min(areas))

    def at(self, tick: int) -> StripFrame:
        """A canonical integer tick, independent of the requested display FPS."""
        if type(tick) is not int or not 0 <= tick <= SPEC["end_tick"]:
            raise ValueError("Prototype time must be a bounded integer simulation tick")
        if tick < self.tick:
            self._reset()
        while self.tick < tick:
            self._step()
        return self._snapshot()
