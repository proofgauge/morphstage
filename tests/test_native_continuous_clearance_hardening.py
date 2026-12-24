"""Independent review regressions: explicit HOLD or invalid input rejection."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native_continuous_clearance import (ActualTriangles,feature_clearance,inspect_continuous,continuous_hold,EPS,NUMERIC_MARGIN_M)

import numpy as np
import pytest

T=np.array([[0.,0.,0.],[.001,0.,0.],[0.,.001,0.]],float)
root_face=np.array([0,1,2]);normal=np.array([0.,0.,1.])
def mesh(tri=T):
    return ActualTriangles(dict(masks=dict(head=np.ones(len(tri),bool),skin=np.ones(len(tri),bool)),indices=np.arange(len(tri))),tri)
class PlaneProjection:
    def gap(self,p):
        return normal.copy(),float(p[2]),float(abs(p[2]))

def measure(p,r=(25e-6,25e-6,20e-6),surface=None):
    return inspect_continuous(mesh() if surface is None else surface,PlaneProjection(),np.array(p,float),np.array(r,float),root_face,normal)

def test_quality_short_exact_coplanar_root_counterexample():
    q=measure([[1e-6,.0002,0.],[-4e-6,.0002,0.],[-4e-6,.0002,.00012]])
    assert q["radius_spans"][1:]==[0,0]  # independently exposed radii clear
    assert q["root_source_status"]=="source_tangent_inward_or_near_parallel"
    assert q["centerline_uncertain"]>0 and continuous_hold(q)

def test_source_root_storage_cross_is_hold_even_below_original_ray_offset():
    q=measure([[.0002,.0002,-.3e-6],[.0002,.0002,.00008],[.0002,.0002,.00012]])
    assert q["radius_spans"][1:]==[0,0]
    assert q["root_source_status"]=="source_inside_then_out"
    assert len(q["root_storage_crossings_um"])==1
    assert abs(q["root_storage_crossings_um"][0]-.3)<1.e-9
    assert continuous_hold(q)

def test_exact_source_attachment_outward_is_not_false_failure():
    q=measure([[.0002,.0002,0.],[.0002,.0002,5e-6],[.0002,.0002,.00012]])
    assert q["root_source_status"]=="outward" and not q["root_storage_crossings_um"]
    assert q["radius_spans"][1:]==[0,0] and not q["root_other_hits"]
    assert q["centerline_uncertain"]==0 and not continuous_hold(q)

def test_almost_coplanar_grazes_and_other_face_on_short_root_segment():
    q=measure([[.0002,.0002,0.],[.000205,.0002,1.e-13],[.000205,.0002,.00012]])
    assert q["root_source_status"]=="source_tangent_inward_or_near_parallel" and continuous_hold(q)
    extra=np.array([[0.,0.,2.e-6],[.001,0.,2.e-6],[0.,.001,2.e-6]])
    q=measure([[.0002,.0002,0.],[.0002,.0002,5e-6],[.0002,.0002,.00012]],surface=mesh(np.vstack((T,extra))))
    assert q["root_source_status"]=="outward"
    assert q["root_other_hits"] or q["centerline_uncertain"]>0
    assert continuous_hold(q)

def test_nan_and_infinity_never_become_empty_broadphase_safe():
    sm=mesh()
    for x in (np.nan,np.inf,-np.inf):
        with pytest.raises(ValueError):sm.span([x,0.,0.],[0.,0.,0.],0.,0.)
        with pytest.raises(ValueError):sm.span([0.,0.,0.],[0.,0.,0.],x,0.)
        with pytest.raises(ValueError):sm.root_hits([0.,0.,0.],[0.,x,0.])
        with pytest.raises(ValueError):mesh(np.where(np.arange(9).reshape(3,3)==0,x,T))
        with pytest.raises(ValueError):measure([[.0002,.0002,0.],[.0002,.0002,5e-6],[.0002,x,.00012]])
    with pytest.raises(ValueError):sm.span([0.,0.,0.],[0.,0.,0.],-1.e-6,0.)
    with pytest.raises(ValueError):feature_clearance(T[None,:],[0.,0.,np.nan],[0.,0.,0.],0.,0.)

def test_exact_eps_boundaries_are_uncertain_and_not_rounded_to_pass():
    sm=mesh()
    r=25e-6
    def probe(z):return sm.span([.0002,.0002,z],[.0003,.0002,z],r,r)[0]
    for delta in (-EPS,0.,EPS):
        assert probe(r+delta)=="uncertain"
    assert probe(r+EPS+NUMERIC_MARGIN_M*.25)=="uncertain"
    assert probe(r-EPS-NUMERIC_MARGIN_M*.25)=="uncertain"
    assert probe(r+EPS+4*NUMERIC_MARGIN_M)=="safe"
    assert probe(r-EPS-4*NUMERIC_MARGIN_M)=="collision"

def test_ill_conditioned_nearby_triangle_is_never_claimed_safe():
    # A very thin projection whose face computations would otherwise be fragile.
    t=np.array([[0.,0.,0.],[.001,0.,0.],[.0005,1.e-11,0.]])
    sm=mesh(t)
    v,tau,bad=feature_clearance(t[None,:],[.0005,-1.e-6,26e-6],[.0005,1.e-6,26e-6],25e-6,25e-6)
    assert bad[0]  # this shape cannot certify a face-distance pass
    assert sm.span([.0005,-1.e-6,25.05e-6],[.0005,1.e-6,25.05e-6],25e-6,25e-6)[0]=="uncertain"

def test_near_parallel_non_root_contact_stays_uncertain():
    sm=mesh()
    p=[.0002,.0002,-1.e-16];q=[.0003,.0002,1.e-16]
    assert sm.span(p,q,0.,0.)[0]=="uncertain"

def test_overflow_class_finite_input_cannot_certify_empty_box():
    sm=mesh()
    with pytest.raises(ValueError):sm.span([1.e308,0.,0.],[-1.e308,0.,0.],0.,0.)
    with pytest.raises(ValueError):sm.span([0.,0.,0.],[0.,0.,0.],0.,1.e308)

def test_exact_zero_root_contact_on_edge_with_second_face_is_not_ignored():
    # The extra triangle shares the origin edge and is coplanar with the source.
    extra=np.array([[0.,0.,0.],[-.001,0.,0.],[0.,.001,0.]])
    result=measure([[0.,.0002,0.],[0.,.0002,5e-6],[0.,.0002,.00012]],
                   surface=mesh(np.vstack((T,extra))))
    assert result["centerline_uncertain"]>0 or result["root_other_hits"]
    assert continuous_hold(result)
