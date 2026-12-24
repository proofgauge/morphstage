"""Synthetic second-link exposure geometry controls, not full physical/visual acceptance."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native_second_link_emergence import propose
import native_continuous_clearance as continuous

import numpy as np
import pytest

def fixture():
    lengths=np.r_[55e-6,70e-6,np.full(10,.0002),np.full(72,.001)]
    angles=np.radians(np.r_[23.,26.,np.full(10,26.),np.linspace(26.,-31.,72)])
    n=np.array([0.,0.,1.]);t=np.array([1.,0.,0.])
    directions=np.cos(angles)[:,None]*t+np.sin(angles)[:,None]*n
    root=np.array([.002,.002,0.],np.float32)
    v=(root+np.vstack((np.zeros(3),np.cumsum(lengths[:,None]*directions,axis=0)))).astype(np.float32)
    r=np.linspace(40e-6,13e-6,85,dtype=np.float32)
    tri=np.array([[0.,0.,0.],[.01,0.,0.],[0.,.01,0.]])
    return v,r,tri,n,root.astype(float)

def test_two_link_rigid_rotation_preserves_turn_and_original_arc_exposure():
    p,r,tri,n,root=fixture();q,detail=propose(p,r,p,tri,n,root)
    assert detail["status"]=="proposed",detail
    assert detail["first_link_m"]<detail["exposure_arc_m"]<detail["second_end_arc_m"]
    assert np.array_equal(q[::12],p[::12]) and np.array_equal(q[12:],p[12:]) and np.array_equal(q[0],p[0])
    assert detail["first_two_turn_delta_deg"]<.03
    assert detail["first_two_length_delta_m"]<1.e-8
    x,rad,j=continuous.at_arc(q.astype(float),r.astype(float),2*r[0])
    assert j==1 and x[2]-rad>1.e-7
    assert detail["new_curvature_min_m"]>=detail["curvature_floor_m"]

def test_outside_second_span_invalid_root_face_conditions_keep_hold():
    p,r,tri,n,root=fixture()
    radii=r*.3
    q,d=propose(p,radii,p,tri,n,root)
    assert d["status"]=="boundary_not_inside_second_span_HOLD" and np.array_equal(q,p)
    with pytest.raises(ValueError):propose(p,r,p,tri,n,root+np.array([.001,0.,0.]))
    bad=p.copy();bad[3,2]=np.nan
    with pytest.raises(ValueError):propose(bad,r,p,tri,n,root)
