"""Test the sleeve audit identity gate, not a synthetic person or geometry pass."""
from pathlib import Path
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from diagnose_business_sleeve import require_asset_correspondence


def _fixture():
    source = {"manifest": {"jointNames": ["head", "eye"]}, "joint_bind": np.zeros((2, 3), np.float32),
              "positions": np.ones((1, 3), np.float32), "skin_weight": np.ones((1, 4), np.float32),
              "parts": {"eye": np.array([0, 0, 0], np.uint32)}}
    candidate = {**source, "joint_bind": source["joint_bind"].copy()}
    def case(asset):
        return {"evaluated": {"asset": asset}, "bind_joints": asset["joint_bind"].astype(np.float64)}
    return {"idle": case(source), "reach": case(candidate), "pray_orans": case(candidate)}


def test_accepts_only_same_source_with_separately_allocated_identical_actor_bind():
    cases = _fixture()
    source = cases["idle"]["evaluated"]["asset"]
    assert cases["reach"]["evaluated"]["asset"] is not source
    assert require_asset_correspondence(cases) is source
    cases["reach"]["evaluated"]["asset"] = source
    assert require_asset_correspondence(cases) is source


@pytest.mark.parametrize("key", ["manifest", "positions", "skin_weight", "parts"])
def test_matching_values_without_shared_source_identity_fail(key):
    cases = _fixture()
    asset = cases["reach"]["evaluated"]["asset"]
    asset[key] = asset[key].copy()
    with pytest.raises(ValueError, match="Asset correspondence"):
        require_asset_correspondence(cases)


@pytest.mark.parametrize("axis", [0, 1, 2])
def test_changed_eye_bind_fails_even_with_same_source(axis):
    cases = _fixture()
    reached = cases["reach"]
    reached["evaluated"]["asset"]["joint_bind"][1, axis] = 1e-6
    reached["bind_joints"][1, axis] = 1e-6
    with pytest.raises(ValueError, match="Asset correspondence"):
        require_asset_correspondence(cases)


def test_in_place_change_and_signed_zero_are_not_byte_equal():
    cases = _fixture()
    source = cases["idle"]["evaluated"]["asset"]
    cases["reach"]["evaluated"]["asset"] = source
    source["joint_bind"][1, 2] = 1e-6
    with pytest.raises(ValueError, match="Asset correspondence"):
        require_asset_correspondence(cases)
    cases = _fixture()
    reached = cases["reach"]
    reached["evaluated"]["asset"]["joint_bind"][1, 0] = -0.
    reached["bind_joints"][1, 0] = -0.
    with pytest.raises(ValueError, match="Asset correspondence"):
        require_asset_correspondence(cases)


def test_float_dtype_mismatch_and_shape_mismatch_rejected():
    for wrong in (np.zeros((2, 3), np.float64), np.zeros((3, 2), np.float32)):
        cases = _fixture()
        cases["reach"]["evaluated"]["asset"]["joint_bind"] = wrong
        with pytest.raises(ValueError, match="Asset correspondence"):
            require_asset_correspondence(cases)
