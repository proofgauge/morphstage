"""SurfaceHash must agree with a full nearest-vertex scan, without GNM assets."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib.collide import SurfaceHash  # noqa: E402


def _surface(points: list | np.ndarray, cell: float) -> SurfaceHash:
    points = np.asarray(points, dtype=np.float32).reshape(-1, 3)
    return SurfaceHash(points, np.zeros_like(points), cell=cell)


def _oracle(surface: SurfaceHash, query: np.ndarray, radius: float) -> tuple[int, float] | None:
    """Full scan; use the existing cell-ring traversal order to resolve exact ties."""
    inv = 1.0 / surface.cell
    origin = [float(value) for value in query]
    query_cell = [math.floor(value * inv) for value in origin]
    candidates = []
    for index, point in enumerate(surface.points):
        coords = [float(value) for value in point]
        delta = [coord - value for coord, value in zip(coords, origin)]
        d2 = delta[0] * delta[0] + delta[1] * delta[1] + delta[2] * delta[2]
        if d2 < radius * radius:  # existing strict-radius contract
            offsets = [math.floor(coord * inv) - cell for coord, cell in zip(coords, query_cell)]
            ring = max(abs(offset) for offset in offsets)
            candidates.append((d2, ring, *offsets, index))
    if not candidates:
        return None
    winner = min(candidates)
    return winner[-1], math.sqrt(winner[0])


def _assert_matches(surface: SurfaceHash, point: list | np.ndarray, radius: float) -> None:
    query = np.asarray(point, dtype=np.float32)
    expected = _oracle(surface, query, radius)
    observed = surface.nearest(query, radius)
    if expected is None:
        assert observed is None
    else:
        assert observed is not None
        assert observed[0] == expected[0]
        assert observed[1] == pytest.approx(expected[1], rel=1e-12, abs=1e-12)


@pytest.mark.parametrize("radius", [1.0, 2.0])
def test_populated_cell_does_not_skip_later_neighbor_in_same_ring(radius: float) -> None:
    # Query is in cell (0,0,0). Cell (-1,-1,-1) is visited before (-1,0,0).
    # If the former point's deltas replace loop offsets, the actual nearest
    # point in the later bucket is missed (even if the first is out of range).
    surface = _surface([[-0.1, -0.1, -0.1], [-0.01, 0.95, 0.95]], 1.0)
    query = np.array([0.95, 0.95, 0.95], dtype=np.float32)
    assert _oracle(surface, query, radius)[0] == 1
    _assert_matches(surface, query, radius)


def test_strict_radius_boundary_and_ties_across_cells() -> None:
    surface = _surface([[0.5, 0, 0], [-0.5, 0, 0], [0, 0.5, 0], [0, 0, 0.5]], 0.5)
    _assert_matches(surface, [0, 0, 0], 0.5)
    assert surface.nearest(np.zeros(3, dtype=np.float32), 0.5) is None
    # The negative-X cell is encountered first, despite its higher vertex index.
    hit = surface.nearest(np.zeros(3, dtype=np.float32), 0.500001)
    assert hit == (1, 0.5)
    _assert_matches(surface, [0, 0, 0], 0.500001)


def test_duplicate_vertices_and_empty_surface() -> None:
    surface = _surface([[0.25, 0.25, 0.25], [0.25, 0.25, 0.25]], 0.5)
    query = np.array([0.25, 0.25, 0.25], dtype=np.float32)
    assert surface.nearest(query, 0.01) == (0, 0.0)
    assert surface.nearest(query, 0.0) is None
    _assert_matches(surface, query, 0.01)
    _assert_matches(_surface([], 0.5), query, 1.0)


@pytest.mark.parametrize("cell", [0.125, 0.25, 0.5])
def test_seeded_queries_match_full_scan_across_negative_and_positive_cells(cell: float) -> None:
    rng = np.random.default_rng(20261224)
    points = rng.uniform(-1.5, 1.5, (96, 3)).astype(np.float32)
    # Include exact cell planes, and a repeated point for deterministic ties.
    points[:5] = np.array([[0, 0, 0], [-cell, cell, 0], [cell, -cell, cell],
                           [-cell, -cell, -cell], [0, 0, 0]], dtype=np.float32)
    surface = _surface(points, cell)
    queries = np.concatenate([
        rng.uniform(-1.8, 1.8, (16, 3)).astype(np.float32),
        points[:5],
        np.array([[-cell, 0, 0], [cell, cell, cell], [0, -cell, cell]], dtype=np.float32),
    ])
    for point in queries:
        for radius in (0.0, cell * 0.4, cell, cell * 1.75, cell * 3.1):
            _assert_matches(surface, point, radius)
