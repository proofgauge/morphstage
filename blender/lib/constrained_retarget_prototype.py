"""Constrained HOLD reference fit; independent diagnostic, not actor evaluation.

Solve fixed pelvis and explicit ankle pose by analytic two-segment reach,
geometry-defined knee hinge and bounded hip/ankle semantic twists.
No source angles/source timing clipped, missing toe ROM never certified.
"""
from __future__ import annotations
from dataclasses import dataclass
import math
import numpy as np
from .retarget_math_prototype import RetargetError, decode_semantic_angles, _rotation, _limits

EPS=1e-9
# Finite deterministic search; failure is not a proof of infeasibility.
TWIST_STEP_DEG=1.0
TWISTS=np.deg2rad(np.arange(-180.,180.,TWIST_STEP_DEG))

def unit(x):
    a=np.asarray(x,dtype=np.float64)
    if a.shape!=(3,) or not np.isfinite(a).all() or np.linalg.norm(a)<EPS:
        raise RetargetError("degenerate direction")
    return a/np.linalg.norm(a)

def axis_rotation(axis,angle):
    x,y,z=unit(axis)
    c,s=math.cos(angle),math.sin(angle)
    cross=np.array([[0.,-z,y],[z,0.,-x],[-y,x,0.]])
    n=np.array([x,y,z])
    return c*np.eye(3)+(1-c)*np.outer(n,n)+s*cross

def hinge_reach_angles(upper,lower,axis,distance,limits):
    """All roots of |upper+R(axis,theta)lower|=distance in flex ROM.

    Only bounded floating error of inverse trig may be round-tripped;
    no source angle is clipped or projected into ROM.
    """
    u,v,n=map(lambda x:np.asarray(x,dtype=np.float64),(upper,lower,axis))
    if (u.shape!=(3,) or v.shape!=(3,) or not np.isfinite(u).all()
        or not np.isfinite(v).all() or min(np.linalg.norm(u),np.linalg.norm(v))<EPS
        or not math.isfinite(distance) or distance<0):
        raise RetargetError("invalid segment reach")
    n=unit(n)
    if (len(limits)!=2 or not all(math.isfinite(x) for x in limits)
        or not 0<=limits[0]<=limits[1]<=180.):
        raise RetargetError("invalid knee flex interval")
    parallel=n*(n@v); perp=v-parallel
    base=u@u+v@v+2*(u@parallel)
    a,b=2*(u@perp),2*(u@np.cross(n,v))
    amp=math.hypot(a,b)
    if amp<EPS:
        raise RetargetError("degenerate hinge reach")
    cosine=(distance*distance-base)/amp
    if cosine < -1.-EPS or cosine>1.+EPS:
        return ()
    off=math.acos(min(1.,max(-1.,cosine)))
    phase=math.atan2(b,a)
    lo,hi=map(math.radians,limits)
    candidates=[]
    for raw in (phase-off,phase+off):
        for k in (-1,0,1):
            t=raw+k*math.tau
            # Existing ROM boundaries are exact. Allow only roundoff
            # when the rechecked geometric residual is also numerical.
            if lo-EPS<=t<=hi+EPS:
                t=min(hi,max(lo,t))
                if abs(np.linalg.norm(u+axis_rotation(n,t)@v)-distance)<=EPS:
                    if not any(abs(t-other)<EPS for other in candidates):
                        candidates.append(t)
    return tuple(sorted(candidates))

def align_vectors(source,target):
    """Shortest proper rotation; deterministic antipodal choice."""
    a,b=unit(source),unit(target)
    c=float(a@b); cross=np.cross(a,b); s=float(np.linalg.norm(cross))
    if s<EPS:
        if c>0:return np.eye(3)
        basis=np.eye(3)[np.argmin(np.abs(a))]
        return axis_rotation(np.cross(a,basis),math.pi)
    return axis_rotation(cross,math.atan2(s,c))

def rotation_distance(a,b):
    """Geodesic SO(3) deviation radians."""
    return math.acos(float(np.clip((np.trace(a.T@b)-1.)/2.,-1.,1.)))

@dataclass(frozen=True)
class LegCandidate:
    hip_rotation: np.ndarray
    knee_rotation: np.ndarray
    foot_rotation: np.ndarray
    knee_flex_deg: float
    semantic_hip: tuple[float,float,float]
    semantic_foot: tuple[float,float,float]
    twist_rad: float
    ankle_error_m: float
    source_deviation_rad: tuple[float,float,float]

def _semantic_tuple(name,r,rom):
    decoded=decode_semantic_angles(name,r,rom)
    return (decoded.flex,decoded.yaw,decoded.roll)

def fit_leg_candidates(side, upper, lower, axis, pelvis_rotation,
                       world_hip, world_ankle, world_foot_rotation,
                       source_local, rom):
    """Finite candidates exact in ankle kinematics, existing ROM throughout.

    A declared geometry hinge replaces only the unavailable world-X knee
    representation; no knee yaw/roll variables. Source rotations are a soft
    orientation reference, not values copied then silently clamped.
    """
    if side not in ("left","right"):raise RetargetError("invalid side")
    p=_rotation(pelvis_rotation,"pelvis")
    w=_rotation(world_foot_rotation,"desired foot")
    hip=np.asarray(world_hip,dtype=np.float64);ankle=np.asarray(world_ankle,dtype=np.float64)
    if hip.shape!=(3,) or ankle.shape!=(3,) or not np.isfinite(hip).all() or not np.isfinite(ankle).all():
        raise RetargetError("invalid desired pivots")
    src=[_rotation(r,"source preference") for r in source_local]
    delta=p.T@(ankle-hip)
    limits=_limits(rom,side+"_knee")[0]
    roots=hinge_reach_angles(upper,lower,axis,float(np.linalg.norm(delta)),limits)
    candidates=[]
    for angle in roots:
        knee=axis_rotation(axis,angle)
        d=upper+knee@lower
        initial=align_vectors(src[0]@d,delta)@src[0]
        for twist in TWISTS:
            r=axis_rotation(delta,float(twist))@initial
            foot=(p@r@knee).T@w
            try:
                sh=_semantic_tuple(side+"_leg",r,rom)
                sf=_semantic_tuple(side+"_foot",foot,rom)
            except RetargetError:
                continue
            residual=float(np.linalg.norm(hip+p@r@d-ankle))
            if residual>2e-8:raise RetargetError("internal ankle reconstruction error")
            candidates.append(LegCandidate(r,knee,foot,math.degrees(angle),sh,sf,float(twist),residual,
                tuple(rotation_distance(a,b) for a,b in zip((r,knee,foot),src,strict=True))))
    return candidates,len(roots)

def choose_continuous(candidates_by_frame,dt):
    """Deterministic DP with explicit soft orientation + angular rate cost.

    One sample per original source frame; no skipped or interpolated samples.
    This minimizes a finite lattice objective, not global continuous optimum.
    Hard ROM/reach already enforced per candidate. No motion acceptance here.
    """
    if not math.isfinite(dt) or dt<=0 or not candidates_by_frame or any(not x for x in candidates_by_frame):
        raise RetargetError("incomplete constrained sequence")
    costs=np.array([sum(x*x for x in c.source_deviation_rad) for c in candidates_by_frame[0]])
    back=[]
    for old,new in zip(candidates_by_frame,candidates_by_frame[1:]):
        # Equivalent chordal change in local matrices; avoids Euler branch
        # wrap. Actual angular velocities and source deviation reported apart.
        a=np.array([[c.hip_rotation,c.knee_rotation,c.foot_rotation] for c in old])
        b=np.array([[c.hip_rotation,c.knee_rotation,c.foot_rotation] for c in new])
        trace=np.einsum('aijk,bijk->ab',a,b)
        smooth=np.maximum(0.,18.-2.*trace)
        # 0.03 s continuity scale independent of sample interval.
        total=costs[:,None]+(.03/dt)**2*smooth
        predecessor=np.argmin(total,axis=0)
        costs=total[predecessor,np.arange(len(new))]+np.array([sum(x*x for x in c.source_deviation_rad) for c in new])
        back.append(predecessor)
    idx=int(np.argmin(costs)); out=[candidates_by_frame[-1][idx]]
    for k in range(len(back)-1,-1,-1):
        idx=int(back[k][idx]); out.append(candidates_by_frame[k][idx])
    return tuple(reversed(out))

def smooth_nonnegative_envelope(lower,dt,time_scale=.05):
    """Unique finite convex fit above measured required lift.

    Minimize ||x||² + (tau/dt)^4||D²x||² + (tau/dt)^6||D³x||²,
    x >= lower >= 0. No phase shift or change to source timestamps.
    Small deterministic active-set box solver with KKT validation. Only
    diagnostic envelope; later actual FK/LBS must recheck physical clearance.
    """
    lo=np.asarray(lower,dtype=np.float64)
    if (lo.ndim!=1 or not 4<=len(lo)<=512 or not np.isfinite(lo).all()
        or np.any(lo<0) or not math.isfinite(dt) or dt<=0
        or not math.isfinite(time_scale) or time_scale<=0 or time_scale/dt>100.):
        raise RetargetError("invalid smooth lift problem")
    n=len(lo);I=np.eye(n)
    d2=np.diff(I,n=2,axis=0);d3=np.diff(I,n=3,axis=0)
    a=time_scale/dt
    H=I+a**4*(d2.T@d2)+a**6*(d3.T@d3)
    x=lo.copy();active=np.ones(n,dtype=bool)
    tol=1e-8
    for _ in range(8*n+8):
        free=~active
        if np.any(free):
            target=x.copy()
            target[active]=lo[active]
            target[free]=np.linalg.solve(H[np.ix_(free,free)],-H[np.ix_(free,active)]@lo[active])
            if np.any(target[free]<lo[free]-EPS):
                # Feasible line search, add blocking lower bound(s).
                step=target-x
                blocked=free & (step<0.) & (target<lo-EPS)
                alpha=float(np.min((lo[blocked]-x[blocked])/step[blocked]))
                if not 0<=alpha<=1+EPS:raise RetargetError("smooth active-set lost feasibility")
                x=x+alpha*step
                hit=blocked & (x<=lo+EPS)
                if not np.any(hit):raise RetargetError("smooth active-set no blocking bound")
                active|=hit;x[hit]=lo[hit]
                continue
            x=target
        grad=H@x
        choices=np.flatnonzero(active & (grad < -tol))
        if not len(choices):
            if np.min(x-lo)<-EPS or (np.any(free) and np.max(np.abs(grad[free]))>tol):
                raise RetargetError("smooth lift KKT failure")
            return x
        i=int(choices[np.argmin(grad[choices])])
        active[i]=False
    raise RetargetError("smooth lift finite iteration limit")

def fit_observed_pitch(samples,dt,time_scale=.05):
    """Constrained source-angle preference fit with exact endpoint/extent.

    Keep source sample times and both endpoint angles. Minimize squared
    angle departure + scaled second/third differences in radians. Reject
    if the unconstrained interior solution leaves the observed angle range.
    No fabricated phase, clipping, new ROM or per-frame arbitrary angles.
    """
    y=np.asarray(samples,dtype=np.float64)
    if (y.ndim!=1 or not 4<=len(y)<=512 or not np.isfinite(y).all()
        or not math.isfinite(dt) or dt<=0 or not math.isfinite(time_scale)
        or time_scale<=0 or time_scale/dt>100.):
        raise RetargetError("invalid pitch fit problem")
    I=np.eye(len(y));d2=np.diff(I,n=2,axis=0);d3=np.diff(I,n=3,axis=0);a=time_scale/dt
    H=I+a**4*d2.T@d2+a**6*d3.T@d3
    interior=np.arange(1,len(y)-1);edges=np.array([0,len(y)-1])
    x=y.copy()
    x[interior]=np.linalg.solve(H[np.ix_(interior,interior)],y[interior]-H[np.ix_(interior,edges)]@y[edges])
    if not np.isfinite(x).all() or x.min()<y.min()-EPS or x.max()>y.max()+EPS:
        raise RetargetError("pitch fit left observed extent")
    grad=H@x-y
    if np.max(np.abs(grad[interior]))>1e-7:
        raise RetargetError("pitch fit linear-system residual")
    return x
