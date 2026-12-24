"""Pure numeric bridge tests. Actual GNM is separately measured, not simulated."""
import json
from pathlib import Path
import sys

import numpy as np
import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.route_trajectory_prototype import RouteTrajectory
from lib.world_footfalls_prototype import WorldFootfallPlan
from lib.world_ik_bridge_preview import prepare_legs, sole_commands, solve_world_feet, yaw_matrix

FIXTURE=json.loads((ROOT/"tests/fixtures/world_footfalls_v1.json").read_text())


def route_plan(name):
    case=next(c for c in FIXTURE["cases"] if c["id"]==name)
    route=RouteTrajectory(case["waypoints"],{**FIXTURE["route_settings"],**case.get("route_settings",{})})
    return WorldFootfallPlan(route,{**FIXTURE["foot_settings"],**case.get("foot_settings",{})})


def synthetic_geometry():
    """Simple linked two-bone/foot numeric oracle, never a human substitute."""
    names=["hips"]
    bind=[[0.,.90,0.]]
    points,weights,joints=[],[],[]
    for side,sign in (("left",1),("right",-1)):
        i=len(names)
        names += [side+"_"+x for x in ("leg","knee","foot","toe_base")]
        bind += [[sign*.10,.85,0.],[sign*.10,.45,.01],[sign*.10,.05,0.],[sign*.10,.03,.1]]
        points += [[sign*.10,0.,-.025],[sign*.12,0.,.06],[sign*.08,.01,.11]]
        joints += [[i+2,0,0,0],[i+2,0,0,0],[i+3,0,0,0]]
        weights += [[1.,0.,0.,0.]]*3
    bind=np.asarray(bind,np.float32)
    rest=np.asarray(points,np.float32)
    asset={"positions":rest.copy(),"manifest":{"jointNames":names},"masks":{"skin":np.ones(len(rest),bool)},
           "skin_index":np.asarray(joints,np.uint16),"skin_weight":np.asarray(weights,np.float32)}
    return asset,rest,bind


def test_sole_reference_lift_and_land_smoothness_and_world_yaw():
    p=route_plan("sharp_turn")
    q=next(e for e in p.events if e.kind=="pivot")
    state,commands=sole_commands(p,(q.lift_time_s+q.land_time_s)/2)
    assert state["support"]!="double"
    moving=commands[q.side]
    np.testing.assert_allclose(moving["origin"][[0,2]],(np.asarray(q.previous.position)+q.target.position)[[0,2]]/2)
    np.testing.assert_allclose(moving["origin"][1],.012+.045)
    np.testing.assert_allclose(moving["yaw_rad"],(q.previous.yaw_rad+q.target.yaw_rad)/2)
    other="right" if q.side=="left" else "left"
    np.testing.assert_allclose(commands[other]["origin"][[0,2]],state["feet"][other]["anchor"]["position"][::2])
    before=sole_commands(p,q.lift_time_s)[1][q.side]
    after=sole_commands(p,q.land_time_s)[1][q.side]
    np.testing.assert_allclose(before["origin"],np.asarray(q.previous.position)+[0,.012,0])
    np.testing.assert_allclose(after["origin"],np.asarray(q.target.position)+[0,.012,0])
    np.testing.assert_allclose(yaw_matrix(np.pi/2)@[0.,0.,1.],[1,0,0],atol=1e-12)


def test_actual_skinning_operator_on_synthetic_fixture_geometry_and_repeat():
    asset,rest,bind=synthetic_geometry()
    g=prepare_legs(asset,rest,bind)
    p=route_plan("straight")
    for t in (0.,.5,1.,1.25,2.5,p.route.duration_s):
        frame=solve_world_feet(p,t,g,bind)
        np.testing.assert_array_equal(frame["root"][[0,2]],np.asarray(p.route.at(t)["position"])[[0,2]])
        assert frame["residual_m"]<=1e-6
        for side in ("left","right"):
            hi,ki,ai,ti=g[side]["chain"]
            xyz=frame["joints"]
            np.testing.assert_allclose(np.linalg.norm(xyz[ki]-xyz[hi]),g[side]["lengths"][0],atol=1e-7)
            np.testing.assert_allclose(np.linalg.norm(xyz[ai]-xyz[ki]),g[side]["lengths"][1],atol=1e-7)
            for q in frame["rotations"][[hi,ki,ai,ti]]:
                np.testing.assert_allclose(q.T@q,np.eye(3),atol=1e-8)
                np.testing.assert_allclose(np.linalg.det(q),1.,atol=1e-8)
            m=frame["metrics"][side]
            assert m["min_floor_gap_m"]>=-2e-5 and m["fixed_patch_xz_max_m"]<2e-6
            if m["state"]=="stance":
                assert abs(m["min_floor_gap_m"])<2e-5
        again=solve_world_feet(p,t,g,bind)
        np.testing.assert_array_equal(frame["joints"],again["joints"])
        np.testing.assert_array_equal(frame["rotations"],again["rotations"])


def test_world_bridge_does_not_invent_missing_sources():
    asset,rest,bind=synthetic_geometry()
    with pytest.raises(ValueError,match="must correspond"):
        prepare_legs(asset,rest[:-1],bind)
    asset["masks"]["skin"][:]=False
    with pytest.raises(ValueError,match="Missing real neutral foot sources"):
        prepare_legs(asset,rest,bind)
    with pytest.raises(ValueError,match="Invalid world yaw"):
        yaw_matrix(float("nan"))
