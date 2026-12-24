"""Data-free validation of one explicit C2 authored transfer."""
from pathlib import Path
import sys
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.authored_one_step_diagnostic import one_step_plan,diagnose_authored_one_step
from lib.authored_lateral_transfer import lateral_offset


def test_lateral_offset_preserves_declared_station_and_clock():
    r,p,t=one_step_plan()
    before=p.record()
    d=lateral_offset(r,p,t)
    np.testing.assert_array_equal(d[:31],np.zeros(31))
    np.testing.assert_array_equal(d[114:],np.full(127,-.1))
    assert d[72]==pytest.approx(-.05)  # .6s, exactly midpoint
    assert np.max(np.diff(d))<=1e-15
    assert before==p.record()
    speed=np.max(np.abs(np.diff(d)))*120.
    assert speed<=.1*1.875/.7+1e-12
    # The quintic has first/second derivative zero at u=0 and 1.
    e=1./120.
    assert abs(d[31])<=.1*10.*(e/.7)**3
    assert abs(d[113]+.1)<=.1*10.*(e/.7)**3


def test_lateral_offset_rejects_altered_clock_not_fit():
    r,p,t=one_step_plan()
    for x in (t[:-1], t+1./120., np.r_[np.nan,t[1:]]):
        with pytest.raises(ValueError):lateral_offset(r,p,x)


def test_research_flag_cannot_silently_enable_unvalidated_solver():
    for kwargs in (dict(lateral_transfer=True),
                   dict(reachable_height=True,lateral_transfer=True),
                   dict(lateral_transfer=1)):
        with pytest.raises(ValueError):diagnose_authored_one_step({},**kwargs)
