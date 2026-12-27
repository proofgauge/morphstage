"""A binocular target with spherical sclera, curved limbus and iris fibres."""
import numpy as np
from anatomy import unit,linear,ease,follow_lid
def proportions(d):
    """Independent lateral translation of the orbit and reach of each canthus."""
    f=d['sex']=='F'
    a=d['tilt'];w=d['wide'];e=d['spacing']-1.
    spacing=13.7*e+(.56 if f else .05)+1.65*a
    length=(21.9*(w-.991)+4.*a+9.3*e+.64*d['build']-.21 if f
            else 18.5*(w-1.01)+3.*e-.17)
    if f:
        # Carry the variation of orbital spacing through the softened radix.
        spacing+=.32*(e-.026)
        length+=.092*(w-.985)
    length=np.clip(length,-2.45,2.05)
    return .5*(spacing+length),.5*length

def reach(x,amount):
    return amount*np.sign(x)*ease(6.,13.1,abs(x))

def corners(offset,side):
    # Small additional reach beyond the optical disc. Rotate the eye
    # within a fixed socket without shearing the pupil or iris.
    x=offset[...,0]
    reach=np.where(side*x<0.,1.68,.83)
    return np.sign(x)*reach*ease(6.85,11.6,abs(x))*ease(17.,12.,abs(x))*ease(12.2,4.5,abs(offset[...,1]))

def eyes(centres,d,target,far=False,study=False):
    seg=40 if far else 88
    phi=np.linspace(0.,2*np.pi,seg,endpoint=False)
    out=[]
    for c in centres:
        axis=unit(target-c)
        side=unit(np.cross([0.,1.,0.],axis))
        up=np.cross(axis,side)
        radius=14.92
        pupil=2.64
        polar=np.arcsin(np.array([.035,pupil*.86,pupil,pupil+.068,2.97,4.09,5.01,5.39,5.75,5.93,6.095,6.47,7.1])/radius)
        theta=np.r_[polar,np.linspace(.56,2.96,9 if far else 19),np.pi-.003]
        r=radius*np.sin(theta[:,None])
        depth=radius*np.cos(theta[:,None])
        R=r+phi[None]*0
        # Keep the corneal apex behind the resting eyelid carrier, even
        # on the lower upper lid of older actors. No blink-dependent scaling.
        wet=(theta[:,None]<.48)*.46*np.maximum(0,1-(r/6.7)**2)**1.35
        X=R*np.cos(phi);Y=R*np.sin(phi)
        v=c+(depth+wet)[:,:,None]*axis+X[:,:,None]*side+Y[:,:,None]*up
        extension=corners(v-c,np.sign(c[0]))*ease(-3.,4.,v[:,:,2]-c[2])
        v[:,:,0]+=extension*ease(.411,.55,theta[:,None])
        x=v[:,:,0]-c[0]
        v[:,:,0]+=reach(x,proportions(d)[1])*ease(-3.,4.,v[:,:,2]-c[2])*ease(.411,.55,theta[:,None])
        fiber=1+.18*np.sin(48*phi+.74*r)+.17*np.cos(33*phi-.42*r)+.095*np.sin(25*phi+r*.24)
        iris=.81*d['iris']*fiber[:,:,None]
        hue=iris*np.where(r[:,:,None]>4.9,.59,1.12)
        hue+=np.exp(-((r-3.)/.46)**2)[:,:,None]*[.103,.067,.008]
        hue=np.where(r[:,:,None]<pupil+.03,[.042,.023,.021],hue)
        eye=[.637,.606,.563] if not study else [.67,.61,.55]
        color=np.where(((R<5.97)&(theta[:,None]<.6))[:,:,None],hue,eye)
        color*=np.clip(1.-.080*np.maximum(Y+1.22,0),.39,1.)[:,:,None]
        if study:color=np.where(((R<5.7)&(theta[:,None]<.6))[:,:,None],[.26,.17,.098],eye)
        if not study and not d.get('classic'):
            # Use actual height in the skull, not just latitude on a rotating eye.
            tilt=np.rad2deg(np.arcsin(axis[1]))
            level=follow_lid(tilt,d)
            H=v[:,:,1]-c[1]
            shadow=ease(-1.25,5.4,H-.81*level)
            iris_mask=(R<5.97)&(theta[:,None]<.6)
            # Pigment only. Soft radial gradient, dark limbus and subtle inner fibres.
            tea=np.clip((float(np.mean(d['iris']))-.11)/.27,0,1)
            base=np.array([.134,.089,.063])+np.array([.186,.119,.082])*tea
            spokes=.043*np.cos(33*phi-.23*r)+.054*np.sin(46*phi+.71*r)+.037*np.cos(23*phi+r)
            fall=1.05-.23*ease(2.66,5.47,R)-.38*ease(4.67,6.,R)
            warm=base*(fall*(1.+spokes))[:,:,None]
            warm=np.where((R<=pupil+.03)[:,:,None],[.033,.026,.024],warm)
            white=np.array([.532,.505,.469])
            color=np.where(iris_mask[:,:,None],warm,white)
            color*=1.-np.where(iris_mask,.39,.55)[:,:,None]*shadow[:,:,None]
        ix=np.arange(R.size).reshape(R.shape)
        j=np.roll(ix,-1,1)
        q=np.stack([ix[:-1],ix[1:],j[1:],j[:-1]],-1).reshape(-1,4)
        uv=np.stack([X/31+.5,Y/31+.5],-1).reshape(-1,2)
        out.append((v.reshape(-1,3),q,linear(color.reshape(-1,3)),uv))
    return dict(eye=np.vstack([i[0] for i in out]),eye_faces=np.vstack([out[0][1],out[1][1]+len(out[0][0])]),eye_rgb=np.vstack([i[2] for i in out]),eye_uv=np.vstack([i[3] for i in out]))

def repose(base,d,rest,sockets):
    """Fit rest tarsal travel from the meridional section of the actual socket.
    Use a fixed sight line. An animated gaze must not re-fit the resting lids.
    """
    up=13.5-5.*ease(33.,78.,d['age']) if d['sex']=='F' and d['hair']!='under' else 0.
    aim=np.array([160.,6.-up,1288.])
    result=[]
    for c in sockets:
        ray=unit(aim-c)
        x=14.95*ray[0]
        top=5.93+13.69*ray[1]
        bottom=top-11.86
        # Cross each triangle with the vertical plane through the pupil.
        p=rest[base.ix]-c
        near=(abs(p[:,0]-x)<9)&(abs(p[:,1])<12)&(p[:,2]>8)
        tri=p[base.f[near[base.f].any(1)]]
        a=tri[:,:,0]<x
        q=tri[(a.any(1))&(~a.all(1))]
        k=q[:,:,0]<x
        edge=k!=np.roll(k,-1,axis=1)
        l=q[edge];r=np.roll(q,-1,axis=1)[edge]
        ends=(l+(r-l)*((x-l[:,0])/(r[:,0]-l[:,0]))[:,None]).reshape(-1,2,3)
        y=np.arange(-8.,8.01,.025)
        u=(y-ends[:,0,1,None])/(ends[:,1,1,None]-ends[:,0,1,None]+1.e-12)
        z=ends[:,0,2,None]+u*(ends[:,1,2,None]-ends[:,0,2,None])
        globe=np.sqrt(14.92**2-x*x-y*y)+.46*np.maximum(0.,1.-((y-14.92*ray[1])/6.7)**2)**1.35
        seen=y[~((z>globe)&(u>=0.)&(u<=1.)).any(0)]
        if not len(seen):raise ValueError("closed neutral socket")
        # A small part of the margin translation is absorbed by the return.
        level=1.54+.16*np.tanh((d['rest_lid']-.61)*2.4)+.05*np.cos(.1*d['seed'])
        catch=.12+.075*np.sin(.14*d['seed'])
        result.append(np.clip([(top-seen.max()-level)*1.06,(bottom-seen.min()+catch)*1.07],-1.15,1.15))
    return result
