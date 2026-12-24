"""Shared civilian independent route contract checks; no actor/mesh needed."""
from pathlib import Path
import sys
import json
import math
from copy import deepcopy
import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.civil_world_route import plan_civil_world_route,CivilWorldRouteError,normalize
from lib.route_trajectory_prototype import RouteTrajectory
from lib.world_footfalls_prototype import WorldFootfallPlan


def fixtures():
    return json.loads((ROOT/"tests/fixtures/civil_world_route_v1.json").read_text())


def test_map_like_straight_turn_stop_and_rounded_contracts():
    for c in fixtures()["cases"]:
        x=plan_civil_world_route(c["spec"]);goal=c["expected"]
        assert x["scope"]["planned_world_sole_references_only"]
        assert not any(v for k,v in x["scope"].items() if k!="planned_world_sole_references_only")
        rec=x["footfalls"]
        assert rec["total_steps"]==goal["total_steps"]
        assert sum(e["kind"]=="pivot" for e in rec["events"])==goal["pivot_count"]
        assert x["start"]["footfall"]["support"]==x["end"]["footfall"]["support"]=="double"
        assert x["start"]["route"]["position"][1]==x["end"]["route"]["position"][1]==0.
        assert 0<x["route"]["peak_speed_mps"]<=2.+1e-7
        intervals=x["route"]["intervals"]
        assert intervals[0]["start_time_s"]==0.
        assert intervals[-1]["end_time_s"]==x["route"]["duration_s"]
        for a,b in zip(intervals,intervals[1:]):
            assert a["end_time_s"]==b["start_time_s"]
            assert a["end_station_m"]==pytest.approx(b["start_station_m"],abs=1e-7)
        if goal.get("turn"):
            turn=[e for e in intervals if e["state"]=="turn"]
            assert len(turn)==1 and turn[0]["start_station_m"]==turn[0]["end_station_m"]
            mid=(turn[0]["start_time_s"]+turn[0]["end_time_s"])/2
            query=plan_civil_world_route({**c["spec"],"sample_times_s":[turn[0]["start_time_s"],mid,turn[0]["end_time_s"]]})
            p=[r["route"] for r in query["samples"]]
            assert p[0]["position"]==p[1]["position"]==p[2]["position"]
            assert all(r["speed_mps"]==0. for r in p)
            assert abs(p[-1]["heading_rad"]-p[0]["heading_rad"])==pytest.approx(1.5707963267948966)
        if goal.get("hold_s"):
            hold=[e for e in intervals if e["state"]=="hold"]
            assert len(hold)==1 and hold[0]["end_time_s"]-hold[0]["start_time_s"]==pytest.approx(goal["hold_s"])
            ss=plan_civil_world_route({**c["spec"],"sample_times_s":[hold[0]["start_time_s"]+.01,hold[0]["end_time_s"]-.01]})["samples"]
            assert all(q["footfall"]["support"]=="double" and q["route"]["speed_mps"]==0. for q in ss)
            assert ss[0]["footfall"]["feet"]==ss[1]["footfall"]["feet"]
        if goal.get("rounded"):
            assert x["route"]["corners"][0]["mode"]=="round"
            arc=[p for p in x["route"]["centerline"] if p["kind"]=="arc"]
            assert len(arc)==1 and arc[0]["radius_m"]==pytest.approx(.8)
            assert arc[0]["speed_cap_mps"]**2/arc[0]["radius_m"]<=1.5+1e-7
            assert arc[0]["speed_cap_mps"]/arc[0]["radius_m"]<=1.5+1e-7


def test_exact_contact_boundaries_and_backward_clock():
    for c in fixtures()["cases"]:
        x=plan_civil_world_route(c["spec"])
        rec=x["footfalls"];duration=x["route"]["duration_s"]
        # Same t repeated and backward; explicit event boundaries plus
        # 101 absolute normalized-time samples, all within version budget.
        times=[0.,duration,0.]+[duration if i==100 else duration*i/100 for i in range(101)]
        for e in rec["events"]:
            times.extend([e["lift_time_s"]-1e-6,e["lift_time_s"],
                          (e["lift_time_s"]+e["land_time_s"])/2,
                          e["land_time_s"]-1e-6,e["land_time_s"]])
        y=plan_civil_world_route({**c["spec"],"sample_times_s":times})
        assert y["samples"][0]==y["samples"][2]
        assert y["footfalls"]==rec
        for t,row in zip(times,y["samples"],strict=True):
            r,f=row["route"],row["footfall"]
            assert r["time_s"]==f["time_s"]==t
            assert r["distance_m"]==f["distance_m"]
            assert r["speed_mps"]<=2.+1e-7
            for side in ("left","right"):
                anchor=rec["initial"][side];swing=None
                for e in rec["events"]:
                    if e["side"]!=side:continue
                    if t<e["lift_time_s"]:break
                    if t<e["land_time_s"]:swing=e;break
                    anchor=e["target"]
                q=f["feet"][side]
                if swing is None:assert q["state"]=="stance" and q["anchor"]==anchor
                else:
                    assert q["state"]=="swing" and q["from"]==swing["previous"] and q["target"]==swing["target"]
        for e in rec["events"]:
            side=e["side"]
            before=y["samples"][times.index(e["lift_time_s"]-1e-6)]["footfall"]["feet"][side]
            at=y["samples"][times.index(e["lift_time_s"])]["footfall"]["feet"][side]
            land=y["samples"][times.index(e["land_time_s"])]["footfall"]["feet"][side]
            assert before["anchor"]==e["previous"]
            assert at["state"]=="swing" and at["progress"]==0.
            assert land["anchor"]==e["target"] and land["state"]=="stance"


def test_strict_json_inputs_and_budgets():
    fs=fixtures();base=fs["cases"][0]["spec"]
    for c in fs["reject"]:
        with pytest.raises(CivilWorldRouteError) as exc:
            plan_civil_world_route({**base,**c["patch"]})
        assert exc.value.code==c["code"],c["id"]
    for patch in (
        {"sample_times_s":[float("nan")]},{"sample_times_s":[float("inf")]},{"sample_times_s":[True]},
        {"sample_times_s":[0.]*257},{"waypoints":[{"x":i,"z":0} for i in range(65)]},
        {"waypoints":[{"x":10**400,"z":0},{"x":1,"z":0}]},
        {"waypoints":tuple(base["waypoints"])},{"foot_corridor_m":None},
        {"route_settings":{"corridor_m":"0.1"}},{"route_settings":{"__proto__":{}}},
        {"waypoints":[{"x":0,"z":0,"constructor":0},{"x":0,"z":4}]},
    ):
        with pytest.raises(CivilWorldRouteError) as exc:plan_civil_world_route({**base,**patch})
        assert exc.value.code=="INVALID_INPUT"
    missing=dict(base);missing.pop("foot_corridor_m")
    with pytest.raises(CivilWorldRouteError):plan_civil_world_route(missing)


def test_detached_record_exact_direct_old_math():
    for c in fixtures()["cases"]:
        way,cfg,foot,lead,times,_=normalize(c["spec"])
        r=RouteTrajectory(way,cfg);p=WorldFootfallPlan(r,{"foot_corridor_m":foot,"lead_foot":lead,"mode":"walk"})
        x=plan_civil_world_route(c["spec"])
        assert p.record()==x["footfalls"]
        assert [{"route":r.at(t),"footfall":p.at(t)} for t in times]==x["samples"]
        original=deepcopy(x)
        x["footfalls"]["initial"]["left"]["position"]=(999.,0.,999.)
        x["samples"][0]["footfall"]["feet"]["left"]["anchor"]=None
        assert plan_civil_world_route(c["spec"])==original


def test_cli_bounded_json_parser():
    sys.path.insert(0,str(ROOT/"tools"))
    from plan_civil_world_route import parse_request,MAX_INPUT_BYTES
    base=fixtures()["cases"][0]["spec"]
    assert parse_request(json.dumps(base).encode())==base
    assert parse_request(json.dumps({"literal":"[{"*40+"}]"*40}).encode())["literal"].startswith("[{")
    for raw in (b'{"version":"v1","version":"v2"}',b'{"v": NaN}',b'{"v":Infinity}',b'{"v":1e999}',
                b'{'*(MAX_INPUT_BYTES+1),b'\xff',b'['*1500+b']'*1500):
        with pytest.raises(CivilWorldRouteError) as exc:parse_request(raw)
        assert exc.value.code=="INVALID_INPUT"


def test_independent_world_corridor_reach_and_velocity_bounds():
    def xz(a,b):return math.hypot(a[0]-b[0],a[2]-b[2])
    def corridor(point,way):
        best=math.inf
        for a,b in zip(way,way[1:]):
            dx=b["x"]-a["x"];dz=b["z"]-a["z"]
            u=max(0.,min(1.,((point[0]-a["x"])*dx+(point[2]-a["z"])*dz)/(dx*dx+dz*dz)))
            best=min(best,math.hypot(point[0]-a["x"]-u*dx,point[2]-a["z"]-u*dz))
        return best
    for c in fixtures()["cases"]:
        x=plan_civil_world_route(c["spec"])
        r=x["route"];rec=x["footfalls"];settings=x["footfall_settings"];route_cfg=r["settings"]
        way=r["waypoints"];T=r["duration_s"];allowed=settings["foot_corridor_m"]-settings["foot_margin_m"]
        live=dict(rec["initial"])
        for a in live.values():assert corridor(a["position"],way)<=allowed+1e-7
        for e in rec["events"]:
            a=e["previous"];b=e["target"];side=e["side"];other="right" if side=="left" else "left"
            assert corridor(b["position"],way)<=allowed+1e-7
            assert xz(a["position"],b["position"])<=settings["max_swing_reach_m"]+1e-7
            assert abs(a["yaw_rad"]-b["yaw_rad"])<=settings["max_foot_yaw_rad"]+1e-7
            assert xz(live[other]["position"],b["position"])<=settings["max_stance_span_m"]+1e-7
            # Independently sampled bounded *reference chord*, not actual moving foot.
            chord=max(corridor([a["position"][j]+(b["position"][j]-a["position"][j])*k/100 for j in range(3)],way)
                      for k in range(101))
            assert chord+xz(a["position"],b["position"])/200<=allowed+1e-7
            live[side]=b
        times=[T if i==100 else T*i/100 for i in range(101)]
        for interval in r["intervals"]:
            if interval["state"]=="turn":
                times.extend([interval["start_time_s"],interval["end_time_s"]])
        samples=plan_civil_world_route({**c["spec"],"sample_times_s":times})["samples"]
        for s in samples:
            rr=s["route"];f=s["footfall"]
            assert -route_cfg["decel_mps2"]-1e-7<=rr["acceleration_mps2"]<=route_cfg["accel_mps2"]+1e-7
            assert corridor(rr["position"],way)<=route_cfg["corridor_m"]+1e-7
            for q in f["feet"].values():
                if q["state"]=="stance":
                    assert xz(rr["position"],q["anchor"]["position"])<=settings["max_root_reach_m"]+1e-7
            if rr["state"]=="move":
                primitives=[p for p in r["centerline"] if p["start_station_m"]-1e-7<=rr["distance_m"]<=p["end_station_m"]+1e-7]
                assert primitives and rr["speed_mps"]<=max(p["speed_cap_mps"] for p in primitives)+1e-7
                arcs=[p for p in primitives if p["kind"]=="arc"]
                for a in arcs:
                    assert rr["speed_mps"]**2/a["radius_m"]<=route_cfg["lateral_accel_mps2"]+1e-7
                    assert rr["speed_mps"]/a["radius_m"]<=route_cfg["yaw_rate_rad_s"]+1e-7
        for interval in r["intervals"]:
            if interval["state"]=="turn":
                a,b=[samples[times.index(t)]["route"] for t in (interval["start_time_s"],interval["end_time_s"])]
                assert 1.5*abs(b["heading_rad"]-a["heading_rad"])/(b["time_s"]-a["time_s"])<=route_cfg["yaw_rate_rad_s"]+1e-7
