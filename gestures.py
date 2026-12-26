"""Three non-looping stress poses in GNM order. The soles determine ground contact."""
import sys
import math
import argparse
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from poses import ac,neutral,swivel,blend_arm,unit,soft,align,rx,ry,rz

FRAMES={'sit':40,'pray':48,'lift':40}


def leg(w,p,r,j,ankle,pitch):
    a,b,c=[w.b[k+1]-w.b[k] for k in range(j,j+3)]
    axis=ankle-p[j]
    d=np.linalg.norm(axis)
    u=axis/d
    along=(a@a-b@b+d*d)/(2*d)
    pole=np.array([.025*np.sign(p[j,0]),0,1.])
    p[j+1]=p[j]+u*along+np.sqrt(max(0.,a@a-along*along))*unit(pole-u*(pole@u))
    p[j+2]=ankle
    r[j]=align(a,p[j+1]-p[j])
    r[j+1]=align(b,p[j+2]-p[j+1])
    r[j+2]=rx(pitch)@r[j+2]
    p[j+3]=p[j+2]+r[j+2]@c
    r[j+3]=r[j+2].copy()


def sample(kind):
    w=ac.Playback()
    base,rest=neutral(w)
    v0=w.skin(base,rest)
    out=[]
    for f in range(FRAMES[kind]):
        t=f/(FRAMES[kind]-1)
        p,r=base.copy(),rest.copy()
        a=float(soft(.075,.887,t))
        b=float(soft(.035,.76,t))
        if kind=='lift':
            # Raise the upper arm in the scapular plane. Rotate the
            # clavicle a little first, then let the forearm follow.
            swivel(p,r,8,32,rz(-.23*a))
            blend_arm(p,r,9,(-.79,.53,.68),soft(.065,.86,t))
            blend_arm(p,r,10,(-.34,.96,.43),soft(.15,.92,t))
            swivel(p,r,11,32,ry(-.31*a))
            swivel(p,r,4,8,rx(-.19*a)@ry(-.15*a))
        else:
            sit=kind=='sit'
            pitch=(.34*math.sin(math.pi*b)+.073*a) if sit else .139*a+.13*math.sin(math.pi*a)
            p[:56]+=np.array([0.,-(.436 if sit else .426)*a,-(.34 if sit else .117)*a])
            for _,j,_ in ac.SIDES:
                p[j]+=p[0]-base[0]
            swivel(p,r,1,56,rx(pitch))
            swivel(p,r,4,8,rx(-.76*pitch if sit else .30*a))
            for sign,j,arm in ac.SIDES:
                ankle=base[j+2].copy()
                tilt=0.
                if not sit:
                    phase=soft(.076 if sign<0 else .283,.763 if sign<0 else .903,t)
                    tilt=1.20*phase
                    foot=v0[np.isin(w.labels,[j+2,j+3])]-base[j+2]
                    floor=-np.min((foot@rx(tilt).T)[:,1])
                    ankle[1]=floor
                    ankle[2]-=.378*phase
                    ankle[0]+=sign*.027*phase
                leg(w,p,r,j,ankle,tilt)
                if sit:
                    blend_arm(p,r,arm+1,(sign*.43,-.92,.24),b)
                    blend_arm(p,r,arm+2,(-sign*.14,-.13,1.),b)
                    swivel(p,r,arm+3,arm+24,rz(sign*.45*b))
                else:
                    blend_arm(p,r,arm+1,(sign*.142,-.94,.895),a)
                    blend_arm(p,r,arm+2,(-sign*.63,.74,.58),a)
                    d=p[arm+3]-p[arm+2]
                    if a>0:
                        swivel(p,r,arm+3,arm+24,align(d,(1-a)*unit(d)+a*unit(np.array([-sign*.029,.96,.22]))))
        ac.curve_fingers(w,p,r)
        v=w.skin(p,r)
        if kind!='pray':
            v[:,1]-=v0[:,1].min()
        out.append(v)
    return np.asarray(out,np.float32)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('kind',choices=tuple(FRAMES))
    parser.add_argument('output',type=Path)
    parser.add_argument('--gnm',type=Path,default=ac.GNM_DIR)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    ac.GNM_DIR=args.gnm
    with args.output.open('xb') as fp:
        np.savez_compressed(fp,body=sample(args.kind),fps=24)
