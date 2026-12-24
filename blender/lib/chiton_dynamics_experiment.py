"""Isolated fixed-tick dynamics for an actual continuous chiton lower mesh.

No production caller. A diagnostic supplies canonical real-body and static
waist-anchor samples; the free cloth never receives the per-frame skinned hem.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np

from .chiton_lower import SPEC as PATTERN
from .collide import BODY_CLEARANCE, SEARCH_RADIUS, SurfaceHash, penetration_stats

STEP_HZ = 120
DT = 1.0 / STEP_HZ
FLOOR = .012
ITERATIONS = 8
CLEANUP = 3
STRETCH = 1e-7
SHEAR = 3e-7
BEND = 1e-4  # isolated tuning hypothesis, not calibrated textile data
DAMPING_PER_S = 3.5
TANGENT_DAMPING = .08
MAX_ACTIVE_STRETCH = 1.08


@dataclass(frozen=True)
class BodyTick:
    """Immutable-by-contract input from one actual canonical GNM evaluation."""
    tick: int
    skin_points: np.ndarray
    skin_normals: np.ndarray
    knee_region: np.ndarray
    anchored_positions: np.ndarray
    hip: np.ndarray
    hip_rotation: np.ndarray


class ChitonCloth:
    """Connected annulus: physical state, fixed waist support, body contacts.

    The nearest-normal contact oracle is the existing sampled body-surface
    representation, not continuous collision detection or full self collision.
    The two-hop distances are bending proxies, and mass is relative triangle
    area, not a calibrated fabric density.
    """
    def __init__(self, rest, indices, initial, pins, *, ignore_knees=False):
        self.rest = np.array(rest, dtype=np.float64, copy=True)
        self.tris = np.asarray(indices, dtype=np.int64).reshape(-1, 3).copy()
        self.pins = np.asarray(pins, dtype=np.int64).copy()
        self.x = np.array(initial, dtype=np.float64, copy=True)
        self.v = np.zeros_like(self.x)
        self.ignore_knees = bool(ignore_knees)
        self.tick = 0
        self.n = PATTERN["segments"]
        self.stacks = PATTERN["stacks"]
        size = self.n * (self.stacks + 1)
        if self.rest.shape != (size, 3) or self.x.shape != self.rest.shape:
            raise ValueError("Expected the corresponding continuous chiton annulus")
        if self.tris.shape != (2 * self.n * self.stacks, 3) or self.tris.min() < 0 or self.tris.max() >= size:
            raise ValueError("Invalid continuous chiton topology")
        if not len(self.pins) or len(self.pins) >= size or len(np.unique(self.pins)) != len(self.pins):
            raise ValueError("A real waist support and free hem are required")
        if self.pins.min() < 0 or self.pins.max() >= size:
            raise ValueError("Invalid waist support indices")
        if not np.isfinite(self.rest).all() or not np.isfinite(self.x).all():
            raise ValueError("Nonfinite cloth")
        a, b, c = (self.rest[self.tris[:, i]] for i in range(3))
        areas = .5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
        mass = np.zeros(size, dtype=np.float64)
        np.add.at(mass, self.tris.reshape(-1), np.repeat(areas / 3, 3))
        if np.any(mass <= 1e-12):
            raise ValueError("Degenerate material masses")
        self.inv = mass.mean() / mass
        self.inv[self.pins] = 0
        self.free = np.flatnonzero(self.inv > 0)
        self.hem = np.arange(size - self.n, size)
        links = []
        added = set()
        active = []

        def edge(i, j, compliance, tracked):
            key = (min(i, j), max(i, j))
            if key in added:
                return
            added.add(key)
            length = float(np.linalg.norm(self.rest[i] - self.rest[j]))
            if length <= 1e-12:
                raise ValueError("Degenerate material link")
            links.append((i, j, length, compliance / (DT * DT)))
            if tracked and self.inv[i] + self.inv[j] > 0:
                active.append((i, j, length))

        for row in range(self.stacks + 1):
            for col in range(self.n):
                i = row * self.n + col
                edge(i, row * self.n + (col + 1) % self.n, STRETCH, True)
                if row < self.stacks:
                    edge(i, i + self.n, STRETCH, True)
                    edge(i, (row + 1) * self.n + (col + 1) % self.n, SHEAR, True)
                    edge(row * self.n + (col + 1) % self.n, i + self.n, SHEAR, True)
        for row in range(self.stacks + 1):
            for col in range(self.n):
                i = row * self.n + col
                edge(i, row * self.n + (col + 2) % self.n, BEND, False)
                if row + 2 <= self.stacks:
                    edge(i, i + 2 * self.n, BEND, False)
        array = np.asarray(links, dtype=np.float64)
        self.i, self.j = array[:, 0].astype(np.int64), array[:, 1].astype(np.int64)
        self.length, self.alpha = array[:, 2], array[:, 3]
        tracked = np.asarray(active, dtype=np.float64)
        self.si, self.sj = tracked[:, 0].astype(np.int64), tracked[:, 1].astype(np.int64)
        self.slength = tracked[:, 2]
        # Deterministic disjoint edge coloring: batch arithmetic without
        # changing an endpoint twice inside a NumPy indexed update.
        groups, occupied = [], []
        for k, (i, j) in enumerate(zip(self.i.tolist(), self.j.tolist(), strict=True)):
            if self.inv[i] + self.inv[j] == 0:
                continue
            for group, used in zip(groups, occupied, strict=True):
                if i not in used and j not in used:
                    group.append(k)
                    used.update((i, j))
                    break
            else:
                groups.append([k])
                occupied.append({i, j})
        self.groups = [np.asarray(g, dtype=np.int64) for g in groups]

        boundary_edges = sorted({tuple(sorted((int(tri[k]), int(tri[(k + 1) % 3]))))
                                 for tri in self.tris for k in range(3)})
        self.edges = np.asarray(boundary_edges, dtype=np.int64)
        self.vertex_samples = [(np.array([i], dtype=np.int64), np.array([1.0])) for i in self.free]
        self.interior_samples = [(edge, np.array([.5, .5])) for edge in self.edges]
        self.interior_samples.extend((tri, np.full(3, 1.0 / 3)) for tri in self.tris)
        self.last = dict(contacts=0, knee_contacts=0, knee_projection_m=0.0)
        self._contact_n = np.zeros_like(self.x)
        self._contact_v = np.zeros_like(self.x)
        self._contact_w = np.zeros(size, dtype=np.float64)

    def _distances(self, lambdas):
        for group in self.groups:
            i, j = self.i[group], self.j[group]
            diff = self.x[i] - self.x[j]
            dist = np.linalg.norm(diff, axis=1)
            good = dist > 1e-12
            if not np.any(good):
                continue
            group, i, j, diff, dist = group[good], i[good], j[good], diff[good], dist[good]
            change = (-(dist - self.length[group]) - self.alpha[group] * lambdas[group]) / (self.inv[i] + self.inv[j] + self.alpha[group])
            lambdas[group] += change
            delta = diff * (change / dist)[:, None]
            self.x[i] += self.inv[i, None] * delta
            self.x[j] -= self.inv[j, None] * delta

    def _contacts(self, samples, surface, low, high, skin_velocity, knee_mask):
        count = 0
        for ids, weights in samples:
            inverse = self.inv[ids]
            denom = float(np.dot(inverse * weights, weights))
            if denom <= 1e-12:
                continue
            point = weights @ self.x[ids]
            if np.any(point < low) or np.any(point > high):
                continue
            hit = surface.nearest(point, SEARCH_RADIUS)
            if hit is None:
                continue
            idx = hit[0]
            knee = bool(knee_mask[idx])
            if self.ignore_knees and knee:
                continue
            normal = surface.normals[idx].astype(np.float64)
            norm = float(np.linalg.norm(normal))
            if norm <= 1e-12:
                continue
            normal /= norm
            gap = float(np.dot(point - surface.points[idx], normal))
            if gap >= BODY_CLEARANCE:
                continue
            correction = BODY_CLEARANCE - gap
            amounts = inverse * weights * (correction / denom)
            delta = amounts[:, None] * normal
            self.x[ids] += delta
            self._contact_n[ids] += delta
            self._contact_w[ids] += amounts
            self._contact_v[ids] += amounts[:, None] * skin_velocity[idx]
            count += 1
            if knee:
                self.last["knee_contacts"] += 1
                self.last["knee_projection_m"] += correction
        self.last["contacts"] += count
        return count

    def advance(self, previous: BodyTick, current: BodyTick):
        if previous.tick != self.tick or current.tick != self.tick + 1:
            raise ValueError("Cloth advance must consume consecutive canonical ticks")
        if previous.skin_points.shape != current.skin_points.shape or current.skin_points.shape != current.skin_normals.shape:
            raise ValueError("Body topology must be stable across the replay")
        if current.knee_region.shape != (len(current.skin_points),):
            raise ValueError("Missing actual knee source mask")
        if current.anchored_positions.shape != (len(self.pins), 3):
            raise ValueError("Missing continuous waist support")
        surface = SurfaceHash(current.skin_points, current.skin_normals)
        low = current.skin_points.min(axis=0) - SEARCH_RADIUS
        high = current.skin_points.max(axis=0) + SEARCH_RADIUS
        skin_velocity = (current.skin_points.astype(np.float64) - previous.skin_points) / DT
        before = self.x.copy()
        self.v[self.free, 1] -= 9.81 * DT
        self.v[self.free] *= math.exp(-DAMPING_PER_S * DT)
        self.x[self.free] += self.v[self.free] * DT
        self.x[self.pins] = current.anchored_positions
        lambdas = np.zeros(len(self.i), dtype=np.float64)
        self.last = dict(contacts=0, knee_contacts=0, knee_projection_m=0.0)
        self._contact_n.fill(0)
        self._contact_v.fill(0)
        self._contact_w.fill(0)
        for iteration in range(ITERATIONS):
            self._distances(lambdas)
            self._contacts(self.vertex_samples, surface, low, high, skin_velocity, current.knee_region)
            if iteration % 4 == 3:
                self._contacts(self.interior_samples, surface, low, high, skin_velocity, current.knee_region)
            self.x[self.free, 1] = np.maximum(self.x[self.free, 1], FLOOR)
        # Final unilateral contact cleanup; no fake phase shift or attraction
        # toward the static free hem. Keep anchored rows immutable.
        for _ in range(CLEANUP):
            moved = self._contacts(self.vertex_samples, surface, low, high, skin_velocity, current.knee_region)
            moved += self._contacts(self.interior_samples, surface, low, high, skin_velocity, current.knee_region)
            self.x[self.free, 1] = np.maximum(self.x[self.free, 1], FLOOR)
            if not moved:
                break
        self.v = (self.x - before) / DT
        lengths = np.linalg.norm(self._contact_n, axis=1)
        ids = np.flatnonzero((lengths > 1e-12) & (self._contact_w > 0) & (self.inv > 0))
        if len(ids):
            normals = self._contact_n[ids] / lengths[ids, None]
            body_v = self._contact_v[ids] / self._contact_w[ids, None]
            relative = self.v[ids] - body_v
            normal_speed = np.einsum("ij,ij->i", relative, normals)
            self.v[ids] -= normals * np.minimum(normal_speed, 0)[:, None]
            self.v[ids] -= TANGENT_DAMPING * (relative - normals * normal_speed[:, None])
        floor = self.free[(self.x[self.free, 1] <= FLOOR + 1e-12) & (self.v[self.free, 1] < 0)]
        self.v[floor, 1] = 0
        self.tick = current.tick

    def inspect(self, frame: BodyTick):
        if frame.tick != self.tick:
            raise ValueError("Report must use matching actual body time")
        surface = SurfaceHash(frame.skin_points, frame.skin_normals)
        x = self.x.astype(np.float32)
        centers = x[self.tris].mean(axis=1)
        mids = x[self.edges].mean(axis=1)
        # Preserve the repository's actual reported vertex/center thresholds;
        # edge midpoints are an additional sampled check, not CCD.
        vertex_bad, vertex_worst = penetration_stats(x, surface, .001)
        center_bad, center_worst = penetration_stats(centers, surface, 0)
        edge_bad, edge_worst = penetration_stats(mids, surface, 0)
        a, b, c = (self.x[self.tris[:, i]] for i in range(3))
        hem_local = (self.x[self.hem] - frame.hip) @ frame.hip_rotation
        return {
            "tick": self.tick, **self.last,
            "finite": bool(np.isfinite(self.x).all() and np.isfinite(self.v).all()),
            "pin_error_m": float(np.abs(self.x[self.pins] - frame.anchored_positions).max()),
            "vertex_bad": vertex_bad, "vertex_worst_m": vertex_worst,
            "center_bad": center_bad, "center_worst_m": center_worst,
            "edge_bad": edge_bad, "edge_worst_m": edge_worst,
            "minimum_triangle_area_m2": float((.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)).min()),
            "maximum_active_edge_stretch": float((np.linalg.norm(self.x[self.si] - self.x[self.sj], axis=1) / self.slength).max()),
            "hem_forward_m": float(hem_local[:, 2].mean()),
            "minimum_y_m": float(self.x[:, 1].min()),
        }


class ChitonReplay:
    """Fixed input trajectory indexed by tick; seeks replay actual prior inputs."""
    def __init__(self, rest, indices, initial, pins, frames, *, ignore_knees=False):
        if not frames or any(frame.tick != i for i, frame in enumerate(frames)):
            raise ValueError("Body trajectory must be canonical and complete")
        self.inputs = (rest, indices, initial, pins)
        self.frames = frames
        self.ignore_knees = ignore_knees
        self._reset()

    def _reset(self):
        self.cloth = ChitonCloth(*self.inputs, ignore_knees=self.ignore_knees)

    def at(self, tick):
        if type(tick) is not int or not 0 <= tick < len(self.frames):
            raise ValueError("Invalid canonical tick")
        if tick < self.cloth.tick:
            self._reset()
        while self.cloth.tick < tick:
            i = self.cloth.tick
            self.cloth.advance(self.frames[i], self.frames[i + 1])
        return self.cloth.x.copy()
