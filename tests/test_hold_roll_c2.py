"""Data-free analytic rotation/bridge oracles, no human asset required."""
import numpy as np
import pytest
from diagnose_hold_roll_c2 import (axis_rotation, eval_jet, quintic_bridge,
    vector_jet, provisional_foot_vectors, _small_so3)


def test_rotations_analytic_derivatives_match_direct_weighted_vectors():
    p=np.array([[.1,.12,.08],[-.06,-.08,.2],[.05,.015,.18]])
    args=(p,np.array([0.,.45,1.]),np.array([0.,.04,0.]),np.array([0.,.01,.1]))
    L0=axis_rotation([1.,0.,0.],.04);L1=axis_rotation([1.,0.,0.],.18)
    R0=axis_rotation([0.,1.,0.],.2);R1=R0@axis_rotation([1.,.2,0.],.11)
    dt=.1; u=.37; h=1e-4
    def q(x):
        return provisional_foot_vectors(*args,_small_so3(L0,L1,x),_small_so3(R0,R1,x))
    q0,v,a=vector_jet(args,L0,L1,R0,R1,u,dt)
    np.testing.assert_allclose(q0,q(u),atol=1e-14,rtol=0)
    np.testing.assert_allclose(v,(q(u+h)-q(u-h))/(2*h*dt),rtol=0,atol=1e-9)
    np.testing.assert_allclose(a,(q(u+h)-2*q(u)+q(u-h))/(h*dt)**2,rtol=0,atol=3e-6)


def test_zero_rotation_rate_has_zero_derivatives():
    args=(np.array([[1.,2.,3.]]),np.array([.8]),np.zeros(3),np.zeros(3))
    q,v,a=vector_jet(args,*([np.eye(3)]*4),.3,.01)
    np.testing.assert_array_equal(q,args[0])
    np.testing.assert_array_equal(v,np.zeros_like(v))
    np.testing.assert_array_equal(a,np.zeros_like(a))


def test_unique_quintic_reproduces_predeclared_polynomial_and_end_jets():
    rng=np.random.default_rng(301)
    c=rng.normal(size=(6,3))
    dt=.2
    a,b=eval_jet(c,0.,dt)[:3],eval_jet(c,1.,dt)[:3]
    fit=quintic_bridge(a,b,dt)
    np.testing.assert_allclose(fit,c,atol=2e-13,rtol=0)
    for u,e in [(0.,a),(1.,b)]:
        np.testing.assert_allclose(eval_jet(fit,u,dt)[:3],e,atol=2e-12,rtol=0)


def test_third_difference_oracle_for_analytic_jerk():
    c=np.array([[.1,.2,.3],[.05,0.,-.1],[0.,.3,.8],[-.1,.2,.5],[.03,.06,.15],[-.05,.04,.02]])
    u=.42;dt=.2;h=1e-5
    exact=eval_jet(c,u,dt)[3]
    fd=(eval_jet(c,u+h,dt)[2]-eval_jet(c,u-h,dt)[2])/(2*h*dt)
    np.testing.assert_allclose(exact,fd,atol=1e-6,rtol=0)


def test_bad_endpoints_and_rotations_rejected():
    for a,b,dt in [(np.zeros((2,3)),np.zeros((3,3)),.1),
                   (np.zeros((3,3)),np.full((3,3),np.nan),.1),
                   (np.zeros((3,3)),np.zeros((3,3)),0.)]:
        with pytest.raises(ValueError):quintic_bridge(a,b,dt)
    args=(np.array([[1.,2.,3.]]),np.array([1.]),np.zeros(3),np.zeros(3))
    with pytest.raises(ValueError):
        vector_jet(args,np.eye(3),np.diag([-1.,1.,1.]),np.eye(3),np.eye(3),.5,.1)
