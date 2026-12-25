"""Data-free time/stance guards for separate closing-step research."""
import numpy as np
import pytest
from diagnose_closing_step import closing_sites,continuous_branch,LAND_TICK,SWING
from lib.authored_one_step_diagnostic import RATE,LIFT


def test_closing_has_one_station_change_and_241_exact_ticks():
    t=np.arange(241,dtype=float)/RATE;a=np.array([-.16,0.,-.09]);b=a+[0.,0.,.25]
    p,c=closing_sites(t,a,b)
    assert np.array_equal(p[0],a)
    assert np.array_equal(p[LAND_TICK:],np.repeat(b[None],241-LAND_TICK,axis=0))
    assert c[0]==0. and all(x is None for x in c[1:LAND_TICK])
    assert all(x==.25 for x in c[LAND_TICK:])
    assert p[LAND_TICK//2,1]==pytest.approx(LIFT)
    assert np.all(np.diff(p[:LAND_TICK+1,2])>=0.)


def test_no_swing_time_or_station_retuning():
    t=np.arange(241,dtype=float)/RATE;a=np.array([-.16,0.,-.09]);b=a+[0.,0.,.25]
    with pytest.raises(ValueError):closing_sites(t+.001,a,b)
    with pytest.raises(ValueError):closing_sites(t,a,b+[0.,0.,.001])
    with pytest.raises(ValueError):closing_sites(t,a,b+[.001,0.,0.])
    with pytest.raises(ValueError):closing_sites(t,a,b+[0.,.001,0.])


def test_swing_position_has_cubic_distance_from_each_zero_jet_knot():
    t=np.arange(241,dtype=float)/RATE;a=np.array([-.16,0.,-.09]);b=a+[0.,0.,.25]
    p,_=closing_sites(t,a,b)
    s=np.linalg.norm(p[1:3]-a,axis=1)
    e=np.linalg.norm(p[LAND_TICK-2:LAND_TICK]-b,axis=1)
    assert 7.5<s[1]/s[0]<8.
    assert 7.5<e[0]/e[1]<8.
    assert np.allclose(s,e[::-1],atol=1e-15)


def test_continuous_branch_rejects_nonmonotone_hinge_and_invalid_inputs():
    u=np.array([0.,-.4,0.]);v=np.array([0.,-.4,.01]);axis=np.array([1.,0.,0.])
    r=continuous_branch(u,v,axis,(0.,140.),0.,.05,.72,(.2,.8))
    assert not r["proved"]
    with pytest.raises(ValueError):continuous_branch(u,v,np.zeros(3),(0.,140.),0.,.05,.72,(.2,.8))
