"""Body 4 blocking. +X left, +Y up, +Z forward. All durations sampled at 24 Hz."""
from functools import lru_cache
from types import SimpleNamespace
import numpy as np
from numpy import sin,cos,pi,array as V
import actors
from actors import rx,ry,unit,SIDES,soft,frame_axes,align
from actions import leg,hand
from poses import neutral,swivel

CLIPS = dict(stand='noble',walk='woman',sit='elder',rise='elder',
             kneel='worker',run='child',raise_arms='worker',adjust='woman')
HEIGHTS = dict(worker=173,noble=182,woman=163,elder=168,child=148)
FRAMES=72

@lru_cache(None)
def actor(role):
    w=actors.make_actor(dict(elder='elder',woman='turn').get(role,'worker'))
    if role=='child':
        # Transform bind joints together with the skin. Shorter clavicles,
        # narrower trunk and more cranial volume per unit of stature.
        for mesh in (w.rest,w.b):
            d=mesh-w.b[5]
            mask=soft(-.106,-.028,d[:,1])[:,None]
            depth=soft(-.92,-.55,d[:,1])[:,None]
            mesh[:]+=mask*d*[.13,.14,.13]-(1-mask)*depth*mesh*[.086,0,.074]
        # The jaw is shorter, with a rounder cheek and a fuller hair cap.
        x,y,z=(w.rest-w.b[5]).T
        skull=soft(-.046,.027,y)
        jaw=soft(-.073,-.024,y)*soft(.104,.028,y)*soft(.01,.083,z)
        hair=soft(.108,.163,y+.49*(.09-z))*soft(.015,.064,y)
        w.rest[:,0]+=x*(.133*skull-.095*jaw+.09*hair)
        w.rest[:,1]+=(.073-y)*.122*jaw+hair*(.008+.002*sin(x*155+z*87))
        w.rest[:,2]+=hair*(z-.014)*.105-.011*jaw
    w.base,w.rot=neutral(w)
    w.skin0=w.skin(w.base,w.rot)
    w.role=role
    w.seed=dict(worker=2.4,elder=.25,woman=1.5,noble=3.8,child=4.25)[role]
    w.scale=1.
    w.scale=HEIGHTS[role]*.01/float(pose(w,'stand',0).body[:,1].max())
    return w


def pose(w,action,f):
    t=f/(FRAMES-1)
    role=w.role
    runner=action=='run'
    walk=float(action in ('walk','run'))
    phase=f/(24 if runner else 36)
    a=2*pi*phase
    breath=sin(2*pi*f/85)
    sit=soft(.1,.87,t) if action=='sit' else 1-soft(.14,.91,t) if action=='rise' else 0.
    kneel=soft(.075,.84,t) if action=='kneel' else 0.
    lift=soft(.06,.80,t) if action=='raise_arms' else 0.
    reach=1. if action=='adjust' else 0.
    pull=soft(.07,.87,t) if action=='adjust' else 0.
    p,r=w.base.copy(),w.rot.copy()
    chair=.44/w.scale
    step=.455 if runner else .251
    z=2*step*phase*walk
    bounce=.073+.023*sin(2*a-.9) if runner else .023+.009*cos(2*a-.25)
    p[:56]+=[-.021*walk*sin(a-.17),sit*(chair+.169-.89)-walk*bounce-.424*kneel,
             z-.372*sit+.036*sin(pi*sit)-.113*kneel]
    lean=(.046 if role=='elder' else .029)+.008*breath+walk*((.162 if runner else .033)+.011*cos(a*2))
    lean+=.055*sit+.165*sin(pi*sit)+.108*kneel+.076*sin(pi*kneel)-.062*lift
    if role=='noble':lean=.019*breath
    swivel(p,r,1,56,ry(.042*cos(a)*walk)@rx(lean))
    head=(.045 if role=='elder' else -.027)-.48*lean+.012*breath+.249*kneel-.21*lift+.174*pull
    if role=='noble':head=.033*breath
    swivel(p,r,4,8,ry(.052*sin(f*.064))@rx(.44*head))
    swivel(p,r,5,8,rx(.56*head))
    for s,j,k in SIDES:
        p[j]+=p[0]-w.base[0]
        offset=.5 if s==1 else 0
        u=phase+offset
        stance=.373 if runner else .52
        swing=soft(stance,1.,u%1)
        up=walk*sin(pi*swing)
        ankle=w.base[j+2].copy()
        ankle[0]+=s*(.023+.024*sit-.018*walk)
        ankle[1]+=.002+(.162 if runner else .05)*up
        ankle[2]+=walk*step*(stance+2*(np.floor(u)-offset+swing))-.045*sit
        tilt=up*.72 if runner else 0.
        if action=='kneel':
            q=soft(.045,.487,t) if s<0 else soft(.476,.857,t)
            tilt=1.27*q
            foot=w.skin0[np.isin(w.labels,[j+2,j+3])]-w.base[j+2]
            ankle[1]=.003-np.min((foot@rx(tilt).T)[:,1])+.022*sin(pi*q)
            ankle[2]-=.396*q
            ankle[0]+=s*.018*q
        leg(w,p,r,j,ankle,tilt)
        p[k+1,0]+=.018*s
        phase_arm=s*(.642 if runner else .225)*cos(a-.18)*walk
        down=unit(V([s*.432,-1.,phase_arm-.03]))
        fore=unit(V([s*.20,-1.,phase_arm+.21]))
        edge=V([0.,0.,1.])
        curl=.61
        if role=='elder':
            down=unit(V([s*.492,-1.,.10+.13*sit]))
            fore=unit(V([-s*.24,-.86+.51*sit,.74]))
        if action=='kneel':
            fore=unit(V([s*.21,-1.,.22+.62*kneel]))
        if runner:
            down=unit(V([s*.639,-1.,phase_arm-.197]))
            fore=unit(V([s*.062,phase_arm-.162,1.]))
            curl=1.12
            edge=V([s,1.4,.33])
        if action=='raise_arms':
            angle=1.47*lift
            down=unit(V([s*(.432+.42*lift),-cos(angle),sin(angle)-.03]))
            fore=unit(V([s*.20,-cos(angle+.2+1.16*lift),sin(angle+.2+1.16*lift)]))
            edge=V([s*lift,1.5*lift,1.-lift])
            curl=.61-.49*lift
        if action=='adjust':
            down=unit(V([s*(.46+.18*reach),-1.,-.03+.99*reach]))
            fore=unit(V([s*(-.523-.243*pull),.014+.466*pull,.95-.11*pull]))
            edge=V([s*reach,.91*reach,1.-reach])
            curl=.93+.22*pull
        for h,d in ((k+1,down),(k+2,fore)):
            bone=w.b[h+1]-w.b[h]
            r[h]=align(bone,d)
            p[h+1]=p[h]+np.linalg.norm(bone)*d
        h=k+3
        palm=fore
        r[h]=frame_axes(palm,edge)@frame_axes(w.b[h+9]-w.b[h],w.b[h+5]-w.b[h+17]).T
        hand(w,p,r,k,curl)
        opposition=soft(.61,.78,curl)
        if opposition:
            swivel(p,r,k+4,k+8,ry(s*.40*opposition))
    if role=='noble':
        # Keep the support and hand shape of the original standing pose.
        from poses import support
        from actors import curve_fingers,rz
        p,r=neutral(w)
        swivel(p,r,1,56,rx(lean))
        swivel(p,r,4,8,ry(.117*sin(f*.064))@rx(head))
        support(p,r,.42*breath)
        swivel(p,r,10,32,rz(-.151))
        curve_fingers(w,p,r)
    body=w.skin(p,r)
    if role=='child':
        body[:,0]*=.895
    return SimpleNamespace(w=w,role=role,action=action,f=f,p=p,r=r,body=body,
        scale=w.scale,breath=breath,sit=sit,chair=chair,lean=lean,a=a,z=z,walk=walk,
        lift=lift,kneel=kneel,pull=pull,reach=reach,run=runner,seed=w.seed)
