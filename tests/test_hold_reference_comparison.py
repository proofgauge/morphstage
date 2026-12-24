"""Proposed explicit hinge math only; no change to production SIGN or ROM."""
from __future__ import annotations

import math
from pathlib import Path
import sys

import numpy as np
import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.hold_reference_comparison import explicit_anatomical_hinge  # noqa: E402
from lib.hold_bvh_intake import HOLD_REFERENCES, BvhIntakeError, parse_hold_reference  # noqa: E402
from lib.retarget_math_prototype import RetargetError  # noqa: E402


def rx(deg):
    c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg))
    return np.array([[1,0,0],[0,c,-s],[0,s,c]])


def rz(deg):
    c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg))
    return np.array([[c,-s,0],[s,c,0],[0,0,1]])


def test_proposed_explicit_axis_hinge_preserves_source_angle_and_geometry():
    b=rz(5.5)
    axis=b[:,0]
    flex,matrix=explicit_anatomical_hinge(rx(30),axis,[0,150])
    assert flex==pytest.approx(30)
    assert matrix==pytest.approx(b@rx(30)@b.T,abs=1e-12)
    assert matrix@axis==pytest.approx(axis,abs=1e-12)
    assert np.linalg.det(matrix)==pytest.approx(1,abs=1e-12)


@pytest.mark.parametrize("matrix,axis,limits,reason",[
    (rx(-4),[1,0,0],[0,150],"outside existing ROM"),
    (rx(151),[1,0,0],[0,150],"outside existing ROM"),
    (rz(1)@rx(20),[1,0,0],[0,150],"not a pure canonical"),
    (rx(20),[2,0,0],[0,150],"target hinge axis"),
    (rx(20),[1,0,0],[150,0],"invalid existing flex"),
    (np.diag([-1.,1.,1.]),[1,0,0],[0,150],"invalid source canonical"),
])
def test_no_silent_correction_of_source_or_target_axis(matrix,axis,limits,reason):
    with pytest.raises(RetargetError,match=reason):
        explicit_anatomical_hinge(matrix,axis,limits)


def test_only_three_explicit_official_reference_identities():
    assert set(HOLD_REFERENCES)=={"002","004","007"}
    for reference,(size,digest,count) in HOLD_REFERENCES.items():
        assert 0<size<=4*1024*1024 and len(digest)==64 and count>=3816
        with pytest.raises(BvhIntakeError,match="size/hash"):
            parse_hold_reference(b"not source",reference)
    with pytest.raises(BvhIntakeError,match="unknown"):
        parse_hold_reference(b"not source","999")
