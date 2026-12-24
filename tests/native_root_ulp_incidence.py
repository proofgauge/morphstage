"""Exact finite float32 neighbourhood incidence search (diagnostic only).

Never writes, chooses, returns or proposes a root coordinate. Only counts
and exact existence/absence within unchanged mathematical and existing
coordinate spheres. Incomplete searches are UNKNOWN/HOLD.
"""
from itertools import product
from fractions import Fraction as F
import numpy as np
import native_root_rounding as rd

PAIR_BUDGET=250_000
R=rd.HALF_UM
INF=np.float32(np.inf)
NINF=np.float32(-np.inf)


def ordered(x):
    """Monotone IEEE float32 word order, including the two zeros."""
    b=int(rd.bits(x).ravel()[0])
    return (~b)&0xffffffff if b&0x80000000 else b^0x80000000


def from_ordered(k):
    if not 0<=k<=0xffffffff:raise ValueError("Invalid float32 ordered key")
    b=(~k)&0xffffffff if k<0x80000000 else k^0x80000000
    f=np.array([b],dtype=np.uint32).view(np.float32)[0]
    if not np.isfinite(f):raise ValueError("Non-finite float order endpoint")
    return f


def exact_span(lo,hi):
    """All finite float32 words whose exact values are in closed [lo,hi]."""
    if lo>hi:return None
    a=rd.nearest32(lo)[0];b=rd.nearest32(hi)[0]
    if rd.frac(a)<lo:a=np.nextafter(a,INF,dtype=np.float32)
    if rd.frac(b)>hi:b=np.nextafter(b,NINF,dtype=np.float32)
    # Include both encodings of zero, when zero is in the closed interval.
    # Candidate existence counts below deduplicate exact rational coordinates.
    if lo<=0<=hi:
        if a==0.:a=np.float32(-0.)
        if b==0.:b=np.float32(+0.)
    left,right=ordered(a),ordered(b)
    if left>right or rd.frac(a)<lo or rd.frac(b)>hi:return None
    # Endpoints and outward adjacent representable values must prove
    # completeness of the exact scalar interval, not just an approximation.
    prev=from_ordered(left-1);nxt=from_ordered(right+1)
    if rd.frac(prev)>=lo or rd.frac(nxt)<=hi:
        raise ValueError("Outward scalar bracket is not exact; UNKNOWN")
    return left,right


def inside_both_anchors(P,exact,canonical):
    return rd.sq(rd.minus(P,exact))<=R*R and rd.sq(rd.minus(P,canonical))<=R*R


def inside_source_face(P,V,N):
    if rd.dot(rd.minus(P,V[0]),N)!=0:return False
    bc=rd.triangle_barycentric(V,N,P)
    return sum(bc)==1 and all(x>=0 for x in bc)


def small_ulp_window(center,V,N,exact,canonical,radius=1):
    """Limited local diagnostic, not proof outside this word-radius box."""
    keys=[ordered(x) for x in center]
    encodings=0;points=set()
    for ks in product(*(range(k-radius,k+radius+1) for k in keys)):
        cand=tuple(rd.frac(from_ordered(k)) for k in ks)
        encodings+=1
        if inside_both_anchors(cand,exact,canonical) and inside_source_face(cand,V,N):
            points.add(cand)
    return dict(word_radius=radius,encodings_checked=encodings,exact_incident_points=len(points))


def search(tri,weights,native_root,canonical):
    V,w,W,N,raw,exact=rd.source_reference(tri,weights)
    C=rd.fvec(canonical);native=rd.fvec(native_root)
    # Existing actual root must itself meet both coordinate reference
    # bounds. Failure is a distinct original root problem, not a reason
    # to enlarge the search region.
    if not inside_both_anchors(native,exact,C):
        return dict(status="incoming_canonical_bound_HOLD")
    normalized_nearest=np.array([rd.nearest32(x)[0] for x in exact],np.float32)
    small_actual=small_ulp_window(native_root,V,N,exact,C)
    small_math=small_ulp_window(normalized_nearest,V,N,exact,C)
    spans=[]
    for j in range(3):
        lo=max(exact[j]-R,C[j]-R);hi=min(exact[j]+R,C[j]+R)
        span=exact_span(lo,hi)
        if span is None:
            return dict(status="NONE_COMPLETE",scalar_word_counts=[0],pairs_checked=0,small_actual=small_actual,small_math=small_math)
        spans.append(span)
    counts=[b-a+1 for a,b in spans]
    choices=[]
    # A complete finite proof: enumerate the two smaller feasible scalar
    # intervals, solve the remaining exact plane coordinate (nonzero N).
    for k in range(3):
        if N[k]==0:continue
        ij=[j for j in range(3) if j!=k]
        choices.append((counts[ij[0]]*counts[ij[1]],k,ij))
    if not choices:raise ValueError("Degenerate exact source normal")
    budget,k,(i,j)=min(choices)
    if budget>PAIR_BUDGET:
        return dict(status="EXISTS_LIMITED_UNKNOWN_COUNT_HOLD" if small_actual["exact_incident_points"] or small_math["exact_incident_points"] else "UNKNOWN_PAIR_BUDGET_HOLD",scalar_word_counts=counts,
            solved_axis=k,pair_count=budget,pairs_checked=0,small_actual=small_actual,small_math=small_math)
    # Keep exact rational words. ±0 duplicates are considered and
    # deduplicated by exact rational coordinates in the final point count.
    vals=[]
    for ax in (i,j):
        vals.append([rd.frac(from_ordered(t)) for t in range(spans[ax][0],spans[ax][1]+1)])
    C_plane=rd.dot(N,V[0]);lo_k=rd.frac(from_ordered(spans[k][0]));hi_k=rd.frac(from_ordered(spans[k][1]))
    exact_word_hits=0;within_both=0;inside_face=0;points=set()
    best_math=None;best_canonical=None
    for x in vals[0]:
        rhs=C_plane-N[i]*x
        for y in vals[1]:
            z=(rhs-N[j]*y)/N[k]
            if z<lo_k or z>hi_k:continue
            # An exactly representable float32 is also exactly representable
            # as float64; round-trip equality of the exact rational decides
            # membership, not approximate closeness.
            f=np.float32(float(z))
            if not np.isfinite(f) or rd.frac(f)!=z:continue
            exact_word_hits+=1
            a=[None]*3;a[i]=x;a[j]=y;a[k]=z;P=tuple(a)
            assert rd.dot(rd.minus(P,V[0]),N)==0
            if not inside_both_anchors(P,exact,C):continue
            within_both+=1
            if not inside_source_face(P,V,N):continue
            inside_face+=1;points.add(P)
            # Scalar distance evidence only; never emit candidate coordinates.
            dm=rd.sq(rd.minus(P,exact));dc=rd.sq(rd.minus(P,C))
            best_math=dm if best_math is None else min(best_math,dm)
            best_canonical=dc if best_canonical is None else min(best_canonical,dc)
    return dict(status="EXISTS" if points else "NONE_COMPLETE",
        scalar_word_counts=counts,solved_axis=k,pair_count=budget,pairs_checked=budget,
        plane_word_hits=exact_word_hits,within_both_anchor_spheres=within_both,
        within_source_face_encodings=inside_face,exact_incident_distinct_points=len(points),
        minimum_math_distance_um=None if best_math is None else float(best_math)**.5*1.e6,
        minimum_existing_canonical_distance_um=None if best_canonical is None else float(best_canonical)**.5*1.e6,
        small_actual=small_actual,small_math=small_math)
