"""GNM 4.0, metres, Y up. Negative X is the wearer's sword hand."""
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
import os
import numpy as np
from numpy import sin,cos,pi,array as V
import actors
from actors import rx,ry,rz,soft,align,unit,frame_axes,SIDES
from poses import swivel,neutral
from actions import hand,leg,limb
actors.GNM_DIR=Path(os.environ.get("GNM","../assets/gnm"))
NAMES=['recruit','veteran','centurion','watchman']+[f'rank{i:02d}' for i in range(5,14)]
MOVES=['march','watch','dice','lean','torch','kneel']
CAST=[0,1,2,0,3,1]
HEIGHTS=(172,176,180,169,165,174,182,168,179,173,171,183,167)
FRAMES=72

@lru_cache(32)
def model(i):
    w=actors.make_actor('worker')
    # Use GNM shape controls for identity; keep the verified rig lengths.
    age=[.09,.85,.56,.64,.25,.37,.61,.7,.3,.19,.26,.46,.71][i]
    rng=np.random.default_rng(831+i)
    v=actors.apply_morphs(w.a,dict(age=age,weight=.08+.14*rng.random(),muscle=.24,
          face_depth=rng.random(),nose_projection=.2+.8*rng.random(),jaw_sharpness=rng.random(),
          brow_depth=rng.random(),cheek_prominence=rng.random()))
    head=np.isin(w.labels,[5,6,7])
    w.rest[head]=v[head]
    # A small amount of variation across the trunk, preserving wrists and ankles.
    torso=np.isin(w.labels,[0,1,2,3,4,8,32])
    w.rest[torso]+=.27*(v[torso]-w.rest[torso])
    w.base,w.rot=neutral(w)
    w.idx=i
    w.old=age
    w.guard=i==3
    w.chief=i==2
    w.scale=1.
    w.helmet=(0,1,2,-1,2,1,0,2,1,0,2,0,1)[i]
    w.geom=np.concatenate([w.a['parts'][k].reshape(-1,3) for k in ('skin','eye','teeth')])
    w.seed=.89+i*1.816
    ref=pose(w,'watch',0)
    w.scale=HEIGHTS[i]*.01/np.ptp(ref.body[:,1])
    return w

def pose(w,action,f):
    t=f/71
    a=2*pi*f/32
    march=float(action=='march')
    dice=float(action=='dice')
    kneel=soft(.048,.766,t) if action=='kneel' else 0.
    leanon=.7-.3*cos(2*pi*t) if action=='lean' else 0.
    hold=soft(.052,.72,t) if action=='torch' else 0.
    throw=(soft(.19,.38,t)-.6*soft(.46,.73,t)) if dice else 0.
    bow=soft(.53,.94,t)*kneel
    breath=sin(2*pi*t*.87+.6*w.seed)
    p,r=w.base.copy(),w.rot.copy()
    chair=.449
    p[:56]+=V([-.017*sin(a-.05)*march-.046*leanon,
       .018-dice*(.89-chair-.166)-march*(.014+.008*cos(a*2))-.397*kneel,
       .59*march*f/32-.345*dice-.016*kneel])
    lean=.032+.007*breath+.12*leanon+.05*kneel+.135*bow+.23*sin(kneel*pi)+(.185+.058*throw)*dice
    swivel(p,r,1,56,rz(.069*leanon)@ry(.05*cos(a-.17)*march)@rx(lean))
    nod=-.45*lean+.011*breath+.32*dice+.18*bow-.14*hold
    yaw=.26*sin(t*pi*1.5-.43) if action=='watch' else .038*sin(t*4.4)
    swivel(p,r,4,8,ry(yaw*.48)@rx(nod*.48))
    swivel(p,r,5,8,ry(yaw*.52)@rx(nod*.52))
    grips=[]
    for side,j,k in SIDES:
        p[j]+=p[0]-w.base[0]
        u=f/32+(.5 if side>0 else 0.)
        swing=soft(.50,1.,u%1)
        step=march*sin(pi*swing)
        ankle=w.base[j+2].copy()
        ankle[0]+=side*(.028+.028*dice-.021*march+.005*kneel)
        ankle[1]+=.018+.055*step
        ankle[2]+=.295*march*(.56+2*(np.floor(u)-(.5 if side>0 else 0.)+swing))-.046*dice+.047*side*leanon
        q=soft(.02,.87,kneel)
        pitch=1.12*q
        if kneel:
            ankle[2]-=.321*q
            sole=w.rest[np.isin(w.labels,[j+2,j+3])]-w.b[j+2]
            ankle[1]=.021-(sole@rx(pitch).T)[:,1].min()+.052*sin(pi*q)
        leg(w,p,r,j,ankle,pitch)
        if kneel:
            limb(w,p,r,j,ankle,V([.019*side,-.82*q,1.]))
        # Elbow flexion precedes the weight at the end of the shaft.
        p[k+1,0]+=.024*side
        s=sin(a+.18)*march*side
        upper=V([side*.46,-1.,.05+.13*s])
        fore=V([side*.11,-.3+.07*s,1.])
        palm=V([.13*side,-.03,1.])
        edge=V([0.,1.,0.])
        grip=1.22
        if side<0:
            upper+=V([-.14*hold,.37*hold,.79*hold+.23*leanon])
            fore=V([-.11,.26+.21*leanon+1.16*hold+.052*s,1.-.48*hold])
            palm=V([-.06,.09+.44*hold,1.])
        if dice:
            roll=.12*sin(20*t)*(1-soft(.21,.35,t)) if side<0 else 0.
            upper=V([side*.31,-.82,.35+(.46*throw if side<0 else .18)])
            fore=V([-side*.70,-.60+.64*roll-.24*throw,1.])
            palm=V([-side*.5,-.34-1.1*throw,1.])
            edge=V([side,.22,0])
            grip=.52+.65*(1-soft(.24,.39,t)) if side<0 else .3
        if action=='kneel' or (action=='lean' and side>0):
            upper=V([side*.54,-1.,.19*kneel])
            fore=V([side*.02,-1.,.38+.25*bow])
            grip=.39
            palm,edge=fore,V([.02,.03,1.])
        for h,d in [(k+1,upper),(k+2,fore)]:
            bone=w.b[h+1]-w.b[h]
            r[h]=align(bone,d)
            p[h+1]=p[h]+unit(d)*np.linalg.norm(bone)
        h=k+3
        r[h]=frame_axes(palm,edge)@frame_axes(w.b[h+9]-w.b[h],w.b[h+5]-w.b[h+17]).T
        hand(w,p,r,k,grip)
        swivel(p,r,k+4,k+8,ry(side*.28))
        # Rigid handles follow the centre between palm and curled fingers.
        grips.append(p[h]+unit(palm)*.091+V([-side*.032,.0,.003]))
    body=w.skin(p,r)
    m=SimpleNamespace(w=w,role='soldier',action=action, f=f,p=p,r=r,body=body,scale=w.scale,
        breath=breath,sit=dice,chair=chair,lean=lean,a=a,z=p[0,2], walk=march,offer=hold,
        seed=w.seed,hold=hold,bow=bow,kneel=kneel,throw=throw,grips=grips,t=t,leanon=leanon)
    return m
