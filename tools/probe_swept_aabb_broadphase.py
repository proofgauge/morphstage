"""Exact-rational swept AABB broad-phase for linear triangle paths.
Synthetic CPU research, mm. Uses the independent exact narrow-phase
fixture; no asset, cloth simulation, physical materials or production import.
"""
from fractions import Fraction as Q
from itertools import combinations, product
import json
import time
from probe_triangle_linear_clearance import (
    area_vector, norm2, rational_tri, translate, verify, xyz,
)

CLEAR = "CERTIFIED_CLEAR"
FAIL = "VIOLATION_WITNESS"
HOLD = "HOLD"


def swept_box(start, end):
    # Each coordinate of a moving vertex lies between its endpoints.
    # A point in the face is a convex combination, so all positions over
    # all times are contained by these 6 vertices' coordinate extrema.
    both = start + end
    return tuple((min(v[k] for v in both),max(v[k] for v in both)) for k in range(3))


def prepare(rows):
    """Validate ALL triangle records before returning any candidate list."""
    if type(rows) not in (list,tuple):
        raise ValueError("expected concrete list/tuple triangle batch")
    records={}
    degenerate=[]
    for record in rows:
        if type(record) not in (list,tuple) or len(record)!=3:
            raise ValueError("expected concrete three-element triangle record")
        ident,start,end=record
        if type(ident) is not int or ident in records:
            raise ValueError("IDs must be unique integers within a set")
        start,end=rational_tri(start),rational_tri(end)
        # Planar boxes of zero xyz extent on an axis are normal; a truly
        # degenerate area vector is a geometry warning, NOT a cull rule.
        if not norm2(area_vector(start)) or not norm2(area_vector(end)):
            degenerate.append(ident)
        records[ident]=(start,end,swept_box(start,end))
    return records,sorted(degenerate)


def overlaps_axis(a,b,gap):
    return a[0] <= b[1]+gap and b[0] <= a[1]+gap


def overlaps(a,b,gap):
    return all(overlaps_axis(i,j,gap) for i,j in zip(a,b,strict=True))


def brute_candidates(a,b,gap,self_mode=False):
    # Reference all pairs based ONLY on conservative AABB criterion; not
    # a physical collision oracle. In self mode no adjacency exceptions.
    pairs=combinations(sorted(a),2) if self_mode else product(sorted(a),sorted(b))
    return sorted((i,j) for i,j in pairs if overlaps(a[i][2],b[j][2],gap))


def sweep_candidates(a,b,gap,self_mode=False):
    events=[]
    groups=(a,) if self_mode else (a,b)
    # Both interval boxes expand by gap/2. Thus pairwise total allowance
    # is exactly gap, rather than an accidental double-gap allowance.
    for side,records in enumerate(groups):
        for ident,(_,_,box) in records.items():
            lo,hi=box[0]
            events.extend(((lo-gap/2,0,side,ident),(hi+gap/2,1,side,ident)))
    # At equal x, process ALL starts before any end (closed intervals).
    events.sort()
    active=[set() for _ in groups]
    found=[]
    x_tests=0
    peak=0
    for _,kind,side,ident in events:
        if kind==1:
            active[side].remove(ident)
            continue
        opposite=side if self_mode else 1-side
        for other in active[opposite]:
            x_tests+=1
            if self_mode:
                i,j=sorted((ident,other))
            else:
                i,j=(ident,other) if side==0 else (other,ident)
            if all(overlaps_axis(a[i][2][k],b[j][2][k],gap) for k in (1,2)):
                found.append((i,j))
        active[side].add(ident)
        peak=max(peak,sum(len(v) for v in active))
    assert not any(active)
    found.sort()
    assert len(found)==len(set(found))
    return found,x_tests,peak


def broadphase(rows_a,rows_b,gap,self_mode=False):
    # A partially parsed shape cannot silently return an incomplete list.
    if type(self_mode) is not bool:
        return {"status":HOLD,"reason":"self_mode must be exact bool","pairs":None}
    if type(gap) is not int or gap not in (6,8):
        return {"status":HOLD,"reason":"clearance must be exact 6 or 8 mm","pairs":None}
    try:
        a,da=prepare(rows_a)
        if self_mode:
            if rows_b is not None:
                raise ValueError("self mode requires one set")
            b,db=a,[]
        else:
            b,db=prepare(rows_b)
    except (TypeError,ValueError) as exc:
        return {"status":HOLD,"reason":str(exc),"pairs":None}
    pairs,xt,peak=sweep_candidates(a,b,Q(gap),self_mode)
    return {"status":HOLD if da or db else "CANDIDATES_ONLY",
            "reason":"degenerate endpoint face; candidates kept, geometry HOLD" if da or db else
                     "swept exact boxes only; not narrow-phase or material certification",
            "pairs":pairs,"degenerate_a":da,"degenerate_b":db,"x_tests":xt,"peak_active":peak}


def at(tri,x,y,z):
    return translate(tri,(Q(x),Q(y),Q(z)))


BASE=xyz(((0,0,0),(10,0,0),(0,10,0)))


def pack():
    # Well-separated fixture stations ensure no intentional inter-station
    # overlap. Candidate spatial or temporal false positives are included.
    a=[];b=[]
    for k in range(8):
        p=at(BASE,200*k,0,0)
        a1=p
        if k==0:  # both endpoints AND midpoint clear, crossing at u=1/4
            b0,b1=at(p,0,0,10),at(p,0,0,-30)
        elif k==1:  # identical projected plane, true overlap
            b0=b1=p
        elif k==2:  # two axes 5 mm gap; true finite distance >8
            b0=b1=at(p,15,15,0)
        elif k==3:  # 8mm exact boundary
            b0=b1=at(p,0,0,8)
        elif k==4:  # rational just beyond 8mm
            b0=b1=at(p,0,0,Q(8)+Q(1,10**12))
        elif k==5:  # rational just below 8mm
            b0=b1=at(p,0,0,Q(8)-Q(1,10**12))
        elif k==6:  # same time separation 10mm; swept volume overlaps
            a1=at(p,60,0,0)
            b0,b1=at(p,20,0,0),at(p,80,0,0)
        else:  # truly far
            b0=b1=at(p,0,0,50)
        a.append((k,p,a1))
        b.append((100+k,b0,b1))
    return a,b


def crosscheck_pack(gap):
    left,right=pack()
    res=broadphase(left,right,gap)
    assert res["status"]=="CANDIDATES_ONLY"
    a,_=prepare(left);b,_=prepare(right)
    pairs=set(res["pairs"])
    want={(0,100),(1,101),(2,102),(6,106)}
    if gap==8: want|={(3,103),(5,105)}
    assert pairs==want==set(brute_candidates(a,b,Q(gap)))
    assert broadphase(list(reversed(left)),list(reversed(right)),gap)["pairs"]==res["pairs"]
    # Small actual exact narrow-phase all-pair reference, including
    # discarded pairs. A candidate violation must be retained. Culling
    # itself has a constructive proof; narrow HOLD isn't a contradiction.
    narrow={}
    full={CLEAR:0,FAIL:0,HOLD:0}
    discarded={CLEAR:0,FAIL:0,HOLD:0}
    for i,j in product(sorted(a),sorted(b)):
        nr=verify(*a[i][:2],*b[j][:2],gap)
        s=nr["status"]
        full[s]+=1
        if (i,j) in pairs:
            narrow[f"{i}:{j}"]={"status":s,"witness_t":nr.get("witness_t"),
                                  "reason":nr["reason"]}
        else:
            discarded[s]+=1
    expected_fail={(0,100),(1,101)}
    if gap==8:expected_fail.add((5,105))
    assert full[FAIL]==len(expected_fail)
    assert {tuple(map(int,k.split(":"))) for k,v in narrow.items() if v["status"]==FAIL}==expected_fail
    assert full[HOLD]==discarded[FAIL]==discarded[HOLD]==0
    assert narrow["0:100"]["witness_t"]==Q(1,4)
    assert narrow["2:102"]["status"]==narrow["6:106"]["status"]==CLEAR
    return dict(candidate_pairs=res["pairs"],candidate_count=len(pairs),all_pairs=len(a)*len(b),
                x_tests=res["x_tests"],peak_active=res["peak_active"],
                brute_aabb_set_equal=True,input_order_invariant=True,
                exact_narrow_all_counts=full,discarded_narrow_counts=discarded,
                candidate_narrow=narrow)


def boundary_invalid_and_self_controls():
    result={}
    # Inclusive equality on EACH axis including x event ties, both gaps.
    for g in (6,8):
        for axis in (0,1,2):
            # A max x/y=10, z=0. B min is A max plus exact gap:
            # translated face can be at the stated Euclidean distance.
            offset=Q(g)+(Q(10) if axis<2 else 0)
            delta=tuple(offset if k==axis else Q(0) for k in range(3))
            t=translate(BASE,delta)
            res=broadphase([(3,BASE,BASE)],[(7,t,t)],g)
            assert res["pairs"]==[(3,7)]
            nr=verify(BASE,BASE,t,t,g)
            assert nr["status"]==CLEAR
            delta2=tuple(Q(1,10**12) if k==axis else Q(0) for k in range(3))
            t2=translate(t,delta2)
            assert broadphase([(3,BASE,BASE)],[(7,t2,t2)],g)["pairs"]==[]
            result[f"touch_axis_{axis}_gap_{g}"]="inclusive candidate; narrow clear; exact rational beyond culled"
    line=xyz(((1,1,8),(2,1,8),(3,1,8)))
    r=broadphase([(3,BASE,BASE)],[(7,line,line)],8)
    assert r["status"]==HOLD and r["pairs"]==[(3,7)] and r["degenerate_b"]==[7]
    assert verify(BASE,BASE,line,line,8)["status"]==HOLD
    result["degenerate_near"]="HOLD with candidate retained"
    far=at(line,200,0,0)
    r=broadphase([(3,BASE,BASE)],[(7,far,far)],8)
    assert r["status"]==HOLD and r["pairs"]==[]
    result["degenerate_far"]="distance-cull is safe but geometry HOLD"
    flip=(BASE[0],BASE[2],BASE[1])
    t=at(BASE,0,0,8)
    r=broadphase([(3,BASE,flip)],[(7,t,t)],8)
    assert r["pairs"]==[(3,7)] and verify(BASE,flip,t,t,8)["status"]==HOLD
    result["midstep_degenerate"]="candidate preserved; narrow area HOLD"
    for bad in (((0.1+0.2,0,0),(10,0,0),(0,10,0)),
                ((float("nan"),0,0),(10,0,0),(0,10,0)),
                ((float("inf"),0,0),(10,0,0),(0,10,0))):
        r=broadphase([(3,BASE,BASE)],[(7,t,t),(8,bad,bad)],8)
        assert r["status"]==HOLD and r["pairs"] is None
    result["ambiguous_float_nan_inf"]="HOLD whole batch; no partial candidate list"
    r=broadphase([(3,BASE,BASE),(3,BASE,BASE)],[(7,t,t)],8)
    assert r["status"]==HOLD and r["pairs"] is None
    result["duplicate_id"]="HOLD"
    assert broadphase([],[],8)["pairs"]==[]
    result["empty_exact_input"]="zero candidates (not physical acceptance)"
    # Self pairs: adjacency isn't silently inferred/excluded. Shared-edge
    # objects are still candidate; policy on intended topology is downstream.
    adj=xyz(((0,0,0),(10,0,0),(10,-10,0)))
    separated=at(BASE,0,0,8)
    far=at(BASE,100,0,0)
    rows=[(9,far,far),(5,BASE,BASE),(8,separated,separated),(2,adj,adj)]
    a,_=prepare(rows)
    r=broadphase(rows,None,8,True)
    assert r["pairs"]==brute_candidates(a,a,Q(8),True)==[(2,5),(2,8),(5,8)]
    assert broadphase(list(reversed(rows)),None,8,True)["pairs"]==r["pairs"]
    assert verify(*a[2][:2],*a[5][:2],8)["status"]==FAIL
    result["self_all_pairs"]={"pairs":r["pairs"],"adjacent_shared_edge_retained":True,
                              "brute_set_equal":True,"no_silent_exemption":True}
    return result


def synthetic_scale():
    # 96 +96 toy independent triangles, sparse 32mm grid; half of the
    # matching face pairs are near, half far in z. Not anatomical meshes.
    left=[];right=[]
    tri=xyz(((0,0,0),(5,0,0),(0,5,0)))
    for row in range(8):
        for col in range(12):
            i=row*12+col
            p=at(tri,32*col,32*row,0)
            left.append((i,p,at(p,1 if i%2 else -1,1,1)))
            z=5 if i%2 else 20
            q=at(p,0,0,z)
            right.append((1000+i,q,at(q,-1 if i%2 else 1,0,-1)))
    a,_=prepare(left);b,_=prepare(right)
    results={}
    for gap in (6,8):
        for self_mode in (False,True):
            target=a if self_mode else b
            n=len(a)*(len(a)-1)//2 if self_mode else len(a)*len(b)
            t=time.perf_counter()
            want=brute_candidates(a,target,Q(gap),self_mode)
            brute_s=time.perf_counter()-t
            t=time.perf_counter()
            got,x_tests,peak=sweep_candidates(a,target,Q(gap),self_mode)
            sweep_s=time.perf_counter()-t
            assert got==want
            assert len(got)==(0 if self_mode else 48)
            results[f"{'self' if self_mode else 'cross'}_{gap}"]={
                "all_pairs":n,"candidate_count":len(got),"x_overlap_checks":x_tests,
                "peak_active":peak,"brute_aabb_seconds":brute_s,
                "sweep_aabb_seconds":sweep_s,"candidate_set_equal":True}
    return results


def encode(v):
    if isinstance(v,Q):return str(v)
    raise TypeError(type(v).__name__)


def main():
    t=time.perf_counter()
    packed={str(g):crosscheck_pack(g) for g in (6,8)}
    controls=boundary_invalid_and_self_controls()
    scale=synthetic_scale()
    elapsed=time.perf_counter()-t
    assert elapsed<30
    print(json.dumps({"scope":"ours linear endpoint triangle paths, exact rational swept AABB, mm, no simulation",
                      "whole_fixture_seconds":elapsed,"small_full_reference":packed,
                      "boundary_and_invalid_controls":controls,"synthetic_aabb_only_scale":scale},
                     default=encode,sort_keys=True,indent=2,allow_nan=False))

if __name__=="__main__":
    main()
