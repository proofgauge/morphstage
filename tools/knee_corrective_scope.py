"""Localize only the exporter-authored knee muscle bulge on the fixed GNM rig.

This is not a learned GNM pose correction, tissue model or ankle IK fix.
Do not apply to any future source with trained correctives.
"""
from __future__ import annotations

import numpy as np


def _smooth01(t):
    u=np.clip(t,0.,1.)
    return u*u*(3.-2.*u)


def authored_knee_support(positions, joints, weights, names, side):
    """Continuous one-side muscle support using full official joint weights.

    The old segment capsule is rounded beyond the ankle. Instead retain
    only same-side leg/knee influence, then taper the distal shank to zero
    between half and three-quarter knee-to-ankle axis length (ours).
    This geometric support is independent of foot-floor test thresholds.
    """
    p0=np.asarray(positions);b0=np.asarray(joints);w0=np.asarray(weights)
    names=tuple(str(n) for n in names)
    if (side not in ("left","right") or len(set(names))!=len(names)
            or p0.ndim!=2 or p0.shape[1]!=3 or not len(p0)
            or b0.shape!=(len(names),3) or w0.shape!=(len(names),len(p0))
            or any(a.dtype.kind not in "fiu" for a in (p0,b0,w0))):
        raise ValueError("invalid complete control skinning layout")
    try:
        with np.errstate(over="raise",invalid="raise",divide="raise"):
            p=p0.astype(np.float64);b=b0.astype(np.float64);w=w0.astype(np.float64)
            if (not all(np.isfinite(a).all() for a in (p,b,w))
                    or np.any(w<0.) or np.any(w>1.00001)
                    or np.max(np.abs(w.sum(axis=0)-1.))>1e-5):
                raise ValueError("invalid complete control skinning layout")
    except FloatingPointError as exc:
        raise ValueError("nonfinite source numeric conversion") from exc
    lookup={n:i for i,n in enumerate(names)}
    try:h,k,f,t=[lookup[side+"_"+j] for j in ("leg","knee","foot","toe_base")]
    except KeyError as exc:raise ValueError("missing rated lower chain") from exc
    try:
        with np.errstate(over="raise",invalid="raise",divide="raise"):
            # Cast before subtraction. Never silently accept an axis whose
            # difference was not representable in the declared source dtype.
            axis=b[f]-b[k]
            if (not np.isfinite(axis).all() or
                    (b0.dtype.kind=="f" and np.max(np.abs(axis))>np.finfo(b0.dtype).max)):
                raise ValueError("nonfinite or unrepresentable shank axis")
            # Preserve the already-reviewed finite source-axis rounding
            # for float32 (and narrower) inputs, *after* computing/checking
            # the exact difference in float64. This avoids changing existing
            # valid GNM arrays merely from precision of the subtraction.
            if b0.dtype.kind=="f" and b0.dtype.itemsize<8:
                axis=axis.astype(b0.dtype).astype(np.float64)
                if not np.isfinite(axis).all():
                    raise ValueError("nonfinite representable shank axis")
            denom=float(axis@axis)
            if not np.isfinite(denom) or denom<1e-12:
                raise ValueError("invalid lower shank squared length")
            delta=p-b[k]
            projection=delta@axis
            position=projection/denom
            taper_coordinate=(position-.50)/.25
            relevant=w[h]+w[k]
            if not all(np.isfinite(a).all() for a in
                       (delta,projection,position,taper_coordinate,relevant)):
                raise ValueError("nonfinite knee locality intermediate")
            distal=1.-_smooth01(taper_coordinate)
            # Exclude pelvis, opposite leg, ankle and toes unless they mix with
            # the relevant thigh/shank controls. The independent distal taper
            # protects mixed ankle skin; no arbitrary world-Y foot mask.
            support=_smooth01(relevant)*distal
            if not np.isfinite(support).all() or np.any((support<0.)|(support>1.)):
                raise ValueError("nonfinite or invalid knee locality support")
            return support.astype(np.float32)
    except FloatingPointError as exc:
        raise ValueError("nonfinite knee locality intermediate") from exc


def localize_authored_knees(positions, joints, weights, names, correctives, *,
                            trained_pose_correctives):
    """Return a shallow copy with only the two named authored arrays changed.

    Byte-exact preservation for all other arrays and unaffected entries.
    A future trained official regressor must be studied, never erased.
    """
    if trained_pose_correctives is not False:
        raise ValueError("cannot remove or reinterpret official pose correctives")
    result=dict(correctives)
    for side,suffix in (("left","l"),("right","r")):
        name="flex_knee_"+suffix
        a=np.asarray(correctives[name])
        if a.shape!=(len(positions),3) or a.dtype!=np.float32 or not np.isfinite(a).all():
            raise ValueError("invalid authored knee array")
        s=authored_knee_support(positions,joints,weights,names,side)
        v=a.copy()
        changed=np.any(a!=0.,axis=1)&(s<1.)
        # Preserve unchanged rows including their exact signed zeros.
        v[changed]=a[changed]*s[changed,None]
        v[changed&(s==0.)]=0.
        if not np.isfinite(v).all():
            raise ValueError("nonfinite authored corrective result")
        result[name]=v
    return result
