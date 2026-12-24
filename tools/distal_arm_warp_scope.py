"""HOLD-only distal-arm scope for legacy non-anatomical Y-band warp.

Use immutable official full control weights, never a coordinate guess or
a new identity/morph source. Correct only the existing raw-to-warp
difference in the declared distal skin region. No production default
change, no extra package, no new weight or corrective.
"""
from __future__ import annotations
import numpy as np

LOW=.20
HIGH=.85
SIDES=("left","right")


def distal_arm_warp_scope(source_weights,joint_names,skin,head,official_distal):
    """Fixed dimensionless C1 smoothstep, zero outside verified distal support."""
    w=np.asarray(source_weights,dtype=np.float64)
    names=tuple(map(str,joint_names))
    s=np.asarray(skin);h=np.asarray(head);d=np.asarray(official_distal)
    if (w.ndim!=2 or len(names)!=w.shape[0] or len(set(names))!=len(names) or
            not np.isfinite(w).all() or (w<0.).any() or (w>1.+2e-6).any() or
            not np.allclose(w.sum(0),1.,atol=2e-6,rtol=0.) or
            any(x.dtype!=np.bool_ or x.shape!=(w.shape[1],) for x in (s,h,d))):
        raise ValueError("invalid official distal source weight/masks")
    distal=np.array([any(n==side+"_elbow" or n.startswith(side+"_hand") for side in SIDES) for n in names])
    permitted=np.array([any(n in (side+"_arm",side+"_elbow") or n.startswith(side+"_hand") for side in SIDES) for n in names])
    if not all(side+"_elbow" in names and side+"_hand" in names and side+"_arm" in names for side in SIDES):
        raise ValueError("official distal source joint family missing")
    q=w[distal].sum(0)
    u=np.clip((q-LOW)/(HIGH-LOW),0.,1.)
    alpha=u*u*(3.-2.*u)
    alpha[~s|h]=0.
    # No torso, clavicle/shoulder, leg, head, eye, or unknown dominant
    # material may be admitted even by a diffuse weight tail.
    dominant=permitted[np.argmax(w,axis=0)]
    if (not np.any(d) or np.any(d&(~s|h)) or np.any(alpha[d]!=1.) or
            np.any((alpha>0.)&~dominant) or not np.isfinite(alpha).all()):
        raise ValueError("official distal semantic scope does not satisfy strict containment")
    return alpha


def official_distal_warp_scope(model):
    mask=np.logical_or.reduce([np.asarray(model.vertex_group_mask(side+"_"+part),dtype=bool)
                              for side in SIDES for part in ("hand","forearm")])
    return distal_arm_warp_scope(model.skinning_weights,model.joint_names,
        np.asarray(model.vertex_group_mask("skin"),dtype=bool),
        np.asarray(model.vertex_group_mask("head"),dtype=bool),mask)


def blend_legacy_warp(raw,legacy,alpha):
    """Leave all zero-weight rows byte exact; fully covered rows exact raw."""
    a=np.asarray(raw);b=np.asarray(legacy);q=np.asarray(alpha,dtype=np.float64)
    if (a.dtype!=np.float32 or b.dtype!=np.float32 or a.shape!=b.shape or
            a.ndim!=2 or a.shape[1]!=3 or q.shape!=(len(a),) or
            not np.isfinite(a).all() or not np.isfinite(b).all() or
            not np.isfinite(q).all() or np.any((q<0.)|(q>1.))):
        raise ValueError("invalid finite raw-to-warp source arrays")
    out=b.copy()
    full=q==1.;mid=(q>0.)&~full
    out[full]=a[full]
    t=q[mid,None]
    out[mid]=(b[mid].astype(np.float64)*(1.-t)+a[mid].astype(np.float64)*t).astype(np.float32)
    if not np.isfinite(out).all():raise ValueError("nonfinite scoped warp")
    return out


def retain_legacy_endpoint_offset(old_final,legacy_warp,scoped_warp,alpha):
    """Retain existing downstream relief displacement; alter only scope."""
    old=np.asarray(old_final);w=np.asarray(legacy_warp);c=np.asarray(scoped_warp)
    q=np.asarray(alpha)
    if old.dtype!=np.float32 or w.dtype!=np.float32 or c.dtype!=np.float32 or old.shape!=w.shape or old.shape!=c.shape or old.ndim!=2 or old.shape[1]!=3 or q.shape!=(len(old),):
        raise ValueError("invalid existing endpoint layout")
    if not all(np.isfinite(x).all() for x in (old,w,c,q)) or np.any((q<0.)|(q>1.)):
        raise ValueError("invalid finite existing endpoint")
    support=q>0.
    out=old.copy()
    out[support]=(c[support].astype(np.float64)+(old[support].astype(np.float64)-w[support].astype(np.float64))).astype(np.float32)
    if not np.isfinite(out).all():raise ValueError("nonfinite scoped endpoint")
    return out
