"""Fit the underarm and the palm contacts on fixed GNM positions."""
import numpy as np
from wear import surf,KEEP,N
from loom import ease

def spread(q,flag,n=6):
    for _ in range(n):
        v=flag[q].mean(1)
        hot=np.where(v>.0001)[0]
        if not len(hot):break
        np.maximum.at(flag,q[hot],.93*v[hot,None])
    return flag

def place(w,body,parts,i,seat):
    from wear import Form
    from mathutils.bvhtree import BVHTree
    frame=Form(w,body)
    yaw=frame.yaw
    c=frame.c
    skin=surf(body,w.faces)
    robe,q,_=parts['robe']
    belt,f,_=parts['belt']
    p=robe[i].astype(float)
    band=belt[i].astype(float)
    sleeve=len(KEEP)-1440
    def boundary(v,faces):
        return BVHTree.FromPolygons(v.tolist(),faces.tolist(),all_triangles=False)
    shell=boundary(p,q)
    sash=boundary(band,f)
    if not skin.overlap(shell) and not skin.overlap(sash) and not shell.overlap(sash):return
    # Under a resting hand the sheet has to fit between two surfaces.
    # Resolve both faces of the gap before doing local edge contact.
    if not seat and len(p)==len(KEEP):
        labels=w.labels[w.faces]
        leg=surf(body,w.faces[np.all((labels>=56)|(labels<=4),1)])
        palm=surf(body,w.faces[np.any(((labels>=10)&(labels<32))|((labels>=34)&(labels<56)),1)])
        v=(p[:sleeve]-c)@yaw
        for side in (-1,1):
            n=side*yaw[:,0]
            sel=(side*v[:,0]>.116)&(v[:,1]<-.109)&(v[:,1]>-.45)
            ids=np.where(sel)[0]
            h=p[ids]-(side*v[ids,0])[:,None]*n
            left=np.array([leg.ray_cast(o+.37*n,-n,.37)[3] for o in h],float)
            right=np.array([palm.ray_cast(o,n,.4)[3] for o in h],float)
            lo=np.nan_to_num(.37-left,nan=.061)
            hi=np.nan_to_num(right,nan=.48)
            gap=hi-lo
            target=np.minimum(hi-.006,lo+np.minimum(.008,.47*gap))
            dx=np.maximum(lo+.004,target)-v[ids,0]*side
            delta=np.zeros(len(p))
            delta[ids]=np.minimum(0.,dx)*ease(.36,.235,hi)*ease(.13,.19,-v[ids,1])
            for _ in range(6):
                cells=delta[q].mean(1)
                np.minimum.at(delta,q,.86*cells[:,None])
            delta[ids]=np.maximum(delta[ids],lo+.0035-v[ids,0]*side)
            delta[:sleeve]*=ease(.093,.147,-v[:,1])
            p+=delta[:,None]*n
    def solve(x,faces,isband):
        for j in range(38):
            t=boundary(x,faces)
            pairs=t.overlap(skin)
            if not pairs:break
            a,b=np.array(pairs).T
            lab=w.labels[w.faces[b,0]]
            arm=((lab>=9)&(lab<=31))|((lab>=33)&(lab<56))
            hand=arm&~np.isin(lab,[9,33])
            trunk=~arm
            rel=(x-c)@yaw
            update=np.zeros_like(x)
            def mark(g):
                v=np.zeros(len(x))
                v[faces[a[g]]]=1.
                return spread(faces,v,6 if j<10 else 2)
            if arm.any():
                own=arm&~hand
                tr=mark(own)
                side=np.sign(rel[:,0])
                update[:,0]-=.0041*side*tr
                if hand.any():
                    m=mark(hand)
                    if seat:
                        if isband:
                            update[:,0]-=.006*side*m
                        else:
                            update[:,1]-=.0037*m
                    else:update[:,0]-=.005*side*m
            if trunk.any():
                h=mark(trunk)
                if seat:
                    low=ease(.069,.025,x[:,1]-seat)
                    update[:,1]-=.0028*low*h
                    update[:,0]+=.0027*(1-low)*h*np.sign(rel[:,0])
                else:
                    update[:,0]+=.0037*h*np.sign(rel[:,0])
            rate=1.-.91*ease(9.,22.,j)
            x+=rate*update@yaw.T
            if j>7 and not seat and not isband:
                # When both sides become active, allow tangential slip
                # around the thumb instead of alternating normal impulses.
                k=faces[a[hand]]
                if len(k):
                    z=np.unique(k)
                    if np.all(z<sleeve):
                        x[z]+=.00082*yaw[:,2]
    solve(p,q,False)
    solve(band,f,True)
    # Re-thread the band between the torso and a resting sleeve. The
    # adjustable turns must stay outside the first panel and under the cuff.
    for _ in range(16):
        pairs=boundary(band,f).overlap(boundary(p,q))
        if not pairs:break
        a,b=np.array(pairs).T
        over=np.any(q[b]>=sleeve,1)
        direction=(band-c)@yaw
        direction[:,1]=0.
        direction/=np.maximum(.01,np.linalg.norm(direction,axis=1)[:,None])
        if np.any(~over):
            m=np.zeros(len(band))
            m[f[a[~over]]]=1.
            band+=.00155*spread(f,m)[:,None]*(direction@yaw.T)
        if over.any():
            m=np.zeros(len(p))
            m[q[b[over]]]=1.
            p[:,1]+=.002*spread(q,m)
        solve(band,f,True)
        solve(p,q,False)
    robe[i]=p
    belt[i]=band

def fit(w,b,parts,seat):
    for i,body in enumerate(b):place(w,body,parts,i,seat)
