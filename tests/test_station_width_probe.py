"""Data-free geometry guards for one fixed-width change."""
import numpy as np
import pytest
from diagnose_station_width_probe import width_interval,WALK_RATIO
from lib.retarget_math_prototype import RetargetError


def test_width_interval_reflects_same_left_and_right_geometry():
    r=np.array([0.,.8,0.]);lim=(.3,1.)
    a=width_interval(r,[.1,0.,0.],[.2,0.,0.],lim,.4,1)
    b=width_interval(r,[-.1,0.,0.],[-.2,0.,0.],lim,.4,-1)
    assert a==pytest.approx((-1.,1.4))
    assert b==pytest.approx(a)


def test_lateral_offset_changes_opposite_width_interval_directions():
    lim=(.3,1.)
    L0=width_interval([0.,.8,0.],[.1,0.,0.],[.2,0.,0.],lim,.4,1)
    R0=width_interval([0.,.8,0.],[-.1,0.,0.],[-.2,0.,0.],lim,.4,-1)
    L=width_interval([.05,.8,0.],[.1,0.,0.],[.2,0.,0.],lim,.4,1)
    R=width_interval([.05,.8,0.],[-.1,0.,0.],[-.2,0.,0.],lim,.4,-1)
    assert L==pytest.approx(np.asarray(L0)+.1) and R==pytest.approx(np.asarray(R0)-.1)


def test_invalid_or_disconnected_intervals_refused():
    with pytest.raises(RetargetError):width_interval([0.,.1,0.],[.1,0.,0.],[.2,0.,0.],(.3,1.),.4,1)
    with pytest.raises(RetargetError):width_interval([0.,1.1,0.],[.1,0.,0.],[.2,0.,0.],(.3,1.),.4,1)
    with pytest.raises(ValueError):width_interval([0.,.8,0.],[.1,0.,0.],[.2,0.,0.],(.3,1.),.4,0)


def test_one_source_reference_width_is_not_fit_parameter():
    assert WALK_RATIO==.13
