"""Data-free route-site and clearance checks for one independent authored step."""
import numpy as np
import pytest
from diagnose_world_material_anchor_step import calibrated_site,corridor_distance,xzdist,one_step_plan


def test_fixed_material_offsets_at_original_stations_not_current_root():
    route,plan,t=one_step_plan();r=plan.record();d=np.array([.18,0.,-.05])
    start=calibrated_site(route,r["initial"]["left"],d)
    end=calibrated_site(route,r["events"][0]["target"],d)
    np.testing.assert_allclose(start,d,atol=1e-14)
    np.testing.assert_allclose(end,d+[0.,0.,.25],atol=1e-14)
    assert xzdist(start,end)==pytest.approx(.25)


def test_old_authored_phase_clock_preserved_and_stance_anchors_repeat():
    route,plan,t=one_step_plan();d=np.array([-.18,0.,-.06])
    right=[calibrated_site(route,plan.at(float(x))["feet"]["right"]["anchor"],d) for x in t]
    assert all(np.array_equal(x,right[0]) for x in right)
    assert len(t)==241
    assert plan.events[0].lift_time_s==pytest.approx(.95)
    assert plan.events[0].land_time_s==pytest.approx(1.75)


def test_closed_line_corridor_includes_endpoint_offset():
    np.testing.assert_allclose(corridor_distance(np.array([[.12,0.,.1],
        [.12,1.,-.05],[-.05,0.,.37]])),[.12,.13,.13],atol=1e-14)


def test_invalid_material_reference_rejects_no_clamp_to_corridor():
    route,plan,_=one_step_plan();a=plan.record()["initial"]["left"]
    with pytest.raises(ValueError):calibrated_site(route,a,np.array([0.,.1,0.]))
    with pytest.raises(ValueError):calibrated_site(route,{**a,"station_m":1.},np.zeros(3))
    with pytest.raises(ValueError):calibrated_site(route,a,np.array([np.nan,0.,0.]))
