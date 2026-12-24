"""Finite moving triangle clearance oracle, exact rational restricted input.
Research fixture only: mm, normalized step, linear vertex paths. No cloth
solver, no material fit, no assets, no third-party dependency.
"""
from fractions import Fraction as Q
from itertools import product
import json
import time

EDGES = ((0, 1), (1, 2), (2, 0))


def add(a, b):
    return tuple(x+y for x, y in zip(a, b, strict=True))


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b, strict=True))


def scale(a, s):
    return tuple(x*s for x in a)


def dot(a, b):
    return sum(x*y for x, y in zip(a, b, strict=True))


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2],
            a[0]*b[1]-a[1]*b[0])


def lerp(a, b, t):
    return add(a, scale(sub(b, a), t))


def clamp(t):
    return min(Q(1), max(Q(0), t))


def norm2(a):
    return dot(a, a)


def area_vector(tri):
    return cross(sub(tri[1], tri[0]), sub(tri[2], tri[0]))


def point_segment2(p, a, b):
    v = sub(b, a)
    vv = norm2(v)
    if not vv:
        return norm2(sub(p, a))
    t = clamp(dot(sub(p,a),v)/vv)
    return norm2(sub(p, lerp(a,b,t)))


def point_triangle2(p, tri):
    a,b,c = tri
    ab,ac,ap = sub(b,a),sub(c,a),sub(p,a)
    aa,abac,cc = norm2(ab),dot(ab,ac),norm2(ac)
    n = cross(ab, ac)
    det = norm2(n)
    # Projection onto the complete closed triangular face.
    if det > 0:
        u = (cc*dot(ap,ab)-abac*dot(ap,ac))/det
        v = (aa*dot(ap,ac)-abac*dot(ap,ab))/det
        if u >= 0 and v >= 0 and u+v <= 1:
            return dot(ap,n)**2/det
    # Outside projection OR degenerate triangle: closed boundary convex
    # hull (collinear segments or a point) is sufficient.
    return min(point_segment2(p,tri[i],tri[j]) for i,j in EDGES)


def segment_segment2(a,b,c,d):
    s,t,w = sub(b,a),sub(d,c),sub(a,c)
    aa,bb,cc,dd,ee = norm2(s),dot(s,t),norm2(t),dot(s,w),dot(t,w)
    det = norm2(cross(s,t))
    vals = [point_segment2(a,c,d),point_segment2(b,c,d),
            point_segment2(c,a,b),point_segment2(d,a,b)]
    if det > 0:
        u = (bb*ee-cc*dd)/det
        v = (aa*ee-bb*dd)/det
        if 0 <= u <= 1 and 0 <= v <= 1:
            vals.append(norm2(sub(lerp(a,b,u),lerp(c,d,v))))
    # Parallel/point segments: minima on a boundary in parameter domain.
    return min(vals)


def edge_face_hit(a,b,tri):
    # Handles non-parallel segment/face intersection, incl. boundary hits.
    # Coplanar overlap is detected by the VF/EE zero distances separately.
    n = area_vector(tri)
    if not norm2(n):
        return False  # degenerate face convex hull is covered by VF/EE
    s = dot(sub(a,tri[0]),n)
    t = dot(sub(b,tri[0]),n)
    if s == t:
        return False
    u = s/(s-t)
    return 0 <= u <= 1 and point_triangle2(lerp(a,b,u),tri) == 0


def distance2(a,b):
    """Exact Euclidean squared distance of closed triangle convex hulls.
    Both VF directions and 9 EE pairs, plus explicit noncoplanar edge-face
    hits. Returns separate feature minima to expose a missed-feature test.
    """
    vf = min(point_triangle2(p,y) for x,y in ((a,b),(b,a)) for p in x)
    ee = min(segment_segment2(a[i],a[j],b[k],b[l])
             for (i,j),(k,l) in product(EDGES,repeat=2))
    ef = any(edge_face_hit(x[i],x[j],y)
             for x,y in ((a,b),(b,a)) for i,j in EDGES)
    if ef:
        return Q(0), "edge_face", vf, ee
    return (vf,"vertex_face",vf,ee) if vf <= ee else (ee,"edge_edge",vf,ee)


def rational_tri(tri):
    # Never silently convert floats to exact physical locations. This
    # benchmark has no interval input uncertainty model.
    if type(tri) not in (list,tuple) or len(tri) != 3:
        raise ValueError("expected concrete list/tuple of three vertices")
    if any(type(v) not in (list,tuple) or len(v)!=3 for v in tri):
        raise ValueError("expected concrete list/tuple 3D vertex")
    if not all(type(x) in (int,Q) for v in tri for x in v):
        raise ValueError("unbounded input representation: require int/Fraction")
    return tuple(tuple(Q(x) for x in v) for v in tri)


def move_tri(a,b,t):
    return tuple(lerp(x,y,t) for x,y in zip(a,b,strict=True))


def speed_upper(a0,a1,b0,b1):
    # Normalized time u. Remove one uniform translation of both triangles.
    # Each material point has barycentric velocity: its Euclidean norm
    # is <= largest vertex norm, which is <= exact rational L1 norm.
    av = [sub(b,a) for a,b in zip(a0,a1,strict=True)]
    bv = [sub(b,a) for a,b in zip(b0,b1,strict=True)]
    common = tuple(sum(x[k] for x in av+bv)/6 for k in range(3))
    l1 = lambda u: sum(abs(x) for x in sub(u,common))
    return max(map(l1,av)) + max(map(l1,bv))


def area_interval_certified(v0,vm,v1):
    # Each oriented area-vector component is quadratic in time with
    # Bernstein controls (c0,2*c_mid-(c0+c1)/2,c1). If any coordinate's
    # controls have one strict sign, that coordinate never vanishes on
    # the whole interval, hence triangle never degenerates there.
    controls = (v0,sub(scale(vm,2),scale(add(v0,v1),Q(1,2))),v1)
    return any(all(p[k]>0 for p in controls) or all(p[k]<0 for p in controls)
               for k in range(3))


def verify(a0,a1,b0,b1,gap,max_depth=10,max_nodes=512):
    """Certify min distance >= engineering offset across linear paths,
    disprove with exact witness, or HOLD on ambiguity/budget/degenerate.
    No TOI, no cloth material limits, not an acceptance certificate for
    solid side/layer order or for nonlinear pose interpolation.
    """
    try:
        a0,a1,b0,b1 = tuple(rational_tri(t) for t in (a0,a1,b0,b1))
    except (ValueError,TypeError) as exc:
        return {"status":"HOLD","reason":str(exc),"samples":0}
    if type(gap) is not int or gap not in (6,8):
        return {"status":"HOLD","reason":"fixture uses exact integer 6 or 8 mm offset","samples":0}
    gap=Q(gap)
    if type(max_depth) is not int or type(max_nodes) is not int or not (0<=max_depth<=20 and 0<max_nodes<=4096):
        return {"status":"HOLD","reason":"invalid bounded interval budget","samples":0}
    M=speed_upper(a0,a1,b0,b1)
    cache={}
    nodes=0
    safe=0
    def get(t):
        if t not in cache:
            a,b=move_tri(a0,a1,t),move_tri(b0,b1,t)
            dd,feature,vf,ee=distance2(a,b)
            cache[t]=(dd,feature,vf,ee,area_vector(a),area_vector(b))
        return cache[t]
    def report(status,reason,**more):
        return dict(status=status,reason=reason,gap_mm=gap,
                    relative_speed_upper_mm_per_step=M,intervals=nodes,
                    certified_intervals=safe,samples=len(cache),**more)
    def check(t):
        d,f,vf,ee,va,vb=get(t)
        if d < gap**2:
            return report("VIOLATION_WITNESS","exact sampled finite distance below offset",
                          witness_t=t,witness_distance_sq_mm2=d,feature=f,
                          witness_vf_sq_mm2=vf,witness_ee_sq_mm2=ee)
        if not norm2(va) or not norm2(vb):
            return report("HOLD","sampled degenerate face; clearance alone cannot validate cloth",
                          witness_t=t,witness_distance_sq_mm2=d)
        return None

    # Endpoint geometry first. A known violation cannot be hidden by a
    # different successful interval. A HOLD never counts as clearance pass.
    for t in (Q(0),Q(1)):
        result=check(t)
        if result: return result
    stack=[(Q(0),Q(1),0)]
    while stack:
        lo,hi,depth=stack.pop()
        if nodes >= max_nodes:
            return report("HOLD","interval budget exhausted",unresolved_interval=(lo,hi))
        nodes+=1
        mid=(lo+hi)/2
        result=check(mid)
        if result:return result
        left,center,right=get(lo),get(mid),get(hi)
        # At any time, one endpoint is <= (hi-lo)/2 away. A lower bound
        # follows from the minimum of endpoint distances minus M times
        # half the interval. Compare squared distances to a rational
        # nonnegative required bound, never approximate sqrt.
        require=gap+M*(hi-lo)/2
        clear=min(left[0],right[0]) >= require**2
        nondeg=all(area_interval_certified(left[k],center[k],right[k]) for k in (4,5))
        if clear and nondeg:
            safe+=1
            continue
        if depth>=max_depth:
            return report("HOLD","cannot certify interval under depth budget",
                          unresolved_interval=(lo,hi),
                          endpoint_min_sq_mm2=min(left[0],right[0]),
                          required_endpoint_sq_mm2=require**2,
                          area_certified=nondeg)
        stack.append((mid,hi,depth+1))
        stack.append((lo,mid,depth+1))
    return report("CERTIFIED_CLEAR","entire interval certified by conservative lower bounds; no cloth material claim",
                  min_sampled_sq_mm2=min(d[0] for d in cache.values()))


def xyz(raw):
    return tuple(tuple(Q(x) for x in v) for v in raw)


def translate(tri,delta):
    return tuple(add(v,delta) for v in tri)


def main():
    started=time.perf_counter()
    results={}
    def trial(name,a0,a1,b0,b1,gap,expect,**budgets):
        res=verify(a0,a1,b0,b1,gap,**budgets)
        assert res["status"]==expect,(name,res,expect)
        results[name]=res
        return res

    clear="CERTIFIED_CLEAR"; fail="VIOLATION_WITNESS"; hold="HOLD"
    a=xyz(((-20,-20,0),(20,-20,0),(0,20,0)))
    b=translate(a,(0,0,9))
    trial("parallel_static_9mm_8",a,a,b,b,8,clear)
    trial("parallel_static_9mm_6",a,a,b,b,6,clear)
    for gap in (6,8):
        b=translate(a,(0,0,gap))
        t=(Q(17),Q(-11),Q(31))
        r=trial(f"common_translation_exact_{gap}",a,translate(a,t),b,translate(b,t),gap,clear)
        assert r["relative_speed_upper_mm_per_step"]==0
    # Three-axis, distinct per-vertex displacements on BOTH faces.
    a1=xyz(((-18,-21,1),(22,-19,0),(1,22,-1)))
    b0=translate(a,(0,0,15))
    b1=xyz(((-23,-18,13),(19,-21,17),(2,21,14)))
    r=trial("independent_xyz_deformation",a,a1,b0,b1,8,clear)
    assert r["relative_speed_upper_mm_per_step"]>0

    # Non-midpoint crossing; midpoint itself is clear. A fixed-subframe
    # single midpoint plus endpoints would miss it.
    start=translate(a,(0,0,10));end=translate(a,(0,0,-30))
    assert distance2(a,start)[0]==100 and distance2(a,end)[0]==900
    assert distance2(a,move_tri(start,end,Q(1,2)))[0]==100
    for gap in (6,8):
        r=trial(f"tunneling_{gap}",a,a,start,end,gap,fail)
        assert r["witness_t"]==Q(1,4) and r["witness_distance_sq_mm2"]==0

    # Nonvertex EE closest points; VF alone reports a false clearance.
    e=xyz(((-20,-1,0),(20,-1,0),(20,1,0)))
    f=xyz(((-1,-20,"7.9"),(-1,20,"7.9"),(1,20,"7.9")))
    d,feat,vf,ee=distance2(e,f)
    assert feat=="edge_edge" and ee==Q(79,10)**2 and vf>64
    r=trial("edge_edge_gap_7_9_at_8",e,e,f,f,8,fail)
    assert r["feature"]=="edge_edge"
    trial("edge_edge_gap_7_9_at_6",e,e,f,f,6,clear)

    # Static strict edge through other face: all VF and boundary EE
    # distances > 8mm. Explicit EF zero detection is necessary.
    p=xyz(((0,0,0),(100,0,0),(0,100,0)))
    q=xyz(((20,15,-12),(20,15,12),(24,15,-12)))
    d,feat,vf,ee=distance2(p,q)
    assert d==0 and feat=="edge_face" and vf>64 and ee>64
    trial("edge_through_face_missed_by_disjoint_formula",p,p,q,q,8,fail)

    # Coplanar overlap and edge-edge crossing without a vertex inside.
    f=xyz(((-1,-20,0),(-1,20,0),(1,20,0)))
    d,feat,vf,ee=distance2(e,f)
    assert d==ee==0 and vf>0
    trial("coplanar_crossing_edges",e,e,f,f,8,fail)
    trial("coplanar_identical_overlap",a,a,a,a,6,fail)
    p=xyz(((0,0,0),(10,0,0),(0,10,0)))
    q=translate(p,(20,0,0))
    assert distance2(p,q)[0]==100
    trial("coplanar_disjoint",p,p,q,q,8,clear)
    q=translate(p,(10,0,0))
    assert distance2(p,q)[0]==0
    trial("coplanar_boundary_touch",p,p,q,q,6,fail)

    # Degenerate triangle convex-hull distance remains well-defined, but
    # a known degenerate mesh or an unproved nondegenerate interval is HOLD
    # if it is not already definitely below offset.
    line=xyz(((-1,0,9),(0,0,9),(1,0,9)))
    assert distance2(a,line)[0]==81
    trial("degenerate_separated_line",a,a,line,line,8,hold)
    point=xyz(((0,0,0),(0,0,0),(0,0,0)))
    assert distance2(a,point)[0]==0
    trial("degenerate_point_contact",a,a,point,point,8,fail)
    a_flip=(a[0],a[2],a[1]);b=translate(a,(0,0,30))
    assert norm2(area_vector(a))>0 and norm2(area_vector(a_flip))>0
    r=trial("interior_area_collapse",a,a_flip,b,b,8,hold)
    assert r["witness_t"]==Q(1,2)

    # Explicit uncertainty handling: exact rational small differences
    # classified without converting to approximate floats; ambiguous raw
    # float geometry is not silently accepted by this prototype.
    eps=Q(1,10**12)
    for gap in (6,8):
        below=translate(a,(0,0,Q(gap)-eps))
        above=translate(a,(0,0,Q(gap)+eps))
        trial(f"exact_rational_below_{gap}",a,a,below,below,gap,fail)
        trial(f"exact_rational_above_{gap}",a,a,above,above,gap,clear)
    bad=((0.1+0.2,0,0),(10,0,0),(0,10,0))
    trial("unknown_float_representation",bad,bad,b,b,8,hold)

    # Actually clear tangential motion at equality, but the coarse relative
    # speed norm cannot certify the whole interval. HOLD instead of accepting
    # on 9 sampled distances or loosening the 8mm offset.
    small=xyz(((-1,-1,8),(1,-1,8),(0,1,8)))
    shifted=translate(small,(2,0,0))
    assert distance2(a,small)[0]==distance2(a,shifted)[0]==64
    r=trial("conservative_depth_limit",a,a,small,shifted,8,hold,max_depth=3,max_nodes=16)
    assert r["reason"]=="cannot certify interval under depth budget"
    r=trial("conservative_node_limit",a,a,small,shifted,8,hold,max_depth=10,max_nodes=1)
    assert r["reason"]=="interval budget exhausted"

    # Permutation & common-translation invariance of static finite gaps.
    assert distance2(q,p)[0]==distance2(p,q)[0]
    e2=translate(e,(Q(100),Q(-5),Q(12)))
    f2=translate(f,(Q(100),Q(-5),Q(12)))
    assert distance2(e2,f2)[0]==distance2(e,f)[0]
    elapsed=time.perf_counter()-started
    assert elapsed<30
    print(json.dumps({"scope":"exact rational linear triangular convex-hull clearance; ours; mm",
                      "counts":{s:sum(v["status"]==s for v in results.values()) for s in (clear,fail,hold)},
                      "static_invariance_controls":"PASS","seconds":elapsed,
                      "results":results},default=lambda v:str(v) if isinstance(v,Q) else None,
                     sort_keys=True,indent=2))

if __name__=="__main__":
    main()
