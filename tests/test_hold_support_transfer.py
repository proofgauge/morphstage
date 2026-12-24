"""Invented contracts only; no authentic data or pose fixtures."""
from pathlib import Path
import sys
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hold_support_transfer_diagnostic import (
    smooth_transition, explicit_marker_states, provisional_foot_vectors, _runs)


def test_gap_blend_is_exact_independent_of_left_or_right_marker_labels():
    ticks=np.arange(0,11)
    w=smooth_transition(ticks,2,8)
    assert np.all(w[:3]==0) and np.all(w[8:]==1)
    assert w[5]==.5
    assert np.all(np.diff(w)>=0)
    assert np.max(np.abs(w+w[::-1]-1)) < 1e-12


def test_gap_blend_has_zero_boundary_velocity_and_acceleration():
    h=1.e-4
    w=smooth_transition(np.array([0.,h,2*h,1.-2*h,1.-h,1.]),0,1)
    assert abs((w[1]-w[0])/h) < 1e-6
    assert abs((w[2]-2*w[1]+w[0])/h**2) < .01
    assert abs((w[-1]-2*w[-2]+w[-3])/h**2)<.01


def test_marker_state_does_not_turn_unknown_into_flight_or_left_right_support():
    votes=np.array([[0,0,0,0],[0,1,0,0],[0,0,12,5],[0,0,6,10],[0,0,6,12]])
    info=explicit_marker_states(votes,0,4)
    assert info["no_marker_votes"]==[0]
    assert info["some_but_no_unanimous_marker"]==[1,3]
    assert info["all_12_by_marker"]["RightSoleHeel_Estimated"]==[2]
    assert info["all_12_by_marker"]["RightSoleToe_Estimated"]==[4]
    assert info["not_a_contact_or_flight_decoder"]


@pytest.mark.parametrize("bad",[-1.,13.,4.5,np.nan])
def test_invalid_votes_fail_closed(bad):
    with pytest.raises(ValueError):
        explicit_marker_states(np.full((2,4),bad),0,1)


def test_one_provisional_leaf_influence_not_an_upper_leg_skinning_claim():
    points=np.array([[0.,0.,-1.],[0.,0.,1.],[0.,0.,2.]])
    weight=np.array([0.,1.,.5])
    R=np.array([[1.,0.,0.],[0.,0.,-1.],[0.,1.,0.]])
    result=provisional_foot_vectors(points,weight,np.zeros(3),np.zeros(3),R,np.eye(3))
    np.testing.assert_allclose(result,[[0,0,-1],[0,-1,0],[0,-1,1]],atol=1e-12)


def test_blocks_never_join_missing_tick():
    assert _runs(np.array([True,True,False,True,False,True]),100)==[(100,101),(103,103),(105,105)]
