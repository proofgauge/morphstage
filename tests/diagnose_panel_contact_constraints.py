"""Explicit numeric contract for proposed edge/clearance rows; no GNM substitute."""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
import pytest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"blender"))
from lib import collide  # noqa: E402
from lib.panel_contact_experiment import ContactRow,_project_rows  # noqa: E402
from lib.panel_contact_constraints import edge_constraint_rows,body_gap_target,layer_signed_target  # noqa: E402


def _edge(length,movable):
    points=np.array([[0.,0.,0.],[length,0.,0.]])
    return points,edge_constraint_rows(points,[[0,1]],[.1],movable)


@pytest.mark.parametrize("length,expected",[(.112,-.004),(.090,.002)])
def test_one_locked_endpoint_corrects_exact_analytic_length(length,expected):
    points,rows=_edge(length,[False,True])
    delta,residual=_project_rows(rows,len(points),passes=8,trust=.008)
    np.testing.assert_allclose(delta[0],0,atol=1e-12)
    np.testing.assert_allclose(delta[1],[expected,0,0],atol=1e-12)
    assert residual<1e-12
    assert .092-1e-12<=np.linalg.norm((points+delta)[1]-(points+delta)[0])<=.108+1e-12


def test_both_endpoints_share_length_correction_and_incompatible_contact():
    points,rows=_edge(.112,[True,True])
    d,res=_project_rows(rows,2,passes=8,trust=.008)
    np.testing.assert_allclose(d,[[.002,0,0],[-.002,0,0]],atol=1e-12)
    assert res<1e-12
    points,rows=_edge(.100,[False,True])
    # Extending 6 mm is feasible; extending 12 mm cannot obey the 8% edge
    # limit. The trust region here is widened only to isolate incompatibility
    # of these analytic half-spaces, not in the actual experimental solver.
    for required,feasible in ((.006,True),(.012,False)):
        contact=ContactRow(np.array([1]),np.array([1.]),np.array([1.,0,0]),required)
        d,res=_project_rows(rows+[contact],2,passes=32,trust=.020)
        if feasible:
            assert res<1e-12
            np.testing.assert_allclose(d[1],[.006,0,0],atol=1e-12)
        else:
            assert res>=.0039, "Incompatible edge/contact rows must not be accepted"
    with pytest.raises(ValueError,match="Degenerate"):
        edge_constraint_rows(np.zeros((2,3)),[[0,1]],[.1],[True,False])


def test_signed_contact_targets_preserve_preexisting_valid_gaps():
    # Body signed gaps increase with improved separation; valid baseline
    # remains the target even if subsequent trial has smaller (still legal) gap.
    assert body_gap_target(.010,.005,.001)==.010
    assert body_gap_target(.003,.006,.001)==.003
    assert body_gap_target(-.0004,.001,.001)==0.
    assert body_gap_target(.002,-.005,.001)==collide.BODY_CLEARANCE
    assert body_gap_target(float("inf"),.004,.001)==.004
    assert body_gap_target(.004,float("inf"),.001) is None
    # Layer signed values decrease with improved separation. An old valid
    # negative gap is not relaxed just to make the candidate easier to solve.
    assert layer_signed_target(-.011,-.002)==-.011
    assert layer_signed_target(-.002,-.007)==-.002
    assert layer_signed_target(.0004,-.001)==0.
    assert layer_signed_target(-.003,.001)==-collide.LAYER_CLEARANCE
    assert layer_signed_target(-.010,.001)==-.010
    assert layer_signed_target(0.,-.004,False)==-.004
