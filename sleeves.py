"""Wrist-length option. Transport a real cuff loop along the measured arm."""
import numpy as np
from actors import unit,soft,align
from wear import grid,FACES,UV,KEEP,TAU,CUFF

COUNT=18
CIRC=60

def layout():
    fs=[FACES]
    uv=[UV.copy()]
    for j in range(2):
        n=len(KEEP)+j*COUNT*CIRC
        _,q,t=grid(COUNT+1,CIRC,n-CIRC)
        q=q.reshape(-1,4)
        edge=q<n
        q[edge]+=len(KEEP)-1440+720*(j+1)-n
        t=t.reshape(-1,4,2)
        # Assign the original upper sleeve to the first portion of the warp.
        sel=slice(len(FACES)-1440+j*720,len(FACES)-720+j*720)
        uv[0][sel,:,1]=.6+.4*uv[0][sel,:,1]
        t[:,:,1]*=.6
        if j==0:q,t=q[:,::-1],t[:,::-1]
        fs.append(q);uv.append(t)
    return np.concatenate(fs),np.concatenate(uv)

def extend(form,robe,reach,loosen=1.):
    extra=[]
    phi=TAU*np.arange(CIRC)/CIRC
    co,si=np.cos(phi),np.sin(phi)
    for j,side in enumerate((-1,1)):
        (sh,a),(b,wrist)=form.sleeves[j]
        elbow=.5*(a+b)
        u,v=unit(elbow-sh),unit(wrist-elbow)
        root=(robe[-1440+j*720:][:720]-form.c)@form.r
        stack=root.reshape(12,60,3)
        # The average of a whole stripe gives a stable radial orientation
        # even when the shoulder deforms at the armpit.
        x=stack[6].T@co
        x=unit(x-u*(u@x))
        z=side*np.cross(u,x)
        first=stack[4]
        points=[first]
        direction=co[:,None]*x+si[:,None]*z
        fore=direction@align(u,v).T
        bisector=unit(u+v)
        # Both arms of the bend meet on the same oblique section.
        # The inside travels a shorter radius than the outside.
        corner=direction-np.outer(direction@bisector,u)/(u@bisector)
        fold=soft(.44,-.2,u@v)
        cuff=.913-.046*soft(.28,.13,abs(wrist[0]))
        for k in range(1,COUNT+8):
            phase=min(1.,k/7.)
            h=max(0.,(k-7.)/COUNT)*reach*cuff
            bend=soft(-.32,.38,(k-7.)/14.)
            center=sh+(elbow-sh)*(.493+.507*phase)+(wrist-elbow)*h
            axis=unit(u*(1-bend)+v*bend)
            normal=(1-phase)*direction+phase*corner if k<=7 else (1.-h)*corner+h*fore
            # Slightly oval section and asymmetric slack under gravity.
            size=np.interp(k,[0,3,7,10,15,20,25],[.081,.075,.071,.069,.063,.058,.052])
            radius=(size+.013*(1.-reach)*soft(14.,24.,k))*loosen+.0027*np.sin(5*phi+.15*k)+.0023*np.sin(3*phi-.12*k)
            slack=soft(.36,-.84,normal[:,1])
            radius+=.009*slack+.003*np.cos(8*phi-.12*k)
            ring=center+radius[:,None]*normal
            ring+=.005*np.sin(3*phi+.12*k)[:,None]*axis*soft(18,25,k)
            ring+=(first-ring)*(1.-soft(0.,5.,k))
            points.append(ring)
        result=np.array(points)
        for _ in range(4):
            result[1:-1]+=.23*(result[2:]+result[:-2]-2*result[1:-1])
        result=np.concatenate([stack[:4],result])
        # Redistribute the shortened axilla section instead of doubling it
        # back under a sharply flexed elbow.
        row=np.arange(30)[:,None]
        lateral=soft(5.,14.,np.arange(CIRC))*soft(48.,35.,np.arange(CIRC))
        inside=soft(.0,3.,row)*soft(15.,10.,row)*lateral
        stretch=np.arange(12)[:,None,None]/11.
        line=(1-stretch)*result[:1]+stretch*result[11:12]
        result[:12]+=(line-result[:12])*inside[:12,:,None]*.78
        for _ in range(22):
            p=.51*(np.roll(result,1,0)+np.roll(result,-1,0))+.49*(np.roll(result,1,1)+np.roll(result,-1,1))
            result+=.31*inside[:,:,None]*(p-2.*result)
        # The underside of a folded forearm is pressed toward the arm by
        # the chest panel. Distribute its slack into the outside of the bend.
        across=soft(-.32,-.81,side*v[0])*soft(.04,.18,elbow[2])
        result[:,:,2]+=.0185*across*soft(6,12,row)*soft(25,17,row)*soft(.212,.116,result[:,:,2])
        close=soft(.319,.21,abs(elbow[0]))*soft(.31,.19,elbow[2])
        result[:,:,0]+=side*close*soft(.31,.122,np.abs(result[:,:,0]))*soft(0.,3.,row)*soft(15.,11.,row)*.041
        # A thick arm consumes some of the ease at the inner elbow.
        # Smooth the transition over the torso-facing armhole sectors.
        chest=form.spine[(form.spine[:,1]>.07)&(form.spine[:,1]<.18),2].max()
        ease=soft(.151,.156,chest)*across
        if ease:
            patch=soft(9,19,np.arange(CIRC))*soft(37.,27.,np.arange(CIRC))*soft(13.,7.,row)
            for _ in range(19):
                pad=np.pad(result,((1,1),(0,0),(0,0)),mode='edge')
                p=pad[2:]+pad[:-2]+np.roll(result,1,1)+np.roll(result,-1,1)
                result+=.2*ease*patch[:,:,None]*(p-4*result)
            result[:,:,0]-=side*.011*ease*patch*soft(0.,4.,row)
            result[:,:,2]+=.023*ease*soft(0.,5.,row)*soft(22.,14.,row)*soft(.21,.13,result[:,:,2])
        result=result@form.r.T+form.c
        robe[-1440+j*720:][:720].reshape(12,60,3)[:]=result[:12]
        extra.append(result[12:].reshape(-1,3))
    return np.concatenate([robe]+extra)
