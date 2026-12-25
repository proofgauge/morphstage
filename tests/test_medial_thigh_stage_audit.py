"""Data-free diagnostic helpers; no mesh repair."""
import math
import numpy as np
import pytest
from diagnose_medial_thigh_stage_audit import axis_angle,norm_range,transition_metrics
from lib.constrained_retarget_prototype import axis_rotation,unit
from lib.retarget_math_prototype import RetargetError

def test_axis_angle_reconstructs_small_exact_rotation():
    axis=unit([.2,-.1,1.])
    R=axis_rotation(axis,.231)
    aa=axis_angle(R)
    assert np.allclose(aa,axis*.231,atol=1e-14)
    assert np.allclose(axis_angle(np.eye(3)),np.zeros(3),atol=1e-15)

def test_axis_angle_rejects_not_rotation_and_ambiguous_pi():
    for bad in (np.zeros((3,3)),np.diag([1.,1.,-1.]),np.diag([1.,-1.,-1.]),np.full((3,3),np.nan)):
        with pytest.raises(RetargetError):axis_angle(bad)

def test_same_material_indices_signed_medial_displacement():
    a=np.array([[.1,0,0],[-.1,0,0],[1,0,0.]])
    b=a.copy();b[0,0]-=.02;b[1,0]+=.03;b[2,0]-=.50
    q=transition_metrics(a,b,{"left":np.array([0]),"right":np.array([1])})
    assert q["left"]["medial_X_displacement_min_median_max_m"]==pytest.approx([.02]*3)
    assert q["right"]["medial_X_displacement_min_median_max_m"]==pytest.approx([.03]*3)

def test_nonfinite_empty_summary_rejected():
    for v in ([],[0.,float("inf")],[float("nan")]):
        with pytest.raises(RetargetError):norm_range(v)
