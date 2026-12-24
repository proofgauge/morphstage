"""Genuine source-pack calibration plus malformed numeric inputs, not a fake eye."""
import numpy as np
import pytest
from blender.lib.gnm_io import load_gnm_asset
from tools.eye_optical_coordinates import calibrate_eye_optics


def test_verified_real_eye_boundaries_preserve_every_source_vertex():
    a=load_gnm_asset()
    p=a["positions"].copy()
    local,thresholds,bands=calibrate_eye_optics(a)
    assert local.dtype == np.float32 and thresholds.dtype == np.float32
    assert len(bands)==2
    assert np.array_equal(a["positions"],p)
    assert a["masks"]["pupil"].sum()==98
    assert 13.6 < thresholds[0] < 13.9 and 22.2 < thresholds[1] < 22.5
    assert np.count_nonzero(local[~a["masks"]["eye"]])==0
    angles=np.rad2deg(np.arccos(np.clip(local[:,2],-1,1)))
    for mask,angle in zip(("pupil","iris"),thresholds,strict=True):
        assert np.array_equal((angles<angle)&a["masks"]["eye"],a["masks"][mask])


def test_invalid_real_source_groups_are_rejected_without_mutation():
    a=load_gnm_asset()
    invalid={**a,"masks":{**a["masks"],"pupil":a["masks"]["pupil"].copy()}}
    invalid["masks"]["pupil"][np.flatnonzero(~a["masks"]["eye"])[0]]=True
    with pytest.raises(ValueError,match="containment"):
        calibrate_eye_optics(invalid)
    invalid={**a,"masks":{**a["masks"],"cornea":np.zeros_like(a["masks"]["cornea"])}}
    with pytest.raises(ValueError,match="Missing bilateral"):
        calibrate_eye_optics(invalid)
    invalid={**a,"positions":a["positions"].copy()}
    invalid["positions"][0,0]=np.nan
    with pytest.raises(ValueError,match="finite source"):
        calibrate_eye_optics(invalid)
