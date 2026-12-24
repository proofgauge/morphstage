"""Pure no-slip rolling controls; no actual asset required."""
from __future__ import annotations
import math
import sys
from pathlib import Path
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.rigid_sagittal_roll_prototype import rigid_sagittal_roll, initial_pivot, sagittal_hull
from lib.retarget_math_prototype import RetargetError

Q=np.array([[0.,-.08,-.1],[0.,-.09,0.],[0.,-.08,.1],
            [.02,.05,.08],[-.02,.05,-.08],[.01,-.06,0.]])
ANCHOR=np.array([.21,.012,.4])

def test_exact_support_switches_plane_and_no_slip():
    a=np.array([-.4,-.05,.05,.4])
    r=rigid_sagittal_roll(Q,a,np.eye(3),ANCHOR,.012)
    assert r.pivot_switches==2
    assert list(r.pivot)==[0,1,1,2]
    assert r.floor_error_max_m<1e-12 and r.segment_anchor_error_max_m<1e-12
    assert np.linalg.norm(r.ankle[0]+r.rotation[0]@Q[r.pivot[0]]-ANCHOR)<1e-12

def test_same_continuous_roll_subdivision_and_reverse():
    a=rigid_sagittal_roll(Q,[-.4,.4],np.eye(3),ANCHOR,.012)
    b=rigid_sagittal_roll(Q,np.linspace(-.4,.4,41),np.eye(3),ANCHOR,.012)
    np.testing.assert_allclose(a.ankle[-1],b.ankle[-1],atol=1e-12,rtol=0)
    end=a.ankle[-1]+a.rotation[-1]@Q[a.pivot[-1]]
    c=rigid_sagittal_roll(Q,[.4,-.4],np.eye(3),end,.012)
    np.testing.assert_allclose(c.ankle[-1],a.ankle[0],atol=1e-12,rtol=0)

def test_constant_pitch_does_not_move_anchor():
    a=rigid_sagittal_roll(Q,[.2,.2,.2],np.eye(3),ANCHOR,.012)
    np.testing.assert_array_equal(a.ankle,np.repeat(a.ankle[:1],3,axis=0))
    assert a.pivot_switches==0

def test_invalid_support_geometry_rejects():
    with pytest.raises(RetargetError):sagittal_hull(np.array([[0,0,0],[0,0,1],[0,0,2]]))
    with pytest.raises(RetargetError):rigid_sagittal_roll(Q,[-2.,.1],np.eye(3),ANCHOR,.012)
    with pytest.raises(RetargetError):rigid_sagittal_roll(Q,[-.2,.1],np.eye(3),ANCHOR,.0)

def test_duplicate_projection_stable_contact():
    q=np.vstack((Q,Q[0]+[.02,0.,0.]))
    assert initial_pivot(q,-.4)==0
    assert 0 in sagittal_hull(q) and len(q)-1 not in sagittal_hull(q)

from lib.continuous_twist_rom_diagnostic import trig_feasible_intervals, continuous_twist_diagnostic
from lib.constrained_retarget_prototype import axis_rotation

def test_exact_trig_positive_quadrant_and_inconsistent_ranges():
    # sin(t)>=0 and cos(t)>=0.
    intervals=trig_feasible_intervals([[0.,0.,1.],[0.,1.,0.]])
    assert len(intervals)==1
    np.testing.assert_allclose(intervals[0],[0.,math.pi/2],atol=1e-12)
    assert trig_feasible_intervals([[-.8,1.,0.],[.4,-1.,0.]])==()

def test_narrow_feasible_arc_not_missed_between_lattice_angles():
    lo,hi=np.deg2rad([.2,.4])
    rows=[[0.,-math.sin(lo),math.cos(lo)],[0.,math.sin(hi),-math.cos(hi)]]
    intervals=trig_feasible_intervals(rows)
    # Differs from original 1° lattice: two analytic boundaries exist.
    assert len(intervals)==1
    np.testing.assert_allclose(intervals[0],[lo,hi],atol=1e-12)

def test_continuous_leg_ROM_has_exact_decodable_candidates():
    I=np.eye(3);u=v=np.array([0.,-.4,0.]);axis=np.array([1.,0.,0.])
    K=axis_rotation(axis,.5)
    rom={"left_leg":{"flex":[-80,80],"yaw":[-40,40],"roll":[-40,40]},
         "left_foot":{"flex":[-40,30],"yaw":[-20,20],"roll":[-15,15]},
         "left_knee":{"flex":[0,150],"yaw":[-5,5],"roll":[-8,8]}}
    rows=continuous_twist_diagnostic("left",u,v,axis,I,np.zeros(3),u+K@v,K,(I,K,I),rom)
    assert len(rows)==1 and rows[0]["continuous_trig_interval_count"]>0
    assert rows[0]["exact_decoder_checked_candidate_count"]>0
