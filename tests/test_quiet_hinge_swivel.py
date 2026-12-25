"""Exact data-free projected swivel kernel tests."""
import math
import numpy as np
import pytest
from diagnose_quiet_hinge_swivel import projected_swivel,planar_difference_deg
from lib.constrained_retarget_prototype import axis_rotation,unit
from lib.retarget_math_prototype import RetargetError

def test_one_closed_form_turn_preserves_parallel_component():
    axis=np.array([0.,-1.,0.]);a=unit([1.,.25,0.]);b=unit([1.,-.2,1.])
    q=projected_swivel(axis,a,b)
    assert math.degrees(q)==pytest.approx(45.)
    A=axis_rotation(axis,q)@a
    assert axis@A==pytest.approx(axis@a)
    u=unit(A-axis*(axis@A));v=unit(b-axis*(axis@b))
    assert np.allclose(u,v,atol=1e-14)
    assert projected_swivel(axis,A,b)==pytest.approx(0.,abs=1e-14)

def test_mirrored_sign_and_existing_zero():
    y=[0.,-1.,0.];a=[1.,0.,0.]
    assert projected_swivel(y,a,[1.,0.,-1.])==pytest.approx(-math.pi/4)
    assert projected_swivel(y,a,a)==pytest.approx(0.)

def test_degenerate_and_antiparallel_refused():
    for axis,a,b in (([0,0,0],[1,0,0],[1,0,0]),([0,1,0],[0,1,0],[1,0,0]),
                     ([0,1,0],[1,0,0],[0,1,0]),([0,1,0],[1,0,0],[-1,0,0]),
                     ([0,1,0],[1,np.inf,0],[0,0,1])):
        with pytest.raises(RetargetError):projected_swivel(axis,a,b)

def test_signed_horizontal_yaw_not_foot_flexion():
    assert planar_difference_deg(np.array([1.,0.,0.]),np.array([1.,.2,1.]),np.array([0.,1.,0.]))==pytest.approx(-45.)
