"""Synthetic bounded middle span geometry only, not actual skin or visual approval."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native_midshaft_witness import propose
import native_continuous_clearance as continuous

import numpy as np
import pytest
normal=np.array([0.,0.,1.])
class Plane:
    def gap(self,p):return normal.copy(),float(p[2]),float(abs(p[2]))

def fixture(second=False):
    x=np.linspace(.001,.0682,85);p=np.stack((x,np.zeros(85),np.full(85,.0002)),axis=1)
    p[0,2]=0.
    for k in ([48,60] if second else [48]):
        u=np.linspace(0.,1.,13);p[k:k+13,2]-=.0004*16.*u*u*(1-u)**2
    p=p.astype(np.float32);r=np.full(85,30e-6,np.float32)
    T=np.array([[-.1,-.1,0.],[.2,-.1,0.],[-.1,.2,0.]])
    surface=continuous.ActualTriangles(dict(masks=dict(head=np.ones(3,bool),skin=np.ones(3,bool)),indices=np.arange(3)),T)
    return surface,p,r,p[0].astype(float)

def test_clamped_actual_plane_middle_witness_one_candidate():
    surf,p,r,root=fixture()
    result,detail=propose(surf,Plane(),p,r,p,normal,root)
    assert detail["status"]=="proposed",detail
    assert detail["span"]==4 and detail["min_direction_dot"]>.999
    assert np.array_equal(result[::12],p[::12]) and np.array_equal(result[:49],p[:49]) and np.array_equal(result[60:],p[60:])
    for k in range(48,60):
        assert surf.span(result[k].astype(float),result[k+1].astype(float),r[k],r[k+1])[0]=="safe"
    assert detail["curvature_new_m"]>=detail["curvature_floor_m"]

def test_multiple_span_or_invalid_root_cannot_move_geometry():
    surf,p,r,root=fixture(True)
    q,d=propose(surf,Plane(),p,r,p,normal,root)
    assert d["status"]=="multiple_or_endpoint_spans_HOLD" and np.array_equal(p,q)
    with pytest.raises(ValueError):propose(surf,Plane(),p,r,p,normal,root+np.array([0.,0.,1e-5]))
    bad=r.copy();bad[22]=np.nan
    with pytest.raises(ValueError):propose(surf,Plane(),p,bad,p,normal,root)
