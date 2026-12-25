"""Research-only fixed short-hair temporal direction; no production import.

One anatomically bounded cap geodesic field from the official ears mask.
Adapt the observed side/back-down brush direction, not the photograph's 3D
geometry. No root, arc target, radius, density, style or contact gate edit.
"""
from __future__ import annotations
import heapq
import hashlib
import inspect
import math
from pathlib import Path
import numpy as np

OFFICIAL_SHA="262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
BODY_SHA="562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf"
SUPPORT_M=.035

def ear_weights(binding, positions, official_npz):
    """Fixed neutral geodesic distance to original ear-supported vertices."""
    with Path(official_npz).open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=OFFICIAL_SHA:
            raise ValueError("Official source mismatch; HOLD")
    with np.load(official_npz,allow_pickle=False) as z:
        labels=list(z["vertex_group_names"])
        raw=z["vertex_groups"][labels.index("ears")]
        if raw.shape!=(37105,) or not np.isin(raw,[0,1]).all():
            raise ValueError("Official ear group mismatch; HOLD")
        ears=raw.astype(bool)
    x=np.asarray(positions)
    if x.shape!=(37105,3) or not np.isfinite(x).all():
        raise ValueError("Invalid canonical positions; HOLD")
    cap=np.asarray(binding.cap);faces=np.asarray(binding.faces)
    if len(np.unique(cap))!=len(cap) or np.any(cap<0) or np.any(cap>=len(x)):
        raise ValueError("Invalid cap; HOLD")
    p=x[cap].astype(np.float64)
    seed=ears[cap];D=np.full(len(cap),np.inf)
    if not seed.any() or seed.all():raise ValueError("Wrong baseline scalp; HOLD")
    D[seed]=0.
    adj=[{} for _ in range(len(cap))]
    for tri in faces:
        for i,j in zip(tri,np.roll(tri,-1)):
            d=float(np.linalg.norm(p[i]-p[j]))
            if not math.isfinite(d) or d<=0.:raise ValueError("Degenerate edge; HOLD")
            adj[i][j]=d;adj[j][i]=d
    Q=[(0.,int(i)) for i in np.flatnonzero(seed)];heapq.heapify(Q)
    while Q:
        d,i=heapq.heappop(Q)
        if d!=D[i]:continue
        for j,w in adj[i].items():
            u=d+w
            if u<D[j] and u<SUPPORT_M:
                D[j]=u;heapq.heappush(Q,(u,int(j)))
    t=np.clip(1.-D/SUPPORT_M,0.,1.)
    weights=t*t*(3.-2.*t)
    return weights,ears,D

def diagonal_rt(rt,rn,weights):
    """Blend projected diagonal (-Y,-Z), using smooth fixed geodesic support.
    Preserve original direction bits outside support. Fail closed on the
    undefined tangent or antipodal mixed vector; don't arbitrarily turn it.
    """
    r=np.asarray(rt,float);n=np.asarray(rn,float);w=np.asarray(weights,float)
    if r.ndim!=2 or r.shape[1]!=3 or n.shape!=r.shape or w.shape!=(len(r),) or not np.isfinite(r).all() or not np.isfinite(n).all() or not np.isfinite(w).all() or np.any((w<0)|(w>1)):
        raise ValueError("Invalid direction data; HOLD")
    idx=np.flatnonzero(w>0.)
    out=rt.copy()
    target=np.array([0.,-1.,-1.])/math.sqrt(2.)
    normals=n[idx];p=target[None,:]-normals*np.einsum("ij,j->i",normals,target)[:,None]
    d=np.linalg.norm(p,axis=1)
    if np.any(d<1.e-7):raise ValueError("Undefined temporal tangent; HOLD")
    p/=d[:,None]
    mix=r[idx]*(1.-w[idx,None])+p*w[idx,None]
    d=np.linalg.norm(mix,axis=1)
    if np.any(d<1.e-7):raise ValueError("Antipodal temporal tangent; HOLD")
    out[idx]=mix/d[:,None]
    return out

def fixed_rest_guide(hc,binding,positions,official_npz):
    """One isolated research callable, fingerprinted by its invoking test."""
    w,ears,D=ear_weights(binding,positions,official_npz)
    source=inspect.getsource(hc._guide_paths)
    anchor="    rt = _unit(flow - rn*(flow*rn).sum(axis=1, keepdims=True), ru)"
    if source.count(anchor)!=1:raise ValueError("Wrong guide source; HOLD")
    ns=dict(hc._guide_paths.__globals__,_temporal_rt=diagonal_rt,_ear_weight=w)
    exec(compile(source.replace(anchor,anchor+"\n    rt = _temporal_rt(rt,rn,_ear_weight)"),"<fixed temporal diagonal>", "exec"),ns)
    modified=ns["_guide_paths"]
    # Preserve source nominal guide arc and all post-initial contact logic.
    source=inspect.getsource(hc._rest_guides)
    anchor="    old, _sides=_guide_paths(binding,rest,posed,style,length_m,(0.,0.,0.))"
    if source.count(anchor)!=1:raise ValueError("Wrong rest source; HOLD")
    direction="_unit(old[:,1]-old[:,0],np.array([0.,0.,-1.])).astype(np.float64)"
    if source.count(direction)!=1:raise ValueError("Wrong initial direction; HOLD")
    ns=dict(hc.__dict__,_temporal_guide=modified)
    source=source.replace(anchor,anchor+"\n    shifted,_=_temporal_guide(binding,rest,posed,style,length_m,(0.,0.,0.))\n    if not np.array_equal(shifted[:,0],old[:,0]):raise ValueError('Root shift; HOLD')")
    source=source.replace(direction,direction.replace("old[","shifted["))
    exec(compile(source,"<fixed temporal rest direction>","exec"),ns)
    return ns["_rest_guides"],w,ears,D
