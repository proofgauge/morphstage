"""Synthetic complete-word-enumeration and conservative budget controls."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import native_root_rounding as rd
from native_root_ulp_incidence import (R,search,inside_both_anchors,inside_source_face,exact_span,from_ordered)
from itertools import product

import numpy as np
from fractions import Fraction as F

def fixture(flat=False):
    if flat:tri=np.array([[1.,1.,1.],[1.003317,1.,1.],[1.,1.004367,1.]],np.float32)
    else:tri=np.array([[1.,1.,1.],[1.003317,1.001113,1.002039],[1.00059,1.004367,1.001829]],np.float32)
    w=np.array([.2,.3,.5],np.float32)
    V,v,W,N,U,P=rd.source_reference(tri,w)
    native=np.array([rd.nearest32(x)[0] for x in P],np.float32)
    canonical=np.array([float(x) for x in U],np.float64)
    return tri,w,V,N,P,rd.fvec(canonical),native,canonical

def independent_brute(tri,w,V,N,P,C):
    vals=[]
    for k in range(3):
        a,b=exact_span(max(P[k]-R,C[k]-R),min(P[k]+R,C[k]+R))
        vals.append([rd.frac(from_ordered(i)) for i in range(a,b+1)])
    return len({q for q in product(*vals) if inside_both_anchors(q,P,C) and inside_source_face(q,V,N)})

def test_exact_plane_exhaustion_matches_bruteforce_exists_and_none():
    for flat in (True,False):
        tri,w,V,N,P,C,root,canonical=fixture(flat)
        result=search(tri,w,root,canonical)
        assert result["status"] in ("EXISTS","NONE_COMPLETE")
        brute=independent_brute(tri,w,V,N,P,C)
        assert result["exact_incident_distinct_points"]==brute
        if flat:assert brute>0
        else:assert brute==0

def test_ieee_word_bounds_include_both_zero_encodings_and_exact_edges():
    sub=rd.frac(np.nextafter(np.float32(0.),np.float32(np.inf),dtype=np.float32))
    a,b=exact_span(-2*sub,2*sub)
    assert b-a+1==6
    assert [rd.frac(from_ordered(i)) for i in range(a,b+1)]==[-2*sub,-sub,F(0),F(0),sub,2*sub]
    x=np.float32(1.5);a,b=exact_span(rd.frac(x),rd.frac(x));assert a==b and rd.bit_equal(from_ordered(a),x)

def test_pair_budget_unknown_is_not_mislabelled_no_incidence():
    tri=np.array([[-.001,-.001,1.],[.001,-.001,1.],[0.,.001,1.]],np.float32)
    w=np.array([.25,.25,.5],np.float32);p=np.array([0.,0.,1.],np.float32)
    result=search(tri,w,p,p.astype(float))
    assert result["status"]=="EXISTS_LIMITED_UNKNOWN_COUNT_HOLD"
    assert result["small_actual"]["exact_incident_points"]>0  # independent limited existence evidence
    assert result["pairs_checked"]==0
