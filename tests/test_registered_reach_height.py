"""Data-free guards for the held registered reach-height study."""
import math
from types import SimpleNamespace
import numpy as np
import pytest
from diagnose_registered_reach_height import continuous_height,finite_contact_geometry
from lib.authored_root_height import SOFTMIN_M,RESERVE_M
from lib.hold_constrained_retarget_diagnostic import FLOOR
from lib.retarget_math_prototype import RetargetError


def test_softmin_is_prespecified_and_symmetric():
    b=np.array([[[.30,.80],[.31,.81]],[[.28,.85],[.32,.85]],[[.30,.83],[.31,.82]]])
    y,c=continuous_height(b,.32,.80)
    yr,_=continuous_height(b[:,::-1],.32,.80)
    assert np.array_equal(y,yr)
    assert y[1]==pytest.approx(.85-RESERVE_M-SOFTMIN_M*math.log(2.))
    assert np.all(y>=b[:,:,0].max(1))
    assert np.all(y<=b[:,:,1].min(1)-RESERVE_M+1e-15)
    assert c["continuous_geometric_reach_certificate"]


def test_reject_unproven_or_invalid_continuous_interval():
    b=np.array([[[.3,.8],[.3,.8]]])
    for lo,hi in ((.2,.8),(.3,.9),(.8,.8)):
        with pytest.raises(RetargetError):continuous_height(b,lo,hi)
    for bad in (np.array([[[.3,np.nan],[.3,.8]]]),np.array([[[.9,.8],[.3,.8]]])):
        with pytest.raises(ValueError):continuous_height(bad,.3,.8)


def _geometry(foot):
    idx=np.array([[0,1,2]])
    def geometry(positions):
        t=positions[idx];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        return {"projected":.5*np.abs(n[:,1]),"down_now":n[:,1]<0,
                "y":np.sort(t[:,:,1],axis=1),"min_y":float(positions[:,1].min())}
    return SimpleNamespace(tri=idx,material_down=np.array([True]),region=np.array([0]),geometry=geometry)


def test_sloped_contact_band_not_finite_planar_support():
    p=np.array([[0.,FLOOR,0.],[1.,FLOOR+.01,0.],[0.,FLOOR+.01,1.]])
    q,c,m=finite_contact_geometry(_geometry(p),p,.001)
    assert q[0]==pytest.approx(.005)
    assert q[1:].sum()==0. and c==0. and m==0


def test_exact_coplanar_finite_area_distinguished():
    p=np.array([[0.,FLOOR,0.],[1.,FLOOR,0.],[0.,FLOOR,1.]])
    q,c,m=finite_contact_geometry(_geometry(p),p,.001)
    assert q[0]==pytest.approx(.5) and c==pytest.approx(.5) and m==1
