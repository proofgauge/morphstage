"""Reference figure in metres. World travel is separate from the tracking camera."""
from cut import *
from wardrobe import styles
from types import SimpleNamespace

def rx(a):
    return V([[1.,0.,0.],[0.,cos(a),-sin(a)],[0.,sin(a),cos(a)]])

def spine(m,y,x=0.,z=0.):
    # Three independently rotated vertebral spans, with a blended area at each joint.
    y,x,z=np.broadcast_arrays(y,x,z)
    def hinge(t):
        return .5*(t+np.sqrt(t*t+.0036))
    v=m.p[0]+vec(x,y*cos(m.q[0]),y*sin(m.q[0]))
    angle=m.q[0]
    for at,l,r in zip((.189,.374),m.q,m.q[1:]):
        v+=hinge(y-at)[...,None]*V([0.,cos(r)-cos(l),sin(r)-sin(l)])
        angle+=(r-l)*soft(at-.089,at+.089,y)
    return v+vec(0,-z*sin(angle),z*cos(angle))

def stance(name,action='stand',frame=0,shape='mid'):
    d=styles[name]
    m=SimpleNamespace(**vars(d))
    m.name=name
    m.action=action
    m.p=np.zeros((64,3))
    m.seed=(list(styles).index(name)//2*.737)%6.28
    m.width={'slim':.863,'stout':1.233,'aged':.93,'mid':.935 if m.female else 1.}[shape]
    if m.role=='child':m.width=1.02
    m.old=m.old or shape=='aged'
    m.sit=float(action=='write')
    m.walk=float(action in ('walk','companion'))
    m.t=t=frame/24
    m.a=a=t*2*pi*.8
    m.breath=sin(t*2.61)
    m.chair=.445
    m.travel=t*.8*.89*m.walk
    m.raise_=(1-cos(2*pi*t/3))*.5 if action=='raise' else 0.
    m.kneel=k=soft(.16,2.29,t) if action=='kneel' else 0.
    m.lean=(.03+.013*m.breath+.33*m.sit+.14*k+.129*sin(k*pi)
            +(.452*soft(.14,2.55,t) if action=='bow' else 0.)+.036*m.walk)
    m.q=V([.46,.94,1.26])*m.lean+V([.025,.19,.439])*m.old
    m.p[0]=V([-.013*m.walk*sin(a),.908-.016*m.walk*(1+cos(2*a-.16))-.298*m.sit-.422*k,-.069*k])
    m.head=spine(m,.689,0,.026+.017*m.old)
    m.rot=rx(.34*m.q[-1]+.234*m.sit+.015*m.breath)
    m.hands={}
    for side,i in ((-1,57),(1,61)):
        cycle=(t*.8+(.5 if side==1 else 0.))%1.
        q=np.clip((cycle-.536)/.464,0.,1.)
        f=.54*soft(0,1,q)+.46*(q-sin(2*pi*q)/(2*pi))
        z=.89*(.268-cycle+f)*m.walk
        h=.059*sin(f*pi)*m.walk
        m.p[i+1]=[side*(.091+.019*m.sit), .083+h+.061*k,.432*m.sit+z-.382*k]
        m.p[i]=[side*(.098+.016*m.sit),.494-.025*m.sit-.363*k+.022*m.walk*sin(pi*f),
                .035+.387*m.sit+z*.52+.068*m.walk*sin(pi*f)+.044*k+.116*sin(pi*k)]
        shoulder=spine(m,.474,(.19*m.width+.007)*side)
        swing=.255*cos(a-.22)*side*m.walk*(.46 if m.cape else 1.)
        lift=m.raise_
        # Shoulder abduction and elbow flexion are continuous. Bend forward when writing.
        angle=.372+1.884*lift
        u=unit(V([side*sin(angle),-cos(angle),.077+swing+.369*lift]))
        v=unit(V([side*sin(angle*.923),-cos(angle+.416*lift+.14),.24+swing+.255*lift]))
        elbow=shoulder+.298*u
        wrist=elbow+.263*v
        if m.staff and side==-1 and action!='raise':
            elbow=shoulder+[-.144,-.239,.069]
            wrist=elbow+[-.041,.018,.249]
        if m.sit:
            elbow=shoulder+[.147*side,-.283,.056]
            pen=.5*(1-side)
            wrist=V([side*.162+pen*(.045*(t/3-.5)+.009*sin(t*8)),.828+.003*pen*sin(14*t),.493+.009*pen*cos(t*8)])
        if action=='kneel':
            elbow=shoulder+[.118*side,-.227,.165]
            wrist=elbow+[-.221*side,.039,.183]
        m.hands[side]=(shoulder,elbow,wrist)
    return m
