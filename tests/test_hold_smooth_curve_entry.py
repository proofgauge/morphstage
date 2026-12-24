"""Synthetic continuity, station-clock and declared geometry tests."""
from pathlib import Path
import sys
import math
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hold_smooth_curve_entry import (
    SmoothEntryGeometry,preflight_design,_station_witness,LINE_M,RAMP_M,RADIUS_M)


def test_two_formula_joins_are_continuous_through_curvature_derivative():
    g=SmoothEntryGeometry();q=g.join_continuity()
    assert q["continuous_unit_tangent_and_curvature"]
    assert q["continuous_curvature_derivative"]
    assert q["independent_24_vs_48_point_quadrature_max_m"]<1e-12
    assert len(q["joins"])==2
    assert q["joins"][0]["curvature_before_after_rad_per_m"]==[0.,0.]
    assert q["joins"][1]["curvature_before_after_rad_per_m"]==[1./RADIUS_M,1./RADIUS_M]
    assert all(j["curvature_jump_rad_per_m"]<1e-12 for j in q["joins"])


@pytest.mark.parametrize("station",[.04,.12,.18,.23,.33])
def test_position_is_unit_speed_and_heading_derivative_matches_curvature(station):
    g=SmoothEntryGeometry();h=1e-5
    p,theta,k,dk=g.differential(station)
    a,ta,ka,_=g.differential(station-h)
    b,tb,kb,_=g.differential(station+h)
    np.testing.assert_allclose((b-a)/(2*h),[math.sin(theta),math.cos(theta)],atol=1e-8)
    assert (tb-ta)/(2*h)==pytest.approx(k,abs=1e-8)
    assert (kb-ka)/(2*h)==pytest.approx(dk,abs=1e-7)


def test_constant_station_motion_continuity_and_yaw_cap_no_sampling_changes():
    dt=.01;s=np.arange(31)*dt*1.1
    prove=preflight_design(s,dt)
    w=prove["declared_station_interpolator"]
    assert w["peak_m_s"]==pytest.approx(1.1)
    assert w["sample_reconstruction_max_m"]<1e-12
    assert prove["max_analytic_yaw_speed_bound_rad_s"]==pytest.approx(1.1/RADIUS_M)
    for j in prove["continuity"]["joins"]:
        assert j["yaw_rate_jump_rad_s"]<1e-12
        assert j["witness_station_velocity_m_s"]==pytest.approx(1.1)


def test_nonuniform_station_interpolation_is_monotone_through_original_join():
    s=np.r_[0.,np.cumsum(np.linspace(.008,.011,35))]
    w,at=_station_witness(s,.009)
    assert w["minimum_m_s"]>0 and w["speed_jump_internal_source_ticks_m_s"]<1e-12
    t,v,i,u=at(.2)
    assert s[i]<=.2<=s[i+1] and 0<=u<=1 and v>0


def test_fast_source_is_rejected_not_clipped():
    with pytest.raises(ValueError):
        preflight_design(np.arange(20)*.02,.01)
