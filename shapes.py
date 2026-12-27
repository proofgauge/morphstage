"""Triangular skin patches, curved tufts and swept bones. +X forward, +Z up."""
from functools import lru_cache
from math import cos,sin,pi
import numpy as np
from scipy.interpolate import PchipInterpolator
V=np.asarray
I=np.eye(3)
def unit(x):
    return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-10)
def rz(a):
    return V([[cos(a),-sin(a),0],[sin(a),cos(a),0],[0,0,1]])
def ry(a):
    return V([[cos(a),0,sin(a)],[0,1,0],[-sin(a),0,cos(a)]])
def rx(a):
    return V([[1,0,0],[0,cos(a),-sin(a)],[0,sin(a),cos(a)]])
def frame(d):
    z=unit(V(d))
    u=unit(np.cross([0,0,1] if abs(z[2])<.92 else [1,0,0],z))
    return V([u,np.cross(z,u),z]).T
@lru_cache(None)
def grid(rows,cols):
    a=np.arange(cols*(rows-1)).reshape(-1,cols)[:,:-1].ravel()
    return np.int32(np.stack([a,a+1,a+cols+1,a,a+cols+1,a+cols],1).reshape(-1,3))
def join(items):
    points,faces=zip(*items)
    offsets=np.cumsum([0]+[len(p) for p in points])
    return np.ascontiguousarray(np.vstack(points),np.float32),np.ascontiguousarray(np.vstack([a+b for a,b in zip(faces,offsets)]),np.int32)
def transform(chunk,point,m=I):
    a,f=chunk
    out=a.copy()
    m=np.float32(m)
    out[:,:3]=a[:,:3]@m.T+np.float32(point)
    out[:,3:6]=a[:,3:6]@m.T
    return out,f

class Skin:
    def __init__(self,seed=5,lod=1):
        self.parts=[]
        self.lod=lod
        self.rng=np.random.default_rng(seed)
        self.r=self.rng.uniform

    def mesh(self,p,n,c,f,shine=.01):
        p=np.float32(p).reshape(-1,3)
        n=unit(V(n).reshape(-1,3))
        color=np.broadcast_to(c,p.shape) if V(c).ndim<=1 else np.broadcast_to(V(c).reshape(-1,3),p.shape)
        self.parts.append((np.float32(np.c_[p,n,color,np.full(len(p),shine)]),f))

    def patch(self,p,c,shine=.01,n=None):
        if n is None:
            n=unit(np.cross(np.gradient(p,axis=1),np.gradient(p,axis=0)))
        self.mesh(p,n,c,grid(*p.shape[:2]),shine)
        return p,n

    def oval(self,center,radii,col,rot=I,k=20,shine=.011):
        k=max(8,int(k*self.lod))
        t,z=np.meshgrid(np.linspace(0,2*pi,k+1),np.linspace(-pi/2,pi/2,1+k//2))
        u=np.stack([np.cos(t)*np.cos(z),np.sin(t)*np.cos(z),np.sin(z)],2)
        p=(u*radii)@rot.T+center
        n=unit((u/radii)@rot.T)
        if callable(col):
            col=col(u)
        self.patch(p,col,shine,n)
    def path(self,pts,radius,col,k=8,shine=.012):
        a=V(pts)
        if np.isscalar(radius):
            radius=np.full(len(a),radius)
        t=unit(np.gradient(a,axis=0))
        v=frame(t[0])[:,0]
        x=[]
        for w in t:
            v=unit(v-w*np.dot(v,w))
            x.append(v)
        r=np.linspace(0,2*pi,max(5,int(self.lod*k))+1)[None,:,None]
        n=V(x)[:,None,:]*np.cos(r)+np.cross(t,x)[:,None,:]*np.sin(r)
        p=a[:,None,:]+n*V(radius)[:,None,None]
        self.patch(p,col,shine,n)
    def loft(self,profile,col,rows=62,cols=62,deform=None):
        # Profile: longitudinal station, centre height, half width,
        # dorsal radius and ventral radius.
        q=V(profile)
        size=max(14,int(rows*self.lod))
        x=np.linspace(q[0,0],q[-1,0],size)
        c,w,h,b=PchipInterpolator(q[:,0],q[:,1:])(x).T
        a,x=np.meshgrid(np.linspace(-pi,pi,max(17,int(cols*self.lod))+1),x)
        y=np.cos(a)*w[:,None]
        z=c[:,None]+np.sin(a)*np.where(np.sin(a)>0,h[:,None],b[:,None])
        p=np.stack([x,y,z],2)
        if deform is not None:
            p=deform(p,a)
        colors=col(p,a) if callable(col) else col
        tangent=np.roll(p,-1,axis=1)-np.roll(p,1,axis=1)
        tangent[:,0]=tangent[:,-1]=p[:,1]-p[:,-2]
        n=unit(np.cross(tangent,np.gradient(p,axis=0)))
        self.patch(p,colors,n=n)
        return p,n,np.broadcast_to(colors,p.shape)

    def hair(self,p,n,c,count,length,width,flow=(0,0,-1),curl=0,spread=.22):
        # Narrow curved ribbons attached to the same points on every frame.
        count=int(count*self.lod**2)
        if count<1:return
        p,n,c=[a.reshape(-1,3) for a in (p,n,c)]
        idx=self.rng.integers(0,len(p),count)
        a=self.r(0,1,(count,1))
        b=self.r(-1,1,(count,3))
        v=n[idx]
        d=V(flow)
        if d.ndim!=1:d=d.reshape(-1,3)[idx]
        d=unit(d+v*.61+spread*b)
        right=unit(np.cross(d,b))
        origins=p[idx]-v*.0014
        sizes=self.r(.58,1.36,(count,1,1))*length
        steps=7 if curl else 4
        s=np.linspace(0,1,steps)[None,:,None]
        mid=origins[:,None,:]+sizes*(d[:,None,:]*s+v[:,None,:]*s*(1-s)*.75)
        if curl:
            theta=s*7.8+a[:,None,:]*6.283
            mid+=curl*sizes*((np.cos(theta)-np.cos(theta[:,:1]))*right[:,None,:]+
                               (np.sin(theta)-np.sin(theta[:,:1]))*v[:,None,:])
        w=right[:,None,:]*width*(1-.963*s)*(.48+a[:,None])
        pts=np.stack([mid+w,mid-w],2)
        normals=unit(v+b*.27)
        normals=np.broadcast_to(normals[:,None,None,:],pts.shape)
        color=np.broadcast_to(c[idx][:,None,None,:]*(.665+.456*s[:,:,None,:])*
                              self.r(.76,1.23,(count,1,1,1)),pts.shape)
        f=(grid(steps,2)[None,:,:]+np.arange(count)[:,None,None]*(2*steps)).reshape(-1,3)
        self.mesh(pts,normals,color,f)
    def finish(self):
        return join(self.parts)
