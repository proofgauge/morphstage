"""Data-free tests of a one-parameter paired pelvis reference registration."""
import numpy as np
import pytest
from diagnose_pelvis_reference_fit import fit_pair_coefficient, register_reference, hinge_distance_bounds
from lib.constrained_retarget_prototype import axis_rotation


def test_pair_shape_fits_separation_without_using_origin():
    t=np.array([[.1,-.03,.01],[-.1,-.03,.01]])
    d=np.array([[.1,-.03,.01],[-.1,-.03,.01]])
    s=.98*t+np.array([.5,.2,-14.])
    c=fit_pair_coefficient(s,t,d)
    assert c==pytest.approx(-.02,abs=1e-12)
    assert fit_pair_coefficient(s+np.array([100.,-20.,7.]),t,d)==pytest.approx(c,abs=1e-12)


def test_fixed_registration_preserves_world_midpoint_under_rotating_pelvis():
    s=np.array([[.09,0,0],[-.09,0,0]])
    t=np.array([[.091,-.025,.01],[-.091,-.025,.01]])
    R=np.stack([axis_rotation([1.,2.,3.],k) for k in (-.2,-.1,.1,.3)])
    src_root=np.array([[0.,1.,0.],[.1,1.03,.3],[.2,.98,.5],[.3,1.,.9]])
    root,o=register_reference(src_root,R,s,t)
    np.testing.assert_allclose(o,[0.,.025,-.01],atol=1e-14)
    np.testing.assert_allclose(root+R@t.mean(axis=0),src_root+R@s.mean(axis=0),atol=1e-14)
    np.testing.assert_allclose(np.linalg.norm(root-src_root,axis=1),np.linalg.norm(o),atol=1e-14)


def test_identity_response_zero_and_large_coefficient_rejected():
    s=np.array([[.09,0,0],[-.09,0,0]])
    t=np.array([[.1,0,0],[-.1,0,0]])
    with pytest.raises(ValueError):fit_pair_coefficient(s,t,np.zeros_like(t))
    with pytest.raises(ValueError):fit_pair_coefficient(s,t,t) # -10% outside narrow 5% study
    with pytest.raises(ValueError):fit_pair_coefficient(s,np.full((2,3),np.nan),t)


def test_bad_registration_rejected_no_framewise_correction():
    s=np.array([[.09,0,0],[-.09,0,0]]);r=np.zeros((2,3))
    with pytest.raises(ValueError):register_reference(r,np.tile(np.diag([-1.,1.,1.]),(2,1,1)),s,s)
    with pytest.raises(ValueError):register_reference(r,np.tile(np.eye(3),(2,1,1)),np.zeros((2,2,3)),s)

def test_hinge_bounds_are_exact_and_do_not_extend_rated_rom():
    u=v=np.array([0.,-.4,0.]);n=np.array([1.,0.,0.])
    lo,hi=hinge_distance_bounds(u,v,n,(0.,150.))
    assert hi==pytest.approx(.8,abs=1e-12)
    assert lo==pytest.approx(.8*np.cos(np.deg2rad(75.)),abs=1e-12)
    lo,hi=hinge_distance_bounds(u,v,n,(30.,60.))
    assert hi==pytest.approx(.8*np.cos(np.deg2rad(15.)),abs=1e-12)
    assert lo==pytest.approx(.8*np.cos(np.deg2rad(30.)),abs=1e-12)
