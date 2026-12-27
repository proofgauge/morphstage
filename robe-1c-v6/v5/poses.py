"""Costume studies. Pose the original GNM point order through the articulated skeleton."""
import math
from pathlib import Path
import argparse
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import actors as ac
from actors import soft,unit,align,rx,ry,rz


def swivel(p,r,j,end,q):
    chain=slice(j,end)
    p[chain]=p[j]+(p[chain]-p[j])@q.T
    r[chain]=q@r[chain]


def aim(p,r,j,end,d):
    swivel(p,r,j,end,align(p[j+1]-p[j],np.array(d)))


def blend_arm(p,r,j,d,w):
    a=unit(p[j+1]-p[j])
    aim(p,r,j,32 if j<32 else 56,(1-w)*a+w*unit(np.array(d)))


def neutral(w):
    p,r=ac.at(w,0,0.)
    for side,_,arm in ac.SIDES:
        for j,a in ((arm+1,.062),(arm+2,.183)):
            swivel(p,r,j,arm+24,rz(-side*a))
    return p,r


def support(p,r,swing):
    # The forearm accepts the drape across the ulna. Leave some
    # counter-swing through the upper arm while keeping the hand low.
    aim(p,r,33,56,(.39,-1.,-.15+.106*swing))
    aim(p,r,34,56,(.074,-.685,.789+.055*swing))
    swivel(p,r,35,56,ry(-.07))
    swivel(p,r,35,56,rz(.065))


def grounded(w,v):
    for side,j,_ in ac.SIDES:
        feet=np.isin(w.labels,(j+2,j+3))
        mask=(v[:,0]*side>0)&(v[:,1]<.18)
        v[mask,1]-=v[feet,1].min()*soft(.18,.05,v[mask,1])
    return v


def wrapped(w,kind,frame,n):
    walk=kind in ('worker','elder')
    t=frame/max(1,n-1)
    phase=frame*ac.PERIOD/n
    poses=[]
    for k in ([int(phase),int(phase)+1] if walk else [0]):
        p,r=ac.at(w,k) if walk else neutral(w)
        if kind!='veil':
            support(p,r,math.cos(math.tau*k/ac.PERIOD-.18) if walk else 0.)
            swivel(p,r,10,32,rz(-.218 if walk else -.151))
        if kind=='reach':
            a=soft(.055,.89,t)
            b=soft(.14,.90,t)
            # Lead with the elbow and open the palm on the way out.
            blend_arm(p,r,9,(-.44,-.54,1.),a)
            blend_arm(p,r,10,(-.038,.189,1.),b)
            swivel(p,r,11,32,rz(.45*b))
        ac.curve_fingers(w,p,r)
        v=w.skin(p,r)
        if not walk:
            v[:,1]-=v[:,1].min()
        poses.append(v)
    v=poses[0]+(phase-int(phase))*(poses[-1]-poses[0])
    if kind=='elder':
        pivot=np.array([p[0,0],.96,.018])
        v+=soft(.83,1.22,v[:,1,None])*((v-pivot)@rx(.157).T-(v-pivot))
        v*=np.array([.944,.966,.905])
        for side,j,_ in ac.SIDES:
            if (phase+(ac.PERIOD//2 if side>0 else 0))%ac.PERIOD<=16.:
                mask=(side*v[:,0]>0)&(v[:,1]<.16)
                v[mask,1]-=v[mask,1].min()*soft(.16,.045,v[mask,1])
    elif kind=='veil':
        v[:,0]*=.965-.035*soft(1.,1.35,v[:,1])
        v[:,1]*=.946
        v[:,2]*=.956
    return v


LENGTHS={'stand':1,'worker':28,'elder':36,'reach':28,'veil':1}


def sample(kind):
    w=ac.make_actor('turn' if kind=='veil' else kind)
    n=LENGTHS[kind]
    return np.asarray([wrapped(w,kind,f,n) for f in range(n)],np.float32)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('kind',choices=tuple(LENGTHS))
    parser.add_argument('output',type=Path)
    parser.add_argument('--gnm',type=Path,default=ac.GNM_DIR)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    ac.GNM_DIR=args.gnm
    clip=sample(args.kind)
    with args.output.open('xb') as fp:
        np.savez_compressed(fp,body=clip,fps=24)
