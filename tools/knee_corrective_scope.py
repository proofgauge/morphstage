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
    p=np.asarray(positions);b=np.asarray(joints);w=np.asarray(weights)
    names=tuple(str(n) for n in names)
    if (side not in ("left","right") or len(set(names))!=len(names)
            or p.ndim!=2 or p.shape[1]!=3 or b.shape!=(len(names),3)
            or w.shape!=(len(names),len(p)) or not np.isfinite(p).all()
            or not np.isfinite(b).all() or not np.isfinite(w).all()
            or np.any(w<0.) or np.max(np.abs(w.sum(axis=0)-1.))>1e-5):
        raise ValueError("invalid complete control skinning layout")
    lookup={n:i for i,n in enumerate(names)}
    try:h,k,f,t=[lookup[side+"_"+j] for j in ("leg","knee","foot","toe_base")]
    except KeyError as exc:raise ValueError("missing rated lower chain") from exc
    axis=(b[f]-b[k]).astype(np.float64)
    if np.linalg.norm(axis)<1e-6:raise ValueError("degenerate lower shank")
    position=((p.astype(np.float64)-b[k])@axis)/float(axis@axis)
    distal=1.-_smooth01((position-.50)/.25)
    # Exclude pelvis, opposite leg, ankle and toes unless they mix with
    # the relevant thigh/shank controls. A pure foot/toe weight cannot
    # receive this proxy; the separately smooth distal taper also protects
    # mixed distal ankle skin. No arbitrary world-Y foot mask is used.
    support=_smooth01(w[h].astype(np.float64)+w[k].astype(np.float64))*distal
    return support.astype(np.float32)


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
        result[name]=v
    return result
