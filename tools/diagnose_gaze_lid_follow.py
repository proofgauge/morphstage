"""Single fixed-pose passive radial stand-off transport (ours).
No medical tissue labels inferred. Same actual gaze shells; no target changes.
"""
from __future__ import annotations
from heapq import heappush,heappop
import numpy as np

FEATHER_M=.002  # ours; transition length, NOT measured skin thickness
CANTHUS_FEATHER_M=.002  # ours, fixed unknown canthal motion sign/amount
MAX_DISPLACEMENT_M=.001 # conservative fixed diagnostic ceiling, no clipping

def smooth(x):
    x=np.clip(x,0.,1.);return x*x*(3-2*x)

def dijkstra(adj,seeds,n):
    d=np.full(n,np.inf);h=[]
    for k in seeds:d[k]=0.;heappush(h,(0.,int(k)))
    while h:
        g,k=heappop(h)
        if g!=d[k]:continue
        for j,w in adj[k]:
            v=g+w
            if v<d[j]:d[j]=v;heappush(h,(v,j))
    return d

def support(c):
    """Fixed source support: prior anterior ocular-contact regions only.
    Original mesh labels are not actual posterior/anterior lamellae.
    Boundary-touching eligible vertices and canthal proxy extrema remain exact.
    """
    n=len(c["rest"]);rest=c["rest"].astype(np.float64);sk=c["sk"];socket=c["socket"];xyz=c["xyz"]
    head=c["a"]["masks"]["head"];skin=c["a"]["masks"]["skin"]
    e=np.unique(np.sort(np.concatenate([sk[:,[0,1]],sk[:,[1,2]],sk[:,[2,0]]],axis=0),axis=1),axis=0)
    S=[];states=[];allw=np.zeros(n,np.float64)
    for side in (0,1):
        side_m=xyz[:,0]*(1 if side==0 else -1)>0
        ring=c["rings"][side];eyez=c["refs"][side][2]
        # All 304 labeled socket vertices in this observed actor are anterior.
        e0=(socket&side_m&(rest[:,2]>=eyez))
        e0[c["outer"][side]]=True;e0[ring]=True
        if np.any(e0&~(skin&head&side_m)):raise ValueError("Unexpected non-facial support")
        full=e0[sk].all(1);mixed=e0[sk].any(1)&~full
        bound=np.unique(sk[mixed][e0[sk[mixed]]]);assert len(bound)>0
        ee=e[e0[e].all(1)];ll=np.linalg.norm(rest[ee[:,0]]-rest[ee[:,1]],axis=1)
        if not np.all(ll>0):raise ValueError("Degenerate eligible edge")
        adj={int(i):[] for i in np.flatnonzero(e0)}
        for (i,j),l in zip(ee,ll):
            adj[int(i)].append((int(j),float(l)));adj[int(j)].append((int(i),float(l)))
        # Source ring extrema in x are the canthal PROXIES, not histology.
        anchors=np.array([ring[np.argmin(xyz[ring,0])],ring[np.argmax(xyz[ring,0])]])
        d=dijkstra(adj,bound,n);dc=dijkstra(adj,anchors,n)
        if np.any(~np.isfinite(d[e0])) or np.any(~np.isfinite(dc[e0])):raise ValueError("Disconnected eligible source")
        w=np.zeros(n,np.float64);w[e0]=smooth(d[e0]/FEATHER_M)*smooth(dc[e0]/CANTHUS_FEATHER_M)
        assert np.all(w[bound]==0) and np.all(w[anchors]==0) and not np.any(w[sk[mixed]]>0)
        if np.any((w>0)&(allw>0)) or np.any(w[~e0]>0):raise ValueError("Unexpected region overlap")
        ids=np.flatnonzero(w>0)
        assert len(ids)>100
        allw+=w;S.append(dict(ids=ids,w=w[ids],eligible=e0,anchors=anchors,bound=bound))
        states.append(dict(side=side,eligible_vertices=int(e0.sum()),positive_vertices=len(ids),
          unit_weight_vertices=int((w==1).sum()),boundary_vertices=len(bound),canthal_proxies=len(anchors),
          outer_ring_positive=int((w[ring]>0).sum()),outer_ring_unit=int((w[ring]==1).sum()),
          socket_exterior_positive=int(((w>0)&socket&c["outside"]).sum()),
          socket_nonexterior_positive=int(((w>0)&socket&(~c["outside"])).sum()),
          non_socket_outer_positive=int(((w>0)&~socket).sum()),
          mixed_or_outside_positive_faces=0))
    assert not np.any((allw>0)&~c["nonocular"])
    return S,allw>0,states

def deform(c,g,ref,S):
    """One direct radial standoff transport, no iterative correction/clamping.
    Preserve signed reference surface distance at full-weight source vertices.
    Never alter eye shell, target, iris, pupil or other body geometry.
    """
    out=g.copy()
    ray=c["ray"];fit=c["fit_center"];details=[]
    for i,row in enumerate(S):
        f=c["subsets"][i][0];v=np.unique(f);ids=row["ids"];w=row["w"]
        old_ctr=fit(ref[v]);new_ctr=fit(g[v]);s0=ray(old_ctr,ref[f]);s1=ray(new_ctr,g[f])
        q0=ref[ids].astype(np.float64)-old_ctr;q1=g[ids].astype(np.float64)-new_ctr
        r0=np.linalg.norm(q0,axis=1);r1=np.linalg.norm(q1,axis=1)
        n0=q0/r0[:,None];n1=q1/r1[:,None]
        rho0=s0.radii(n0);rho1=s1.radii(n1)
        if not np.isfinite(rho0).all() or not np.isfinite(rho1).all():raise ValueError("Unresolved actual shell")
        clearance0=r0-rho0;clearance1=r1-rho1
        requested=w*(clearance0-clearance1)
        if np.max(np.abs(requested))>MAX_DISPLACEMENT_M:
            raise ValueError("Requested displacement exceeds fixed research limit; HOLD, no clipping")
        out[ids]=(g[ids].astype(np.float64)+requested[:,None]*n1).astype(np.float32)
        newq=out[ids].astype(np.float64)-new_ctr;rr=np.linalg.norm(newq,axis=1)
        post=rr-s1.radii(newq)
        full=w==1.
        if not np.any(full):raise ValueError("No full support")
        err=np.abs(post[full]-clearance0[full])
        details.append(dict(side=i,requested_abs_max_mm=float(np.abs(requested).max()*1000),
          actual_abs_max_mm=float(np.linalg.norm(out[ids].astype(np.float64)-g[ids],axis=1).max()*1000),
          full_weight_standoff_error_mm=float(err.max()*1000),
          weighted_partial_standoff_delta_max_mm=float(np.abs((post-clearance1)-requested).max()*1000)))
    return out,details
