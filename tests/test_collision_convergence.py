"""Fixed pre-convergence solver oracles on independent points and triangles.

These numeric fixtures are not a GNM mesh or replacement asset. Existing
full real-body collision and wardrobe tests remain the acceptance gate.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib import collide  # noqa: E402
from lib.collide import SEARCH_RADIUS, SurfaceHash, _signed  # noqa: E402


# Preserve the exact pre-change two-stage update and aggregation order as
# independent regression oracles. Only the fixed nearest-query implementation
# is shared; the control flow under test remains the old code.
def _legacy_project_outside(cloth: np.ndarray, surface: SurfaceHash, clearance: float, iterations: int = 2) -> np.ndarray:
    """Push cloth vertices out along the nearest surface normal until the clearance holds."""
    if cloth.shape[0] == 0 or surface.points.shape[0] == 0:
        return np.asarray(cloth, dtype=np.float32)
    out = np.asarray(cloth, dtype=np.float32).copy()
    for _ in range(iterations):
        moved = False
        for i in range(out.shape[0]):
            hit = surface.nearest(out[i], SEARCH_RADIUS)
            if hit is None:
                continue
            index, _dist = hit
            signed = (float(out[i, 0]) - surface.px[index]) * surface.nx[index] + (float(out[i, 1]) - surface.py[index]) * surface.ny[index] + (float(out[i, 2]) - surface.pz[index]) * surface.nz[index]
            if signed < clearance:
                push = clearance - signed
                out[i, 0] += surface.nx[index] * push
                out[i, 1] += surface.ny[index] * push
                out[i, 2] += surface.nz[index] * push
                moved = True
        if not moved:
            break
    # Keep pushing along the nearest normal. Relocating a vertex onto that point
    # tears a skirt when neighbouring vertices land on different parts of the body.
    for _ in range(4):
        moved = False
        for i in range(out.shape[0]):
            hit = surface.nearest(out[i], SEARCH_RADIUS)
            if hit is None:
                continue
            index, _dist = hit
            signed = (float(out[i, 0]) - surface.px[index]) * surface.nx[index] + (float(out[i, 1]) - surface.py[index]) * surface.ny[index] + (float(out[i, 2]) - surface.pz[index]) * surface.nz[index]
            if signed < clearance:
                push = clearance - signed
                out[i, 0] += surface.nx[index] * push
                out[i, 1] += surface.ny[index] * push
                out[i, 2] += surface.nz[index] * push
                moved = True
        if not moved:
            break
    return out


def _legacy_clear_triangle_interiors(cloth: np.ndarray, indices: np.ndarray, surface: SurfaceHash, clearance: float, passes: int = 4) -> np.ndarray:
    """Push a triangle out when its centre or an edge crosses the body, even if the corners are clear."""
    out = np.asarray(cloth, dtype=np.float32).copy()
    tris = np.asarray(indices, dtype=np.int32).reshape(-1, 3)
    if out.shape[0] == 0 or tris.shape[0] == 0:
        return out
    for _ in range(passes):
        push = np.zeros_like(out)
        weight = np.zeros(out.shape[0], dtype=np.float32)
        moved = False
        for tri in tris:
            corners = out[tri]
            samples = [corners[0], corners[1], corners[2], corners.mean(axis=0), (corners[0] + corners[1]) * 0.5, (corners[1] + corners[2]) * 0.5, (corners[2] + corners[0]) * 0.5]
            for sample in samples:
                hit = surface.nearest(sample, SEARCH_RADIUS)
                if hit is None:
                    continue
                index, _dist = hit
                signed = _signed(sample, surface, index)
                if signed >= clearance:
                    continue
                delta = surface.normals[index] * (clearance - signed)
                for vertex in tri:
                    push[int(vertex)] += delta
                    weight[int(vertex)] += 1.0
                moved = True
        if not moved:
            break
        chosen = weight > 0
        out[chosen] += push[chosen] / weight[chosen, None]
    # Averaged pushes can leave one centre a few millimetres inside. Seat that triangle.
    for _ in range(6):
        moved = False
        for tri in tris:
            corners = out[tri]
            samples = [corners[0], corners[1], corners[2], corners.mean(axis=0), (corners[0] + corners[1]) * 0.5, (corners[1] + corners[2]) * 0.5, (corners[2] + corners[0]) * 0.5]
            for sample in samples:
                hit = surface.nearest(sample, SEARCH_RADIUS)
                if hit is None:
                    continue
                index, _dist = hit
                signed = _signed(sample, surface, index)
                if signed >= clearance:
                    continue
                out[tri] += surface.normals[index] * (clearance - signed)
                moved = True
        if not moved:
            break
    return out



PLANE = np.array([
    [-0.04, 0.20, 0], [0.04, 0.20, 0], [-0.04, 0.28, 0], [0.04, 0.28, 0],
], dtype=np.float32)
TRIANGLES = np.array([0, 1, 2, 1, 3, 2], dtype=np.uint32)


class CountingSurface(SurfaceHash):
    def __init__(self, normal_z):
        normals = np.tile(np.array([0, 0, normal_z], dtype=np.float32), (len(PLANE), 1))
        super().__init__(PLANE, normals)
        self.queries = 0

    def nearest(self, point, radius):
        self.queries += 1
        return super().nearest(point, radius)


def _samples(case):
    cloth = PLANE.copy()
    if case == "clear":
        cloth[:, 2] = 0.03
        normal_z = 1.0
    elif case == "mixed":
        cloth[:, 2] = [-0.005, 0, 0.01, 0.03]
        normal_z = 1.0
    else:
        # A degenerate zero normal ensures the solver flags a violation every
        # pass but cannot move a point. The full old pass budget must remain.
        normal_z = 0.0
    return cloth, normal_z


@pytest.mark.parametrize("iterations", [-1, 0, 1, 2, 4])
@pytest.mark.parametrize("case", ["clear", "mixed", "still"])
def test_vertex_projection_matches_old_order_and_pass_budget(case, iterations):
    cloth, normal_z = _samples(case)
    reference = CountingSurface(normal_z)
    candidate = CountingSurface(normal_z)
    original = cloth.copy()
    expected = _legacy_project_outside(cloth, reference, collide.BODY_CLEARANCE, iterations)
    actual = collide.project_outside(cloth, candidate, collide.BODY_CLEARANCE, iterations)
    np.testing.assert_array_equal(actual, expected)
    assert actual.tobytes() == expected.tobytes()
    np.testing.assert_array_equal(cloth, original)
    assert candidate.queries <= reference.queries
    if case == "clear" and iterations > 0:
        assert candidate.queries == len(cloth)
        assert reference.queries == len(cloth) * 2
    if case == "still":
        assert candidate.queries == reference.queries == len(cloth) * (max(0, iterations) + 4)


@pytest.mark.parametrize("passes", [0, 1, 4])
@pytest.mark.parametrize("case", ["clear", "mixed", "still"])
def test_triangle_projection_preserves_old_averaged_and_sequential_updates(case, passes):
    cloth, normal_z = _samples(case)
    reference = CountingSurface(normal_z)
    candidate = CountingSurface(normal_z)
    original = cloth.copy()
    expected = _legacy_clear_triangle_interiors(cloth, TRIANGLES, reference, collide.BODY_CLEARANCE, passes)
    actual = collide.clear_triangle_interiors(cloth, TRIANGLES, candidate, collide.BODY_CLEARANCE, passes)
    np.testing.assert_array_equal(actual, expected)
    assert actual.tobytes() == expected.tobytes()
    np.testing.assert_array_equal(cloth, original)
    assert candidate.queries <= reference.queries
    queries_per_pass = (len(TRIANGLES) // 3) * 7
    if case == "clear" and passes > 0:
        assert candidate.queries == queries_per_pass
        assert reference.queries == queries_per_pass * 2
    if case == "still":
        assert candidate.queries == reference.queries == queries_per_pass * (passes + 6)


def test_only_normals_used_by_an_outer_collider_are_computed(monkeypatch):
    normals = np.tile(np.array([0, 0, 1], dtype=np.float32), (len(PLANE), 1))
    inner = PLANE.copy()
    inner[:, 2] = collide.BODY_CLEARANCE
    outer = PLANE.copy()
    outer[:, 2] = 0.03
    layers = [
        {"name": "top", "posed": inner, "indices": TRIANGLES, "sources": np.arange(len(PLANE))},
        {"name": "coat_body", "posed": outer, "indices": TRIANGLES},
    ]
    originals = [layer["posed"].copy() for layer in layers]
    original_recompute = collide.recompute_normals
    original_orient = collide.orient_normals_outward
    calls = []

    def recompute(points, indices):
        calls.append(("recompute", points.copy()))
        return original_recompute(points, indices)

    def orient(points, vertex_normals, surface):
        calls.append(("orient", points.copy()))
        return original_orient(points, vertex_normals, surface)

    monkeypatch.setattr(collide, "recompute_normals", recompute)
    monkeypatch.setattr(collide, "orient_normals_outward", orient)
    resolved = collide.resolve_garment_collisions(PLANE, normals, np.ones(len(PLANE), dtype=bool), layers)
    assert [layer["name"] for layer in resolved] == ["top", "coat_body"]
    assert [name for name, _ in calls] == ["recompute", "orient"]
    for _name, points in calls:
        # The inner collision surface is actually consumed by the outer layer.
        np.testing.assert_array_equal(points, inner)
    for i in range(len(layers)):
        np.testing.assert_array_equal(resolved[i]["posed"], originals[i])
        np.testing.assert_array_equal(layers[i]["posed"], originals[i])
        np.testing.assert_array_equal(resolved[i]["indices"], TRIANGLES)
