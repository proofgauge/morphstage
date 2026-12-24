"""Offline true-triangle scalp strand contact refinement (Blender only).

The prior nearest-vertex normal proxy is retained, not replaced. This stage
uses actual posed skin triangle BVH queries and straight control-segment rays.
Three interior radius samples provide a capsule *proxy*, not a continuous
smoothed finite-radius curve or body/cloth collision proof.
"""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np

from .hair_rest_comb import HeadSurface
from .hair_strands import StrandBundle, POINTS_PER_STRAND

SEARCH_M=.024
MARGIN_M=.00008
ROOT_RAY_EPS_M=.00001
MAX_STEP_M=.004
MAX_TOTAL_OFFSET_M=.008
MAX_ITERATIONS=8


@dataclass
class Counts:
    controls: int=0
    root_departure: int=0
    root_segments: int=0
    other_segments: int=0
    radius_samples: int=0

    def total(self):
        return self.controls+self.root_departure+self.root_segments+self.other_segments+self.radius_samples

    def add(self,other):
        for key in ("controls","root_departure","root_segments","other_segments","radius_samples"):
            setattr(self,key,getattr(self,key)+getattr(other,key))

    def dict(self):
        return {key:getattr(self,key) for key in ("controls","root_departure","root_segments","other_segments","radius_samples")}


@dataclass(frozen=True)
class TriangleContactResult:
    bundle: StrandBundle
    checked_strands: int
    requested_strands: int
    initially: Counts
    remaining: Counts
    changed_strands: int
    failed_routes: int
    local_proxy_failures: int
    arc_guard_failures: int
    kink_guard_failures: int
    displacement_guard_failures: int
    arc_min_ratio: float
    arc_max_ratio: float
    max_displacement_m: float
    min_signed_control_gap_m: float | None

    @property
    def accepted(self):
        return (self.checked_strands==self.requested_strands and self.remaining.total()==0 and self.failed_routes==0
                and self.local_proxy_failures==0 and self.arc_guard_failures==0
                and self.kink_guard_failures==0 and self.displacement_guard_failures==0)


class TriangleSurface:
    def __init__(self,asset,posed):
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        self.Vector=Vector
        mask=np.asarray(asset["masks"]["skin"],bool)&np.asarray(asset["masks"]["head"],bool)
        f=np.asarray(asset["indices"],dtype=np.int64).reshape(-1,3)
        f=f[mask[f].all(axis=1)]
        if not len(f):
            raise ValueError("Missing actual head-skin triangles")
        self.tree=BVHTree.FromPolygons(np.asarray(posed).tolist(),f.tolist(),all_triangles=True,epsilon=0.)
        self.faces=f

    def gap(self,p):
        point=self.Vector(p)
        co,n,_ix,distance=self.tree.find_nearest(point,SEARCH_M)
        if co is None:
            return None,float("inf"),SEARCH_M
        return np.array(n,dtype=np.float64),float((point-co).dot(n)),float(distance)

    def segment(self,p,q,is_root):
        delta=np.asarray(q)-p
        length=float(np.linalg.norm(delta))
        if length<=1e-8:
            return None,None,length
        direction=delta/length
        eps=min(ROOT_RAY_EPS_M if is_root else 1e-7,length*.01)
        co,n,_ix,distance=self.tree.ray_cast(self.Vector(p+direction*eps),self.Vector(direction),length-eps)
        if co is None:
            return None,None,length
        u=min(1.,max(0.,(float(distance)+eps)/length))
        return np.array(n,dtype=np.float64),u,length


def _limit(v,limit=MAX_STEP_M):
    norm=float(np.linalg.norm(v))
    return v*min(1.,limit/max(norm,1e-12))


def _push_pair(delta,k,u,normal,depth):
    """Weighted correction of a segment point, with root inverse mass zero."""
    a=0. if k==0 else 1.-u
    b=u
    den=a*a+b*b
    if den<=1e-10:
        return
    change=normal*depth/den
    if k>0:
        delta[k]+=_limit(change*a)
    delta[k+1]+=_limit(change*b)


def inspect_strand(surface,points,radii,root_normal,*,capsule=True):
    counts=Counts()
    delta=np.zeros_like(points,dtype=np.float64)
    distance=np.full(len(points),SEARCH_M)
    minimum=float("inf")
    # Root touches its own source surface by design. Root shaft emergence
    # direction is nevertheless outward, and the remainder ray is checked.
    emergence=float(np.dot(points[1]-points[0],root_normal))
    if emergence< -1e-7:
        counts.root_departure+=1
        delta[1]+=root_normal*(-emergence+max(float(radii[0])*.25,.00002))
    for k in range(1,len(points)):
        n,gap,d=surface.gap(points[k])
        distance[k]=d
        if n is None:
            continue
        minimum=min(minimum,gap)
        if gap<float(radii[k]):
            counts.controls+=1
            delta[k]+=_limit(n*(float(radii[k])+MARGIN_M-gap))
    for k in range(len(points)-1):
        p,q=points[k],points[k+1]
        length=float(np.linalg.norm(q-p))
        max_radius=float(max(radii[k],radii[k+1]))
        # Distance-to-surface is 1-Lipschitz; endpoints very far from the
        # surface can rule out a nearby capsule/segment entirely.
        if k>0 and min(distance[k],distance[k+1])>length*.5+max_radius:
            continue
        n,u,_=surface.segment(p,q,k==0)
        if n is not None:
            if k==0:
                counts.root_segments+=1
            else:
                counts.other_segments+=1
            radius=float((1.-u)*radii[k]+u*radii[k+1])
            # Crossings need clearance beyond the hit plane; a bounded
            # geometric push, followed by actual ray rechecking.
            _push_pair(delta,k,u,n,max(.00045,radius+MARGIN_M))
            if k==0:
                delta[1]+=_limit(root_normal*.0003)
        if capsule:
            for u in (.25,.5,.75):
                # A root shaft is intentionally anchored in the skin within
                # two root radii. Do not exempt millimetre-scale re-entry.
                if k==0 and u*length<=2.*float(radii[0]):
                    continue
                point=p+(q-p)*u
                n,gap,_d=surface.gap(point)
                radius=float((1.-u)*radii[k]+u*radii[k+1])
                if n is not None and gap<radius:
                    counts.radius_samples+=1
                    _push_pair(delta,k,u,n,radius+MARGIN_M-gap)
    return counts,delta,minimum


def _smooth_delta(delta):
    """Small neighbouring displacement avoids introducing an isolated kink."""
    out=delta.copy()
    out[2:]+=.20*delta[1:-1]
    out[1:-1]+=.20*delta[2:]
    out[0]=0.
    n=np.linalg.norm(out,axis=1)
    return out*np.minimum(1.,MAX_STEP_M/np.maximum(n,1e-12))[:,None]


def _arc(p):
    return float(np.linalg.norm(np.diff(p,axis=0),axis=1).sum())


def _turns(p):
    d=np.diff(p,axis=0)
    n=np.linalg.norm(d,axis=1)
    q=d/np.maximum(n,1e-12)[:,None]
    return np.arccos(np.clip(np.sum(q[:-1]*q[1:],axis=1),-1.,1.))


def _unit(v):
    v=np.asarray(v,dtype=np.float64)
    n=float(np.linalg.norm(v))
    return v/n if n>1e-10 else None


def _safe_segment(surface,proxy,p,q,r0,r1,root_normal,is_root):
    length=float(np.linalg.norm(q-p))
    if is_root and float(np.dot(q-p,root_normal))<0.:
        return False
    n,gap,d=surface.gap(q)
    if n is not None and gap<r1+.000002:
        return False
    n,_u,_L=surface.segment(p,q,is_root)
    if n is not None:
        return False
    for u in (.25,.5,.75):
        if is_root and u*length<=2.*r0:
            continue
        n,gap,_d=surface.gap(p+(q-p)*u)
        if n is not None and gap<(1.-u)*r0+u*r1+.000002:
            return False
    hit=proxy.query(np.asarray(q).reshape(1,3))
    return not bool(hit.near[0] and hit.signed[0]<r1+.000002)


def _directions(surface,p,old_q,old_dir,prev,root_normal):
    candidates=[]
    seen=set()
    def add(v):
        v=_unit(v)
        if v is None:
            return
        key=tuple(np.round(v,4))
        if key not in seen:
            seen.add(key);candidates.append(v)
    target=_unit(old_q-p)
    add(old_dir)
    if target is not None:add(target)
    if prev is not None:add(prev)
    normals=[root_normal]
    n,_gap,_dist=surface.gap(p)
    if n is not None:normals.insert(0,n)
    n,_u,_d=surface.segment(p,old_q,False)
    if n is not None:normals.insert(0,n)
    for n in normals:
        n=_unit(n)
        if n is None:continue
        add(n)
        for d in (old_dir,target,prev):
            if d is None:continue
            tangent=_unit(d-n*np.dot(d,n))
            if tangent is None:
                continue
            side=_unit(np.cross(n,tangent))
            for theta in (0.,15.,-15.,30.,-30.,60.,-60.,90.,-90.):
                a=np.deg2rad(theta)
                t=tangent*np.cos(a)+side*np.sin(a)
                for lift in (0.,.18,.4,.75,1.2,2.):
                    add(t+n*lift)
    return candidates


def _reroute_strand(surface,proxy,old,radii,root_normal):
    segments=np.diff(old,axis=0)
    lengths=np.linalg.norm(segments,axis=1)
    if np.any(lengths<=1e-8):
        return None
    dirs=segments/lengths[:,None]
    old_turns=_turns(old)
    # Beam stores only paths at original fixed segment lengths. Strongly
    # prefer original shape and reject newly introduced sharp folding.
    beam=[(0.,[old[0]],None)]
    for k,length in enumerate(lengths):
        next_paths=[]
        for cost,path,prev in beam:
            p=path[-1]
            # Ordering cheaply evaluates shape before expensive BVH checks.
            options=[]
            for d in _directions(surface,p,old[k+1],dirs[k],prev,root_normal):
                # Verify the *actual* Blender float32 control positions,
                # not a temporary double path that may become unsafe on cast.
                q=np.asarray(p+d*length,dtype=np.float32).astype(np.float64)
                actual_direction=_unit(q-p)
                if actual_direction is None:continue
                d=actual_direction
                displacement=float(np.linalg.norm(q-old[k+1]))
                if displacement>MAX_TOTAL_OFFSET_M:continue
                if prev is None:
                    turn_cost=0.
                else:
                    turn=float(np.arccos(np.clip(np.dot(prev,d),-1.,1.)))
                    if turn>np.deg2rad(100.) and turn-old_turns[k-1]>np.deg2rad(30.):
                        continue
                    turn_cost=.45*(1.-float(np.dot(prev,d)))
                score=cost+(displacement/max(length,.0015))**2+.24*(1.-float(np.dot(d,dirs[k])))+turn_cost
                options.append((score,q,d))
            options.sort(key=lambda a:a[0])
            found=0
            for score,q,d in options:
                if _safe_segment(surface,proxy,p,q,float(radii[k]),float(radii[k+1]),root_normal,k==0):
                    next_paths.append((score,path+[q],d))
                    found+=1
                    if found>=4:break
        if not next_paths:return None
        next_paths.sort(key=lambda a:a[0])
        beam=next_paths[:4]
    return np.asarray(beam[0][1],dtype=np.float32)


def correct_native_triangle_contact(asset,posed,bundle,*,max_strands=None):
    """Offline true triangle refinement; a prefix run is diagnostic only.

    Never lowers the old near-normal radius gate; after correcting the actual
    triangle/segment contact it rechecks modified control points against that
    proxy. Uncorrected/failed strands and length/kink violations are reported.
    """
    original=np.asarray(bundle.positions,dtype=np.float32)
    radii=np.asarray(bundle.radii,dtype=np.float32)
    if original.ndim!=3 or original.shape[1:]!=(POINTS_PER_STRAND,3) or radii.shape!=original.shape[:2]:
        raise ValueError("Invalid native scalp triangle-contact bundle")
    posed=np.asarray(posed,dtype=np.float64)
    b=bundle.binding
    requested=len(original)
    checked=requested if max_strands is None else min(requested,max(0,int(max_strands)))
    if not checked:
        raise ValueError("Triangle-contact diagnostic must check at least one strand")
    surface=TriangleSurface(asset,posed)
    proxy=HeadSurface(asset,posed,b.cap)
    # Exact native source-triangle departure normal at the barycentric root.
    tri=posed[b.cap[b.faces[b.root_faces[:checked]]]]
    normals=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    lens=np.linalg.norm(normals,axis=1)
    if np.any(lens<=1e-12):
        raise ValueError("Collapsed native root triangle")
    normals/=lens[:,None]
    points=original.copy()
    initial=Counts()
    finals={}
    min_gaps={}
    changed=np.zeros(checked,bool)
    failed_routes=0
    for i in range(checked):
        q=points[i].astype(np.float64)
        radius=radii[i]
        counts,_delta,minimum=inspect_strand(surface,q,radius,normals[i])
        initial.add(counts)
        if not counts.total():
            finals[i]=counts;min_gaps[i]=minimum
            continue
        fixed=_reroute_strand(surface,proxy,q,radius,normals[i])
        if fixed is None:
            failed_routes+=1
            finals[i]=counts;min_gaps[i]=minimum
            continue
        changed[i]=True
        points[i]=fixed
    ids=np.flatnonzero(changed)
    # Actual float32 geometry after *all* corrections is rechecked. Only the
    # modified strands changed from the initial exact pass.
    for i in ids:
        counts,_d,minimum=inspect_strand(surface,points[i].astype(np.float64),radii[i],normals[i])
        finals[i]=counts;min_gaps[i]=minimum
    remaining=Counts()
    for value in finals.values():
        remaining.add(value)
    proxy_bad=0
    if len(ids):
        hit=proxy.query(points[ids,1:].reshape(-1,3))
        proxy_bad=int(np.count_nonzero(hit.near&(hit.signed<radii[ids,1:].reshape(-1))))
    ratios=[]
    kink_bad=0
    disp_bad=0
    max_displacement=0.
    for i in ids:
        old=original[i].astype(np.float64)
        new=points[i].astype(np.float64)
        ratios.append(_arc(new)/max(_arc(old),1e-9))
        disp=float(np.linalg.norm(new-old,axis=1).max())
        max_displacement=max(max_displacement,disp)
        disp_bad+=int(disp>MAX_TOTAL_OFFSET_M+1e-6)
        oldturn,newturn=_turns(old),_turns(new)
        kink_bad+=int(np.any((newturn>np.deg2rad(100.))&(newturn-oldturn>np.deg2rad(30.))))
        kink_bad+=int(np.any(np.linalg.norm(np.diff(new,axis=0),axis=1)<=1e-8))
    if not np.array_equal(points[:,0],original[:,0]):
        raise ValueError("Exact triangle correction moved a native hair root")
    ratios=np.asarray([1.,*ratios])
    finite=[x for x in min_gaps.values() if np.isfinite(x)]
    result=StrandBundle(points,bundle.radii,bundle.binding,bundle.guide_count)
    return TriangleContactResult(result,checked,requested,initial,remaining,len(ids),failed_routes,proxy_bad,
        int(np.count_nonzero((ratios<.90)|(ratios>1.18))),kink_bad,disp_bad,
        float(ratios.min()),float(ratios.max()),max_displacement,min(finite) if finite else None)
