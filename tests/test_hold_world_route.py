"""Data-free rigid route transform and source-clock contracts."""
from pathlib import Path
import sys
import math
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hold_world_route_diagnostic import to_route,time_for_station
from lib.route_trajectory_prototype import RouteTrajectory
from lib.world_footfalls_prototype import WorldFootfallPlan


def test_straight_moving_frame_is_one_constant_world_map_for_fixed_material():
    route=RouteTrajectory([{"x":3,"z":2},{"x":5,"z":6}])
    source_origin=np.array([.8,0.,-.4]);source_yaw=-.7
    p=np.array([[.4,.012,.5],[1.,.3,.2]])
    a=route.at_distance(.5)
    expected=to_route(p,source_origin,source_yaw,a["position"],a["heading_rad"],0.)
    for ds in (.0,.1,.7,1.1):
        s=route.at_distance(.5+ds)
        actual=to_route(p,source_origin,source_yaw,s["position"],s["heading_rad"],ds)
        np.testing.assert_allclose(actual,expected,atol=2e-15)


def test_curved_tangent_motion_slides_fixed_point_while_preserving_instantaneous_shape():
    route=RouteTrajectory([{"x":0,"z":0},{"x":0,"z":2,"round_radius_m":.5},{"x":2,"z":2}],
                          {"corridor_m":.2})
    arc=next(q for q in route.primitives if q["kind"]=="arc")
    p=np.array([[.2,.012,-.2],[-.1,.7,.3]])
    a=route.at_distance(arc["s0"]);b=route.at_distance(arc["s0"]+.3)
    q0=to_route(p,[0,0,0],0.,a["position"],a["heading_rad"],0.)
    q1=to_route(p,[0,0,0],0.,b["position"],b["heading_rad"],.3)
    assert np.linalg.norm(q1[0]-q0[0])>.02
    np.testing.assert_array_equal(q0[:,1],p[:,1])
    np.testing.assert_array_equal(q1[:,1],p[:,1])
    assert np.linalg.norm(q0[1]-q0[0])==pytest.approx(np.linalg.norm(p[1]-p[0]))
    assert np.linalg.norm(q1[1]-q1[0])==pytest.approx(np.linalg.norm(p[1]-p[0]))


def test_route_clock_remains_independent_of_source_geometry_lookup():
    route=RouteTrajectory([{"x":0,"z":0,"speed_mps":1.2},{"x":0,"z":4}],
                          {"accel_mps2":1,"decel_mps2":1})
    plan=WorldFootfallPlan(route,{"foot_corridor_m":.4})
    t=time_for_station(route,.5)
    assert route.at(t)["distance_m"]==pytest.approx(.5)
    dt=.1
    planned=plan.at(t+dt)
    assert planned["time_s"]==pytest.approx(t+dt)
    assert planned["distance_m"]!=pytest.approx(.5+.04)


def test_map_rejects_vertical_translation_and_nonfinite():
    with pytest.raises(ValueError):to_route([1,2,3],[0,0,0],0.,[0,.1,0],0.,0.)
    with pytest.raises(ValueError):to_route([1,2,np.nan],[0,0,0],0.,[0,0,0],0.,0.)
