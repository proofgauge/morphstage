"""Research-only finite world fixation and eye/head timing. No runtime import."""
from __future__ import annotations
import math
import numpy as np

AMPLITUDE=8.0
RANGE_M=4.0
SACCADE_START=.10
SACCADE_SECONDS=(24.7+2.8*AMPLITUDE)/1000.
HEAD_START=.12
HEAD_SECONDS=.40
HEAD_YAW=4.0
END=.65
P=1.2
# Harwood et al 1999 mean duration/amplitude, observed Q band, NOT
# a neural control fit. Ours raised-sine power position integral,
# C2 endpoints and no artificial dwell in the shift itself.
_X,_W=np.polynomial.legendre.leggauss(48)
_NORM=math.sqrt(math.pi)*math.gamma((P+1)/2)/(math.pi*math.gamma((P+2)/2))

def saccade_progress(t):
    if not math.isfinite(t):raise ValueError("Finite time required")
    u=(t-SACCADE_START)/SACCADE_SECONDS
    if u<=0:return 0.
    if u>=1:return 1.
    if u>.5:return 1.-_integral(1-u)
    return _integral(u)

def _integral(u):
    a=(_X+1)*u*.5
    return float((u*.5/_NORM)*np.sum(_W*np.sin(math.pi*a)**P))

def head_yaw(t):
    if not math.isfinite(t):raise ValueError("Finite time required")
    u=min(1.,max(0.,(t-HEAD_START)/HEAD_SECONDS))
    return HEAD_YAW*(u**3*(10+u*(-15+6*u)))

def unit(x):
    x=np.asarray(x,np.float64);n=np.linalg.norm(x)
    if x.shape!=(3,) or not np.isfinite(x).all() or n<1e-12:raise ValueError("Invalid finite 3D direction")
    return x/n

def angle(a,b):
    a=unit(a);b=unit(b)
    return math.degrees(math.atan2(np.linalg.norm(np.cross(a,b)),float(a@b)))

def ry(a):
    c,s=math.cos(a),math.sin(a)
    return np.array([[c,0,s],[0,1,0],[-s,0,c]],np.float64)

def rx(a):
    c,s=math.cos(a),math.sin(a)
    return np.array([[1,0,0],[0,c,-s],[0,s,c]],np.float64)

def gaze_point(t,origin,primary):
    origin=np.asarray(origin,np.float64)
    return origin+RANGE_M*(ry(math.radians(AMPLITUDE*saccade_progress(t)))@unit(primary))

def fit_center(v):
    v=np.asarray(v,np.float64);mid=v.mean(0);q=v-mid
    q2=np.sum(q*q,axis=1)
    return mid+np.linalg.lstsq(2*q,q2-q2.mean(),rcond=None)[0]

def solve_eye(axis,offset,pivot,parent,p):
    """Solve R_y(yaw) R_x(flex) to optical-axis proxy, zero torsion.
    Iterate actual pivot-center offset, not a fake target at infinity.
    No ROM clipping, fixed validation bounds are ours (not human limits).
    """
    axis=unit(axis);offset=np.asarray(offset,np.float64);pivot=np.asarray(pivot,np.float64)
    parent=np.asarray(parent,np.float64);p=np.asarray(p,np.float64)
    if parent.shape!=(3,3) or not np.isfinite(parent).all() or np.max(np.abs(parent.T@parent-np.eye(3)))>1e-5:
        raise ValueError("Invalid parent rigid rotation")
    if np.linalg.norm(p-pivot)<2.:raise ValueError("Only the distant fixed target research fixture")
    center=pivot+parent@offset
    for _ in range(4):
        d=unit(parent.T@(p-center))
        amp=math.hypot(axis[1],axis[2])
        if abs(d[1])>amp:raise ValueError("Unsupported no-roll aim")
        flex=math.atan2(axis[1],axis[2])-math.asin(d[1]/amp)
        q=rx(flex)@axis
        yaw=math.atan2(d[0],d[2])-math.atan2(q[0],q[2])
        local=ry(yaw)@rx(flex)
        center=pivot+parent@local@offset
    y,f=math.degrees(yaw),math.degrees(flex)
    if not (abs(y)<=10.5 and abs(f)<=3.):
        raise ValueError("Outside predeclared limited research orbital excursion")
    got=parent@local@axis
    if angle(got,p-center)>1e-5:
        raise ValueError("Finite gaze target solver did not converge")
    return y,f

def intersection(c,d,target):
    """Closest forward binocular optical-axis rays, not actual visual axis/fovea."""
    c=np.asarray(c,np.float64);u,v=map(unit,d)
    st=np.linalg.lstsq(np.stack((u,-v),1),c[1]-c[0],rcond=None)[0]
    p,q=c[0]+st[0]*u,c[1]+st[1]*v
    return dict(distance_m=float(np.linalg.norm(p-q)),
        target_error_m=float(np.linalg.norm((p+q)*.5-target)),depths=st.tolist(),
        vergence_deg=angle(u,v))
