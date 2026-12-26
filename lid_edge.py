"""Lash roots on ordered GNM margin edges. All directions in head-local mm."""
import numpy as np
from anatomy import unit,ease

def margin(base,d,kind,count):
    upper=kind==4
    strip=[24360,24359,24361,24362,24363,24342,24343,24344,24345,24346,24347] if upper else list(range(20366,20377))
    rim=np.searchsorted(base.ix,strip)
    u=base.canonical[rim]*[-1.,1.,1.]+[.5,0.,0.]
    other=np.argmin(np.linalg.norm(base.canonical[None,:,:]-u[:,None,:],axis=2),axis=1)
    sides=[]
    for chain in (other,rim):
        indices=[];start=[];stop=[]
        for a,b in zip(chain,chain[1:]):
            hit=np.flatnonzero(np.any(base.f==a,1)&np.any(base.f==b,1))
            if not len(hit):raise ValueError(('lid margin',a,b))
            i=hit[0];indices.append(i)
            start.append((base.f[i]==a).astype(float));stop.append((base.f[i]==b).astype(float))
        sides.append((indices,start,stop))
    rng=np.random.default_rng(d['seed']+kind)
    n=162 if upper else 29
    j=np.arange(count)%n
    # Alternating sides means the reduced set still samples both eyes.
    t=(j//2+.48+.5*(rng.random(count)-.5))/np.where(j%2==0,(n+1)//2,n//2)
    u=.24+9.61*t
    ix=u.astype(int)
    idx,lo,hi=[np.asarray(a)[j%2,ix] for a in zip(*sides)]
    return idx,lo+(hi-lo)*(u-ix)[:,None]

def fan(kind,r,path,cv,u,d):
    take=kind>=4
    top=kind[take]==4
    direction=unit(np.column_stack([np.sign(r[take,0])*np.ones(len(top)),np.zeros((len(top),2))]))
    c=np.abs(r[take,0])
    t=np.clip((c-21.)/21,0.,1.)
    blink=d.get('_blink',0.)
    down=d.get('_lowering',0.)
    length=(.74+.26*np.sin(np.pi*t))*(1.+cv[1,take]*.29)*np.where(top,4.85,1.84)
    angle=np.where(top,.135-.53*blink-.39*down,-.53)+.12*cv[2,take]
    u=u[0,:,0][None]
    sx=direction[:,0]*(-.015+.51*t+.074*cv[3,take])
    delta=np.stack([sx[:,None]*u,(angle[:,None]*u+.14*(1.-blink)*u**2),.91*u+0*t[:,None]],2)
    path[take]=r[take,None,:]+length[:,None,None]*delta

def brow_surface(base,skin,out):
    # Sample the actual moving forehead, not a light-facing sprite. The first
    # point remains on its barycentric root. Strip widths are not inflated.
    ids=np.flatnonzero(out['kind']==3)
    if not len(ids):return
    s=out['strands'][ids];q=np.linspace(0,1,s.shape[1])[None,:,None]
    root=np.einsum('nij,ni->nj',skin[base.f[out['root_faces'][ids]]],out['root_bary'][ids])
    # Shorten the outer tails in projection as the frontal plane turns
    # into the temple. Keep the parameter on the rest cage stable at both LODs.
    neutral=np.einsum('nij,ni->nj',base.canonical[base.f[out['root_faces'][ids]]],out['root_bary'][ids])
    spread=.82-.51*ease(31.,50.,np.abs(neutral[:,0]))
    trial=root[:,None]+(s-s[:,:1])*spread[:,None,None]
    tri=skin[base.f]
    p=tri[(tri[:,:,1].min(1)<65)&(tri[:,:,1].max(1)>-17)&(tri[:,:,2].min(1)>-42)]
    # Frontmost depth at 0.25 mm samples, with continuous bilinear interpolation.
    a=p*4;lo=np.maximum(np.ceil(a[:,:,:2].min(1)).astype(int),[-290,-64])
    hi=np.minimum(np.floor(a[:,:,:2].max(1)).astype(int),[290,256])
    w,h=np.maximum(hi-lo+1,0).T
    area=w*h
    i=np.repeat(np.arange(len(p)),area);k=np.arange(len(i))-np.repeat(area.cumsum()-area,area)
    x=lo[i,0]+k%w[i];y=lo[i,1]+k//w[i]
    a,b,c=p.transpose(1,0,2);b-=a;c-=a
    dx=x*.25-a[i,0];dy=y*.25-a[i,1]
    det=b[:,0]*c[:,1]-b[:,1]*c[:,0]
    with np.errstate(invalid='ignore',divide='ignore'):
        m=(dx*c[i,1]-dy*c[i,0])/det[i];n=(dy*b[i,0]-dx*b[i,1])/det[i]
    ok=(m>=0)&(n>=0)&(m+n<=1)
    buf=np.full((321,581),-500.)
    j=i[ok];np.maximum.at(buf,(y[ok]+64,x[ok]+290),a[j,2]+m[ok]*b[j,2]+n[ok]*c[j,2])
    xx=np.clip(trial[:,:,0]*4+290,0.,579.99);yy=np.clip(trial[:,:,1]*4+64,0.,319.99)
    i=xx.astype(int);j=yy.astype(int);u=xx-i;v=yy-j
    depth=(buf[j,i]*(1.-u)+buf[j,i+1]*u)*(1.-v)+(buf[j+1,i]*(1.-u)+buf[j+1,i+1]*u)*v
    t=q[0,:,0]
    gap=.42*np.sin(2.42*t)+.085*t
    z=trial[:,:,2]
    # At a sharp turn the depth can change by more than 9 mm.
    # Follow the valid front layer all the way to the tip.
    if (depth<-60).any():raise ValueError('brow outside frontal support')
    z[:]=depth+gap
    trial[:,0]=root
    move=trial-root[:,None]+s[:,:1]-s
    out['strands'][ids]+=move
    out['hair'].reshape(len(out['kind']),len(t),2,3)[ids]+=move[:,:,None,:]
