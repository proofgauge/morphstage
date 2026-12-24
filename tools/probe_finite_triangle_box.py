"""Exact-rational, restricted triangle/box geometry bench. Research only.
All fixture dimensions/ratios are ours (mm), not measured woven cloth.
No asset, package, rendering, time integrations, forces or production usage.
"""
from fractions import Fraction as Q
from itertools import combinations
import json
import math
import time

GAP = Q(8)
RATIO_MAX = Q(27, 25)  # fixture only, not a Morphstage material parameter
RATIO_MIN = Q(1)
XY = ((Q(-30), Q(0)), (Q(30), Q(0)), (Q(0), Q(60)))
RECT = (Q(-5), Q(5), Q(40), Q(47))
START_TOP = Q(-10)
# Obstacle vertical thickness is also ours, held fixed throughout a step.
BOX_HEIGHT = Q(10)
UNIT_BARY = tuple(tuple(Q(i == j) for j in range(3)) for i in range(3))


def lin(a, b, t):
    return tuple(x + t*(y-x) for x, y in zip(a, b, strict=True))


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b, strict=True))


def dot(a, b):
    return sum(x*y for x, y in zip(a, b, strict=True))


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2],
            a[0]*b[1]-a[1]*b[0])


def xy_at(w, xy=XY):
    return tuple(sum(w[i]*xy[i][j] for i in range(3)) for j in range(2))


def clip_halfplane(poly, axis, sign, bound, xy):
    # Keep all barycentric polygon vertices for sign * (xy-axis-bound) >= 0.
    if not poly:
        return []
    out = []
    prev = poly[-1]
    s = sign*(xy_at(prev, xy)[axis]-bound)
    for cur in poly:
        u = sign*(xy_at(cur, xy)[axis]-bound)
        if (s >= 0) != (u >= 0):
            out.append(lin(prev, cur, s/(s-u)))  # exact boundary touch
        if u >= 0:
            out.append(cur)
        prev, s = cur, u
    return out


def clip_projected_triangle(xy, rect, gap):
    lo_x, hi_x, lo_y, hi_y = rect
    poly = list(UNIT_BARY)
    for axis, sign, value in ((0, 1, lo_x-gap), (0, -1, hi_x+gap),
                               (1, 1, lo_y-gap), (1, -1, hi_y+gap)):
        poly = clip_halfplane(poly, axis, sign, value, xy)
    # On a vertical step only Z moves; these exact barycentrics are fixed.
    return tuple(dict.fromkeys(poly))


def positions(h):
    # Fixed edge 0--1, free vertex 2 moves only vertically.
    return tuple((*xy, h if i == 2 else Q(0)) for i, xy in enumerate(XY))


def norm2_range(start, end):
    # Vector is affine in normalized time; squared norm is convex quadratic.
    dv = sub(end, start)
    aa = dot(dv, dv)
    bb = dot(start, dv)
    samples = [dot(start, start), dot(end, end)]
    if aa and 0 < -bb/aa < 1:
        x = lin(start, end, -bb/aa)
        samples.append(dot(x, x))
    return min(samples), max(samples)


def area_vector(p):
    # Twice physical triangle area; the factor cancels in the ratio.
    return cross(sub(p[1], p[0]), sub(p[2], p[0]))


def material_ranges(h0, h1):
    rest, start, end = positions(Q(0)), positions(h0), positions(h1)
    edge_ranges = {}
    for a, b in combinations(range(3), 2):
        ref = sub(rest[b], rest[a])
        denom = dot(ref, ref)
        assert denom > 0
        edge_ranges[f"{a}-{b}"] = tuple(
            q/denom for q in norm2_range(sub(start[b], start[a]), sub(end[b], end[a])))
    # Cross product is affine in time here because projected xy is fixed.
    ar = area_vector(rest)
    denom = dot(ar, ar)
    assert denom > 0
    area_range = tuple(q/denom for q in norm2_range(area_vector(start), area_vector(end)))
    return edge_ranges, area_range


def satisfies_material(edge_ranges, area_range):
    return all(RATIO_MIN**2 <= lo <= hi <= RATIO_MAX**2
               for lo, hi in (*edge_ranges.values(), area_range))


def min_support_gap(poly, h0, h1, top0, top1):
    # On this fixed projection the shadow-clipped polygon is static. Plane
    # height is affine in barycentrics AND affine in time. The global minimum
    # over polygon and one linear step is at a polygon vertex and time end.
    # Outside the expanded rectangle, at least one horizontal coordinate
    # differs from the obstacle by > GAP, independently of height.
    if not poly:
        return None  # horizontally disjoint; true clearance >= GAP
    return min(w[2]*lift-top for w in poly
               for lift, top in ((h0, top0), (h1, top1)))


def propose_lift(top1):
    # Minimal nonnegative apex height satisfying the sufficient top-clearance
    # support on every vertex of the enlarged projected obstacle intersection.
    poly = clip_projected_triangle(XY, RECT, GAP)
    initial = min_support_gap(poly, Q(0), Q(0), START_TOP, START_TOP)
    if initial is not None and initial < GAP:
        return {"status": "INITIAL_NOT_CERTIFIED"}
    need = []
    for w in poly:
        rhs = top1+GAP
        if w[2] == 0:
            if rhs > 0:
                return {"status": "SUPPORT_BLOCKED_BY_ANCHOR"}
            continue
        need.append(rhs/w[2])
    h1 = max([Q(0), *need])
    er, ar = material_ranges(Q(0), h1)
    gmin = min_support_gap(poly, Q(0), h1, START_TOP, top1)
    assert gmin is None or gmin >= GAP
    # No candidate is accepted on support alone. Check continuous edge/area.
    good = satisfies_material(er, ar)
    return {"status": "CERTIFIED_CANDIDATE" if good else "SUPPORT_CANDIDATE_REJECTED_MATERIAL",
            "polygon_vertices": len(poly), "min_apex_weight": min(w[2] for w in poly),
            "lift_mm": h1, "support_gap_lower_bound_mm": gmin,
            "edge_sq_ratio_ranges": er, "area_sq_ratio_range": ar}


def direct_infeasibility(top1):
    # A fixed material point on the triangle at (0,42), strictly inside the
    # obstacle footprint, has apex weight 2/3. It begins ABOVE the box.
    # With its XY fixed for all time and a continuous trajectory, it cannot
    # pass below a solid box without breaking clearance; it must stay above
    # its top. This condition is necessary for the ACTUAL finite obstacle,
    # not just the expanded-rectangle conservative support.
    w = (Q(3,20), Q(3,20), Q(7,10))
    x, y = xy_at(w)
    assert RECT[0] < x < RECT[1] and RECT[2] < y < RECT[3]
    assert -START_TOP > GAP
    min_h = (top1+GAP)/w[2]
    assert min_h > 0
    er, ar = material_ranges(Q(0), min_h)
    # Edge and area squared measures at endpoint increase monotonically
    # with nonnegative apex lift under this fixed-XY/anchor geometry.
    beyond = {key: hi for key, (lo,hi) in er.items() if hi > RATIO_MAX**2}
    assert ar[1] > RATIO_MAX**2 and len(beyond) == 2
    return {"status": "INFEASIBLE_FIXED_XY_ANCHOR_MODEL",
            "witness_xy_mm": (x,y), "minimum_necessary_apex_lift_mm": min_h,
            "necessary_area_sq_ratio": ar[1], "necessary_edge_sq_ratio": beyond,
            "max_allowed_sq_ratio": RATIO_MAX**2}


def point_box_distance2(p, lower, upper):
    return sum(max(lo-x, Q(0), x-hi)**2
               for x,lo,hi in zip(p,lower,upper,strict=True))


def missed_seven_points():
    # A separate static mathematical fixture: seven cloth samples all clear
    # even with TRUE point-to-box distance; triangle interior intersects box.
    tri = ((Q(0), Q(0), Q(0)), (Q(100), Q(0), Q(0)), (Q(0), Q(100), Q(0)))
    box_lo = (Q(20), Q(15), Q(-12))
    box_hi = (Q(24), Q(19), Q(12))
    center = tuple(sum(v[j] for v in tri)/3 for j in range(3))
    samples = (*tri, center, *(lin(tri[i],tri[j],Q(1,2)) for i,j in combinations(range(3),2)))
    distances = [point_box_distance2(v,box_lo,box_hi) for v in samples]
    w = (Q(61,100), Q(22,100), Q(17,100))
    inside = tuple(sum(w[i]*tri[i][j] for i in range(3)) for j in range(3))
    assert all(d > GAP**2 for d in distances) and sum(w)==1 and min(w)>0
    assert all(lo < v < hi for lo,v,hi in zip(box_lo,inside,box_hi,strict=True))
    assert point_box_distance2(inside,box_lo,box_hi)==0
    return {"all_7_true_point_clear": True, "min_7_gap_sq_mm2": min(distances),
            "min_7_gap_mm": math.sqrt(float(min(distances))),
            "interior_witness_mm": inside, "actual_triangle_box_gap_mm": Q(0)}


def missed_temporal_endpoints():
    # Stationary triangle XY; box moves from entirely under to entirely
    # above it via exact linear Z motion. Endpoint unsigned gaps each 10 mm.
    start = ((RECT[0],RECT[2],Q(-20)), (RECT[1],RECT[3],Q(-10)))
    end = ((RECT[0],RECT[2],Q(10)), (RECT[1],RECT[3],Q(20)))
    p = (Q(0),Q(42),Q(0))  # lies on stationary triangle and box footprint
    d0 = point_box_distance2(p,*start)
    d1 = point_box_distance2(p,*end)
    mid = tuple(lin(a,b,Q(1,2)) for a,b in zip(start,end,strict=True))
    assert d0 == d1 == 100 and point_box_distance2(p,*mid)==0
    first = (Q(-8)-start[1][2])/(end[1][2]-start[1][2])
    assert first == Q(1,15)
    assert lin(start[1],end[1],first)[2] == -GAP
    poly = clip_projected_triangle(XY,RECT,GAP)
    assert min_support_gap(poly,Q(0),Q(0),Q(-10),Q(20)) < GAP
    return {"endpoint_gap_mm": 10, "first_offset_boundary_t_fraction": first,
            "middle_intersection_t_fraction": Q(1,2), "continuous_safe": False}


def as_json(obj):
    if isinstance(obj,Q):
        return str(obj)  # exact rationals, no float rounding in assertions
    raise TypeError(type(obj))


def main():
    start = time.perf_counter()
    positive = propose_lift(Q(4))
    negative = propose_lift(Q(12))
    assert positive["status"] == "CERTIFIED_CANDIDATE"
    assert positive["lift_mm"] == Q(45,2)
    assert positive["support_gap_lower_bound_mm"] == GAP
    assert positive["area_sq_ratio_range"] == (Q(1),Q(73,64))
    assert negative["status"] == "SUPPORT_CANDIDATE_REJECTED_MATERIAL"
    proof = direct_infeasibility(Q(12))
    assert proof["minimum_necessary_apex_lift_mm"] == Q(200,7)
    assert proof["necessary_area_sq_ratio"] == Q(541,441)
    # Guard geometry arithmetic: disjoint footprints have no projected
    # support witness; unchanged height has exactly unit material ratios.
    disjoint = clip_projected_triangle(XY,(Q(110),Q(111),Q(40),Q(47)),GAP)
    assert not disjoint
    assert min_support_gap(disjoint,Q(0),Q(0),START_TOP,START_TOP) is None
    er,ar=material_ranges(Q(0),Q(0))
    assert ar==(Q(1),Q(1)) and all(v==(Q(1),Q(1)) for v in er.values())
    # Norm range minimizer really tests interiors, not only endpoints.
    assert norm2_range((Q(1),Q(0),Q(-1)),(Q(1),Q(0),Q(1)))==(Q(1),Q(2))
    # The proposed positive material path uses no hidden or moving anchor.
    assert positions(Q(0))[:2] == positions(positive["lift_mm"])[:2]
    out={"scope":"restricted fixed-XY triangle + vertical finite box; ours; mm",
         "gap_mm":GAP,"fixture_length_area_ratio_upper":RATIO_MAX,
         "triangle_xy_mm":XY,"fixed_vertices":[0,1],"moving_vertex":2,
         "box_xy_rect_mm":RECT,"box_height_mm":BOX_HEIGHT,
         "box_top_start_mm":START_TOP,"positive_box_top_end_mm":Q(4),
         "negative_box_top_end_mm":Q(12),
         "positive":positive,"negative_support_trial":negative,
         "negative_true_finite_obstacle_proof":proof,
         "seven_sample_counterexample":missed_seven_points(),
         "temporal_counterexample":missed_temporal_endpoints(),
         "controls":"disjoint/identity/quadratic interior minimum/fixed anchors PASS",
         "seconds":time.perf_counter()-start}
    assert out["seconds"] < 30
    print(json.dumps(out, default=as_json, sort_keys=True, indent=2))

if __name__ == "__main__":
    main()
