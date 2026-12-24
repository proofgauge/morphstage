"""Invented geometry contracts; no HOLD or GNM data committed."""
from pathlib import Path
import sys
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hold_curved_support_ik import illustrative_curve,fixed_station_goal
from lib.hold_gnm_transfer_diagnostic import _yaw_matrix


def test_declared_curve_is_not_a_hidden_speed_limited_point_transform():
    route,arc=illustrative_curve()
    assert arc["radius_m"]==pytest.approx(1.5)
    assert route.settings["yaw_rate_rad_s"]==pytest.approx(1.5)
    speed=1.35;dt=1./120.
    a=route.at_distance(arc["s0"]+.1)
    b=route.at_distance(arc["s0"]+.1+speed*dt)
    assert abs(a["heading_rad"]-b["heading_rad"])/dt==pytest.approx(speed/1.5)
    assert speed<arc["cap"]


def test_fixed_material_station_goal_exact_in_rotating_coordinate_frame():
    q=np.array([[.1,-.04,.2],[.15,-.04,.25]])
    point=0;station=np.array([3.,.012,7.])
    goals=[]
    for yaw in (0.,.1,.2,.3):
        v=q@_yaw_matrix(yaw).T
        g=fixed_station_goal(station,v,point)
        np.testing.assert_allclose(g+v[point],station,atol=1e-14)
        goals.append(g)
    assert np.linalg.norm(goals[-1]-goals[0])>.02


def test_rotating_common_minimum_defines_new_station_not_a_world_slide():
    q=np.array([[.15,-.02,.21],[.16,-.02,.23]])
    q=q@_yaw_matrix(.35).T
    a=np.array([.5,.012,1.])
    b=a+q[1]-q[0]
    np.testing.assert_allclose(fixed_station_goal(a,q,0),fixed_station_goal(b,q,1),atol=1e-15)
    assert np.linalg.norm(b-a)==pytest.approx(np.sqrt(.01**2+.02**2))


def test_material_goal_rejects_invalid_index_and_nonfinite_station():
    with pytest.raises(ValueError):fixed_station_goal([1,2,3],np.zeros((2,3)),2)
    with pytest.raises(ValueError):fixed_station_goal([1,np.nan,3],np.zeros((2,3)),0)
