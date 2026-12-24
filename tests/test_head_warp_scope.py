"""GNM face geometry must not be cut by procedural brow/jaw coordinate boxes."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
sys.path.insert(0, str(ROOT / "tools"))

from export_gnm import apply_proportion_warp  # noqa: E402
from lib.gnm_io import load_gnm_asset  # noqa: E402


def test_protected_source_vertices_are_stable_across_hard_coordinate_boundaries():
    p = np.array([
        [.04, 1.60 - .0001, .10], [.04, 1.60 + .0001, .10],
        [.04, 1.65, .10], [.04, 1.54 - .0001, .10],
        [.04, 1.54 + .0001, .10], [.04, 1.52, .10],
        [.04, 1.65, .10], [.04, 1.52, .10],
        [.13, 1.31, .12],
    ], np.float32)
    protected = np.array([True] * 6 + [False] * 3)
    for gender, age in ((0., 0.), (1., 1.), (.18, .22)):
        state = {"gender": gender, "age": age, "shoulder": .8}
        old = apply_proportion_warp(p, state, {})
        fixed = apply_proportion_warp(p, state, {}, head_mask=protected)
        np.testing.assert_array_equal(fixed[protected], p[protected])
        np.testing.assert_array_equal(fixed[~protected], old[~protected])
        assert np.count_nonzero(old[protected] - p[protected]) > 0
        assert np.count_nonzero(old[~protected] - p[~protected]) > 0
    with pytest.raises(ValueError):
        apply_proportion_warp(p, {}, {}, head_mask=protected[:-1])


def test_real_gnm_skin_eyes_teeth_and_tongue_are_protected_by_neutral_source_ids():
    a = load_gnm_asset()
    p, masks = a["positions"], a["masks"]
    head = masks["head"]
    assert int(head.sum()) == 17821
    for name in ("eye", "cornea", "teeth", "tongue"):
        assert not np.any(masks[name] & ~head)
    # At these heights the existing torso/shoulder controls have zero support,
    # so removing the unrelated face box leaves the source points exactly intact.
    face = head & (p[:, 1] > 1.50) & (p[:, 1] < 1.70) & (p[:, 2] > .06)
    assert int(face.sum()) > 5000
    for state in ({"gender": 0., "age": 1.}, {"gender": 1., "age": .7}):
        old = apply_proportion_warp(p, state, {})
        candidate = apply_proportion_warp(p, state, {}, head_mask=head)
        np.testing.assert_array_equal(candidate[face], p[face])
        np.testing.assert_array_equal(candidate[~head], old[~head])
        assert np.count_nonzero(old[face] - p[face]) > 1000
