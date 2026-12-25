"""Research-only batch nearest vertex query with the exact existing ring semantics.

No additional dependency. Does not change the physical collision model or claim
finite-triangle contact. Inputs are bounded finite points in the fixed test.
"""
from __future__ import annotations
import math
import numpy as np

def nearest_batch(surface, points, radius):
    q=np.asarray(points,dtype=np.float64)
    if q.ndim!=2 or q.shape[1]!=3 or not np.isfinite(q).all() or type(radius) is not float or not 0<radius<1e6 or len(q)>1_000_000:
        raise ValueError("bounded finite Nx3 queries required")
    P=np.column_stack((surface.px,surface.py,surface.pz)).astype(np.float64,copy=False)
    if len(P)>500_000:raise ValueError("research surface point cap exceeded")
    out=np.full(len(q),-1,np.int64);sd=np.full(len(q),radius*radius,np.float64)
    if not len(P):return out,sd
    cell=float(surface.cell)
    if not math.isfinite(cell) or cell<=0 or radius/cell>16:raise ValueError("unsupported research ring budget")
    inv=1.0/cell
    keys=np.floor(q*inv)
    if np.abs(keys).max(initial=0)>1e12:raise ValueError("query cell out of range")
    groups={}
    for j,k in enumerate(keys.astype(np.int64)):groups.setdefault(tuple(map(int,k)),[]).append(j)
    mr=max(1,int(math.ceil(radius/cell)))
    offsets=[[(ox,oy,oz) for ox in range(-ring,ring+1) for oy in range(-ring,ring+1) for oz in range(-ring,ring+1) if not ring or max(abs(ox),abs(oy),abs(oz))==ring] for ring in range(mr+1)]
    for (cx,cy,cz),members in groups.items():
        act=np.asarray(members,dtype=np.int64)
        for ring,offs in enumerate(offsets):
            ids=np.asarray([i for ox,oy,oz in offs for i in surface.buckets.get((cx+ox,cy+oy,cz+oz),())],dtype=np.int64)
            if len(ids):
                # Each ring traverses the exact original bucket order. Strict <,
                # then argmin's first occurrence, preserve the incumbent ties.
                for start in range(0,len(act),64):
                    js=act[start:start+64];p=q[js]
                    for k in range(0,len(ids),2048):
                        ci=ids[k:k+2048];c=P[ci]
                        dx=c[None,:,0]-p[:,None,0];dy=c[None,:,1]-p[:,None,1];dz=c[None,:,2]-p[:,None,2]
                        d=dx*dx+dy*dy+dz*dz
                        idx=np.argmin(d,axis=1);v=d[np.arange(len(js)),idx]
                        take=v<sd[js]
                        out[js[take]]=ci[idx[take]];sd[js[take]]=v[take]
            p=q[act]
            margin=np.minimum.reduce((p[:,0]-(cx-ring)*cell,(cx+ring+1)*cell-p[:,0],p[:,1]-(cy-ring)*cell,(cy+ring+1)*cell-p[:,1],p[:,2]-(cz-ring)*cell,(cz+ring+1)*cell-p[:,2]))
            keep=(out[act]<0)|(sd[act]>margin*margin)
            act=act[keep]
            if not len(act):break
    return out,sd

def penetration_stats_batch(samples,surface,clearance,radius=.16,slack=.0015):
    if type(clearance) is not float or type(slack) is not float or not math.isfinite(clearance) or not math.isfinite(slack):raise ValueError("Python float thresholds required")
    q=np.asarray(samples,dtype=np.float64)
    ids,_=nearest_batch(surface,q,radius)
    good=ids>=0
    p=np.column_stack((surface.px,surface.py,surface.pz))[ids[good]]
    n=np.column_stack((surface.nx,surface.ny,surface.nz))[ids[good]]
    d=q[good]-p
    signed=d[:,0]*n[:,0]+d[:,1]*n[:,1]+d[:,2]*n[:,2]
    bad=signed<clearance-slack
    return int(bad.sum()),min(clearance,float(signed[bad].min())) if bad.any() else clearance
