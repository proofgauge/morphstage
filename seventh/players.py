"""Deterministic 24 Hz blocking in GNM space. -X is the actor's right."""
from functools import lru_cache
from types import SimpleNamespace
import numpy as np
from numpy import sin, cos, pi, array as V
import actors
from actors import rx, ry, unit, SIDES, soft, frame_axes, align
from actions import limb, leg, hand
from poses import neutral, swivel

JOBS = dict(monk=['stand','walk','write','lookup'], bishop=['sit','rise','walk'],
            emperor=['stand','walk','receive'], official=['stand','walk','receive'],
            soldier=['walk','stand'])
FRAMES = 80
HEIGHTS = (168,185)


@lru_cache(None)
def actor(role, height):
    w = actors.make_actor('elder' if role in ('monk','bishop') else 'worker')
    w.base, w.rot = neutral(w)
    w.seed = list(JOBS).index(role)*1.21 + (height-168)*.14
    w.role = role
    w.height = height
    w.scale = 1.
    ref = pose(w, 'stand', 0)
    w.scale = (height*.01)/float(ref.body[:,1].max())
    return w


def pose(w, action, f):
    role = w.role
    monk = role == 'monk'
    bishop = role == 'bishop'
    t = f/(FRAMES-1)
    phase = f/(48 if monk else 42 if bishop else 33)
    a = 2*pi*phase
    walking = float(action == 'walk')
    breath = sin(2*pi*f/85)
    writing = action in ('write','lookup')
    lift = soft(.19,.77,t) if action=='lookup' else 0.
    offer = soft(.08,.60,t) if action=='receive' else 0.
    take = soft(.56,.94,t) if action=='receive' else 0.
    sit = float(writing or action=='sit')
    if action=='rise':
        sit = 1-soft(.14,.91,t)
    p, r = w.base.copy(), w.rot.copy()
    scale = w.scale
    chair = (.46 if bishop else .44)/scale
    step = .208 if monk else .275 if bishop else .302
    z = 2*step*phase*walking
    p[:56] += [walking*(-.024*sin(a-.17)), sit*(chair+.169-.89) -
                walking*(.016+.009*cos(2*a-.25)), z-.372*sit+.036*sin(pi*sit)]
    lean = (.155 if monk else .027)+.008*breath+walking*(.033+.011*cos(a*2))
    lean += (.12-.133*lift if writing else .055*sit)+.28*sin(pi*sit)
    swivel(p,r,1,56,ry(.042*cos(a)*walking)@rx(lean))
    head = (.045 if monk else -.027)+(.336-.568*lift if writing else -.48*lean+.012*breath)
    swivel(p,r,4,8,ry(.052*sin(f*.064)+.08*lift)@rx(.44*head))
    swivel(p,r,5,8,rx(.56*head))
    feet = []
    for s,j,k in SIDES:
        p[j] += p[0]-w.base[0]
        u = phase+(.5 if s==1 else 0)
        swing = soft(.56 if monk else .50,1.,u%1)
        up = walking*sin(pi*swing)
        ankle = w.base[j+2].copy()
        ankle[0] += s*(.023+.024*sit-.018*walking)
        ankle[1] += .009+.045*up
        ankle[2] += walking*step*(.56+2*(np.floor(u)-(.5 if s==1 else 0)+swing))
        ankle[2] -= .045*sit
        leg(w,p,r,j,ankle,0.)
        feet.append(ankle)
        # Broad upper sleeve, relaxed forearm. Workers using both hands
        # reach from the elbow. The staff plants for part of each stride.
        p[k+1,0] += (.018 if writing or (monk and walking and s<0) else .036-.018*offer)*s
        armphase = s*.242*cos(a-.18)*walking
        down = unit(V([s*.238,-1.,armphase*.71-.028]))
        fore = unit(V([s*(.100+.104*walking),-1.,armphase*.8+.143]))
        palm = fore
        edge = V([0.,0.,1.])
        curl = .61
        if writing:
            stroke = 2*pi*f/18.
            pen = (1-lift) if s<0 else 0.
            end = V([s*.150+pen*(.035*t+.012*sin(stroke)),
                     chair+.343+(.018 if s<0 else 0.)+.004*pen*cos(stroke*2),
                     .025+pen*.013*cos(stroke)])
            limb(w,p,r,k+1,end,V([s*3.7,-.95,-.29]))
            palm,edge = V([-s*.32,-.28,1.]),V([-s,.52 if s<0 else 0.,-.20])
            curl = .78 if s<0 else .18
        elif monk and walking and s<0:
            end = p[0]+V([-.367,.089+.038*up,.342+step*(.56+2*(np.floor(u)+swing-phase))*.53])
            # Keep a little bend throughout the plant. A hard reach limit
            # makes the elbow snap as the pole comes over vertical.
            reach=end-p[k+1]
            reach_limit=np.linalg.norm(np.diff(w.b[k+1:k+4],axis=0),axis=1).sum()-.012
            end-=unit(reach)*np.logaddexp(0,85*(np.linalg.norm(reach)-reach_limit))/85
            limb(w,p,r,k+1,end,V([-1.51,-1.27,-.42]))
            palm,edge,curl = V([.25,-.12,1.]),V([.12,1.,0.]),1.35
        else:
            if bishop:
                down = unit(V([s*(.240+.048*sit),-1.,-.013+.167*sit+.147*armphase]))
                fore = unit(V([s*(.173+.052*(walking+soft(0,.30,sit))-.545*sit**4+.19*sin(pi*sit)),-1.+(.696+.053*soft(.99,1.08,scale))*sit+.065*sin(pi*sit),.145+.77*sit]))
                palm = unit(fore+V([-s*.26*sit,-.24*sit,.13*sit]))
                edge = V([-s*sit,-.09*sit,1-sit*.86])
                curl=.58-.36*sit
            elif action=='receive':
                down = unit(V([s*(.238+.318*offer),-1.,.014+.69*offer-.39*take]))
                fore = unit(V([s*(.126-.50*offer),-.945+.83*offer+.51*take,.26+.88*offer]))
                palm = unit(fore+[0,.21*offer,0])
                edge = V([s*offer,offer*.2,1.-offer])
                curl = .59-.48*offer+.85*take
            for h,d in ((k+1,down),(k+2,fore)):
                bone = w.b[h+1]-w.b[h]
                r[h] = align(bone,d)
                p[h+1] = p[h]+np.linalg.norm(bone)*d
        h = k+3
        r[h] = frame_axes(palm,edge) @ frame_axes(w.b[h+9]-w.b[h],w.b[h+5]-w.b[h+17]).T
        hand(w,p,r,k,curl)
        opposition = soft(.61,.78,curl)
        if opposition:
            swivel(p,r,k+4,k+8,ry(s*.40*opposition))
    body = w.skin(p,r)
    if writing:
        # Distribute forearm pronation about the wrist. Linear blending
        # alone collapses the cross-section where palm and ulna turn.
        from scipy.spatial.transform import Rotation
        for side,j,k in SIDES:
            h=k+3
            region=(w.labels==h-1)|(w.labels==h)
            rel=w.rest[region]-w.b[h]
            d=rel@unit(w.b[h]-w.b[h-1])
            delta=Rotation.from_matrix(r[h]@r[h-1].T).as_rotvec()
            spin=Rotation.from_rotvec(soft(-.109,.019,d)[:,None]*delta)
            wrist=p[h]+spin.apply(rel@r[h-1].T)
            weight=soft(-.145,-.101,d)*soft(.052,.024,d)
            body[region]+=weight[:,None]*(wrist-body[region])
    return SimpleNamespace(w=w, role=role, action=action, f=f, p=p, r=r, body=body,
        scale=scale, breath=breath, sit=sit, chair=chair, lean=lean, a=a, z=z,
        walk=walking, lift=lift, offer=offer, take=take, feet=feet, seed=w.seed)
