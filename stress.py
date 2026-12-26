"""Extra skeletal fixtures for arm contact, chair height and stooped gait."""
from pathlib import Path
import argparse,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from actors import ry
from actions import ac,neutral,swivel,blend_arm,limb,leg,hand,rx,rz,SIDES,soft

def setup():
    w=ac.make_actor('worker')
    base,rest=neutral(w)
    return w,base,rest

def actor(w,base,rest,case,t):
    p,r=base.copy(),rest.copy()
    if case=='stoop':
        p,r=ac.at(w,int(t)%28)
        swivel(p,r,1,56,rx(.348+.021*np.sin(t*np.pi/7.)))
        swivel(p,r,4,8,rx(-.17))
        for s,j,a in SIDES:swivel(p,r,a+1,a+24,rz(s*.087))
        ac.curve_fingers(w,p,r)
    elif case=='chair':
        p[:56]+=[0.,-.295,-.34]
        for s,j,a in SIDES:p[j]+=p[0]-base[0]
        swivel(p,r,1,56,rx(.101))
        swivel(p,r,4,8,rx(-.05))
        for s,j,a in SIDES:
            leg(w,p,r,j,base[j+2],0.)
            p[a+1,0]+=s*.022
            # Palms face down. The finger axis follows the thigh.
            finger=w.b[a+15]-w.b[a+3]
            across=w.b[a+8]-w.b[a+20]
            axis=ac.frame_axes(finger,across)
            target=ac.frame_axes(np.array([-s*.13,-.432,1.]),np.array([-s,0.,-.13]))
            r[a+3]=target@axis.T
            q=soft(0.,.72,t)
            end=np.array([s*(.169-.026*q),.750-.090*q,-.067+.018*q])
            limb(w,p,r,a+1,end,np.array([s*2.1,-.55,-.82]))
            hand(w,p,r,a,.09)
            swivel(p,r,a+4,a+8,rx(-.226))
            for f in (a+8,a+12,a+16,a+20):
                swivel(p,r,f,f+4,rx(.329))
    else:
        for s,j,a in SIDES:
            q=soft(.02,.78,t)
            blend_arm(p,r,a+1,(s*.076,-1.,.024),q)
            blend_arm(p,r,a+2,(s*.047,-1.,.081),q)
            p[a+1:a+24,0]+=s*.040
            axis=ac.frame_axes(w.b[a+15]-w.b[a+3],w.b[a+8]-w.b[a+20])
            r[a+3]=ac.frame_axes(np.array([s*.068,-1.,.079]),np.array([0,0,1.]))@axis.T
            hand(w,p,r,a,.14)
            swivel(p,r,a+4,a+8,ry(s*.493))
    v=w.skin(p,r)
    v[:,1]+= .0009-v[:,1].min()
    return v.astype(np.float32)

def sample(case):
    w,base,rest=setup()
    times=range(28) if case=='stoop' else np.linspace(0,1,25)
    return np.stack([actor(w,base,rest,case,t) for t in times])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('case',choices=['down','chair','stoop'])
    p.add_argument('output',type=Path)
    p.add_argument('--gnm',type=Path,default=ac.GNM_DIR)
    args=p.parse_args()
    ac.GNM_DIR=args.gnm
    with args.output.open('xb') as f:np.savez_compressed(f,body=sample(args.case),fps=24)
