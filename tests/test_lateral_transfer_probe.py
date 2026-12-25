"""Data-free guards for one authored fixed-clock lateral transfer."""
import numpy as np
import pytest
from diagnose_lateral_transfer_probe import lateral_path,allowable_X_interval,blocks,AMP
from lib.authored_one_step_diagnostic import RATE
from lib.retarget_math_prototype import RetargetError


def test_exact_two_signed_shifts_and_no_motion_in_old_holds():
    t=np.arange(481,dtype=float)/RATE
    x=lateral_path(t)
    assert x[162]==pytest.approx(-AMP) and x[288]==pytest.approx(AMP)
    assert np.all(x[:31]==0.) and np.all(x[210:241]==0.) and np.all(x[336:]==0.)
    assert np.all(x[31:210]<0.) and np.all(x[241:336]>0.)
    assert x[114]<0.  # preposition before first swing
    assert x[240]==0. # deliberately no closing prep in prior hold


def test_clock_rejects_retime():
    t=np.arange(481,dtype=float)/RATE
    with pytest.raises(ValueError):lateral_path(t+.001)
    with pytest.raises(ValueError):lateral_path(t[:-1])


def test_analytic_lateral_interval_not_componentwise_clip():
    # Fixed vertical .8, max length 1.0, desired lateral center .2,
    # allowable X is .2 +/- .6.
    a=allowable_X_interval([.8,0.],[0.,0.,0.],[.2,0.,0.],(.3,1.))
    assert a==pytest.approx((-.4,.8))
    assert a[0]<=0.<=a[1] and .9>a[1]
    with pytest.raises(RetargetError):allowable_X_interval([.1,0.],[0.,0.,0.],[0.,0.,0.],(.3,1.))
    with pytest.raises(RetargetError):allowable_X_interval([1.1,0.],[0.,0.,0.],[0.,0.,0.],(.3,1.))


def test_invalid_gap_never_bridged():
    r=blocks([True,True,False,True,False,False,True,True])
    assert [x.tolist() for x in r]==[[0,1],[3],[6,7]]
    assert not blocks([False,False])
