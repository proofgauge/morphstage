"""Analytic stance and swing, clamped anatomical joints in withers-height units."""
from shapes import *
from dataclasses import dataclass

@dataclass
class Spec:
    name:str
    height:float
    stride:float
    front:float
    rear:float
    span:float
    hip:float
    shoulder:float
    neck:tuple
    poll:tuple
    pitch:float
    toe:float
    vertebrae:tuple
    duty:tuple=(.589,.619)
    young:bool=False
    sink:float=.386
    feed:float=2.056
    rate:float=.241

def sheep(age,weight):
    lamb=age<1
    h=(.449 if lamb else .65)*(weight/(19 if lamb else 55))**.26
    return Spec('sheep',h,1.287,.394,-.414,.128,.762,.744,
                (.386,0,.757),(.691,0,1.099),.646,.063,(7,13,6,4,17),young=lamb,sink=.437 if lamb else .386)
def ramp(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)
def progression(s,t,gait,speed,seconds):
    if gait not in ('walk','low','stop'):
        return 0.,0.
    if gait=='stop':
        start=seconds*.355
        period=seconds*.46
        u=max(0,min(1,(t-start)/period))
        return (min(t,start)+period*(u-.5*u*u))*speed/s.height,1-u
    return t*speed/s.height,1.
def pose(s,t,gait='walk',speed=1.1,seconds=4,offset=0):
    x,velocity=progression(s,t,gait,speed,seconds)
    phase=x/s.stride+offset
    ph=phase*2*pi
    active=gait in ('walk','low','stop')
    u=t/max(.001,seconds)
    fold=ramp((u-.067)*1.37) if gait in ('lie','sit') else (1-ramp((u-.096)*1.36) if gait=='rise' else 0.)
    sit=gait=='sit'
    graze=(ramp(u*4.4)*(1-.73*ramp((u-.81)*5))) if gait=='graze' else 0.
    look=sin(pi*ramp(u)) if gait=='turn' else 0.
    roar=sin(pi*ramp(u)) if gait=='roar' else 0.
    low=.121 if gait=='low' else 0.
    bob=(.013*sin(2*ph-.65)*velocity if active else 0)+.003*sin(2.88*t)
    lower=(.299 if sit else s.sink)*fold+low
    center=V([x,velocity*.019*sin(ph+.44),bob-lower])
    tilt=ry(-.393*fold if sit else .024*cos(2*ph+.23)*velocity)
    def trunk(q):
        return tilt@V(q)+center
    legs={}
    # Sequential lateral walk: hind, fore on same side, opposite hind, opposite fore.
    for fo,side,touch,label in [(0,1,0,'LH'),(1,1,s.rate,'LF'),(0,-1,.5,'RH'),(1,-1,s.rate+.5,'RF')]:
        duty=s.duty[0 if fo else 1]
        cx=s.front if fo else s.rear
        cycle=(phase-touch)%1
        if active:
            if cycle<duty:
                fx=s.stride*(.5*duty-cycle)
                lift=0.
            else:
                q=(cycle-duty)/(1-duty)
                # The departing forefoot clears the track before the hind foot advances.
                timing={'donkey':.084,'sheep':.103,'lion':.096}[s.name]
                w=q+(timing if fo else -timing)*sin(q*pi)
                fx=s.stride*(.5*duty-cycle+w-sin(w*2*pi)/(2*pi))
                lift=.117*sin(q*pi)**2*ramp(velocity*2.7)
        else:
            fx=(.036 if fo else -.02)*side
            lift=0
        tuck=fold*(1-int(fo and sit))
        # Fold a pair in sequence. The hoof lifts before changing position.
        start=(.012 if fo else .467)+(.152 if side<0 else 0)
        step=ramp((tuck-start)/.365)
        fx+=(.208 if not fo else -.168)*step
        if 0<step<1:lift=.053*sin(pi*step)**2
        spacing=(.064 if fo else -.064) if s.name=='donkey' and active else 0.
        base=V([x+cx+fx+spacing,s.span*side,lift])
        glide=fx*(.268 if fo else .111) if s.name=='donkey' else fx*(.299 if fo else .174)
        load=.016*max(0,sin(pi*cycle/duty)) if cycle<duty and active else 0
        if s.name=='lion' and not fo:glide*=.396
        root=trunk((cx+glide+( .023 if fo else 0),side*s.span*.761,
                    (s.shoulder if fo else s.hip)-load))
        if s.name=='donkey' and not fo:root[0]+=.011
        blade=trunk((cx+glide*.935+(-.112 if fo else -.023),side*s.span*.714,
                     (.963 if fo else .918)-load))
        ankle=base+[-.035,0,s.toe+.035]
        u0=root-ankle
        # Move the carpus ahead of the fetlock; the hock points backwards.
        bend=(.014 if fo else -.081)+(lift*(.88 if fo else -.41))
        joint=ankle+u0*(.324 if fo else .323)+[bend,side*.005,0]
        elbow=root*.509+joint*.491
        elbow[0]+=(-.103 if fo else .142)*(1+fold*.419)-fx*.109
        if fo:
            joint[0]+=.286*tuck
            joint[2]-=.083*tuck
            elbow[0]-=.058*fold
        else:
            joint[0]-=.18*tuck
            joint[2]-=.054*tuck
            elbow[0]+=.093*fold
        if s.name=='lion':
            elbow[0]+=.041 if fo else -.027
            joint[0]+=.027 if not fo else -.028
            if sit and fo: joint[0]+=.014*fold
        if s.name=='donkey':
            if fo:elbow[0]+=.047
            if not fo:
                elbow[0]-=.028
                joint[0]+=.031
        for p in (root,blade,ankle,joint,elbow):
            p[2]=max(.096,p[2])
        legs[label]=(base,blade,root,elbow,joint,ankle,lift==0)
    neck=trunk(s.neck)
    rel=V(s.poll)-s.neck
    yaw=1.26*look+.029*sin(3.7*t)
    theta=(s.feed*graze+.48*low-.464*roar+.019*sin(2*ph+.3)*velocity)
    poll=neck+rz(yaw)@ry(theta)@rel
    if graze>0:
        poll[2]-=graze*(.022+.004*sin(11*t))
    angle=s.pitch+.723*graze+.137*low-.747*roar+.039*cos(2*ph)*velocity+.011*sin(5*t)
    return dict(center=center,tilt=tilt,legs=legs,neck=neck,poll=poll,head=rz(yaw)@ry(angle),
                pitch=angle,yaw=yaw,roar=roar,graze=graze,phase=ph,fold=fold,travel=x)

SEAT=V([.027,0,1.046])
def donkey(age,weight):
    h=1.152*(weight/185)**.26
    return Spec('donkey',h,1.095,.357,-.377,.105,.795,.749,
                (.328,0,.783),(.625,0,1.137),.828,.062,(7,18,5,5,18),
                duty=(.641,.635),sink=.456,feed=1.773,rate=.237)

def lion(age,weight,female):
    h=(1.009 if female else 1.106)*(weight/(125 if female else 184))**.269
    return Spec('lion',h,1.438,.423,-.492,.137,.746,.694,
                (.367,0,.804),(.796,0,1.005),.244,.078,(7,13,7,3,25),
                duty=(.641,.616),sink=.408,rate=.178)
