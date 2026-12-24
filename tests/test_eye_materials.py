"""Tests for actual official eye material assignments, not fabricated eyes."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib.eye_materials import eye_material_indices, srgb_linear  # noqa: E402
from lib.gnm_io import load_gnm_asset  # noqa: E402


def test_eye_material_source_assignment_and_legacy_fallback():
    faces=np.array([0,1,2, 2,3,4, 4,5,6, 1,4,7],dtype=np.uint32)
    iris=np.array([0,0,1,1,1,1,1,0],dtype=bool)
    pupil=np.array([0,0,0,0,1,1,1,0],dtype=bool)
    # Sclera/iris and pupil/iris boundaries use a majority; pupil takes precedence.
    np.testing.assert_array_equal(eye_material_indices(faces,iris,pupil),[0,1,2,0])
    np.testing.assert_array_equal(eye_material_indices(faces,iris),[0,1,1,0])
    with pytest.raises(ValueError):
        eye_material_indices(faces,iris,np.ones(len(iris),dtype=bool))
    assert srgb_linear((0.,.5,1.)) == pytest.approx((0.,.2140411405,1.))


def test_official_regenerated_eye_material_groups():
    asset=load_gnm_asset()
    eye,iris,pupil=asset["masks"]["eye"],asset["masks"]["iris"],asset["masks"].get("pupil")
    assert int(eye.sum())==770 and int(iris.sum())==290
    assert not np.any(iris&~eye)
    assert pupil is not None, "Re-export the verified official GNM Body pack with the pupil source mask"
    assert int(pupil.sum())==98 and not np.any(pupil&~iris)
    labels=eye_material_indices(asset["parts"]["eye"],iris,pupil)
    # The exact official original 1,488 triangles remain unmodified;
    # source mask boundaries are assigned, never rebuilt.
    np.testing.assert_array_equal(np.bincount(labels,minlength=3),[912,384,192])
    assert len(labels)*3==len(asset["parts"]["eye"])
    np.testing.assert_array_equal(np.bincount(eye_material_indices(asset["parts"]["eye"],iris),minlength=3),[912,576,0])
