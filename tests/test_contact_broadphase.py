"""Broad-phase contact queries preserve the exact former box scan."""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib import collide  # noqa: E402


class _FullScan:
    def __init__(self, samples):
        self.samples = samples

    def within(self, low, high):
        return np.flatnonzero(np.all((self.samples >= low) & (self.samples <= high), axis=1))


@pytest.mark.parametrize("dtype", [np.float32, np.float64])
@pytest.mark.parametrize("count", [5, 128, 513])
def test_sorted_bounds_exact_scan(dtype, count: int) -> None:
    rng = np.random.default_rng(81)
    points = rng.uniform([-1, -2, -0.1], [1, 2, 0.1], (count, 3)).astype(dtype)
    points[:3] = [[-0.5, -0.5, 0.0], [0, 0, 0], [0.5, 0.5, 0]]
    index = collide._SampleBounds(points)
    scan = _FullScan(points)
    for lo, hi in [
        ([-.5, -.5, 0], [.5, .5, 0]), ([-3, -3, -3], [3, 3, 3]),
        ([0, 0, 0], [0, 0, 0]), ([2, 2, 2], [3, 3, 3]),
        ([-.7, -.8, -.05], [.2, .3, .07]),
    ]:
        low = np.asarray(lo, dtype=dtype)
        high = np.asarray(hi, dtype=dtype)
        assert np.array_equal(index.within(low, high), scan.within(low, high))


@pytest.mark.parametrize("dtype", [np.float32, np.float64])
@pytest.mark.parametrize("reach", [0.04, 0.42])
def test_covering_contacts_matches_full_scan(monkeypatch, dtype, reach: float) -> None:
    rng = np.random.default_rng(19)
    outer = np.asarray([
        [-.2, .5, .15], [.2, .5, .15], [-.2, 1.1, .15], [.2, 1.1, .15],
        [.2, .5, .18], [.2, 1.1, .18],
    ], dtype=dtype)
    indices = np.array([[0, 1, 2], [1, 3, 2], [1, 4, 3], [4, 5, 3], [0, 0, 0]])
    spine = np.array([[0, .4, 0], [0, 1.2, 0]], dtype=dtype)
    samples = rng.uniform([-.3, .4, .08], [.3, 1.2, .22], (400, 3)).astype(dtype)
    samples[:3] = [[0, .8, .15], [.1, .5, .15], [0, .9, .14]]
    got = collide._covering_contacts(samples, outer, indices, spine, reach=reach)
    monkeypatch.setattr(collide, "_SampleBounds", _FullScan)
    want = collide._covering_contacts(samples, outer, indices, spine, reach=reach)
    assert np.count_nonzero(want[0] >= 0) > 0
    for result, oracle in zip(got, want, strict=True):
        np.testing.assert_array_equal(result, oracle)


def test_sorted_bounds_cost_diagnostic(capsys) -> None:
    rng = np.random.default_rng(83)
    points = rng.uniform([-.3, 0, -.2], [.3, 1.8, .2], (20000, 3)).astype(np.float32)
    boxes = rng.uniform([-.3, 0, -.2], [.3, 1.8, .2], (200, 3)).astype(np.float32)
    start = time.perf_counter()
    scan = _FullScan(points)
    expected = [scan.within(center - .04, center + .04) for center in boxes]
    middle = time.perf_counter()
    index = collide._SampleBounds(points)
    actual = [index.within(center - .04, center + .04) for center in boxes]
    end = time.perf_counter()
    for a, b in zip(actual, expected, strict=True):
        np.testing.assert_array_equal(a, b)
    with capsys.disabled():
        print(f"MORPHSTAGE_SAMPLE_BOUNDS_COST full={middle-start:.6f}s indexed={end-middle:.6f}s")
