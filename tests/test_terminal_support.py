"""Data-free model-interpretation guards; no clinical acceptance test."""
import numpy as np
import pytest
from diagnose_terminal_support import direction_bounds,pendulum_proxy,G


def test_constant_center_velocity_and_ideal_proxy():
    dt=.01;time=np.arange(6)*dt
    p=np.column_stack((.2*time,.8+0.*time,-.1*time))
    x,u,v,a=pendulum_proxy(p,G,dt)
    assert np.allclose(v,[[.2,-.1]]*6)
    assert np.allclose(a,0.)
    assert np.allclose(x,p[:,[0,2]]+v)
    assert np.allclose(u,p[:,[0,2]])


def test_signed_directions_not_unsigned_hull_or_dynamic_stability():
    box=np.array([[0.,0.],[1.,0.],[1.,1.],[0.,1.]])
    assert np.allclose(direction_bounds(box,np.array([.5,2.])),[.5,-1.])
    assert np.allclose(direction_bounds(box,np.array([-2.,.5])),[-2.,.5])
    # Inside bbox need not lie inside actual triangular hull.
    assert np.all(direction_bounds(box[:3],np.array([.2,.8]))>0.)


def test_velocity_central_difference_static_stop():
    p=np.repeat([[.2,.8,.3]],6,axis=0)
    x,u,v,a=pendulum_proxy(p,.8,1./120.)
    assert np.allclose(v,0.) and np.allclose(a,0.)
    assert np.allclose(x,p[:,[0,2]]) and np.allclose(u,p[:,[0,2]])


def test_reject_bad_input():
    p=np.zeros((4,3))
    for l,dt in ((0.,1.),(1.,float("nan")),(-1.,1.)):
        with pytest.raises(ValueError):pendulum_proxy(p,l,dt)
    with pytest.raises(ValueError):direction_bounds(np.zeros((0,2)),[0.,0.])
