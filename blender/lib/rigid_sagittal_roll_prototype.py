"""Rigid sagittal no-slip rolling geometry (not articulated cloth or foot).

Fixed yaw and source-time pitch. Continuous pivot events from actual
sagittal convex hull vertices, not nearest-point re-anchoring per frame.
No force/GRF, toe articulation, body or gait accepted here.
"""
from __future__ import annotations
from dataclasses import dataclass
import math
import numpy as np
from .retarget_math_prototype import RetargetError, _rotation
from .constrained_retarget_prototype import axis_rotation

def sagittal_hull(points):
    q=np.asarray(points,dtype=np.float64)
    if q.ndim!=2 or q.shape[1]!=3 or not 3<=len(q)<=50_000 or not np.isfinite(q).all():
        raise RetargetError("invalid rolling foot point set")
    # Sort z,y then stable material index. Duplicate projection keeps first.
    unique=[]
    for i in sorted(range(len(q)),key=lambda i:(q[i,2],q[i,1],i)):
        zy=(float(q[i,2]),float(q[i,1]))
        if unique and unique[-1][0]==zy:continue
        unique.append((zy,i))
    if len(unique)<3:raise RetargetError("degenerate sagittal hull")
    def cross(a,b,c):
        (x,y),(u,v),(s,t)=a[0],b[0],c[0]
        return (u-x)*(t-y)-(v-y)*(s-x)
    def half(items):
        out=[]
        for x in items:
            while len(out)>1 and cross(out[-2],out[-1],x)<=0:out.pop()
            out.append(x)
        return out
    h=half(unique)[:-1]+half(unique[::-1])[:-1]
    if len(h)<3:raise RetargetError("collinear rolling foot")
    return np.array([i for _,i in h],dtype=np.int64)

def _support(points,pitch):
    # y component of Rx(pitch) q; fixed yaw has no vertical effect.
    vertical=math.cos(pitch)*points[:,1]-math.sin(pitch)*points[:,2]
    return int(np.argmin(vertical)),float(vertical.min())

def initial_pivot(points,pitch):
    return _support(np.asarray(points,dtype=np.float64),float(pitch))[0]

@dataclass(frozen=True)
class RollingPlan:
    ankle: np.ndarray
    rotation: np.ndarray
    pivot: np.ndarray
    floor_error_max_m: float
    segment_anchor_error_max_m: float
    pivot_switches: int
    hull_vertices: int
    pitch_breakpoints: int

def rigid_sagittal_roll(points,pitch,flat_yaw,anchor,floor):
    """Exact rigid no-slip support transitions on a flat plane.

    The first minimum-height material point is anchored at the supplied
    world location. Between angles integrate rigid rotation about the
    current actual lower-hull point. Switch only at analytic equal-height
    events; no new arbitrary translation or closest-point re-anchoring.
    Plane min and fixed pivot invariants rechecked at every sub-event.
    """
    q=np.asarray(points,dtype=np.float64)
    hull=sagittal_hull(q)
    alpha=np.asarray(pitch,dtype=np.float64)
    yaw=_rotation(flat_yaw,"fixed rolling yaw")
    pin=np.asarray(anchor,dtype=np.float64)
    if (alpha.ndim!=1 or not 2<=len(alpha)<=4096 or not np.isfinite(alpha).all()
        or np.max(np.abs(alpha))>math.pi/2 or np.ptp(alpha)>math.pi/2
        or pin.shape!=(3,) or not np.isfinite(pin).all() or not math.isfinite(floor)
        or abs(pin[1]-floor)>1e-10 or np.max(np.abs(yaw[1]-[0.,1.,0.]))>1e-8):
        raise RetargetError("invalid planar rolling trajectory")
    # All lower convex-hull switch events occur at adjacent equality.
    breaks=[]
    for a,b in zip(hull,np.roll(hull,-1),strict=True):
        d=q[b]-q[a]
        base=math.atan2(float(d[1]),float(d[2]))
        for k in (-1,0,1):
            t=base+k*math.pi
            if alpha.min()<t<alpha.max():breaks.append(t)
    breaks=sorted(set(breaks))
    def R(a):return yaw@axis_rotation([1.,0.,0.],float(a))
    first=initial_pivot(q,alpha[0])
    rot=R(alpha[0])
    ankle=pin-rot@q[first]
    positions=[ankle.copy()];rotations=[rot];pivots=[first]
    max_floor=0.;max_anchor=0.;switch_count=0;last_pivot=first
    for a,b in zip(alpha,alpha[1:]):
        # Need no integration or re-anchoring for constant orientation.
        inside=[t for t in breaks if min(a,b)<t<max(a,b)]
        path=[a]+(inside if b>a else inside[::-1])+[b]
        for x,y in zip(path,path[1:]):
            if abs(x-y)<1e-15:continue
            ix,_=_support(q,(x+y)/2.)
            rx,ry=R(x),R(y)
            old_anchor=ankle+rx@q[ix]
            if abs(old_anchor[1]-floor)>1e-8:
                raise RetargetError("roll switch occurred away from floor")
            ankle=old_anchor-ry@q[ix]
            now=ankle+ry@q[ix]
            max_anchor=max(max_anchor,float(np.linalg.norm(now-old_anchor)))
            min_floor=float(np.min((q@ry.T+ankle)[:,1])-floor)
            max_floor=max(max_floor,abs(min_floor))
            if abs(min_floor)>1e-8:raise RetargetError("roll envelope floor residual")
            if ix!=last_pivot:switch_count+=1;last_pivot=ix
        rot=R(b)
        index,_=_support(q,b)
        floor_error=float(np.min((q@rot.T+ankle)[:,1])-floor)
        if abs(floor_error)>1e-8:raise RetargetError("sample floor residual")
        max_floor=max(max_floor,abs(floor_error));positions.append(ankle.copy())
        rotations.append(rot);pivots.append(index)
    return RollingPlan(np.asarray(positions),np.asarray(rotations),np.asarray(pivots),
                       max_floor,max_anchor,switch_count,len(hull),len(breaks))
