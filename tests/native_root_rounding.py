"""Exact rational source-root representation audit, no coordinate edits.

The immutable source face vertices and weights are actual stored float32
values. Normalize proportional barycentrics ONLY in the reference
calculation; native roots, binding weights and production geometry remain
unchanged. Signed source-plane arithmetic is exact on stored binary values.
"""
from fractions import Fraction as F
import math
import numpy as np

U=F(1,2**24)
GAMMA5=5*U/(1-5*U)
F32_TINY=F(float(np.finfo(np.float32).tiny))
HALF_UM=F(1,2_000_000)

def frac(x):return F(float(x))
def fvec(x):return tuple(frac(a) for a in x)
def minus(a,b):return tuple(x-y for x,y in zip(a,b))
def plus(a,b):return tuple(x+y for x,y in zip(a,b))
def mul(a,b):return tuple(x*b for x in a)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def sq(a):return dot(a,a)
def sign(x):return int(x>0)-int(x<0)
def bits(x):return np.ascontiguousarray(x,dtype=np.float32).view(np.uint32)
def bit_equal(a,b):return bool(np.array_equal(bits(a),bits(b)))

def nearest32(q):
    """Exact nearest float32 among the bracketing representable numbers.

    float64 is used only to locate the bracket, then exact rational
    distances decide round-to-nearest/ties-to-even. Never writes geometry.
    """
    guess=np.float32(float(q));g=frac(guess)
    if not np.isfinite(guess):raise ValueError("Non-finite exact rounding bracket")
    if g==q:return guess,False,True
    if g<q:
        lo=guess;hi=np.nextafter(guess,np.float32(np.inf),dtype=np.float32)
    else:
        hi=guess;lo=np.nextafter(guess,np.float32(-np.inf),dtype=np.float32)
    a,b=frac(lo),frac(hi)
    if not a<=q<=b:raise ValueError("Unable to prove nearest-float bracket")
    ea,eb=q-a,b-q
    tie=ea==eb
    if tie:
        v=lo if (int(bits(lo).ravel()[0])&1)==0 else hi
    else:v=lo if ea<eb else hi
    return v,tie,False

def source_reference(tri,weights):
    V=tuple(fvec(v) for v in tri);w=fvec(weights);W=sum(w)
    if W<=0 or any(x<0 for x in w):raise ValueError("Invalid source barycentric proportions")
    N=cross(minus(V[1],V[0]),minus(V[2],V[0]))
    if sq(N)==0:raise ValueError("Degenerate exact source triangle")
    raw=tuple(sum(w[i]*V[i][k] for i in range(3)) for k in range(3))
    exact=tuple(x/W for x in raw)
    assert dot(minus(exact,V[0]),N)==0
    return V,w,W,N,raw,exact

def triangle_barycentric(V,N,Q):
    ab=minus(V[1],V[0]);ac=minus(V[2],V[0]);z=minus(Q,V[0]);den=sq(N)
    u=dot(cross(z,ac),N)/den;v=dot(cross(ab,z),N)/den
    return (1-u-v,u,v)

def witness(tri,weights,direct,divergent_base,divergent_offset,comb_root,native_root,next_native):
    """Exact decomposition and checked IEEE-bound on one original follicle.

    Direct float32 replay is required outside this helper. Gamma(5) covers
    three rounded products and two rounded summations (or fewer FMA
    operations). Normal-range preconditions and the actual observed
    error bound are checked. Sub/add fallback has two separate bounds.
    """
    tri=np.asarray(tri,np.float32);weights=np.asarray(weights,np.float32)
    vectors=[np.asarray(x,np.float32) for x in (direct,comb_root,native_root,next_native)]
    if tri.shape!=(3,3) or weights.shape!=(3,) or not all(x.shape==(3,) for x in vectors) or not all(np.isfinite(x).all() for x in (tri,weights,*vectors)):
        raise ValueError("Invalid finite actual root evidence")
    V,w,W,N,raw,exact=source_reference(tri,weights)
    direct_f,comb_f,native_f,next_f=map(fvec,vectors)
    weight_delta=minus(raw,exact)
    dot_delta=minus(direct_f,raw)
    fallback_delta=minus(comb_f,direct_f)
    transport_delta=minus(native_f,comb_f)
    actual_delta=minus(native_f,exact)
    assert plus(plus(weight_delta,dot_delta),plus(fallback_delta,transport_delta))==actual_delta
    D_weight=dot(weight_delta,N);D_dot=dot(dot_delta,N)
    D_fallback=dot(fallback_delta,N);D_native_transfer=dot(transport_delta,N)
    D=dot(minus(native_f,V[0]),N)
    assert D==D_weight+D_dot+D_fallback+D_native_transfer
    denom=sq(N);normal_len=math.sqrt(float(denom))
    if not math.isfinite(normal_len) or normal_len<=0.:raise ValueError("Invalid exact normal display scale")
    amp_bound=[];normal_range=True;dot_bound_ok=True;fallback_bound_ok=True
    for k in range(3):
        products=tuple(w[j]*V[j][k] for j in range(3))
        direct_bound=GAMMA5*sum(abs(x) for x in products)
        # Check all products and all possible nonzero partial sums;
        # under/overflow is independently out of scope for relative bound.
        partial=list(products)+[products[i]+products[j] for i,j in ((0,1),(1,2),(0,2))]+[sum(products),direct_f[k]]
        normal_range &= all(x==0 or F32_TINY*2<=abs(x)<F(2**120) for x in partial)
        dot_bound_ok &= abs(dot_delta[k])<=direct_bound
        fb=F(0)
        if divergent_base is not None:
            a=frac(divergent_base[k]);offset=frac(divergent_offset[k])
            exact_sub=direct_f[k]-a;exact_add=a+offset
            normal_range &= all(x==0 or F32_TINY*2<=abs(x)<F(2**120) for x in (exact_sub,exact_add,offset))
            fb=U*(abs(exact_sub)+abs(exact_add))
            fallback_bound_ok &= abs(offset-exact_sub)<=U*abs(exact_sub)
            fallback_bound_ok &= abs(comb_f[k]-exact_add)<=U*abs(exact_add)
        fallback_bound_ok &= abs(fallback_delta[k])<=fb
        amp_bound.append(abs(weight_delta[k])+direct_bound+fb+abs(transport_delta[k]))
    error2=sq(actual_delta);proved_within_root_coordinate=error2<=HALF_UM**2
    plane_bound=sum(abs(N[k])*amp_bound[k] for k in range(3))
    joint_bound=normal_range and dot_bound_ok and fallback_bound_ok and abs(D)<=plane_bound
    nr=[nearest32(v) for v in exact];ur=[nearest32(v) for v in raw]
    rn=np.array([x[0] for x in nr],np.float32);un=np.array([x[0] for x in ur],np.float32)
    D_RN=dot(minus(fvec(rn),V[0]),N);D_UN=dot(minus(fvec(un),V[0]),N)
    next_D=dot(minus(next_f,V[0]),N)
    crossing=None;cross_inside=None;cross_bc_min=None
    if D<0 and next_D>0:
        t=-D/(next_D-D)
        P=plus(native_f,mul(minus(next_f,native_f),t))
        assert dot(minus(P,V[0]),N)==0
        bc=triangle_barycentric(V,N,P)
        assert sum(bc)==1
        cross_inside=all(b>=0 for b in bc)
        cross_bc_min=float(min(bc))
        crossing=float(t)*math.sqrt(float(sq(minus(next_f,native_f))))
    def um(x):return float(x)/normal_len*1.e6
    return dict(weight_sum_delta=float(W-1),math_exact_incidence=True,weights_positive=all(x>0 for x in w),
        divergent=divergent_base is not None,transfer_bit_exact=bit_equal(comb_root,native_root),
        exact_normal_source_side=sign(D),exact_next_source_side=sign(next_D),
        mathematical_incidence_rounded_rn=sign(D_RN),unnormalized_rounded_side=sign(D_UN),
        mathematical_nearest_values_exactly_representable=all(x[2] for x in nr),
        mathematical_nearest_unique=not any(x[1] for x in nr),
        actual_matches_normalized_nearest_bits=bit_equal(native_root,rn),
        actual_matches_unnormalized_nearest_bits=bit_equal(native_root,un),
        weight_sum_component_um=um(D_weight),direct_dot_component_um=um(D_dot),
        divergent_component_um=um(D_fallback),native_transfer_component_um=um(D_native_transfer),
        actual_source_height_um=um(D),normalized_nearest_height_um=um(D_RN),unnormalized_nearest_height_um=um(D_UN),
        exact_math_anchor_error_um=math.sqrt(float(error2))*1.e6,
        exact_math_anchor_coordinate_within_existing_half_um=bool(proved_within_root_coordinate),
        model_normal_range=bool(normal_range),float32_direct_gamma5_bound_ok=bool(dot_bound_ok),
        float32_divergence_subadd_bound_ok=bool(fallback_bound_ok),rigorous_decomposition_plane_bound_ok=bool(joint_bound),
        signed_plane_error_bound_um=um(plane_bound),source_crossing_arc_um=None if crossing is None else crossing*1.e6,
        source_crossing_inside_finite_face=cross_inside,source_crossing_min_barycentric=cross_bc_min)
