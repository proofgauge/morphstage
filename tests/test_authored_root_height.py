"""Synthetic distance/height proof checks, not a substitute body asset."""
from pathlib import Path
import sys
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.authored_root_height import hinge_distance_interval,height_interval,lower_soft_min,SOFTMIN_M,RESERVE_M


def test_analytic_hinge_extrema_include_interior_critical_angle():
    # Two collinear unit segments, positive hinge flex increases angle.
    lo,hi=hinge_distance_interval([0,-1,0],[0,-1,0],[1,0,0],[0,90])
    assert lo==pytest.approx(np.sqrt(2.)) and hi==pytest.approx(2.)
    # Rest vectors pre-bent by -30deg, now maximum reach occurs at +30.
    low=np.array([0,-np.cos(np.pi/6),np.sin(np.pi/6)])
    lo,hi=hinge_distance_interval([0,-1,0],low,[1,0,0],[0,60])
    assert hi==pytest.approx(2.)
    assert lo==pytest.approx(2*np.cos(np.pi/12))


def test_vertical_height_range_exact_under_fixed_horizontal_reach():
    lo,hi=height_interval(np.array([0.,0.]),np.array([.2,.1,0.]),
                          np.zeros(3),(.3,.8))
    assert lo==pytest.approx(.1+np.sqrt(.3**2-.2**2))
    assert hi==pytest.approx(.1+np.sqrt(.8**2-.2**2))
    with pytest.raises(ValueError):
        height_interval(np.array([0.,0.]),np.array([.8,.1,0.]),np.zeros(3),(.3,.8))


def test_softmin_strict_reserve_and_bounded_lower_approximation():
    for v in ([.8,.9],[.9,.8],[.8,.8],[.8,.80001]):
        y=lower_soft_min(v)
        assert min(v)-RESERVE_M-SOFTMIN_M*np.log(2.)-1e-12<=y<=min(v)-RESERVE_M+1e-12
    # Smooth when the two ceilings exchange limiting role.
    e=1e-6;y0=lower_soft_min([.8,.8])
    left=(y0-lower_soft_min([.8-e,.8+e]))/e
    right=(lower_soft_min([.8+e,.8-e])-y0)/e
    assert abs(left-right)<.002


def test_bad_hinge_or_height_fails_closed():
    with pytest.raises(ValueError):hinge_distance_interval([0,-1,0],[0,-1,0],[0,0,0],[0,150])
    with pytest.raises(ValueError):lower_soft_min([.8,float("nan")])

def test_local_angular_dynamics_constant_rate_and_bad_matrix():
    from lib.gait_cause_audit import _local_rotation_dynamics
    dt=.01; a=np.arange(20)*dt
    R=np.array([[[1.,0.,0.],[0.,np.cos(x),-np.sin(x)],[0.,np.sin(x),np.cos(x)]] for x in a])
    q=_local_rotation_dynamics(R,dt)
    assert q["angular_velocity_deg_s"]==pytest.approx(180./np.pi,abs=1e-10)
    assert q["angular_acceleration_deg_s2"]<1e-8
    assert q["angular_jerk_deg_s3"]<1e-6
    R[2,0,0]=-1.
    with pytest.raises(ValueError):_local_rotation_dynamics(R,dt)
