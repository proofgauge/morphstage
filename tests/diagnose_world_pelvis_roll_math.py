"""Synthetic numeric support-clock/pelvis rotation tests, no GNM data."""
from pathlib import Path
import sys

import numpy as np
import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib.route_trajectory_prototype import RouteTrajectory
from lib.world_footfalls_prototype import WorldFootfallPlan
from lib.world_pelvis_roll_preview import support_roll_deg,rolled_attachment,MAX_ROLL_DEG


def test_roll_is_continuous_bounded_and_deterministic():
    route=RouteTrajectory([{"x":0,"z":0,"speed_mps":1.2},{"x":0,"z":4}])
    plan=WorldFootfallPlan(route,{"foot_corridor_m":.4})
    assert support_roll_deg(plan,0)==0 and support_roll_deg(plan,route.duration_s)==0
    for i,event in enumerate(plan.events):
        for t in (event.lift_time_s,event.land_time_s):
            a,b,c=(support_roll_deg(plan,x) for x in (np.nextafter(t,0.),t,np.nextafter(t,np.inf)))
            assert max(abs(a-b),abs(b-c))<1e-8
        mid=(event.lift_time_s+event.land_time_s)/2
        roll=support_roll_deg(plan,mid)
        assert (roll>0)==(event.side=="left")
        assert 0<abs(roll)<=MAX_ROLL_DEG
        if i<len(plan.events)-1:assert abs(roll)==MAX_ROLL_DEG
    times=np.linspace(0,route.duration_s,101)
    first=[support_roll_deg(plan,t) for t in times]
    assert all(abs(x)<=MAX_ROLL_DEG+1e-9 for x in first)
    assert first==list(reversed([support_roll_deg(plan,t) for t in times[::-1]]))


def test_pelvis_center_fixed_and_attachment_distance_preserved():
    h=np.array([0.,.9,0.]);left=np.array([.1,.85,0.]);right=np.array([-.1,.85,0.])
    np.testing.assert_array_equal(rolled_attachment(h,h,-4.2),h)
    l,r=rolled_attachment(h,left,-4.2),rolled_attachment(h,right,-4.2)
    assert l[1]<left[1] and r[1]>right[1]
    np.testing.assert_allclose(np.linalg.norm(l-h),np.linalg.norm(left-h),atol=1e-12)
    np.testing.assert_allclose(np.linalg.norm(r-h),np.linalg.norm(right-h),atol=1e-12)
    with pytest.raises(ValueError,match="amplitude"):
        rolled_attachment(h,left,5.)
