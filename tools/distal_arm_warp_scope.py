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


# One prespecified physical source-graph blend distance (ours).
GEODESIC_FADE_M=.06


def geodesic_distal_scope(raw_neutral,triangles,base_alpha,source_weights,joint_names,skin,head):
    """One local C1 geodesic fade, constrained to official arm-dominant skin.

    Keep the exact previous fully protected distal core. Use shortest
    paths over immutable official neutral material edges, never spatial
    nearest points which can jump across limbs. Reject if fade would
    touch a forbidden anatomical boundary. No target mesh fit.
    """
    import heapq
    p=np.asarray(raw_neutral,dtype=np.float64)
    tri=np.asarray(triangles)
    old=np.asarray(base_alpha,dtype=np.float64)
    w=np.asarray(source_weights,dtype=np.float64)
    names=tuple(map(str,joint_names));s=np.asarray(skin);h=np.asarray(head)
    if (p.ndim!=2 or p.shape[1]!=3 or not np.isfinite(p).all() or
            tri.ndim!=2 or tri.shape[1]!=3 or tri.dtype.kind not in "iu" or
            np.any(tri<0) or np.any(tri>=len(p)) or
            old.shape!=(len(p),) or not np.isfinite(old).all() or
            np.any((old<0.)|(old>1.)) or not np.any(old==1.) or
            w.shape!=(len(names),len(p)) or not np.isfinite(w).all() or
            np.any(w<0.) or not np.allclose(w.sum(0),1.,atol=2e-6,rtol=0.) or
            s.dtype!=np.bool_ or h.dtype!=np.bool_ or s.shape!=old.shape or h.shape!=old.shape):
        raise ValueError("invalid immutable source geodesic data")
    permitted=np.array([any(n in (side+"_arm",side+"_elbow") or n.startswith(side+"_hand") for side in SIDES) for n in names])
    eligible=s&~h&permitted[np.argmax(w,axis=0)]
    if np.any((old>0.)&~eligible):
        raise ValueError("old distal scope exceeds official eligible region")
    ed=np.unique(np.sort(np.concatenate((tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]),axis=0),axis=1),axis=0)
    adjacent=ed[eligible[ed].all(1)]
    boundary=ed[eligible[ed].sum(1)==1]
    exposed=np.unique(boundary[eligible[boundary]])
    lengths=np.linalg.norm(p[adjacent[:,0]]-p[adjacent[:,1]],axis=1)
    if not np.isfinite(lengths).all() or np.any(lengths<=1e-12):
        raise ValueError("invalid official material adjacency")
    adj={}
    for (a,b),l in zip(adjacent,lengths,strict=True):
        a=int(a);b=int(b);v=float(l)
        adj.setdefault(a,[]).append((b,v));adj.setdefault(b,[]).append((a,v))
    dist=np.full(len(p),np.inf)
    core=np.flatnonzero(old==1.)
    dist[core]=0.
    queue=[(0.,int(i)) for i in core];heapq.heapify(queue)
    while queue:
        d,i=heapq.heappop(queue)
        if d!=dist[i]:continue
        for j,l in adj.get(i,()):
            cand=d+l
            if cand<dist[j]:
                dist[j]=cand;heapq.heappush(queue,(cand,j))
    if len(exposed)==0 or not np.isfinite(dist[exposed]).any():
        raise ValueError("no auditable path to official forbidden boundary")
    clearance=float(np.min(dist[exposed]))
    if not clearance>GEODESIC_FADE_M:
        raise ValueError("source geodesic fade intersects non-arm material boundary")
    if np.any(dist[old>0.]>=GEODESIC_FADE_M):
        raise ValueError("prespecified fade does not contain previous distal scope")
    q=np.zeros(len(p),dtype=np.float64)
    sel=eligible&(dist<GEODESIC_FADE_M)
    u=dist[sel]/GEODESIC_FADE_M
    q[sel]=1.-u*u*(3.-2.*u)
    q[core]=1.
    if np.any((q>0.)&~eligible) or np.any(q[core]!=1.) or not np.isfinite(q).all() or np.any((q<0.)|(q>1.)):
        raise ValueError("noncontained source geodesic support")
    info={"geodesic_fade_m_ours":GEODESIC_FADE_M,
          "core_rows":len(core),"eligible_rows":int(eligible.sum()),
          "support_rows":int((q>0.).sum()),"transition_rows":int(((q>0.)&(q<1.)).sum()),
          "new_rows_outside_old_weight_scope":int(np.sum((q>0.)&(old==0.))),
          "nearest_forbidden_boundary_m":clearance,
          "nearest_forbidden_boundary_margin_m":clearance-GEODESIC_FADE_M,
          "max_old_weight_scope_distance_m":float(dist[old>0.].max()),
          "max_supported_graph_distance_m":float(dist[q>0.].max()),
          "entire_core_exact":True,"dominant_non_arm_support_rows":0}
    return q,info


def official_geodesic_distal_warp_scope(model):
    old=official_distal_warp_scope(model)
    raw=model.vertex_positions_bind_pose(np.zeros(model.identity_dim,np.float32),
                                         np.zeros(model.expression_dim,np.float32))
    return geodesic_distal_scope(raw,np.asarray(model.triangles).reshape(-1,3),
        old,model.skinning_weights,model.joint_names,
        np.asarray(model.vertex_group_mask("skin"),dtype=bool),
        np.asarray(model.vertex_group_mask("head"),dtype=bool))
