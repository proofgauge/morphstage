"""Synthetic witnessed residual tests; not human geometry approval."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import native_midshaft_witness as middle
import native_continuous_clearance as continuous
from native_midshaft_refinement import propose

import numpy as np
import pytest
normal=np.array([0.,0.,1.])
class Plane:
    def gap(self,p):return normal.copy(),float(p[2]),float(abs(p[2]))

def fixture():
    x=np.linspace(.001,.0682,85);p=np.stack((x,np.zeros(85),np.full(85,.0002)),axis=1)
    p[0,2]=0.;u=np.linspace(0.,1.,13);p[48:61,2]-=.0004*16.*u*u*(1-u)**2
    p=p.astype(np.float32);r=np.full(85,30e-6,np.float32)
    T=np.array([[-.1,-.1,0.],[.2,-.1,0.],[-.1,.2,0.]])
    surface=continuous.ActualTriangles(dict(masks=dict(head=np.ones(3,bool),skin=np.ones(3,bool)),indices=np.arange(3)),T)
    return surface,p,r,p[0].astype(float)

def test_clear_first_stage_not_tuned():
    S,p,r,root=fixture()
    first,info=middle.propose(S,Plane(),p,r,p,normal,root)
    q,d=propose(S,Plane(),p,r,p,normal,root)
    assert info["status"]=="proposed" and d["status"]=="first_stage_no_residual"
    np.testing.assert_array_equal(q,first)

def test_deliberate_known_residual_gets_one_measured_increment():
    S,p,r,root=fixture()
    # Exercise the one increment using a deliberately under-corrected prior
    # candidate, not retuning actual groom rows. Actual finite triangle
    # witnesses remain real, including the remaining collision on the plane.
    arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p.astype(float),axis=0),axis=1))]
    u=np.clip((arc-arc[48])/(arc[60]-arc[48]),0.,1.);basis=16.*u*u*(1.-u)**2
    first_amp=.00021
    first=(p.astype(float)+basis[:,None]*first_amp*normal).astype(np.float32)
    info=dict(status="proposed",span=4,amplitude_m=first_amp,curvature_floor_m=.001)
    assert any(w["kind"]=="continuous_collision" for w in middle.witnesses(S,Plane(),first,r))
    prev=middle.propose
    try:
        middle.propose=lambda *a,**kw:(first.copy(),dict(info))
        q,d=propose(S,Plane(),p,r,p,normal,root)
    finally:
        middle.propose=prev
    assert d["status"]=="second_measured_proposed",d
    assert d["additional_amplitude_m"]>0. and d["residual_before_clearance_m"]<0.
    assert np.array_equal(q[::12],p[::12]) and np.array_equal(q[:49],p[:49]) and np.array_equal(q[60:],p[60:])
    for k in range(48,60):
        assert S.span(q[k].astype(float),q[k+1].astype(float),r[k],r[k+1])[0]=="safe"
