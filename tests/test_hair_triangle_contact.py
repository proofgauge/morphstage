"""Experimental triangle-contact regression (synthetic surface; not GNM acceptance)."""
from pathlib import Path
import sys
from types import SimpleNamespace
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hair_triangle_contact import (Counts, inspect_strand,_reroute_strand,
                                      _arc,TriangleContactResult)

class PlaneSurface:
    n=np.array([0.,0.,1.])
    def gap(self,p):
        return self.n,float(p[2]),abs(float(p[2]))
    def segment(self,p,q,is_root):
        length=float(np.linalg.norm(q-p))
        # Root anchoring is intentional; an actual subsequent re-entry is not.
        if p[2]*q[2]<0.:
            u=float(p[2]/(p[2]-q[2]))
            return self.n,u,length
        return None,None,length

class PlaneProxy:
    def query(self,p):
        return SimpleNamespace(near=np.ones(len(p),bool),signed=p[:,2])

def test_fixed_length_route_preserves_root_and_checks_old_proxy():
    surface=PlaneSurface();proxy=PlaneProxy()
    q=np.array([[0.,0.,0.],[.001,0.,-.0003],[.002,0.,.0004],
                [.003,0.,.0008],[.004,0.,.001],[.005,0.,.001],
                [.006,0.,.001],[.007,0.,.001]],dtype=float)
    radii=np.linspace(.00004,.000008,len(q))
    counts,_delta,_gap=inspect_strand(surface,q,radii,surface.n)
    assert counts.root_departure==1 and counts.controls==1 and counts.other_segments==1
    fixed=_reroute_strand(surface,proxy,q,radii,surface.n)
    assert fixed is not None
    np.testing.assert_array_equal(fixed[0],q[0])
    np.testing.assert_allclose(np.linalg.norm(np.diff(fixed,axis=0),axis=1),
                               np.linalg.norm(np.diff(q,axis=0),axis=1),atol=5e-9)
    assert abs(_arc(fixed)-_arc(q))<1e-8
    counts,_delta,_gap=inspect_strand(surface,fixed.astype(float),radii,surface.n)
    assert counts.total()==0
    assert np.all(fixed[1:,2]>=radii[1:])

def test_prefix_or_failed_route_cannot_mean_accepted():
    common=dict(bundle=None,initially=Counts(),remaining=Counts(),
        changed_strands=0,local_proxy_failures=0,arc_guard_failures=0,
        kink_guard_failures=0,displacement_guard_failures=0,
        arc_min_ratio=1.,arc_max_ratio=1.,max_displacement_m=0.,
        min_signed_control_gap_m=None)
    assert not TriangleContactResult(checked_strands=8192,requested_strands=120000,failed_routes=0,**common).accepted
    assert not TriangleContactResult(checked_strands=120000,requested_strands=120000,failed_routes=1,**common).accepted
    assert TriangleContactResult(checked_strands=120000,requested_strands=120000,failed_routes=0,**common).accepted

def test_candidate_ray_checks_actual_float32_storage_points():
    class ActualStoragePlane(PlaneSurface):
        def segment(self,p,q,is_root):
            # Both endpoints must be precisely what the eventual native
            # float32 points will store. The segment itself is continuous.
            for point in (p,q):
                np.testing.assert_array_equal(np.asarray(point,dtype=np.float32).astype(float),point)
            return super().segment(p,q,is_root)
    surface=ActualStoragePlane();proxy=PlaneProxy()
    q=np.array([[0.,0.,0.],[.001,0.,-.0003],[.002,0.,.0004],
                [.003,0.,.0008],[.004,0.,.001],[.005,0.,.001],
                [.006,0.,.001],[.007,0.,.001]],dtype=np.float32).astype(float)
    fixed=_reroute_strand(surface,proxy,q,np.linspace(.00004,.000008,len(q)),surface.n)
    assert fixed is not None
    np.testing.assert_array_equal(fixed[0],q[0])
