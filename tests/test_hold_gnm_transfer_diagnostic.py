"""Synthetic independent checks of diagnostic math; no measured-data fixture."""
from __future__ import annotations

import math
from pathlib import Path
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.hold_gnm_transfer_diagnostic import (  # noqa: E402
    _diagnose_joint, _ranges, signed_knee_geometry, split_stage_heading,
)
from lib.retarget_math_prototype import RetargetError  # noqa: E402


def rx(deg):
    c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg))
    return np.array([[1,0,0],[0,c,-s],[0,s,c]])


def ry(deg):
    c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg))
    return np.array([[c,0,s],[0,1,0],[-s,0,c]])


def rz(deg):
    c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg))
    return np.array([[c,-s,0],[s,c,0],[0,0,1]])


def test_separate_route_heading_not_local_rom_or_timewarp():
    heading=120.
    stage=ry(heading)
    local=np.stack([rx(5),rx(-3)])
    global_rotation=stage@local
    yaw,residual=split_stage_heading(global_rotation,[0,0,0],stage@np.array([0,0,2.]))
    assert math.degrees(yaw)==pytest.approx(heading,abs=1e-10)
    assert residual==pytest.approx(local,abs=1e-12)
    assert stage@residual==pytest.approx(global_rotation,abs=1e-12)
    with pytest.raises(RetargetError):
        split_stage_heading(global_rotation,[0,0,0],[0,1,0])


def test_signed_segment_angle_keeps_extension_beyond_model_zero():
    angles=[-5.,0.,32.]
    proximal=np.tile([0.,1,0],(3,1));joint=np.zeros((3,3))
    distal=-np.stack([rx(a)@np.array([0.,1,0]) for a in angles])
    lateral=np.tile([1.,0,0],(3,1))
    assert signed_knee_geometry(proximal,joint,distal,lateral)==pytest.approx(angles,abs=1e-12)


def test_anatomical_basis_mismatch_and_source_range_are_separate():
    rom={"left_knee":{"flex":[0,150],"yaw":[-5,5],"roll":[-8,8]}}
    pure=np.stack([rx(20),rx(-4)])
    b=rz(5)
    geometry=b@pure@b.T
    v,reason=_diagnose_joint("left_knee",geometry,rom)
    assert not v.any() and reason["rejected"]=={"yaw not representable by target SIGN":2}
    v2,reason2=_diagnose_joint("left_knee",pure,rom)
    assert v2.tolist()==[True,False] and reason2["rejected"]=={"flex outside existing ROM":1}
    assert reason2["local_xyz_degrees_min"][0]==pytest.approx(-4)
    assert reason2["local_xyz_degrees_max"][0]==pytest.approx(20)


def test_contiguous_intervals_do_not_skip_or_join_failed_frames():
    assert _ranges(np.array([True,True,False,True,True,True,False]),100,.01)==[
        {"frames":[103,105],"span_s":.02},{"frames":[100,101],"span_s":.01}]
    assert _ranges(np.zeros(5,dtype=bool),0,.01)==[]
