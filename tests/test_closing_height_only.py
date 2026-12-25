"""Data-free proof guards for one Y-only endpoint trajectory."""
import math
import numpy as np
import pytest
from diagnose_closing_height_only import endpoint_height,concave_cap_certificate
from lib.authored_one_step_diagnostic import RATE
from lib.authored_root_height import RESERVE_M


def test_unique_quintic_endpoint_values_and_analytic_norms():
    t=np.arange(241,dtype=float)/RATE
    y,p=endpoint_height(t,.81,.87)
    assert y[0]==.81 and y[48]==pytest.approx(.84) and y[96]==.87
    assert np.array_equal(y[96:],np.full(145,.87))
    assert p["analytic_velocity_abs_max_m_s"]==pytest.approx(1.875*.06/.8)
    assert p["analytic_acceleration_abs_max_m_s2"]==pytest.approx(10*math.sqrt(3)/3*.06/.8**2)
    assert p["analytic_jerk_abs_supremum_inside_swing_m_s3"]==pytest.approx(60*.06/.8**3)
    # Third finite difference, no hidden smoothing: close to exact bound.
    assert np.max(np.abs(np.diff(y,n=3)))*RATE**3<=p["analytic_jerk_abs_supremum_inside_swing_m_s3"]+1e-10


def test_concave_cap_certificate_allows_chord():
    t=np.arange(241,dtype=float)/RATE;y,_=endpoint_height(t,.80,.86)
    q=(y-.80)/.06
    u=np.column_stack((np.full(241,.87),.80+RESERVE_M+.06*q+.02*q*(1.-q)))
    l=np.full((241,2),.30)
    p=concave_cap_certificate(y,u,l,.87,.30)
    assert p["proved_all_time_reach"] and p["continuous_upper_margin_m"]==pytest.approx(.001)


def test_no_boundary_retiming_or_clipping():
    t=np.arange(241,dtype=float)/RATE
    for time,start,end in ((t+.01,.8,.86),(t,.86,.8),(t,.8,float("nan"))):
        with pytest.raises(ValueError):endpoint_height(time,start,end)


def test_reach_certificate_rejects_unsupported_candidate():
    t=np.arange(241,dtype=float)/RATE;y,_=endpoint_height(t,.80,.86)
    q=(y-.80)/.06
    u=np.column_stack((np.full(241,.87),.80+RESERVE_M+.06*q+.02*q*(1.-q)))
    l=np.full((241,2),.30);u[48,1]=y[48]-.002
    from lib.retarget_math_prototype import RetargetError
    with pytest.raises(RetargetError):concave_cap_certificate(y,u,l,.87,.30)
