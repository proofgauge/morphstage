"""Parted hair over the actor's own crown, nape coil and three-strand coronet."""
import numpy as np
from anatomy import unit,ease

def route(style,r,face,variates,U):
    cen=np.array([0.,1.,-75.])
    radii=np.array([77.,104.,96.])
    # A radial envelope from this actor's scalp. Mask ears and low facial points.
    q=(face-cen)/radii
    mask=(q[:,1]>-.62)&~((abs(q[:,0])>.87)&(q[:,1]<.17)&(abs(q[:,2])<.36))
    q=q[mask]
    def coords(p):
        return ((np.arctan2(p[...,0],p[...,2])+np.pi)*72/(2*np.pi),
            np.clip((np.arcsin(np.clip(unit(p)[...,1],-1,1))+np.pi/2)*32/np.pi,0,31.99))
    x,y=coords(q)
    mesh=np.full((72,33),.88)
    np.maximum.at(mesh,(np.rint(x).astype(int)%72,np.rint(y).astype(int)),np.linalg.norm(q,axis=-1))
    for _ in range(2):
        mesh=np.maximum(mesh,np.maximum(np.roll(mesh,1,0),np.roll(mesh,-1,0))-.016)
        mesh[:,1:]=np.maximum(mesh[:,1:],mesh[:,:-1]-.021)
        mesh[:,:-1]=np.maximum(mesh[:,:-1],mesh[:,1:]-.021)
    mesh[:,-1]=mesh[:,-1].max()
    def surface(p,extra):
        h,k=coords(p);i=h.astype(int);j=k.astype(int)
        a=h-i;b=k-j
        b0=(1-a)*mesh[i%72,j]+a*mesh[(i+1)%72,j]
        b1=(1-a)*mesh[i%72,j+1]+a*mesh[(i+1)%72,j+1]
        return cen+unit(p)*((b0*(1-b)+b1*b)[...,None]*radii+np.asarray(extra)[...,None])
    x,y,z=r.T;cv=variates
    sign=np.where(x>.6*np.sin(z*.041),1.,-1.)
    phase=np.floor((y-.32*z)/9.)*.969+1.56*sign+cv[0]*.38
    from0=unit((r-cen)/radii)
    # Sweep diagonally back on either side of a narrow centre part.
    via=unit(np.stack([sign*(.97+.11*cv[1]),.45+.5*ease(16.,96.,y)+.04*np.cos(phase),-.13+.32*cv[4]],1))
    rear=unit(np.stack([.25*sign+.29*cv[1],-.37+.18*cv[2],-1.+.05*cv[3]],1))
    t=U.reshape(1,-1)
    if style=='under':
        # Low-profile parting, omit the chignon under a veil.
        v=unit(from0[:,None,:]*.96+(via-from0)[:,None,:]*(t*.19)[...,None])
        bundle=surface(v,.36+1.06*ease(0.,.33,t))
        return r[:,None,:]+(bundle-r[:,None,:])*ease(0,.57,t)[...,None]
    u=(t*(.805+.18*cv[6,:,None]))[...,None]
    u*=1.-.37*ease(-97.,-159.,z)[:,None,None]
    u=np.clip(u,0.,1.)
    bend=(1-u)**2*from0[:,None]+2*u*(1-u)*via[:,None]+u*u*rear[:,None]
    bend[:,:,1]+=(.028*np.sin(phase[:,None]+8*t)+.039*cv[1,:,None])*ease(0,.3,t)
    extra=3.1+2.43*np.sin(np.pi*t)+2.35*np.cos(phase[:,None])+.88*np.cos(13*t+phase[:,None])+.93*cv[8,:,None]
    result=surface(bend,extra)
    # Low intertwined bun, fed by occipital locks.
    if style=='coil':
        m=(z<-104)&(cv[8]>.04)
        a=6.283*cv[2,m,None]+.35*phase[m,None]
        radial=2*np.pi*cv[5,m,None]
        wind=radial+7.4*(t-.46)+.36*np.sin(phase[m,None])
        angle=a+3.32*(t-.46)
        R=20.8+11.8*np.cos(wind)+4.1*cv[3,m,None]
        coil=np.stack([R*np.sin(angle),-46.+.91*R*np.cos(angle),
                       -169.-19.6*np.sin(wind)+5.6*cv[6,m,None]],2)
        result[m]+=ease(.02,.44,t)[...,None]*(coil-result[m])
    else:
        # Three phase-shifted plaits cross over and under a swept band.
        m=(cv[5]>.06)
        theta=np.arctan2(x[m],z[m]+75.)
        side=np.where(cv[7,m]>0,1.,-1.)
        travel=theta[:,None]+side[:,None]*(.98+.32*cv[0,m,None])*t
        course=(np.floor(3*(cv[1,m,None]+.5))*(2*np.pi/3))
        twist=travel*8.+course
        lat=.50+.331*np.cos(travel)+(.066*np.sin(twist)+.072*cv[6,m,None])
        direction=np.stack([np.sin(travel)*np.cos(lat),np.sin(lat),np.cos(travel)*np.cos(lat)],2)
        over=9.8+4.3*np.cos(2*twist)+5.65*cv[4,m,None]
        thread=surface(direction,over)
        result[m]+=ease(.0,.32,t)[...,None]*(thread-result[m])
    result[:,0]=r
    return result
