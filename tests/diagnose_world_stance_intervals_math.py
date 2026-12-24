"""Independent elementary fixed-station interval cases, no human input."""
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from diagnose_world_stance_intervals import intersect_station,sample_times


def test_bounded_fixed_station_intersection_or_disjoint():
    out=intersect_station([(1.,.25),(1.5,.25)],4.)
    assert out["feasible"] and out["lo_m"]==1. and out["hi_m"]==1.5
    out=intersect_station([(1.,.25),(2.5,.25)],4.)
    assert not out["feasible"] and out["negative_radius_samples"]==0 and out["interval_gap_m"]==.5
    out=intersect_station([(1.,.25),(1.5,-.001)],4.)
    assert not out["feasible"] and out["negative_radius_samples"]==1
    out=intersect_station([(-.1,.04),(0.,.04)],4.)
    assert out["feasible"] and out["lo_m"]==0.


def test_stance_includes_touchdown_but_not_swing_instant():
    out=sample_times(.25,.75,False)
    assert out[0]==.25 and out[-1]<.75 and .75-out[-1]<1e-12
    assert sample_times(.25,.75,True)[-1]==.75
