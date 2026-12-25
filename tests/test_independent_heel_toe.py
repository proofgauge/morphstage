"""Deterministic roll-station geometry test, no source asset."""
import numpy as np
import pytest
from lib.constrained_retarget_prototype import axis_rotation
from lib.hold_support_transfer_diagnostic import provisional_foot_vectors
from lib.retarget_math_prototype import RetargetError
from diagnose_independent_heel_toe import continuous_roll

def fixture(extra=False):
    p=[[0.,-.01,-.2],[0.,-.01,.2]]
    if extra:p.append([0.,-.012,0.])
    p=np.array(p);ar=(p,np.zeros(len(p)),np.zeros(3),np.zeros(3))
    R=np.stack([axis_rotation([1.,0.,0.],x) for x in (-.1,-.02,.02,.1)])
    L=np.repeat(np.eye(3)[None],4,axis=0)
    vec=np.stack([provisional_foot_vectors(*ar,a,b) for a,b in zip(L,R,strict=True)])
    return vec,np.zeros((4,3)),ar,L,R,np.arange(10,14)

def test_fixed_material_world_station_and_common_minimum_transfer():
    v,src,ar,L,R,t=fixture()
    goal,mi,st,events,flags=continuous_roll(v,src,ar,L,R,t,1.e-5)
    assert not flags and len(st)==2 and len(events)==1
    assert np.array_equal(mi,[0,0,1,1])
    assert events[0]["scalar"]["fraction"]==pytest.approx(.5,abs=1e-12)
    assert events[0]["scalar"]["geometric_ankle_closure_m"]<1e-10
    for a,b,k,anchor in st:
        assert np.allclose(goal[a:b]+v[a:b,k],anchor[None],atol=1e-12)
    assert st[1][3][2]-st[0][3][2]==pytest.approx(.4)

def test_third_point_lower_between_ticks_refused_not_relabelled():
    v,src,ar,L,R,t=fixture(extra=True)
    goal,mi,st,events,flags=continuous_roll(v,src,ar,L,R,t,1.e-5)
    assert goal is None and flags

def test_invalid_geometry_rejected():
    v,src,ar,L,R,t=fixture();v[0,0,0]=np.nan
    with pytest.raises(RetargetError):continuous_roll(v,src,ar,L,R,t,1.e-5)
