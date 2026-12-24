from __future__ import annotations

import itertools
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib.cornea_ray import CorneaRayIndex  # noqa: E402


def octahedron():
    center = np.array([.1, -.2, .3])
    triangles = np.array([
        [[sx, 0., 0.], [0., sy, 0.], [0., 0., sz]]
        for sx, sy, sz in itertools.product((-1., 1.), repeat=3)
    ]) + center
    return center, triangles


def directions_fixture():
    k = np.arange(256, dtype=np.float64)
    return np.vstack([
        np.column_stack([np.cos(k*.731), np.sin(k*1.13), np.cos(k*.37)]),
        [1, 0, 0], [1, 1, 0], [-1, -1, -1], [0, 0, -1], [2, 3, 4],
    ])


def test_conservative_ray_cap_matches_dense_and_known_octahedron():
    c, t = octahedron()
    index = CorneaRayIndex(c, t)
    d = directions_fixture()
    fast = index.radii(d)
    pairs = index.last_candidate_pairs
    assert index.last_fallback_rays == 0
    slow = index.radii(d, dense=True)
    np.testing.assert_allclose(fast, slow, rtol=0, atol=1e-12)
    unit = d / np.linalg.norm(d, axis=1)[:, None]
    np.testing.assert_allclose(fast, 1/np.sum(np.abs(unit), axis=1), rtol=0, atol=1e-12)
    assert pairs < index.last_candidate_pairs


def test_unbounded_cap_and_no_hit_fallback_match_dense():
    c, t = octahedron()
    # Center-touching/degenerate directions cannot define a safe positive cap.
    extra = np.array([[c, c+[.1, .2, 0], c+[-.1, -.2, 0]]])
    idx = CorneaRayIndex(c, np.concatenate([t, extra]))
    d = directions_fixture()
    np.testing.assert_allclose(idx.radii(d), idx.radii(d, dense=True), rtol=0, atol=1e-12)
    single = CorneaRayIndex(c, t[:1])
    assert np.isinf(single.radii(np.array([[1., 1., 1.]])))[0]
    assert single.last_fallback_rays == 1
    with pytest.raises(ValueError):
        idx.radii(np.zeros((1, 3)))
    with pytest.raises(ValueError):
        idx.radii(np.array([[np.nan, 0., 1.]]))
