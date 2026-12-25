"""Exact Boolean corridor witness comparisons against the original full distance."""
from __future__ import annotations

import json
import math
from pathlib import Path
import random
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.route_trajectory_prototype import RouteTrajectory
from lib.world_footfalls_prototype import (_PolylineCorridor, _distance_to_polyline,
    _swing_corridor, _xz_distance, EPS)

FIXTURE=json.loads((ROOT/"tests/fixtures/world_footfalls_v1.json").read_text())

def routes():
    for c in FIXTURE["cases"]:
        yield RouteTrajectory(c["waypoints"],{**FIXTURE["route_settings"],**c.get("route_settings",{})})

def near(value):
    return (math.nextafter(value,-math.inf),value,math.nextafter(value,math.inf))

def test_witness_matches_exact_minimum_at_float_boundaries():
    rng=random.Random(0x5eed)
    for route in routes():
        index=_PolylineCorridor(route)
        assert index.safe
        for _ in range(500):
            point=(rng.uniform(-5,5),0.,rng.uniform(-5,5))
            margin=rng.uniform(0,.2)
            val=_distance_to_polyline(point,route)+margin
            for limit in (*near(val),rng.uniform(0,8)):
                expected=val<=limit
                assert index.within(point,margin,limit)==expected
                assert index.within(point,margin,limit,landing=True)==expected

def test_swing_bound_matches_full_minimax_including_rounding():
    rng=random.Random(0xc011)
    for route in routes():
        index=_PolylineCorridor(route)
        for _ in range(150):
            old=(rng.uniform(-2,4),0.,rng.uniform(-2,4))
            new=(old[0]+rng.uniform(-1.5,1.5),0.,old[2]+rng.uniform(-1.5,1.5))
            length=_xz_distance(old,new);count=max(1,math.ceil(length/.02))
            bound=max(_distance_to_polyline(tuple(a+(b-a)*(i/count) for a,b in zip(old,new)),route)
                      for i in range(count+1))
            allowed=bound+length/(2*count)-EPS
            for limit in (*near(allowed),rng.uniform(.01,1)):
                assert _swing_corridor(route,old,new,limit,index)==_swing_corridor(route,old,new,limit)
        assert not _swing_corridor(route,(0.,0.,0.),(20.,0.,0.),1.,index)

def test_old_fallback_for_extended_domain_and_subclass():
    route=next(routes());index=_PolylineCorridor(route)
    point=(1e101,0.,-1e101)
    assert not index.eligible(point)
    for limit in near(_distance_to_polyline(point,route)):
        assert index.within(point,0.,limit)==(_distance_to_polyline(point,route)<=limit)
        assert index.within(point,0.,limit,landing=True)==not_greater(_distance_to_polyline(point,route),limit)
        assert _swing_corridor(route,point,point,limit,index)==_swing_corridor(route,point,point,limit)
    class Subclass(RouteTrajectory): pass
    sub=Subclass(FIXTURE["cases"][0]["waypoints"],FIXTURE["route_settings"])
    obj=_PolylineCorridor(sub);assert not obj.eligible((0.,0.,0.))
    assert obj.within((0.,0.,0.),.05,.1)

def not_greater(a,b):
    return not (a>b)
