"""Invented source-selection tests, no private capture fixture."""
from pathlib import Path
import sys
import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hold_cross_source_support import eligible_complete_run


def window(a,b,c,f=.95):
    return {"frames":[a,b],"chord_arc_ratio":c,"forward_median":f,"heading_span_degrees":12.}


def test_rank_by_existing_geometry_not_longest_or_first_available_solver_run():
    v=np.zeros((60,4),dtype=np.uint8)
    v[5:20,1]=12;v[35:45,3]=12
    chosen,report=eligible_complete_run([window(0,25,.98),window(30,50,.99)],v,.01)
    assert chosen[1]==(3,35,44)
    assert report["complete_eligible"]==2


def test_partial_marker_run_not_truncated_to_create_selected_window():
    v=np.zeros((40,4),dtype=np.uint8);v[3:28,1]=12
    chosen,report=eligible_complete_run([window(10,30,.99)],v,.01)
    assert chosen is None and report["complete_eligible"]==0
    assert report["partially_eligible"]==1


def test_no_unanimous_evidence_returns_hold_not_flight_or_fallback():
    v=np.full((40,4),10,dtype=np.uint8)
    chosen,report=eligible_complete_run([window(0,39,.99)],v,.01)
    assert chosen is None and report["complete_eligible"]==0


def test_complete_runs_tie_break_longest_then_earliest():
    v=np.zeros((40,4),dtype=np.uint8);v[3:13,1]=12;v[20:30,3]=12
    chosen,_=eligible_complete_run([window(0,39,.99)],v,.01)
    assert chosen[1]==(1,3,12)


def test_invalid_vote_or_window_rejected():
    with pytest.raises(ValueError):eligible_complete_run([window(0,39,.99)],np.full((40,4),13),.01)
    with pytest.raises(ValueError):eligible_complete_run([window(0,40,.99)],np.zeros((40,4)),.01)
