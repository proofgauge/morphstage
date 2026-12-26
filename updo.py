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
        # Work in the scalp tangent plane as the part turns into two swept
        # sections. Keep a fine filament silhouette within the veil clearance.
        dis=sign[:,None]
        exposed=ease(34,65,y)[:,None]*ease(-59,4,z)[:,None]
        reach=(.176+.09*cv[1,:,None]+.094*exposed)
        v=unit(from0[:,None,:]*.96+(via-from0)[:,None,:]*(t*reach)[...,None])
        v[:,:,1]+=.023*exposed*np.sin(3.15*t)*(.88+.39*np.cos(phase[:,None]))
        v[:,:,0]+=.017*np.sin(5.7*t+phase[:,None])*(t**2)*dis
        h=.24+.81*ease(0.,.31,t)+exposed*(.84+.55*cv[5,:,None])*np.sin(np.pi*t)
        bundle=surface(v,h)
        return r[:,None,:]+(bundle-r[:,None,:])*ease(0,.42,t)[...,None]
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
        # Locks from both temples join a sloping plait. End it in the nape,
        # taper its height towards the part and tuck the ends into the sweep.
        theta=np.arctan2(x,z+75.)
        m=(cv[5]>.04)&(abs(theta)<2.68)&(y>-8.)
        az=theta[m,None]
        side=np.where(az<0,-1.,1.)
        travel=az+side*(1.31+.44*cv[0,m,None])*t
        bend=np.minimum(3.12,abs(travel))
        course=np.floor(3*(cv[1,m,None]+.5))*(2*np.pi/3)
        twist=bend*8.4+course+.28*np.sin(bend*4.)
        section=ease(.06,.88,bend)*ease(3.18,2.37,bend)
        lat=.46+.42*np.cos(bend)+.09*np.sin(2.6*bend)+.08*side*np.sin(bend)
        lat+=section*(.074*np.sin(twist)+.088*cv[6,m,None])
        lat-=ease(2.2,3.12,bend)*.31
        direction=np.stack([side*np.sin(bend)*np.cos(lat),np.sin(lat),np.cos(bend)*np.cos(lat)],2)
        over=3.8+section*(7.15+4.53*np.cos(2*twist)+5.1*cv[4,m,None])
        thread=surface(direction,over-6.*ease(2.68,3.12,bend))
        result[m]+=ease(.0,.46,t)[...,None]*(thread-result[m])
        # Return the ends under the occipital sweep, with no separate ring.
        m2=(z<-103)&(y<20.)
        phi=2*np.pi*cv[2,m2,None]+t*3.74
        course=17.+6.*np.cos(2*np.pi*cv[3,m2,None]+t*5.8)
        tucked=unit(np.stack([course*np.sin(phi),-32.+course*np.cos(phi),-99.+cv[0,m2,None]*t],2))
        base=surface(tucked,2.4+2.3*np.cos(phi*2.+.68))
        result[m2]+=ease(.08,.51,t)[...,None]*(base-result[m2])
    # Feed a veil of locks over the upper helix. Lower roots turn up
    # toward the bun, rather than stopping behind the ear on a hard line.
    az=np.arctan2(abs(x),z+75.)
    m=(az>.85)&(az<1.82)&(y<34.)&(y>-40.)&(cv[4]<.34)
    if np.any(m):
        ang=az[m,None]+t*(1.73+cv[1,m,None]*.35)
        down=16.5+13.*cv[3,m,None]
        h=y[m,None]*(1-t)-41.*t-down*np.sin(np.pi*t)
        direction=np.stack([sign[m,None]*np.sin(ang),h/96.,np.cos(ang)],2)
        pass_ear=np.exp(-((ang-1.47)/.27)**2)
        lock=surface(direction,3.8+cv[5,m,None]*3.+pass_ear*(6.9+cv[6,m,None]*3.7))
        result[m]+=ease(0.,.19,t)[...,None]*(lock-result[m])
    m=(az>1.72)&(y<-19.)
    ang=az[m,None]+(3.07-az[m,None])*t
    h=y[m,None]*(1.-t)+t*(-34.+cv[3,m,None]*21.)-7.*np.sin(t*np.pi)
    direction=np.stack([sign[m,None]*np.sin(ang),h/88.,np.cos(ang)],2)
    feed=surface(direction,2.8+cv[4,m,None]*2.8+2.1*np.sin(t*3.7))
    result[m]+=ease(0.,.18,t)[...,None]*(feed-result[m])
    result[:,0]=r
    return result
