"""Bounded dense sampled-contact candidate. No continuous-radius or full-groom proof."""
import numpy as np

def length(p):
    return np.linalg.norm(np.diff(p,axis=0),axis=1).sum()

def turns(p):
    d=np.diff(p,axis=0); ll=np.linalg.norm(d,axis=1)
    unit=d/np.maximum(ll[:,None],1e-12)
    return np.degrees(np.arccos(np.clip((unit[1:]*unit[:-1]).sum(1),-1.,1.)))

def shape(old,p):
    seg=np.linalg.norm(np.diff(p,axis=0),axis=1)
    t0,t1=turns(old),turns(p)
    arc=float(length(p)/length(old));offset=float(np.linalg.norm(p-old,axis=1).max())
    growth=float(np.maximum(0.,t1-t0).max())
    okay=(seg.min()>1e-8 and .98<=arc<=1.02 and offset<=.008 and growth<=12.
          and t1.sum()<=1.25*t0.sum()+10. and np.array_equal(p[::12],old[::12]))
    return bool(okay),arc,offset,growth

def inspect(surface,proxy,p,r,root_normal,want_push=True):
    p=np.asarray(p,float);r=np.asarray(r,float)
    seg=np.linalg.norm(np.diff(p,axis=0),axis=1); along=np.r_[0.,np.cumsum(seg)]
    # [negative centre points, ray crossings, radius point/sample, legacy proxy, bad departure]
    hits=np.zeros(5,np.int32);push=np.zeros_like(p);weights=np.zeros(len(p))
    hits[4]=np.dot(p[1]-p[0],root_normal)<-1.e-7
    h=proxy.query(p[1:]);allowed=along[1:]>2*r[0]
    bad=h.near&(h.signed<r[1:])&allowed
    hits[3]=bad.sum()
    for i in np.flatnonzero(bad)+1:
        if want_push:push[i]+=h.normal[i-1]*(r[i]+.00008-h.signed[i-1]);weights[i]+=1.
    def distribute(i,u,n,depth):
        if not want_push or depth<=0 or n is None:return
        k0=0. if i%12==0 else 1.-u
        k1=0. if (i+1)%12==0 else u
        den=k0*k0+k1*k1
        if den<=1e-12:return
        for k,w in ((i,k0),(i+1,k1)):
            if w:push[k]+=n*min(.0018,w*depth/den);weights[k]+=1.
    for j in range(1,len(p)):
        n,g,_d=surface.gap(p[j])
        hits[0]+=int(g< -1.e-7)
        if along[j]>2*r[0] and g<r[j]:
            hits[2]+=1
            if want_push and n is not None:push[j]+=n*min(.0018,r[j]+.00008-g);weights[j]+=1.
        n0,u0,_d=surface.segment(p[j-1],p[j],j==1)
        if n0 is not None:
            hits[1]+=1;distribute(j-1,u0,n0,r[j]+.00018)
        for u in (.25,.5,.75):
            if along[j-1]+u*seg[j-1]<=2*r[0]:continue
            x=p[j-1]*(1-u)+p[j]*u;rad=r[j-1]*(1.-u)+r[j]*u
            n,g,_d=surface.gap(x)
            if g<rad:
                hits[2]+=1;distribute(j-1,u,n,rad+.00008-g)
    push/=np.maximum(weights[:,None],1.)
    push[::12]=0.
    return hits,push

def refine(surface,proxy,old,r,root_normal):
    old=np.asarray(old,dtype=np.float32)
    initial,_=inspect(surface,proxy,old,r,root_normal,False)
    if not initial.any():return old.copy(),initial,initial,True,1.
    dense=old.astype(float)
    x=np.arange(len(old))/12.
    k=np.minimum(x.astype(int),6);u=x-k
    chord=dense[::12][k]*(1.-u[:,None])+dense[::12][k+1]*u[:,None]
    best=old.copy();fewest=int(initial.sum())
    for amt in (1.,.8,.55,.3,0.):
        q=(chord+(dense-chord)*amt).astype(np.float32)
        q[::12]=old[::12]
        for it in range(12):
            h,push=inspect(surface,proxy,q,r,root_normal)
            if h.sum()<fewest:
                fewest=int(h.sum());best=q.copy()
            if not h.any():
                if shape(dense,q.astype(float))[0]:
                    return q,initial,h,True,amt
                break
            if not np.any(push):break
            p=push.copy()
            # A local source-normal correction is extended smoothly through
            # each original span. Never move any of the eight genuine knots.
            for j in range(1,85):
                span=(j//12)*12
                if j%12==0:continue
                for d,w in ((-3,.18),(-2,.39),(-1,.71),(1,.71),(2,.39),(3,.18)):
                    t=j+d
                    if span<t<min(span+12,85):
                        p[t]+=push[j]*w
            mag=np.linalg.norm(p,axis=1)
            p*=np.minimum(1.,.0012/np.maximum(mag,1e-12))[:,None]
            q=(q.astype(float)+p).astype(np.float32);q[::12]=old[::12]
    # No silent fallback counted as a successful repair. Preserve original
    # for failed rows and report their original true counts for the output.
    return old.copy(),initial,initial,False,None
