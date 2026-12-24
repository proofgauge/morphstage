"""Independent small numerical audit, never a real-body or production test.

Run: python tests/audit_native_continuous_clearance_independent.py
Exit nonzero while a stricter gate has demonstrated false-negative paths.
No GNM, bpy, rendering, downloads, mutation or new dependency.
"""
from __future__ import annotations
import json
import numpy as np

import native_continuous_clearance as dut

EPS = 1e-7
T = np.array([[0., 0., 0.], [.001, 0., 0.], [0., .001, 0.]])


def make(triangles):
    vertices = np.asarray(triangles, float).reshape(-1, 3)
    return dut.ActualTriangles(
        {"masks":{"skin":np.ones(len(vertices), bool),
                  "head":np.ones(len(vertices), bool)},
         "indices":np.arange(len(vertices))}, vertices)


def distance(x, tri):
    # Independent least-squares face projection and finite clamped edges.
    a = tri[1:] - tri[0]
    s = np.linalg.lstsq(a.T, x - tri[0], rcond=None)[0]
    candidates = [np.linalg.norm(x - tri[i]) for i in range(3)]
    if np.all(s >= 0.) and s.sum() <= 1.:
        candidates.append(np.linalg.norm(x - (tri[0] + s @ a)))
    for i,j in ((0,1),(1,2),(2,0)):
        e = tri[j] - tri[i]
        z = np.dot(e,e)
        if z > 0.:
            candidates.append(np.linalg.norm(x - (tri[i] + np.clip(np.dot(x-tri[i],e)/z,0,1)*e)))
    return min(candidates)


def scalar_oracle(tri,p,q,r0,r1):
    # Distance to a finite convex triangle is convex; subtracting affine
    # radius preserves convexity. Independent bounded scalar minimization.
    def f(t):
        return float(distance(p+t*(q-p),tri)-(r0+t*(r1-r0)))
    lo,hi=0.,1.
    for _ in range(72):
        a=lo+(hi-lo)/3.;b=hi-(hi-lo)/3.
        if f(a)<f(b):
            hi=b
        else:
            lo=a
    return min(f(0),f(1),f((lo+hi)*.5))


def sample(label,tri,p,q,r0,r1):
    p,q=np.asarray(p,float),np.asarray(q,float)
    g,t,deg=dut.feature_clearance(tri[None],p,q,r0,r1)
    true=scalar_oracle(tri,p,q,r0,r1)
    tag=make(tri[None]).span(p,q,r0,r1)[0]
    return {"case":label,"computed_um":float(g[0]*1e6),
            "oracle_um":true*1e6,"t":float(t[0]),"tag":tag,
            "degenerate":bool(deg[0])}


def reports_no_centerline_problem(row):
    return not (row["root_other_hits"] or row["centerline_uncertain"] or
                row["centerline_intersection_spans"] or row["negative_dense_signed"])


def no_exposed_radius_problem(row):
    return not any(row["radius_spans"][1:])


def run():
    cases=[
        sample("face variable collision",T,[.0002,.0002,.0003],[.0002,.0002,.0001],.00005,.00012),
        sample("face between-knot crossing",T,[.0002,.0002,.0003],[.0002,.0002,-.0002],.00003,.00003),
        sample("vertex variable stationary safe",T,[-.0003,-.0004,-.001],[-.0003,-.0004,.001],.0001,.0005),
        sample("vertex variable stationary hit",T,[-.0003,-.0004,-.001],[-.0003,-.0004,.001],.00035,.00075),
        sample("edge variable stationary",T,[.0005,-.0003,-.001],[.0005,-.0003,.001],.0001,.0003),
        sample("edge interval clipping",T,[-.0005,-.0002,0.],[.0015,-.0002,0.],.0001,.0001),
        sample("positive radius slope exceeds speed",T,[-.0003,-.0004,.0002],[-.0003,-.0004,.0003],.0001,.0008),
        sample("negative radius slope exceeds speed",T,[-.0003,-.0004,.0002],[-.0003,-.0004,.0003],.0008,.0001),
        sample("zero motion growing radius",T,[.0002,.0002,.0001],[.0002,.0002,.0001],.00005,.0002),
    ]
    expected=["collision","collision","safe","collision","safe","safe","collision","collision","collision"]
    assert [x["tag"] for x in cases]==expected
    assert max(abs(x["computed_um"]-x["oracle_um"]) for x in cases)<1e-6
    band=[]
    for off in (-.11,-.10,-.05,0.,.05,.10,.11):
        height=.00005+off*1e-6
        band.append(sample("nominal band "+str(off),T,[.0002,.0002,height],
                           [.0003,.0002,height],.00005,.00005))
    assert [band[i]["tag"] for i in (0,2,3,4,6)]==["collision","uncertain","uncertain","uncertain","safe"]

    rng=np.random.default_rng(20261225)
    max_over=-1.; max_abs=0.; wrong=0
    for i in range(32):
        tri=rng.normal(size=(3,3))*.001
        p=rng.normal(size=3)*.002; q=rng.normal(size=3)*.002
        r0,r1=rng.uniform(.000005,.001,2)
        got,t,_=dut.feature_clearance(tri[None],p,q,r0,r1)
        true=scalar_oracle(tri,p,q,r0,r1)
        max_over=max(max_over,float(got[0]-true));max_abs=max(max_abs,abs(float(got[0]-true)))
        verdict=make(tri[None]).span(p,q,r0,r1)[0]
        wrong+=int(verdict=="safe" and true<=EPS or verdict=="collision" and true>=-EPS)
    assert wrong==0 and max_abs<1e-10

    # Degenerate candidate inside the AABB but clearly off the finite line.
    line=np.array([[[0.,0.,0.],[.001,.001,0.],[.0005,.0005,0.]]])
    deg_clear=make(line).span(np.array([.0005,.0002,0.]),np.array([.0006,.0002,0.]),.00005,.00005)
    deg_hit=make(line).span(np.array([.0005,.00051,0.]),np.array([.0006,.00061,0.]),.00005,.00005)
    assert deg_clear[0]=="uncertain" and deg_hit[0]=="collision"
    # A triangle can intersect the swept envelope only in the middle.
    two=np.array([[[.00049,-.00001,0.],[.00051,-.00001,0.],[.0005,.00001,0.]],
                  [[3.,3.,3.],[3.001,3.,3.],[3.,3.001,3.]]])
    middle=make(two).span(np.array([0.,0.,.00001]),np.array([.001,0.,.00001]),.000015,.000015)
    assert middle[0]=="collision"
    sliver=np.array([[[0.,0.,0.],[.001,0.,0.],[.0005,1.01e-11,0.]]])
    sliver_tag=make(sliver).span(np.array([.0005,5e-12,.00003]),np.array([.0005,5e-12,.00003]),.00003,.00003)
    assert sliver_tag[0]=="uncertain"

    # Synthetic known outward normal and finite triangle, no generated body.
    class PlaneProxy:
        def gap(self,x):
            return np.array([0.,0.,1.]),float(x[2]),float(distance(x,T))
    tri=make(T[None]);r=np.array([.000025,.000025,.00002])
    # A 5um first segment starts on source interior and travels 1um along
    # the actual source surface before exiting its edge, then away.
    p=np.array([[.000001,.0002,0.],[-.000004,.0002,0.],[-.000004,.0002,.00012]])
    coplanar=dut.inspect_continuous(tri,PlaneProxy(),p,r,np.arange(3),np.array([0.,0.,1.]))
    # Actual first segment starts 0.3um on the wrong side then intersects
    # its source plane. Reported root storage rounding is NOT strict clear.
    p2=np.array([[.0002,.0002,-.3e-6],[.0002,.0002,.00012],[.0002,.0002,.0002]])
    rounding=dut.inspect_continuous(tri,PlaneProxy(),p2,r,np.arange(3),np.array([0.,0.,1.]))

    def invalid(p,q,r0,r1):
        try:
            return tri.span(np.array(p),np.array(q),r0,r1)[0]
        except (ValueError,TypeError):
            return "rejected"
    nan_tag=invalid([float("nan"),0.,0.],[0.,0.,0.],.000025,.000025)
    negative_tag=invalid([.0002,.0002,0.],[.0003,.0002,0.],-.00003,-.00003)
    faults={
        "first_source_coplanar_missed": reports_no_centerline_problem(coplanar) and no_exposed_radius_problem(coplanar),
        "outbound_storage_crossing_unvetoed_by_recorded_strict_fields":
            bool(rounding["root_storage_crossings_um"]) and reports_no_centerline_problem(rounding)
            and no_exposed_radius_problem(rounding),
        "nonfinite_input_safe":nan_tag=="safe",
        "negative_radius_safe":negative_tag=="safe",
    }
    print(json.dumps({"cases":cases,"nominal_eps_band":band,
        "random32":{"max_over_um":max_over*1e6,"max_abs_um":max_abs*1e6,"wrong":wrong},
        "degen_clear":deg_clear,"degen_hit":deg_hit,"middle":middle,"sliver":sliver_tag,
        "coplanar_source_first_5um":coplanar,"root_storage_outbound_0p3um":rounding,
        "nan_input":nan_tag,"negative_radius":negative_tag,"strict_faults":faults},
        default=lambda x:x.item()))
    if any(faults.values()):
        raise SystemExit("HOLD: independently demonstrated strict contact/validation limitations")


if __name__ == "__main__":
    run()
