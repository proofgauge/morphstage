"""Shared-world footfall event contract; never substitutes for actual body gates."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.route_trajectory_prototype import RouteTrajectory
from lib.world_footfalls_prototype import WorldFootfallPlan, FootfallPlanError

FIXTURE=json.loads((ROOT/"tests/fixtures/world_footfalls_v1.json").read_text())
SIDES=("left","right")
TOL=1e-8


def build(case):
    route=RouteTrajectory(case["waypoints"],{**FIXTURE["route_settings"],**case.get("route_settings",{})})
    return route,WorldFootfallPlan(route,{**FIXTURE["foot_settings"],**case.get("foot_settings",{})})


def quantized(value):
    """Sorted primitive record at 0.1 micrometre/radian/second precision."""
    if isinstance(value,bool) or value is None or isinstance(value,str):
        return value
    if isinstance(value,(int,float)):
        return math.floor(value*1e7+.5)
    if isinstance(value,dict):
        return {key:quantized(value[key]) for key in sorted(value)}
    return [quantized(x) for x in value]


def close(actual,expected,tol=TOL):
    assert abs(actual-expected)<=tol,(actual,expected)


def dist(a,b):
    return math.hypot(a[0]-b[0],a[2]-b[2])


def corridor(p,points):
    best=math.inf
    for a,b in zip(points,points[1:]):
        dx,dz=b["x"]-a["x"],b["z"]-a["z"]
        l2=dx*dx+dz*dz
        if l2<=0:
            continue
        u=max(0.,min(1.,((p[0]-a["x"])*dx+(p[2]-a["z"])*dz)/l2))
        best=min(best,math.hypot(p[0]-a["x"]-u*dx,p[2]-a["z"]-u*dz))
    return best


@pytest.mark.parametrize("case",FIXTURE["cases"],ids=lambda c:c["id"])
def test_planned_feet_are_exact_world_anchors_and_legal_intervals(case):
    route,plan=build(case)
    c=plan.settings
    expected=case["expected"]
    record=plan.record()
    if "total_steps" in expected:
        assert record["total_steps"]==expected["total_steps"]
    assert sum(e.kind=="pivot" for e in plan.events)==expected["pivot_count"]
    if expected.get("rounded"):
        assert any(p["kind"]=="arc" for p in route.primitives)
    if case["id"]=="straight":
        first=plan.events[0]
        assert first.side=="left"
        close(first.land_time_s,expected["first_land_time_s"])
        close(first.land_distance_m,expected["first_land_distance_m"])
        for a,b in zip(first.target.position,expected["first_left_reference"]):
            close(a,b)
    assert plan.at(0)["support"]=="double"
    assert plan.at(route.duration_s)["support"]=="double"
    assert plan.at(-10)==plan.at(0)
    assert plan.at(route.duration_s+10)==plan.at(route.duration_s)
    last_land,old_side=0.,None
    sole={side:record["initial"][side] for side in SIDES}
    for event in record["events"]:
        side=event["side"]
        assert side!=old_side
        previous,target=event["previous"],event["target"]
        assert previous==sole[side]
        lift,land=event["lift_time_s"],event["land_time_s"]
        assert lift-last_land>=c["double_support_s"]-TOL
        assert c["min_swing_s"]-TOL<=land-lift<=c["max_swing_s"]+TOL
        close(route.at(lift)["distance_m"],event["lift_distance_m"])
        close(route.at(land)["distance_m"],event["land_distance_m"])
        close(target["yaw_rad"],route.at(land)["heading_rad"])
        close(target["position"][1],0.)
        assert abs(target["yaw_rad"]-previous["yaw_rad"])<=c["max_foot_yaw_rad"]+TOL
        assert dist(previous["position"],target["position"])<=c["max_swing_reach_m"]+TOL
        assert corridor(target["position"],case["waypoints"])+c["foot_margin_m"]<=c["foot_corridor_m"]+TOL
        for k in range(41):
            u=k/40
            xz=[a+(b-a)*u for a,b in zip(previous["position"],target["position"])]
            assert corridor(xz,case["waypoints"])+c["foot_margin_m"]<=c["foot_corridor_m"]+TOL
        other="right" if side=="left" else "left"
        assert dist(sole[other]["position"],target["position"])<=c["max_stance_span_m"]+TOL
        for u in (0.,.1,.5,.9):
            sample=plan.at(lift+(land-lift)*u)
            assert sample["support"]==other
            assert sample["feet"][other]["anchor"]==sole[other]
            foot=sample["feet"][side]
            assert foot["state"]=="swing" and foot["anchor"] is None
            assert foot["from"]==previous and foot["target"]==target
            close(foot["progress"],u)
        sample=plan.at(land)
        assert sample["support"]=="double"
        assert sample["feet"][side]["anchor"]==target
        sole[side]=target
        last_land,old_side=land,side

    # Sample true root trajectory and prove every support reference remains
    # exact world position/yaw; no frame-order mutation or flight.
    times=sorted(set([0.,route.duration_s]+[i/60 for i in range(math.floor(60*route.duration_s)+1)]
                     +[e.lift_time_s for e in plan.events]+[e.land_time_s for e in plan.events]))
    before=[plan.at(t) for t in times]
    previous=before[0]
    for t,out in zip(times,before):
        assert out["step_phase"]+TOL>=previous["step_phase"]
        planted=[s for s in SIDES if out["feet"][s]["state"]=="stance"]
        assert planted
        for side in planted:
            foot=out["feet"][side]
            assert dist(foot["anchor"]["position"],route.at(t)["position"])<=c["max_root_reach_m"]+TOL
            old=previous["feet"][side]
            if old["state"]=="stance" and not any(e.side==side and previous["time_s"]<e.land_time_s<=t for e in plan.events):
                assert foot["anchor"]==old["anchor"]
        previous=out
    for event in route.timeline:
        if event["state"]=="hold":
            times2=[event["t0"],(event["t0"]+event["t1"])/2,event["t1"]]
            held=[plan.at(t) for t in times2]
            assert all(h["support"]=="double" for h in held)
            assert held[0]["feet"]==held[1]["feet"]==held[2]["feet"]
            assert held[0]["step_phase"]==held[1]["step_phase"]==held[2]["step_phase"]
        elif event["state"]=="turn":
            pivots=[q for q in plan.events if q.kind=="pivot" and event["t0"]<=q.lift_time_s<q.land_time_s<=event["t1"]+TOL]
            assert pivots
            start=plan.at(event["t0"])
            for p in pivots:
                sample=plan.at((p.lift_time_s+p.land_time_s)/2)
                assert route.at(sample["time_s"])["position"]==route.at(event["t0"])["position"]
                close(sample["distance_m"],start["distance_m"])
                close(sample["step_phase"],start["step_phase"])
                assert sample["support"]!="double"
            assert plan.at(event["t1"])["support"]=="double"
    # Same tick must be exactly equal after arbitrary reverse/forward seeks.
    assert before==[plan.at(t) for t in times]
    assert before==list(reversed([plan.at(t) for t in reversed(times)]))
    for k in range(math.floor(route.duration_s*6)+1):
        t=k/6
        # Shared ticks are exactly the same real time, not accumulated deltas.
        assert plan.at(t)==plan.at((4*k)/24)==plan.at((5*k)/30)==plan.at((10*k)/60)
    parity={"record":record,"samples":[plan.at(route.duration_s*i/100) for i in range(101)]}
    digest=hashlib.sha256(json.dumps(quantized(parity),sort_keys=True,separators=(",",":")).encode()).hexdigest()
    print("FOOTFALL_PARITY",case["id"],len(plan.events),digest)
    record["events"][0]["target"]["yaw_rad"]+=100
    assert plan.record()["events"][0]["target"]["yaw_rad"]!=record["events"][0]["target"]["yaw_rad"]


@pytest.mark.parametrize("case",FIXTURE["reject"],ids=lambda c:c["id"])
def test_impossible_or_unsupported_plan_rejected(case):
    with pytest.raises(FootfallPlanError,match=case["message"]):
        build(case)


def test_missing_corridor_invalid_swing_and_lead_rejected():
    route,_=build(FIXTURE["cases"][0])
    for settings in ({},{"foot_corridor_m":.4,"min_swing_s":.9,"max_swing_s":.1},
                     {"foot_corridor_m":.4,"lead_foot":None},{"foot_corridor_m":.4,"mode":None}):
        with pytest.raises(FootfallPlanError):
            WorldFootfallPlan(route,settings)


def test_extreme_finite_controls_reject_unrepresentable_event_count_or_swing():
    route,_=build(FIXTURE["cases"][0])
    with pytest.raises(FootfallPlanError,match="Non-finite bounded step count"):
        WorldFootfallPlan(route,{"foot_corridor_m":.4,"min_step_m":5e-324})
    with pytest.raises(FootfallPlanError,match="Insufficient time"):
        WorldFootfallPlan(route,{"foot_corridor_m":.4,"min_swing_s":5e-324,"swing_fraction":5e-324})
    route,_=build(next(c for c in FIXTURE["cases"] if c["id"]=="sharp_turn"))
    with pytest.raises(FootfallPlanError,match="Pivot budget"):
        WorldFootfallPlan(route,{"foot_corridor_m":.4,"pivot_yaw_rad":5e-324})
