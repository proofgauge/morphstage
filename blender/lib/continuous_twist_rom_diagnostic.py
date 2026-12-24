"""Continuous 1D ROM feasibility for exact analytic leg reach.

Every hard hip/ankle Euler bound becomes a linear trigonometric
inequality a+b*cos(t)+c*sin(t)>=0. Split at all analytic roots.
No coarse-grid false infeasibility, no widened limits.
"""
from __future__ import annotations
import math
import numpy as np
from .retarget_math_prototype import RetargetError, _limits, decode_semantic_angles
from .motion import SIGN
from .constrained_retarget_prototype import unit, axis_rotation, hinge_reach_angles, align_vectors

def _coefficients(side, h, f, rom):
    """h,f = (constant,cos,sin) coefficient arrays of 3x3 rotations."""
    rows=[]
    for joint,R in ((side+"_leg",h),(side+"_foot",f)):
        limits=_limits(rom,joint); signs=SIGN[joint]
        raw=[]
        for (lo,hi),sign in zip(limits,signs,strict=True):
            if abs(sign)!=1:raise RetargetError("unsupported twist semantic sign")
            raw.append(sorted((math.radians(lo*sign),math.radians(hi*sign))))
        # Principal Rz Ry Rx: flex atan2(r21,r22), roll atan2(r10,r00).
        # Each declared angular arc shorter than pi is the intersection
        # of two halfplanes on the sine/cosine argument vector.
        for (lo,hi),(y,x) in ((raw[0],(R[:,2,1],R[:,2,2])),
                              (raw[2],(R[:,1,0],R[:,0,0]))):
            if not (-math.pi<=lo<=hi<=math.pi and hi-lo<math.pi):
                raise RetargetError("non-principal angular arc")
            rows.extend((y*math.cos(lo)-x*math.sin(lo),
                         x*math.sin(hi)-y*math.cos(hi)))
        # Principal yaw = asin(-r20), strict interior excludes singularity.
        lo,hi=raw[1]
        if not -math.pi/2<lo<=hi<math.pi/2:
            raise RetargetError("yaw range includes singularity")
        rows.extend((-R[:,2,0]-np.array([math.sin(lo),0.,0.]),
                      R[:,2,0]+np.array([math.sin(hi),0.,0.])))
    return np.asarray(rows)

def trig_feasible_intervals(rows):
    """Return all closed interval/point candidates before exact decoder.

    A small numerical tolerance identifies roots/ties, not an acceptance
    relaxation: caller must reconstruct and run exact existing ROM decoder.
    """
    inequalities=np.asarray(rows,dtype=np.float64)
    if inequalities.ndim!=2 or inequalities.shape[1]!=3 or not np.isfinite(inequalities).all():
        raise RetargetError("invalid trig inequalities")
    cuts=[-math.pi,math.pi]
    for a,b,c in inequalities:
        amp=math.hypot(b,c)
        if amp<1e-13:
            if a < -1e-12:return ()
            continue
        z=-a/amp
        if z<-1.-1e-12 or z>1.+1e-12:continue
        off=math.acos(min(1.,max(-1.,z)));phase=math.atan2(c,b)
        for t in (phase-off,phase+off):
            normalized=(t+math.pi)%math.tau-math.pi
            cuts.append(normalized)
    cuts=sorted(set(cuts))
    feasible=[]
    def good(x):return bool(np.all(inequalities@np.array([1.,math.cos(x),math.sin(x)])>=-1e-12))
    for a,b in zip(cuts,cuts[1:]):
        if b-a>1e-13 and good((a+b)/2):feasible.append((a,b))
    for a in cuts:
        if good(a) and not any(lo-1e-13<=a<=hi+1e-13 for lo,hi in feasible):
            feasible.append((a,a))
    return tuple(sorted(feasible))

def continuous_twist_diagnostic(side,upper,lower,axis,pelvis,H,A,W,source_local,rom,dense_grid=True):
    """Exact roots of all ROM inequalities on the remaining twist circle."""
    p=np.asarray(pelvis,dtype=np.float64);delta=p.T@(A-H)
    roots=hinge_reach_angles(upper,lower,axis,float(np.linalg.norm(delta)),_limits(rom,side+"_knee")[0])
    entries=[]
    for angle in roots:
        knee=axis_rotation(axis,angle)
        d=upper+knee@lower
        initial=align_vectors(source_local[0]@d,delta)@source_local[0]
        n=unit(delta);outer=np.outer(n,n)
        x,y,z=n;cross=np.array([[0.,-z,y],[z,0.,-x],[-y,x,0.]])
        h=np.stack((outer@initial,(np.eye(3)-outer)@initial,cross@initial))
        f=np.stack([knee.T@r.T@p.T@W for r in h])
        rows=_coefficients(side,h,f,rom)
        intervals=trig_feasible_intervals(rows)
        decoded=[]
        for lo,hi in intervals:
            for t in ((lo+hi)/2.,lo,hi):
                vals=np.array([1.,math.cos(t),math.sin(t)])
                hip=np.einsum("i,ijk->jk",vals,h);foot=np.einsum("i,ijk->jk",vals,f)
                try:
                    decode_semantic_angles(side+"_leg",hip,rom)
                    decode_semantic_angles(side+"_foot",foot,rom)
                except RetargetError:continue
                decoded.append(math.degrees(t))
        summary={"knee_flex_deg":math.degrees(angle),"continuous_trig_interval_count":len(intervals),
                 "continuous_trig_interval_width_deg":sum(math.degrees(hi-lo) for lo,hi in intervals),
                 "exact_decoder_checked_candidate_count":len(decoded)}
        if not dense_grid:
            entries.append(summary);continue
        # Independent dense grid records how far the nearest raw angle
        # vector violates a declared bound. It is NOT the interval proof.
        ts=np.linspace(-math.pi,math.pi,36001)
        values=np.column_stack((np.ones(len(ts)),np.cos(ts),np.sin(ts)))
        rh=np.einsum("ti,ijk->tjk",values,h);rf=np.einsum("ti,ijk->tjk",values,f)
        worst=np.zeros(len(ts));labels=[];columns=[]
        for name,rs in ((side+"_leg",rh),(side+"_foot",rf)):
            xyz=np.rad2deg(np.column_stack((np.arctan2(rs[:,2,1],rs[:,2,2]),
                    np.arctan2(-rs[:,2,0],np.hypot(rs[:,0,0],rs[:,1,0])),
                    np.arctan2(rs[:,1,0],rs[:,0,0]))))
            xyz/=np.asarray(SIGN[name])
            for i,(lo,hi) in enumerate(_limits(rom,name)):
                col=np.maximum(0.,np.maximum(lo-xyz[:,i],xyz[:,i]-hi))
                columns.append(col);labels.append(name+":"+("flex","yaw","roll")[i])
                worst=np.maximum(worst,col)
        index=int(np.argmin(worst))
        entries.append({**summary,
                        "dense_0_01_deg_grid_nearest_max_ROM_violation_deg":float(worst[index]),
                        "dense_nearest_violated_fields":{label:float(col[index]) for label,col in zip(labels,columns,strict=True) if col[index]>1e-9}})
    return entries
