"""Examples for the motion wardrobe, sampled at 24 Hz in GNM 4 point order."""
from pathlib import Path
import sys
import argparse
import numpy as np
import math
sys.path.insert(0,str(Path(__file__).resolve().parent))
import actors as ac
from poses import neutral,swivel,aim,blend_arm,soft,unit,align,rx,ry,rz
from actors import SIDES

LENGTH={'pray':90,'sit':68,'lift':58,'offer':55,'pick':68,'turn':64,'kneel':55,'walk':28,'weep':60,'reach':48}
V=np.array

def chain(root,end,a,b,pole):
    axis=end-root
    d=np.linalg.norm(axis)
    n=axis/d
    along=(a@a-b@b+d*d)/(2*d)
    bend=np.sqrt(max(.000001,a@a-along*along))
    return root+along*n+bend*unit(pole-n*(pole@n))

def limb(w,p,r,i,end,pole):
    a,b=np.diff(w.b[i:i+3],axis=0)
    mid=chain(p[i],end,a,b,pole)
    p[i+1:i+3]=[mid,end]
    r[i]=align(a,mid-p[i])
    r[i+1]=align(b,end-mid)

def leg(w,p,r,j,ankle,pitch):
    limb(w,p,r,j,ankle,V([.035*np.sign(p[j,0]),0,1.]))
    r[j+2]=rx(pitch)@r[j+2]
    p[j+3]=p[j+2]+r[j+2]@(w.b[j+3]-w.b[j+2])
    r[j+3]=r[j+2].copy()

def hand(w,p,r,arm,curl):
    h=arm+3
    for start,c in [(h+1,0.),(h+5,1.),(h+9,1.1),(h+13,1.24),(h+17,1.37)]:
        for k in range(4):
            i=start+k
            parent=w.parents[i]
            p[i]=p[parent]+r[parent]@(w.b[i]-w.b[parent])
            side=1 if arm==32 else -1
            r[i]=r[h]@(rz(-side*c*curl*(.25,.67,.92,.92)[k]) if c else rx((.28,.40,.46,.44)[k]))

def pose(w,base,rest,skin,kind,t):
    p,r=base.copy(),rest.copy()
    d=min(t,1-t)
    pray=kind in ('pray','kneel')
    if kind=='kneel': d=.469*t
    sit=kind=='sit'
    q=soft(.038,.373,d)
    bow=soft(.362,.493,d)
    dwell=soft(.05,.441,d)
    pitch=(.087*q+.030*bow+.073*math.sin(math.pi*q)) if kind=='kneel' else (.112*q+.184*bow+.118*math.sin(math.pi*q)) if pray else (.295*math.sin(math.pi*q)+.069*q) if sit else 0.
    if kind=='weep':
        sob=soft(.16,.51,t)*(.5+.50*math.sin(10*math.pi*t))
        pitch=.152*soft(.06,.75,t)+.019*sob
        swivel(p,r,4,8,rx(.428*soft(.04,.55,t)+.059*sob))
        for side,_,arm in SIDES:
            swivel(p,r,arm,arm+24,rz(.10*side*sob))
    if kind=='pick':
        pitch=.836*soft(.145,.46,d)
        p[:56]+=V([0.,-.495*dwell,-.148*dwell])
    p[:56]+=V([0.,-.425*q if pray else -.436*q if sit else 0.,-.11*q if pray else -.34*q if sit else 0.])
    for side,j,arm in SIDES:
        p[j]+=p[0]-base[0]
    swivel(p,r,1,56,rx(pitch))
    swivel(p,r,4,8,rx(.107*q+.124*bow if kind=='kneel' else .16*q+.39*bow if pray else -.41*pitch if kind in ('weep','pick') else -.75*pitch))
    for side,j,arm in SIDES:
        phase=soft(.03 if side<0 else .12,.278 if side<0 else .37,d) if pray else 0.
        if kind=='pick':
            phase=soft(.043 if side<0 else .108,.35 if side<0 else .404,d)
        ankle=base[j+2].copy()
        tilt=1.20*phase
        if phase:
            foot=skin[np.isin(w.labels,[j+2,j+3])]-base[j+2]
            ankle[1]=.001-np.min((foot@rx(tilt).T)[:,1])+.038*math.sin(math.pi*phase)
            ankle[2]-=(.439 if kind=='pick' else .378)*phase
            ankle[0]+=side*.023*phase
        if pray or sit or kind=='pick':
            leg(w,p,r,j,ankle,tilt)
        curl=.91
        if kind=='kneel':
            blend_arm(p,r,arm+1,(side*.474,-1.,.071),q)
            blend_arm(p,r,arm+2,(side*.018,-1.,.589),q)
            r[arm+3]=rx(-.39*q)@rest[arm+3]
        elif pray:
            # Clear the wrap with both wrists before bringing palms together.
            a=soft(.04,.315,d)
            h=soft(.174,.371,d)
            sh=p[arm+1]
            elbow=unit(V([side*(.40+.16*np.sin(np.pi*a)),-1.,.65*a]))
            wrist=unit(V([side*(.14-.38*h),-1.+1.16*a,.10+1.76*a]))
            blend_arm(p,r,arm+1,elbow,a)
            blend_arm(p,r,arm+2,wrist,a)
            at=p[arm+3].copy()
            dest=p[1]+V([side*.0428,.136-.015*bow,.319+.04*bow])
            pos=at+(dest-at)*h
            if h>.00001:
                pole=unit(p[arm+2]-sh-.50*(at-sh))
                t0=soft(0.,.42,h)
                limb(w,p,r,arm+1,pos,(1-t0)*pole+t0*V([side*1.0,-.41,.34]))
            r[arm+3]=rx(-1.35*a-1.59*h)@rz(-side*.10)@rest[arm+3]
            curl=.91-.90*a
        elif sit:
            blend_arm(p,r,arm+1,(side*.431,-.92,.33),q)
            blend_arm(p,r,arm+2,(-side*.26,-.29,1.),q)
            r[arm+3]=rx(-1.18*q)@rest[arm+3]
        elif kind=='pick':
            h=soft(.014,.44,d)
            if side<0:
                blend_arm(p,r,arm+1,(-.421,-.99,.18),h)
                blend_arm(p,r,arm+2,(.015,-1.,.045),h)
                r[arm+3]=rx(-.035*h)@rest[arm+3]
                curl=.25+.74*soft(.42,.52,t)
            else:
                blend_arm(p,r,arm+1,(.71,-.38,-.87),h)
                blend_arm(p,r,arm+2,(.48,-.87,-.47),h)
        elif kind=='offer':
            h=soft(.09,.886,t)
            tip=p[0]+V([side*.125,.209+.100*h,.310+.115*h])
            limb(w,p,r,arm+1,tip,V([side*1.65,-.34,.18]))
            r[arm+3]=rx(-1.27-.17*h)@rz(-side*.103)@rest[arm+3]
            curl=.51
        elif kind=='reach' and side<0:
            h=soft(.033,.86,t)
            blend_arm(p,r,arm+1,(-.48,-.45,1.),h)
            blend_arm(p,r,arm+2,(-.052,.16,1.),soft(.115,.89,t))
            r[arm+3]=rx(-1.41*h)@rest[arm+3]
            curl=.87-.67*h
        elif kind=='lift' and side<0:
            a=soft(.048,.435,d)
            swivel(p,r,8,32,rz(-.23*a))
            blend_arm(p,r,9,(-.79,.53,.68),a)
            blend_arm(p,r,10,(-.34,.96,.43),soft(.14,.47,d))
            swivel(p,r,4,8,rx(-.19*a)@ry(-.15*a))
            curl=.86-.62*a
        hand(w,p,r,arm,curl)
        if kind=='pray':
            h0=arm+3
            swivel(p,r,h0,h0+21,rz(side*.179*h))
            axis=p[h0+4]-p[h0+1]
            swivel(p,r,h0+1,h0+5,align(axis,unit(axis)*(1.-h)+V([side*.07,.91,-.38])*h))
    return p,r

def turn(w,base,r0,t):
    # Pivot on the balls of the feet, then take two staggered steps.
    p,r=base.copy(),r0.copy()
    a=soft(.02,.424,t)
    stride1=soft(.39,.702,t)
    stride2=soft(.65,.96,t)
    yaw=-1.86*(1-a)
    c=V([.027*math.sin(4*math.pi*t),-.033*math.sin(math.pi*stride1)**2-.042*math.sin(math.pi*stride2)**2,
         -.281+.231*(stride1+stride2)])
    p+=c
    swivel(p,r,0,64,ry(yaw))
    lead=soft(.01,.26,t)-a
    swivel(p,r,1,56,ry(.54*lead))
    swivel(p,r,4,8,ry(.79*lead))
    for side,j,arm in SIDES:
        h=stride1 if side<0 else stride2
        # Settle each foot onto the floor before the next weight transfer.
        f=soft(.045 if side<0 else .12,.35 if side<0 else .43,t)
        step=ry(-1.86*(1-f))
        pivot=base[0]+V([0.,0.,-.281+.462*h])
        ankle=pivot+step@(base[j+2]-base[0])
        ankle[1]+=.039*math.sin(math.pi*h)+.012*math.sin(math.pi*f)
        pole=step@V([.04*side,0,1.])
        limb(w,p,r,j,ankle,pole)
        r[j+2]=r[j+3]=step@r0[j+2]
        p[j+3]=ankle+r[j+2]@(w.b[j+3]-w.b[j+2])
        swivel(p,r,arm+1,arm+24,ry(yaw)@rx(-side*.31*math.sin(math.pi*(stride1+stride2)))@ry(-yaw))
    ac.curve_fingers(w,p,r)
    return p,r

def sample(kind,female=False,support=False):
    w=ac.make_actor('turn' if female else 'worker')
    base,r0=neutral(w)
    for side,_,arm in SIDES:
        swivel(base,r0,arm+1,arm+24,rz(side*.10))
    skin=w.skin(base,r0)
    n=LENGTH[kind]
    output=[]
    for i in range(n):
        if kind=='walk':
            p,r=ac.at(w,i)
            for side,_,arm in SIDES:
                swivel(p,r,arm+1,arm+24,rz(side*.096))
            ac.curve_fingers(w,p,r)
        elif kind=='turn':
            p,r=turn(w,base,r0,i/(n-1))
        else:
            p,r=pose(w,base,r0,skin,kind,i/(n-1))
        if support:
            # Free the right arm for work. Cradle the outer edge with the left.
            h=i/(n-1)
            work=1.-soft(.02,.79,h) if kind=='reach' else 1.
            swivel(p,r,9,32,rz(-.203*work))
            if kind=='sit':
                swivel(p,r,10,32,ry(-.21*soft(.05,.37,min(h,1.-h))))
                swivel(p,r,34,56,rx(.207*soft(.12,.42,min(h,1.-h))))
            if kind!='sit':
                blend_arm(p,r,33,(.395,-1.,-.085),.80)
                blend_arm(p,r,34,(-.145,-.682,.686),.92)
                r[35]=rx(-.735)@r0[35]
            hand(w,p,r,32,.88)
        v=w.skin(p,r)
        if kind=='pray':
            # Normal compliance on the two facing palms. The wrist moves
            # in IK, then soft tissue yields near the contact plane.
            close=soft(.305,.365,min(i,n-1-i)/(n-1))
            for side,_,arm in SIDES:
                wrist=p[arm+3]
                mask=(w.labels>=arm+2)&(w.labels<arm+24)
                h=side*v[mask,0]
                weight=close*soft(.26,.18,np.linalg.norm(v[mask]-wrist,axis=1))
                approach=h-.0074*soft(.155,.043,h)
                gap=.00010+np.logaddexp(0.,(approach-.00010)*980.)/980.
                v[mask,0]+=side*weight*(gap-h)
        v[:,1]-=v[:,1].min()-.0009
        if female:
            v*=V([.946,.946,.946])
        output.append(v)
    return np.array(output,np.float32)

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('motion',choices=tuple(LENGTH))
    a.add_argument('dest',type=Path)
    a.add_argument('--gnm',type=Path,default=ac.GNM_DIR)
    a.add_argument('--female',action='store_true')
    a.add_argument('--support',action='store_true')
    args=a.parse_args()
    ac.GNM_DIR=args.gnm
    b=sample(args.motion,args.female,args.support)
    with args.dest.open('xb') as fp:
        np.savez_compressed(fp,body=b,fps=24)
    print(args.dest,len(b))
