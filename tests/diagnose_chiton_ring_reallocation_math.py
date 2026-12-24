"""Numeric conditional ring geometry and adjacent-material graph oracles."""
from pathlib import Path
import math
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from diagnose_chiton_ring_reallocation import (  # noqa: E402
    blend_support, support_polygon, resample_polygon, directed_clearance,
    ring_ratios, select_path,
)


def test_support_blend_preserves_required_planes_and_perimeter_budget():
    angle = np.arange(72) * 2 * math.pi / 72
    normals = np.stack((np.cos(angle), np.sin(angle)), axis=1)
    body = np.array([[-.4,-.3],[.4,-.3],[.4,.3],[-.4,.3]])
    old = body + [.2,.1]
    required = (body @ normals.T).max(axis=0) + .008
    previous = (old @ normals.T).max(axis=0)
    f = 2 * math.tan(math.pi/len(normals))
    minimum, maximum = f*required.sum(), f*np.maximum(required,previous).sum()
    assert blend_support(required,previous,minimum-.01,f) is None
    budget = (minimum+maximum)/2
    h = blend_support(required,previous,budget,f)
    assert np.all(h>=required-1e-12)
    assert f*h.sum() == pytest.approx(budget, abs=1e-12)
    polygon = support_polygon(normals,h)
    assert directed_clearance(polygon,body) >= .008-1e-9
    assert np.all(polygon@normals.T<=h[None,:]+1e-8)


def test_arc_fraction_keeps_order_and_exact_square_edges():
    square = np.array([[-1.,-1.],[1.,-1.],[1.,1.],[-1.,1.]])
    pts = resample_polygon(square,np.arange(4)/4,0)
    np.testing.assert_allclose(pts,square,atol=1e-12)
    ring = np.column_stack((pts[:,0],np.zeros(4),pts[:,1]))
    np.testing.assert_allclose(ring_ratios(ring,np.full(4,2.)),1.)
    assert directed_clearance(pts,.5*square)==pytest.approx(.5)


def test_cross_row_path_reports_impossible_transition_without_relaxing():
    square = np.array([[-1.,-1.],[1.,-1.],[1.,1.],[-1.,1.]])
    a = np.column_stack((square[:,0],np.ones(4),square[:,1]))
    b = np.column_stack((square[:,0],np.zeros(4),square[:,1]))
    points = np.concatenate((a,b))
    links=np.array([(i,i+4) for i in range(4)]+[(i,(i+1)%4+4) for i in range(4)]
                   + [(i,(i+1)%4) for i in range(4)]+[(i+4,(i+1)%4+4) for i in range(4)])
    lengths=np.linalg.norm(points[links[:,0]]-points[links[:,1]],axis=1)
    def option(q):
        return {"points":q,"cost":0.,"label":"numeric","clearance_m":.01}
    solved,result=select_path([[option(a)],[option(b)]],links,lengths,4)
    np.testing.assert_array_equal(solved,points)
    assert result["max_all_ratio"]==pytest.approx(1.)
    failed,result=select_path([[option(a)],[option(b+[3,0,0])]],links,lengths,4)
    assert failed is None and result["first_unreachable_row"]==1
    assert result["nearest_transition"]["violation"]>0
