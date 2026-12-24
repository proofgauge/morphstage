"""Exact rational synthetic root and float32 representation controls."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native_root_rounding import (source_reference,dot,minus,fvec,nearest32,frac,bit_equal,witness)

import numpy as np
from fractions import Fraction as F

def test_exact_normalized_incidence_despite_nonunit_stored_weight_sum():
    tri=np.array([[0.,0.,1.],[1.,0.,1.],[0.,1.,1.]],np.float32)
    weights=np.array([.1,.2,.70000005],np.float32)
    V,w,W,N,raw,exact=source_reference(tri,weights)
    assert W!=1 and dot(minus(exact,V[0]),N)==0 and dot(minus(raw,V[0]),N)!=0
    direct=(weights[:,None]*tri).sum(0,dtype=np.float32)
    q=witness(tri,weights,direct,None,None,direct,direct,direct+np.array([0,0,.001],np.float32))
    assert q["math_exact_incidence"] and q["rigorous_decomposition_plane_bound_ok"]
    assert q["weight_sum_component_um"]!=0 and q["transfer_bit_exact"]

def test_exact_nearest_float32_halfway_uses_even_and_not_a_replacement():
    a=np.float32(1.);b=np.nextafter(a,np.float32(np.inf),dtype=np.float32)
    mid=(frac(a)+frac(b))/2
    value,tie,exact=nearest32(mid)
    assert tie and not exact and bit_equal(value,a)
    value,tie,exact=nearest32(frac(b))
    assert exact and not tie and bit_equal(value,b)

def test_actual_negative_source_side_decomposes_while_math_incidence_is_exact():
    # The source plane is tilted; the normalized mathematical point is
    # exactly incident, but independent componentwise float32 rounding is
    # not generally incidence-preserving. This fixed fixture uses the
    # real float32 weight values, not decimal rational idealizations.
    tri=np.array([[0.,0.,1.],[1.,0.,2.],[0.,1.,2.]],np.float32)
    w=np.array([.33333334,.33333334,.33333334],np.float32)
    V,weights,W,N,raw,exact=source_reference(tri,w)
    d=np.array([nearest32(x)[0] for x in raw],np.float32)
    q=np.array([nearest32(x)[0] for x in exact],np.float32)
    # Pick the actually distinct float representable point immediately inside
    # the shared tilted source plane (no experimental change to real data).
    q[2]=np.nextafter(q[2],np.float32(-np.inf),dtype=np.float32)
    n=q+np.array([0.,0.,.001],np.float32)
    obs=witness(tri,w,d,None,None,d,q,n)
    assert obs["math_exact_incidence"] and obs["exact_normal_source_side"]<0
    assert obs["source_crossing_inside_finite_face"] and obs["source_crossing_arc_um"]>0
    assert not obs["transfer_bit_exact"]  # synthetic transport difference cannot masquerade as unchanged data
    assert obs["rigorous_decomposition_plane_bound_ok"]

def test_divergent_subadd_bound_and_exact_root_bits():
    tri=np.array([[.01,.2,.1],[.011,.201,.102],[.012,.199,.104]],np.float32)
    weights=np.array([.2,.3,.5],np.float32)
    d=(weights[:,None]*tri).sum(0,dtype=np.float32)
    b=tri[1];off=d-b;p=b+off
    obs=witness(tri,weights,d,b,off,p,p,p+np.array([0,.001,0],np.float32))
    assert obs["transfer_bit_exact"] and obs["float32_direct_gamma5_bound_ok"] and obs["float32_divergence_subadd_bound_ok"]
    a=np.array([0.,-0.],np.float32);z=np.array([0.,0.],np.float32)
    assert np.array_equal(a,z) and not bit_equal(a,z)

def test_nearest_even_math_root_is_not_guaranteed_incident_after_float32_rounding():
    tri=np.array([[0.,0.,1.],[1.,0.,2.],[0.,1.,2.]],np.float32)
    V,w,W,N,raw,exact=source_reference(tri,np.array([.2,.3,.5],np.float32))
    assert dot(minus(exact,V[0]),N)==0
    nearest=np.array([nearest32(x)[0] for x in exact],np.float32)
    assert dot(minus(fvec(nearest),V[0]),N)<0
    assert all(not nearest32(x)[1] for x in exact)
