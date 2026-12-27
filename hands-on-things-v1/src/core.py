"""World space is Y up, forward Z. All internal lengths in the base rig's metres."""
from pathlib import Path
import json,sys
import numpy as np
from functools import lru_cache
from types import SimpleNamespace
from scipy.spatial.transform import Rotation
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'base'))
from rig import V,UP as Y,X,Z,SIDES,basis,rx,ry,rz,align,unit
from pose import solve
from stride import Roll
from digits import hinge
from math import pi
data=json.loads((ROOT/'skeleton.json').read_text())
names=data['names']
parent=data['parents']
B=np.array(data['bind'])
I=np.eye(3)
def xyz(x=0,y=0,z=0):return np.stack(np.broadcast_arrays(x,y,z),axis=-1)
def unitv(p):return p/np.maximum(1e-13,np.linalg.norm(p,axis=-1,keepdims=True))
def apply(a,b):return np.einsum('...ij,...j->...i',a,b)
def T(a):return np.swapaxes(a,-1,-2)
def rot(q):
    return Rotation.from_rotvec(q).as_matrix()
def pitch(t):return rot(np.asarray(t)[...,None]*X)
def yaw(t):return rot(np.asarray(t)[...,None]*Y)
def roll(t):return rot(np.asarray(t)[...,None]*Z)
def alignv(a,b):
    a,b=unitv(a),unitv(b)
    u=np.cross(a,b)
    cos=(a*b).sum(-1)
    x,y,z=u.T;zero=x*0
    k=np.stack([xyz(0,-z,y),xyz(z,0,-x),xyz(-y,x,0)],axis=1)
    r=I+k+(k@k)/np.maximum(1.e-10,1+cos)[:,None,None]
    for j in np.flatnonzero(cos<-.999999):
        r[j]=align(np.broadcast_to(a,b.shape)[j],b[j])
    return r

def ramp(x,a=0,b=1):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)
def mix(a,b,v):
    return np.asarray(a)+np.asarray(v)[...,None]*(np.asarray(b)-a)
def chain(t,*keys):
    v=np.zeros((len(t),3))+keys[0][1]
    for (a,p),(b,q) in zip(keys,keys[1:]):v+=ramp(t,a,b)[:,None]*(V(q)-p)
    return v

def ik(p,r,j,target,pole,base):
    # Batched equivalent of pose.solve, with the same straight-limb reserve.
    a,b=np.diff(B[j:j+3],axis=0)
    d=target-p[:,j];l=np.linalg.norm(d,axis=1)
    n=unitv(d)
    c=np.minimum(l,np.linalg.norm(a)+np.linalg.norm(b)-.0006)
    c=np.maximum(c,abs(np.linalg.norm(a)-np.linalg.norm(b))+.00001)
    s=.5*(a@a-b@b+c*c)/c
    h=np.sqrt(np.maximum(0,a@a-s*s))
    p[:,j+1]=p[:,j]+s[:,None]*n+h[:,None]*unitv(pole-n*(pole*n).sum(-1)[:,None])
    p[:,j+2]=p[:,j]+c[:,None]*n
    for k,v in ((j,a),(j+1,b)):r[:,k]=alignv(apply(base,v),p[:,k+1]-p[:,k])@base
    return np.abs(c-l)

# Base local hand axes. +Z toward fingertips. In this orientation, both thumbs are up.
def palm(side):
    h=11 if side<0 else 35
    u=unit(B[h+9]-B[h]);x=unit(np.cross(B[h+5]-B[h+17],u))
    frame=np.column_stack([x,np.cross(u,x),u])
    return h,frame,(B[h+1:h+21]-B[h])@frame
RADIUS=[.0094,.0081,.0083,.0079,.00745]
SIZES={'rod':.0145,'staff':.018,'tool':.0085,'cord':.006,'ball':.019,'edge':.016,'leaf':.002,'loaf':.018}
def tangent(xz,r,sign):
    n=unit(xz)
    a=np.clip(r/np.linalg.norm(xz),0,1)
    return -n*np.sqrt(1-a*a)+np.array([-n[1],n[0]])*a*sign

@lru_cache(None)
def grip(side,kind):
    h,frame,q=palm(side)
    dim=SIZES[kind]
    slab=kind in ['edge','leaf','loaf']
    lift=dim+.0084
    wrist=V([side*.028,.006,lift-q[16,2]+.0004]) if slab else V([side*(dim+.023),.007,-.076])
    # Segment lengths and proximal offsets are inherited, never rescaled per digit.
    target=[]
    for i in range(5):
        first=h+1+4*i
        p=q[i*4]+wrist
        path=[p]
        for j,L in enumerate(np.linalg.norm(np.diff(B[first:first+4],axis=0),axis=-1)):
            rad=dim+RADIUS[i]+.00042
            # Thumb passes the index on the proximal side of the cylinder.
            dy=.029 if not i and not j and not slab and kind!='ball' else 0
            L=np.sqrt(L*L-dy*dy)
            if slab:
                z=rad if i else -rad
                delta=np.clip(z-p[2],-.968*L,.968*L)
                d=V([-side*np.sqrt(L*L-delta*delta),0,delta])
            elif kind=='ball':
                e=-unit(p)
                d=e*np.sqrt(max(0,1-min(1.,rad/np.linalg.norm(p))**2))
                d+=unit(np.cross(e,Y))*side*(1 if i else -1)*min(1.,rad/np.linalg.norm(p))
                d=d*L
            else:
                a=tangent(p[[0,2]],rad,side*(1 if i else -1))
                d=V([a[0],dy,a[1]])*L
            p=p+d
            path.append(p)
        target.append(V(path))
    return wrist,V(target)

def fd(q,kind,side):
    rad=SIZES[kind]
    if kind in ['edge','leaf','loaf']:
        # The frame origin is the outer edge, and -side X runs into the object.
        d=abs(q+V([side*.129,0,0]))-[.129,.137,rad]
        return np.linalg.norm(d.clip(min=0),axis=-1)+np.minimum(d.max(-1),0)
    if kind=='ball':return np.linalg.norm(q,axis=-1)-rad
    d=xyz(np.linalg.norm(q[...,[0,2]],axis=-1)-rad,abs(q[...,1])-.055,-1)
    return np.linalg.norm(d.clip(min=0),axis=-1)+np.minimum(d.max(-1),0)

@lru_cache(None)
def bends(side,kind,pose):
    h,frame,q=palm(side)
    off,path=grip(side,kind)
    # Smooth bend across each knuckle for open, pointing and relaxed fingers.
    R=np.zeros((5,3,3,3));straight=R.copy()
    for i in range(5):
        k=4*i
        free=0.0 if pose=='flat' or (pose=='point' and i==1) else (.89 if pose=='point' else .23)
        for j in range(3):
            src=q[k+j+1]-q[k+j]
            d=path[i,j+1]-path[i,j]
            R[i,j]=align(src,d)
            if i==0:d=unit([-side*.34,.27,.59])
            else:
                tip=hinge(V([[0.,0.,0.],[0.,.023,0.]]),.004,free*(j+1),.0038)
                _,x,z=tip[1]-tip[0]
                d=unit([-side*z,(2.3-i)*.00091,x])
            straight[i,j]=align(src,d)
    vec=Rotation.from_matrix((T(straight)@R).reshape(-1,3,3)).as_rotvec()
    return straight.reshape(15,3,3),vec

def fingers(p,r,side,W,k,amount,pose):
    h,axes,_=palm(side)
    r[:,h]=W@axes.T
    init,v=bends(side,k,pose)
    moves=init@rot((amount[:,None,None]*v).reshape(-1,3)).reshape(-1,15,3,3)
    for i in range(5):
        a=h+1+4*i
        for j in range(4):
            b=a+j
            p[:,b]=p[:,parent[b]]+apply(r[:,parent[b]],B[b]-B[parent[b]])
            r[:,b]=W@moves[:,i*3+min(j,2)]@axes.T

@lru_cache(None)
def rollcurve(side):
    k=58 if side==-1 else 62
    # Flat shoe with round toe, all samples in the reference frame.
    pts=V([[0.,-.078,z] for z in (-.063,.01,.105,.159)])+B[k]
    w=SimpleNamespace(v=pts,soles={side:np.arange(4)},b=B)
    return Roll(w,side,k-2)
