"""Data-free exact direction/circle/ROM oracles; no human capture needed."""
import math
import numpy as np
import pytest
from diagnose_shank_phase_cause import (
    circle_plane_twists,unconstrained_circle,exact_source_sagittal_candidates,
    axis_rotation,shank_angle)


def test_two_analytic_roots_and_tangency_without_lattice():
    U=np.array([1.,0.,0.]);V=np.array([0.,1.,0.]);n=U
    C=np.array([-.5,0.,1.]);roots=circle_plane_twists(C,U,V,n)
    assert len(roots)==2
    np.testing.assert_allclose(sorted(roots),[-math.pi/3,math.pi/3],atol=1e-12)
    assert len(circle_plane_twists(-U,U,V,n))==1


def test_circle_plane_miss_and_infinite_solutions_fail_closed():
    U=np.array([1.,0.,0.]);V=np.array([0.,1.,0.]);n=U
    assert circle_plane_twists(2*U,U,V,n)==()
    with pytest.raises(ValueError):
        circle_plane_twists(np.zeros(3),U,V,np.array([0.,0.,1.]))
    with pytest.raises(ValueError):
        circle_plane_twists(np.zeros(3),U,V,np.zeros(3))


def test_unconstrained_circle_angle_possible_versus_full_length_incompatible():
    h=np.array([0.,.7,0.]);a=np.zeros(3);heading=np.array([0.,0.,1.])
    q=unconstrained_circle(h,a,.4,.4,heading,0.)
    assert q["sagittal_plane_intersection_possible"]
    assert q["free_shank_forward_component_range_m"][0]<0<q["free_shank_forward_component_range_m"][1]
    assert not unconstrained_circle(h,a,.4,.4,heading,math.pi/2)["sagittal_plane_intersection_possible"]
    assert not unconstrained_circle(np.array([0.,.82,0.]),a,.4,.4,heading,0.)["reachable"]


def test_exact_phase_roots_reproduce_known_ankle_and_shank_without_grid():
    u=np.array([0.,-.4,0.]);v=np.array([.0,-.4,0.]);axis=np.array([1.,0.,0.]);I=np.eye(3)
    H=np.zeros(3);heading=np.array([0.,0.,1.]);r=axis_rotation([0.,0.,1.],.17)@axis_rotation(axis,-.21)
    knee=axis_rotation(axis,.57);foot=axis_rotation(axis,-.12)
    A=r@(u+knee@v);W=r@knee@foot;ang=shank_angle(r@u-A,heading)
    rom={f"right_{j}":{"flex":[0,150] if j=="knee" else [-80,80],"yaw":[-80,80],"roll":[-80,80]}
         for j in ("leg","knee","foot")}
    sols,rows,n=exact_source_sagittal_candidates("right",u,v,axis,I,H,A,W,[r,knee,foot],rom,heading,ang)
    assert n==1 and len(rows)==2 and sols
    for c in sols:
        C=c.hip_rotation@u
        np.testing.assert_allclose(c.hip_rotation@(u+c.knee_rotation@v),A,atol=1e-9)
        assert shank_angle(C-A,heading)==pytest.approx(ang,abs=1e-8)
    assert any(np.max(np.abs(c.hip_rotation-r))<1e-8 for c in sols)
    # ROM narrower than all exact-phase solutions can fail without moving
    # the ankle or silently clamping the angle.
    rom["right_foot"]={"flex":[0,0],"yaw":[0,0],"roll":[0,0]}
    sols2,rows2,_=exact_source_sagittal_candidates("right",u,v,axis,I,H,A,W,[r,knee,foot],rom,heading,ang)
    assert not sols2 and all(row["rated_ROM_failures"] for row in rows2)
