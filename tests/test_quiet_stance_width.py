"""Data-free checks for the single quiet width definition."""
import numpy as np
import pytest
from diagnose_quiet_stance_width import shift_quiet_pair,QUIET_POSTERIOR_PROXY_M

def fixture():
    geom={"original_width_m":{"posterior_heel_proxy":.34,"mid_envelope":.37}}
    goals={"left":np.array([[.17,.2,.3]]),"right":np.array([[-.17,.21,.4]])}
    sites={"left":np.array([[.16,0.,.2]]),"right":np.array([[-.18,0.,.2]])}
    return geom,goals,sites

def test_reference_definition_and_pair_translation_only():
    geom,goals,sites=fixture()
    g,p,d,w=shift_quiet_pair(geom,goals,sites)
    assert QUIET_POSTERIOR_PROXY_M==.17
    assert d==pytest.approx(-.085)
    assert w==pytest.approx(.20)
    assert geom["original_width_m"]["posterior_heel_proxy"]==.34
    for s,sgn in (("left",1),("right",-1)):
        assert np.array_equal(g[s][:,1:],goals[s][:,1:])
        assert np.array_equal(p[s][:,1:],sites[s][:,1:])
        assert g[s][0,0]-goals[s][0,0]==pytest.approx(d*sgn)
        assert p[s][0,0]-sites[s][0,0]==pytest.approx(d*sgn)
        assert np.array_equal(goals[s][0,1:], (.2,.3) if s=="left" else (.21,.4))

def test_immutable_pair_midpoint_preserved():
    geom,goals,sites=fixture()
    g,p,d,w=shift_quiet_pair(geom,goals,sites)
    assert np.allclose(g["left"]+g["right"],goals["left"]+goals["right"],atol=1e-16,rtol=0.)
    assert np.allclose(p["left"]+p["right"],sites["left"]+sites["right"],atol=1e-16,rtol=0.)
    assert np.allclose(g["left"]-p["left"],goals["left"]-sites["left"],atol=1e-16,rtol=0.)

def test_reject_nonstatic_or_nonfinite_coordinates():
    geom,goals,sites=fixture()
    goals["left"]=np.repeat(goals["left"],2,axis=0)
    with pytest.raises(ValueError):shift_quiet_pair(geom,goals,sites)
    geom,goals,sites=fixture()
    goals["left"][0,1]=np.nan
    with pytest.raises(ValueError):shift_quiet_pair(geom,goals,sites)
    geom,goals,sites=fixture()
    sites["right"][0,0]=1e309
    with pytest.raises(ValueError):shift_quiet_pair(geom,goals,sites)

def test_reject_invalid_width():
    geom,goals,sites=fixture()
    for w in (0.,-1.,np.nan,np.inf):
        geom["original_width_m"]["posterior_heel_proxy"]=w
        with pytest.raises(ValueError):shift_quiet_pair(geom,goals,sites)
