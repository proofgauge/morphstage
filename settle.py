"""Contact constraints on precomputed strips and guides. Inputs use world metres."""
import numpy as np
from anatomy import ease,unit

def triangles(f):
    return f if f.shape[1]==3 else np.concatenate([f[:,[0,1,2]],f[:,[0,2,3]]])

class Front:
    """Front drape under the chin. Orthographic support field pitched towards the chest."""
    def __init__(self,origin,axis,sign=1):
        self.origin=np.asarray(origin)
        self.rotation=np.array([[1.,0.,0.],[0.,.916515,.4],[0.,-.4*sign,.916515*sign]])
        self.rotation=axis.T@self.rotation
        self.m=np.full((500,550),-540.,dtype='f')
        self.shift=np.array([275.,372.,0.])
    def local(self,p):
        return (p-self.origin)@self.rotation*1000.+self.shift
    def add(self,verts,faces):
        v=self.local(verts)
        q=v[triangles(faces)]
        keep=(q[:,:,1].max(1)>0)&(q[:,:,1].min(1)<499)&(q[:,:,0].max(1)>0)&(q[:,:,0].min(1)<549)
        q=q[keep]
        lo=np.maximum(0,np.ceil(q[:,:,:2].min(1))).astype(int)
        hi=np.minimum([549,499],np.floor(q[:,:,:2].max(1))).astype(int)
        w,h=np.maximum(hi+1-lo,0).T
        size=w*h
        i=np.repeat(np.arange(len(q)),size)
        k=np.arange(len(i))-np.repeat(np.cumsum(size)-size,size)
        x=lo[i,0]+k%w[i];y=lo[i,1]+k//w[i]
        a=q[:,0];b=q[:,1]-a;c=q[:,2]-a
        det=b[:,0]*c[:,1]-b[:,1]*c[:,0]
        dx=x-a[i,0];dy=y-a[i,1]
        with np.errstate(divide='ignore',invalid='ignore'):
            s=(dx*c[i,1]-dy*c[i,0])/det[i]
            t=(b[i,0]*dy-b[i,1]*dx)/det[i]
        m=(s>=-1e-6)&(t>=-1e-6)&(s+t<=1.000001)&np.isfinite(s+t)
        j=i[m]
        np.maximum.at(self.m,(y[m],x[m]),a[j,2]+s[m]*b[j,2]+t[m]*c[j,2])
    def finish(self):
        # Close sub-pixel cracks. Blend across the collar and shoulder boundary.
        m=self.m
        for axis in (0,1):
            m=np.maximum(m,np.maximum(np.roll(m,1,axis),np.roll(m,-1,axis)))
        for _ in range(4):
            for axis in (0,1):
                l=np.roll(m,1,axis);r=np.roll(m,-1,axis)
                m=np.maximum(m,.5*(l+r)-.08)
        # Continue the neck of the field above a hard neckline. A strip
        # cannot tunnel through the top edge between two guide samples.
        yy=np.arange(len(m))[:,None]*1.08
        m=np.maximum.accumulate(m+yy,axis=0)-yy
        xx=np.arange(m.shape[1])[None,:]*1.44
        m=np.maximum.accumulate(m+xx,axis=1)-xx
        m=(np.maximum.accumulate((m-xx)[:,::-1],axis=1)[:,::-1]+xx)
        self.m=m
        return self
    def sample(self,v):
        x=np.clip(v[...,0],0,548.9);y=np.clip(v[...,1],0,498.9)
        a=x.astype(int);b=y.astype(int)
        h=x-a;k=y-b;f=self.m
        return (1-k)*((1-h)*f[b,a]+h*f[b,a+1])+k*((1-h)*f[b+1,a]+h*f[b+1,a+1])
    def bend(self,points,width):
        p=self.local(points)
        w=self.sample(p)
        d=np.maximum(0.,w+width*1000.+2.8-p[:,:,2])
        active=np.nonzero(d.max(1)>0.)[0]
        if not len(active):return points,0
        u=p[active].copy()
        offset=d[active].copy()
        offset[:,0]=0.
        for _ in range(5):
            offset[:,1:-1]=np.maximum(offset[:,1:-1],.492*(offset[:,:-2]+offset[:,2:]))
        # Keep neighbouring fibres together as the contact travels up the chin.
        u[:,:,2]+=offset
        rest=np.diff(p[active],axis=1)
        arc=np.linalg.norm(rest,axis=-1)
        for _ in range(7):
            vec=np.diff(u,axis=1)
            error=vec-unit(vec)*arc[:,:,None]
            u[:,1:]-=.45*error
            u[:,1:-1]+=.45*error[:,1:]
            u[:,1:-1]+=.12*(u[:,:-2]+u[:,2:]-2.*u[:,1:-1])
            floor=self.sample(u)+width[active]*1000.+2.8
            u[:,1:,2]=np.maximum(u[:,1:,2],floor[:,1:])
        # Fade the bending correction in continuously at first contact.
        u=p[active]+(u-p[active])*ease(0.,2.1,d[active].max(1))[:,None,None]
        # The renderer joins adjacent samples. Constrain the span too.
        for _ in range(3):
            mid=.5*(u[:,1:]+u[:,:-1])
            miss=np.maximum(0.,self.sample(mid)+2.35-mid[:,:,2])
            correction=np.zeros_like(u[:,:,2])
            correction[:,1:]=miss
            correction[:,:-1]=np.maximum(correction[:,:-1],miss)
            correction[:,1]+=miss[:,0]
            u[:,1:,2]+=correction[:,1:]
        out=points.copy()
        out[active]+=(u-p[active])@self.rotation.T*.001
        return out,len(active)

def support(base,body,garment,index,back=False):
    R,_,origin=base.body_pose(body)
    front=Front(origin,R,-1 if back else 1)
    front.add(body,base.skin[~base.keep])
    n=base.faces[base.p[base.faces,1].max(1)<-130.]
    front.add(body,n)
    for k in ('robe','mantle','belt'):
        if k+'_vertices' in garment:
            v=garment[k+'_vertices']
            front.add(v[index] if v.ndim==3 else v,garment[k+'_faces'])
    return front.finish()

def transport(obj,front,history=None,back=None,delay=.56):
    if not 0.<=delay<1.:raise ValueError('delay')
    p=obj['strands'].astype(float)
    raw=p.copy()
    arclength=np.cumsum(np.linalg.norm(np.diff(p,axis=1,prepend=p[:,:1]),axis=2),axis=1)
    free=np.isin(obj['kind'],[0,1])
    flex=ease(.008,.070,arclength)*free[:,None]
    # The inertial state is deliberately independent of cloth correction.
    if history is not None:
        if 'free' in history:
            prev=history['free']
            if prev.shape!=p.shape:raise ValueError('cannot mix different grooms in one shot')
            p+=delay*flex[:,:,None]*(prev-raw)
        history['free']=p.copy()
    delayed=np.linalg.norm(p-raw,axis=2).max()*1000
    active=0
    for k,grid in ((1,front),(0,back)):
        if grid is None:continue
        indices=np.flatnonzero((obj['kind']==k)&(arclength[:,-1]>.006))
        if len(indices):
            p[indices],n=grid.bend(p[indices],obj['radii'][indices])
            active+=n
    obj['hair'].reshape(*p.shape[:2],2,3)[:]+=(p-raw)[:,:,None,:]
    obj['strands'][:]=p
    obj['lag_mm']=np.array(delayed);obj['contacts']=np.array(active)
    return p
