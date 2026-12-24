"""Dependency-free numeric controls; no source assets needed."""
from __future__ import annotations
import math
import sys
from pathlib import Path
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.constrained_retarget_prototype import (
    axis_rotation, hinge_reach_angles, align_vectors, rotation_distance,
    fit_leg_candidates, choose_continuous, smooth_nonnegative_envelope, fit_observed_pitch,
)
from lib.hold_constrained_retarget_diagnostic import update_vertical_goals, fixed_support_interval
from lib.retarget_math_prototype import RetargetError

def _rom(lo=-80,hi=80):
    return {s+"_"+j:{"flex":[0,150] if j=="knee" else [lo,hi],
                     "yaw":[lo,hi],"roll":[lo,hi]}
            for s in ("left","right") for j in ("leg","knee","foot")}

def test_closed_two_segment_reach_with_tilted_hinge():
    u=np.array([.02,-.39,.01]);v=np.array([-.01,-.4,.03]);n=np.array([.996,.045,.077]);n/=np.linalg.norm(n)
    theta=math.radians(63.)
    target=np.linalg.norm(u+axis_rotation(n,theta)@v)
    roots=hinge_reach_angles(u,v,n,target,(0,150))
    assert min(abs(r-theta) for r in roots)<1e-10
    for root in roots:
        assert 0<=root<=math.radians(150)
        assert abs(np.linalg.norm(u+axis_rotation(n,root)@v)-target)<1e-9

def test_unreachable_ankle_and_limited_hinge_reject():
    u=v=np.array([0.,-.4,0.]);n=np.array([1.,0.,0.])
    assert hinge_reach_angles(u,v,n,.81,(0,150))==()
    assert hinge_reach_angles(u,v,n,.5,(0,10))==()
    roots=hinge_reach_angles(u,v,n,.8,(0,150))
    assert len(roots)==1 and abs(roots[0])<1e-8

def test_anti_parallel_alignment_is_proper():
    a=np.array([0.,1.,0.]);r=align_vectors(a,-a)
    np.testing.assert_allclose(r@a,-a,atol=1e-12)
    np.testing.assert_allclose(r.T@r,np.eye(3),atol=1e-12)
    assert abs(np.linalg.det(r)-1.)<1e-12

def test_source_negative_knee_not_copied_or_silently_clamped():
    u=v=np.array([0.,-.4,0.]);n=np.array([1.,0.,0.]);I=np.eye(3)
    theta=math.radians(30.);K=axis_rotation(n,theta);ankle=u+K@v
    # Exact ankle constraints require +30°, not a zero-clamped -4°.
    candidates,roots=fit_leg_candidates("left",u,v,n,I,np.zeros(3),ankle,K,
                       (I,axis_rotation(n,math.radians(-4.)),I),_rom())
    assert roots==1 and candidates
    best=min(candidates,key=lambda c:sum(x*x for x in c.source_deviation_rad))
    assert abs(best.knee_flex_deg-30)<1e-8
    assert abs(math.degrees(best.source_deviation_rad[1])-34)<1e-8
    assert best.ankle_error_m<1e-10
    np.testing.assert_allclose(best.hip_rotation@best.knee_rotation@best.foot_rotation,K,atol=1e-10)

def test_no_feasible_ankle_orientation_with_fixed_zero_hip_foot():
    u=v=np.array([0.,-.4,0.]);n=np.array([1.,0.,0.]);I=np.eye(3)
    candidates,roots=fit_leg_candidates("left",u,v,n,I,np.zeros(3),u+v,
                   axis_rotation(n,math.pi/2),(I,I,I),_rom(0,0))
    assert roots==1 and candidates==[]

def test_sequence_requires_every_sample_and_is_repeatable():
    u=v=np.array([0.,-.4,0.]);n=np.array([1.,0.,0.]);I=np.eye(3);K=axis_rotation(n,.5)
    cs,_=fit_leg_candidates("left",u,v,n,I,np.zeros(3),u+K@v,K,(I,K,I),_rom())
    assert cs
    a=choose_continuous([cs,cs,cs],1/120)
    b=choose_continuous([cs,cs,cs],1/120)
    assert [x.twist_rad for x in a]==[x.twist_rad for x in b]
    assert len(set(x.twist_rad for x in a))==1
    with pytest.raises(RetargetError):
        choose_continuous([cs,[],cs],1/120)

def test_pre_fk_floor_updates_stance_and_nonnegative_swing():
    lifts={"left":np.array([0.,.001]),"right":np.array([.01,0.])}
    floors={"left":np.array([-.0001,.0001]),"right":np.array([.012,-.015])}
    out=update_vertical_goals(lifts,floors,"left")
    np.testing.assert_allclose(out["left"],[.0001,.0009])
    np.testing.assert_allclose(out["right"],[0.,.015])
    np.testing.assert_array_equal(lifts["right"],[.01,0.])

def test_smoothed_envelope_preserves_all_bounds_deterministically():
    lo=np.maximum(0.,np.linspace(.015,-.012,32));dt=.008333
    x=smooth_nonnegative_envelope(lo,dt)
    assert np.min(x-lo)>=-1e-9
    assert np.array_equal(x,smooth_nonnegative_envelope(lo,dt))
    assert np.max(np.abs(np.diff(x,n=3))) < np.max(np.abs(np.diff(lo,n=3)))
    a=.05/dt
    def objective(y):return np.sum(y*y)+a**4*np.sum(np.diff(y,n=2)**2)+a**6*np.sum(np.diff(y,n=3)**2)
    assert objective(x)<=objective(lo)+1e-10
    np.testing.assert_array_equal(smooth_nonnegative_envelope(np.zeros(8),dt),np.zeros(8))

def test_bad_envelope_inputs_reject():
    for x in ([0,0,-.01,0],[0,0,float("nan"),0],[0,0,0]):
        with pytest.raises(RetargetError):smooth_nonnegative_envelope(x,.008333)

def test_no_contact_schedule_invented_for_other_source_window():
    with pytest.raises(RetargetError):fixed_support_interval({})
    with pytest.raises(RetargetError):fixed_support_interval({"best_window_contact_candidates":{
        "candidate_same_side_repeat":{"side":"right","candidate_onsets":[2200,2294,2349]}}})

def test_bilateral_source_overlap_windows_are_prespecified():
    report={"best_window_contact_candidates":{
        "candidate_same_side_repeat":{"side":"left","candidate_onsets":[2859,2929,3003]},
        "contact_thresholds":[{},{"height_limit_L":.02,"speed_limit_L_s":.06,
            "sole_candidate_drift_L":{
                "LeftSoleHeel_Estimated":[{"frames":[2859,2893]},{"frames":[3003,3144]}],
                "LeftSoleToe_Estimated":[{"frames":[2862,2919]},{"frames":[3006,3157]}],
                "RightSoleHeel_Estimated":[{"frames":[2929,2971]}],
                "RightSoleToe_Estimated":[{"frames":[2799,2849]},{"frames":[2933,2991]}],
            }}]
    }}
    assert fixed_support_interval(report,"left")==("left",(2862,2893),(2859,2929,3003))
    assert fixed_support_interval(report,"right")==("right",(2933,2971),(2859,2929,3003))

def test_observed_pitch_fit_keeps_endpoint_range_and_reduces_jerk():
    t=np.linspace(0.,1.,39)
    y=.11+.08*t+.001*np.sin(18*np.pi*t)*np.sin(np.pi*t)
    x=fit_observed_pitch(y,.008333)
    assert np.array_equal(x[[0,-1]],y[[0,-1]])
    assert y.min()-1e-9<=x.min()<=x.max()<=y.max()+1e-9
    assert np.max(np.abs(np.diff(x,n=3)))<np.max(np.abs(np.diff(y,n=3)))
    assert np.array_equal(x,fit_observed_pitch(y,.008333))

def test_observed_pitch_linear_reference_preserved():
    y=np.linspace(.11,.19,39)
    np.testing.assert_allclose(fit_observed_pitch(y,.008333),y,atol=1e-10,rtol=0)
    for bad in ([.1,.2,float("inf"),.3],[.1,.2,.3]):
        with pytest.raises(RetargetError):fit_observed_pitch(bad,.008333)
