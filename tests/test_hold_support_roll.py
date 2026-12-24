"""Invented numeric tests; no HOLD or GNM asset required."""
from pathlib import Path
import sys
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hold_support_roll_diagnostic import (
    constrained_gap_minimum_jerk, _small_so3, one_minimum_transfer)


def test_straight_gap_is_unique_unchanged_minimizer_without_bounds():
    t=np.arange(15,dtype=float)
    base=np.column_stack((.1*t, .02*t, -.03*t))
    q,info=constrained_gap_minimum_jerk(base,4,10,np.full(7,-5.))
    np.testing.assert_allclose(q,base,atol=1e-10)
    assert info["active_Y_lower_bound_count"]==0
    assert info["new_third_difference_squared_sum_m2"]<1e-19


def test_positive_floor_bound_and_fixed_outside_samples():
    base=np.zeros((15,3));bound=np.array([0.,0.,.01,.04,.01,0.,0.])
    q,info=constrained_gap_minimum_jerk(base,4,10,bound)
    np.testing.assert_array_equal(q[:4],base[:4])
    np.testing.assert_array_equal(q[11:],base[11:])
    assert np.all(q[4:11,1]>=bound-1e-11)
    assert info["active_Y_lower_bound_count"]>=1
    assert info["free_gradient_abs_max"]<1e-10
    assert info["active_negative_gradient_max"]<1e-10


def test_minimum_jerk_cost_beats_another_feasible_gap_not_by_relaxing_bound():
    rng=np.random.default_rng(44)
    t=np.arange(15.)
    base=np.column_stack((t, t*.1, t*.05))
    base[4:11]+=rng.uniform(0.,1.,size=(7,3))
    bound=base[4:11,1]-.2
    q,info=constrained_gap_minimum_jerk(base,4,10,bound)
    assert np.all(q[4:11,1]>=bound-1e-11)
    assert info["new_third_difference_squared_sum_m2"] < info["prior_third_difference_squared_sum_m2"]


def test_subtick_rotations_are_proper_and_preserve_exact_measured_endpoints():
    a=np.eye(3); t=.2
    b=np.array([[1.,0.,0.],[0.,np.cos(t),-np.sin(t)],[0.,np.sin(t),np.cos(t)]])
    np.testing.assert_array_equal(_small_so3(a,b,0.),a)
    np.testing.assert_array_equal(_small_so3(a,b,1.),b)
    mid=_small_so3(a,b,.5)
    np.testing.assert_allclose(mid@mid,b,atol=1e-12)
    np.testing.assert_allclose(mid.T@mid,a,atol=1e-12)


def test_common_minimum_exchange_keeps_two_distinct_stations_geometrically_continuous():
    v=np.array([[[0.,0.,0.],[1.,2.,0.],[2.,5.,0.]],
                [[0.,0.,0.],[1.,1.,0.],[2.,5.,0.]],
                [[0.,0.,0.],[1.,-3.,0.],[2.,5.,0.]]])
    at=lambda a,b,u:(1-u)*v[a]+u*v[b]
    j,new,t,q,info=one_minimum_transfer(v,0,0,1e-8,at)
    assert (j,new)==(2,1)
    assert t==pytest.approx(.25)
    station0=np.zeros(3);station1=station0+q[new]-q[0]
    np.testing.assert_allclose(station0-q[0],station1-q[new],atol=1e-12)
    assert info["max_crossing_clearance_m"]<1e-12


def test_multiple_crossings_rejected_instead_of_reselecting_each_tick():
    v=np.zeros((4,2,3))
    v[:,1,1]=[1.,-1.,1.,-1.]
    with pytest.raises(ValueError):
        one_minimum_transfer(v,0,0,1e-8,lambda a,b,u:(1-u)*v[a]+u*v[b])


def test_invalid_gap_bounds_and_reflection_fail():
    base=np.zeros((15,3))
    with pytest.raises(ValueError):constrained_gap_minimum_jerk(base,2,10,np.zeros(9))
    with pytest.raises(ValueError):constrained_gap_minimum_jerk(base,4,10,np.full(7,np.inf))
    with pytest.raises(ValueError):_small_so3(np.eye(3),np.diag([1.,1.,-1.]),.5)
