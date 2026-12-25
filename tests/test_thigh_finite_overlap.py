"""Data-free finite section integration and refusal checks."""
import math
import numpy as np
import pytest
from diagnose_thigh_finite_overlap import (SectionError,section_loops,one_loop,overlap_section,area,
    point_inside,closest_triangle_distance,fixed_section_summary,boundary_free_prefix,disjoint_witness_balls)

def rect(x0,x1,z0,z1):
    return np.array([[x0,z0],[x1,z0],[x1,z1],[x0,z1]],float)

def test_exact_overlap_area_projection_and_width_for_rectangles():
    a=rect(.0,2,0,2);b=rect(-1.,.5,1,3);q=overlap_section(a,b)
    assert q["area_m2"]==pytest.approx(.5)
    assert q["overlap_Z_span_measure_m"]==pytest.approx(1.)
    assert q["max_overlap_X_width_m"]==pytest.approx(.5)
    assert q["ordered_X_separation_required_m"]==pytest.approx(.5)
    assert overlap_section(rect(.7,2,0,2),b)["area_m2"]==0.

def test_rotated_diamond_intersection_exact():
    a=rect(-.5,.5,-.5,.5)
    b=np.array([[0.,.75],[.75,0.],[0.,-.75],[-.75,0.]])
    q=overlap_section(a,b)
    assert q["area_m2"]==pytest.approx(.875)
    assert q["overlap_Z_span_measure_m"]==pytest.approx(1.)

def cube(x0,x1):
    v=np.array([[x0,0,0],[x1,0,0],[x1,0,1],[x0,0,1],
                [x0,1,0],[x1,1,0],[x1,1,1],[x0,1,1]],float)
    f=np.array([[0,1,2],[0,2,3],[4,6,5],[4,7,6],[0,4,5],[0,5,1],
                [1,5,6],[1,6,2],[2,6,7],[2,7,3],[3,7,4],[3,4,0]])
    return v,f

def test_exact_closed_mesh_section_and_volume_integration():
    a,ta=cube(0,1);b,tb=cube(-.5,.25);m=np.concatenate((a,b));t={"left":ta,"right":tb+8}
    p=one_loop(m,ta,.37)
    assert area(p)==pytest.approx(1.)
    assert point_inside([.5,.5],p) is True
    assert point_inside([1.5,.5],p) is False
    q,best=fixed_section_summary(m,t,0.,1.,32)
    assert q["valid"]==32 and q["midpoint_numerical_volume_intersection_m3"]==pytest.approx(.25)
    assert q["midpoint_numerical_overlap_YZ_projection_m2"]==pytest.approx(1.)

def test_incomplete_topology_refused_instead_of_welding():
    a,t=cube(0,1)
    with pytest.raises(SectionError):one_loop(a,t[:-1],.4)
    with pytest.raises(SectionError):one_loop(a,t,0.)

def test_finite_triangle_closest_distance_inside_edge_vertex():
    tri=np.array([[[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]]])
    assert closest_triangle_distance([.2,.3,.7],tri)==pytest.approx(.7)
    assert closest_triangle_distance([.5,-.5,0.],tri)==pytest.approx(.5)
    assert closest_triangle_distance([2.,-.5,0.],tri)==pytest.approx(math.sqrt(1.25))

def test_boundary_prefix_never_fabricates_missing_lid():
    a,ta=cube(0,1);b,tb=cube(-.5,.25);m=np.concatenate((a,b))
    end,_=boundary_free_prefix(m,{"left":ta,"right":tb+8},0.,1.)
    assert end==1.
    end,_=boundary_free_prefix(m,{"left":ta[:-1],"right":tb+8},0.,1.)
    assert end==0.

def test_disjoint_balls_lower_bound_against_known_box_intersection():
    a,ta=cube(0,1);b,tb=cube(-.5,.25);m=np.concatenate((a,b));t={"left":ta,"right":tb+8}
    w=[];row,_=fixed_section_summary(m,t,0.,1.,32,w)
    q=disjoint_witness_balls(m,t,0.,1.,w)
    assert 0.<q["sum_disjoint_inscribed_volume_m3"]<row["midpoint_numerical_volume_intersection_m3"]
    assert 0<q["pairwise_disjoint_balls"]<=q["candidate_inside_balls"]
