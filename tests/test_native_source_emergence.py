"""Synthetic local source-elevation geometry, not physical/art approval."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native_source_emergence import propose
import native_continuous_clearance as continuous
import native_root_transition_math as root_shape

import numpy as np
import pytest

def fixture():
    n=np.array([0.,0.,1.]);t=np.array([1.,0.,0.])
    rad=np.linspace(40e-6,15e-6,85,dtype=np.float32)
    lengths=np.r_[np.full(12,.00020),np.full(72,.001)]
    angle=np.radians(np.r_[np.full(12,25.),np.linspace(25.,-30.,72)])
    dirs=np.cos(angle)[:,None]*t+np.sin(angle)[:,None]*n
    root=np.array([.002,.002,0.],np.float32)
    p=(root+np.vstack((np.zeros(3),np.cumsum(lengths[:,None]*dirs,axis=0)))).astype(np.float32)
    tri=np.array([[0.,0.,0.],[.01,0.,0.],[0.,.01,0.]])
    return p,rad,tri,n,root.astype(float)

def test_single_angle_transition_keeps_all_knots_and_first_link_length():
    p,r,tri,n,root=fixture()
    q,info=propose(p,r,p,tri,n,root)
    assert info["status"]=="proposed",info
    assert np.array_equal(q[::12],p[::12]) and np.array_equal(q[12:],p[12:])
    assert np.array_equal(q[0],p[0]) and np.max(np.abs(q-p))>1.e-6
    assert info["actual_deg"]>30. and abs(info["required_deg"]-info["actual_deg"])<.01
    assert info["root_link_length_delta_m"]<1.e-8
    assert info["curvature_new_m"]>=info["curvature_floor_m"]
    x,r0,_=continuous.at_arc(q.astype(float),r.astype(float),2*r[0])
    assert x[2]-r0>1.e-7
    assert root_shape.assess_shape(p.astype(float),q.astype(float),n,True)[0]

def test_source_edge_and_canonical_root_constraints_hold_without_movement():
    p,r,tri,n,root=fixture()
    shifted=p.copy()
    shifted[:,0]-=shifted[0,0];shifted[:,1]-=shifted[0,1]
    # Source edge requirement is deliberately not generalized to arbitrary
    # adjacent surface patches in this one local-plane candidate.
    q,info=propose(shifted,r,shifted,tri,n,shifted[0].astype(float))
    assert info["status"]=="source_boundary_projection_HOLD" and np.array_equal(q,shifted)
    bad=shifted.copy();bad[0,0]+=1.e-5
    with pytest.raises(ValueError):propose(bad,r,bad,tri,n,shifted[0].astype(float))
    with pytest.raises(ValueError):propose(p,r,p,tri,n*100,root)
    bad=p.copy();bad[2,0]=np.nan
    with pytest.raises(ValueError):propose(bad,r,p,tri,n,root)
