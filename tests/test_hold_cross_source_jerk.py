"""Invented finite-difference and SO(3) decomposition tests."""
from pathlib import Path
import sys
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hold_cross_source_jerk import jerk,_so3_rate,angular_summary,_pair_at
from lib.constrained_retarget_prototype import axis_rotation


def test_third_difference_exact_for_cubic_original_clock():
    dt=.01;t=np.arange(12)*dt
    q=np.column_stack((2*t**3,0*t,3*t**2))
    np.testing.assert_allclose(jerk(q,dt),np.tile([12.,0.,0.],(9,1)),atol=1e-10)


def test_vector_contribution_identity_not_maximum_scalar_subtraction():
    rng=np.random.default_rng(4);a=rng.normal(size=(20,3));b=rng.normal(size=(20,3))
    np.testing.assert_allclose(jerk(a+b,.02),jerk(a,.02)+jerk(b,.02),atol=1e-9)
    q=_pair_at(np.array([1.,0,0]),np.array([-2.,0,0]))
    assert q["cosine"]==-1 and q["resultant_norm"]==1


def test_constant_rotation_rate_has_no_geodesic_acceleration():
    dt=.01
    r=np.array([axis_rotation([0,1.,0],2.*i*dt) for i in range(10)])
    vel=_so3_rate(r,dt)
    np.testing.assert_allclose(vel,np.tile([0,2.,0],(9,1)),atol=1e-12)
    q=angular_summary(r,dt,100)
    assert q["sampled_rate_deg_s"]["norm_max"]==pytest.approx(np.rad2deg(2.))
    assert q["sampled_rate_first_difference_deg_s2"]["norm_max"]<1e-8


def test_third_difference_sample_error_bound_coefficients():
    dt=.008333;e=1.e-6
    x=np.zeros((4,3));x[:,0]=[-e,e,-e,e]
    assert abs(jerk(x,dt)[0,0])==pytest.approx(8*e/dt**3)


def test_bad_matrices_and_nonfinite_data_fail_closed():
    with pytest.raises(ValueError):jerk(np.full((5,3),np.nan),.01)
    r=np.repeat(np.eye(3)[None],4,axis=0);r[2,1,1]=.5
    with pytest.raises(ValueError):_so3_rate(r,.01)
