"""Independent numeric cross-section geometry oracles; no GNM model."""
from pathlib import Path
import math
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from diagnose_chiton_pose_envelope import (  # noqa: E402
    array_description, convex_hull, exact, perimeter, row_diagnostic, section_edges,
    BODY_CLEARANCE,
)


def test_square_triangle_sections_and_source_edges():
    # Simple synthetic cube, not an asset or substitute human body.
    vertices = np.array([[-1,0,-1], [1,0,-1], [1,0,1], [-1,0,1],
                         [-1,1,-1], [1,1,-1], [1,1,1], [-1,1,1]], dtype=np.float64)
    triangles = []
    for j in range(4):
        k = (j + 1) % 4
        triangles.extend([[j,k,j+4], [k,k+4,j+4]])
    triangles = np.asarray(triangles, dtype=np.int32)
    for y in (.0,.5,1.):
        xz, edges = section_edges(vertices, triangles, y)
        hull = convex_hull(xz)
        assert len(hull) == 4
        assert perimeter(hull) == pytest.approx(8., abs=1e-12)
        assert len(edges) == len(xz)
        assert edges.min() >= 0 and edges.max() < len(vertices)
        for (a,b), p in zip(edges, xz, strict=True):
            p0, p1 = vertices[[a,b]][:, [0,2]]
            assert np.all(p >= np.minimum(p0,p1) - 1e-12)
            assert np.all(p <= np.maximum(p0,p1) + 1e-12)
    points, ids = section_edges(vertices, triangles, 2.)
    assert points.shape == ids.shape == (0,2)


def test_conditional_length_bound_and_directional_deficit_are_distinct():
    # One square material ring, three independent planar body section
    # geometries: inner, shifted with identical circumference, and larger.
    square = np.array([[-1.,-1.],[1.,-1.],[1.,1.],[-1.,1.]])
    rest = np.column_stack((square[:,0],np.zeros(4),square[:,1]))
    directions = np.array([[1.,0.],[0.,1.],[-1.,0.],[0.,-1.]])
    small = row_diagnostic(rest, rest, .8*square, directions)
    assert small["status"] == "conditional_length_bound_satisfied"
    assert small["cleared_hull_perimeter_m"] == pytest.approx(6.4 + 2*math.pi*BODY_CLEARANCE)
    assert small["max_directional_deficit_m"] < 0
    shifted = row_diagnostic(rest, rest, .8*square + [0.35,0], directions)
    assert shifted["status"] == "conditional_length_bound_satisfied"
    assert shifted["cleared_hull_perimeter_m"] == pytest.approx(small["cleared_hull_perimeter_m"])
    assert shifted["max_directional_deficit_m"] > 0
    larger = row_diagnostic(rest, rest, 1.2*square, directions)
    assert larger["status"] == "conditional_plane_deficit"
    assert larger["remaining_allowance_m"] < 0
    empty = row_diagnostic(rest, rest, np.zeros((0,2)), directions)
    assert empty["status"] == "insufficient_section" and empty["required_over_material"] is None


def test_cache_exact_and_no_object_arrays():
    x = np.array([[1., 2.]], dtype=np.float32)
    assert exact(x,x.copy(),"numeric example") == array_description(x)
    with pytest.raises(RuntimeError, match="mismatch"):
        exact(x,x.astype(np.float64),"numeric example dtype")
    with pytest.raises(ValueError, match="Object"):
        array_description(np.array([object()], dtype=object))
