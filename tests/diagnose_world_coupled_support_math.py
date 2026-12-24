"""Pure interval/height search math, no actual GNM needed."""
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from diagnose_world_coupled_support import merge_intervals,intersect_sets,_candidate_stations,_bounds,ANGLES,CENTER


def test_interval_set_gap_is_not_filled():
    a=merge_intervals([(0.,1.),(2.,3.),(.5,1.2)])
    assert a==[(0.,1.2),(2.,3.)]
    assert intersect_sets(a,[(1.3,1.9)])==[]
    assert intersect_sets(a,[(1.,2.1)])==[(1.,1.2),(2.,2.1)]
    points=_candidate_stations([(0.,.015),(.03,.04)],.009)
    assert min(points)==0. and max(points)==.04 and .009 in points
    assert not any(.015<x<.03 for x in points)
    assert ANGLES[CENTER]==0.


def test_actual_length_upper_and_lower_height_bounds():
    import numpy as np
    g={"lengths":(.4,.4)}
    h=np.array([0.,.8,0.]);off=np.array([0.,.05,0.]);root=np.zeros(3)
    assert _bounds(h,off,root,0.,1.,g,(-.02,.02)) is None
    allowed=_bounds(h,off,root,0.,0.,g,(-.02,.02))
    assert allowed==(-.02,.02)
    assert _bounds(h,off,root,0.,0.,g,(.1,.2)) is None
