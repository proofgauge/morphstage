"""Recorded action layer for the Body 4.0 cache writer."""
import argparse
from math import sin,cos,pi,sqrt,radians,atan2,tanh
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline
from partners import Take,lift
from cues import approach
from human import Profile
from gait import recording, Recorded, Incline
from rig import curve,V,rx,ry,rz,ramp,mix,unit,X,UP,Z
from motion import export

IDLES=['Neutral','Akimbo','ArmsFolded','Old','WalkingStickRight','ArmsBySide']
KEYS={f'wait{i}':[k+'_ID'] for i,k in enumerate(IDLES)}
KEYS.update(run=['09_02'],lift=['26_11','26_11'],hug=['22_10','23_10'],shoulder=['23_04','22_04'],assist=['20_02','21_02'],slope=['74_15'],stairs=['113_19'])


class Driver:
    def __init__(self,take,score,case,i,key):
        self.take,self.score,self.case,self.i,self.key=take,score,case,i,key
        self.name=take.name
        self.w=score.actor
        self.T=take.frames/24
        self.motion=score.clips[0].walk
        self.cycles=max(1,round(self.T/5.6),int(np.ceil(self.T/7.65)))
        raw=recording(key)
        if self.name=='wait':
            # Select a recorded transfer between stable, separated extrema.
            span=min(199,len(raw)//2)
            j=np.argmax(np.abs(raw[span:,0]-raw[:-span,0]))
            raw=raw[j:j+span+1]
        self.center=(raw.max(0)+raw.min(0))/2
        self.radius=np.maximum(.0005,np.ptp(raw,axis=0)*.5)
        self.curve=CubicSpline(np.linspace(0,1,len(raw)),raw)

    def sample(self,index):
        t=index/24
        phase=index/self.take.frames*self.cycles%1.
        wave=.5-.5*cos(2*pi*phase)
        self.clock=wave*(self.T/self.cycles)*.57
        if self.motion:
            self.v=self.motion.signal((t/self.motion.dt/2+self.motion.offset/2)%1.)
        else:
            self.v=self.curve(wave)
        self.dev=self.v-self.center
        self.weight=self.dev[0]/self.radius[0]
        if self.name=='lift':
            progress=(self.v[1]-self.center[1])/self.radius[1]
            self.descent=(1-progress)*.5
            # Map the recorded recovery only to the lift. The approach is
            # constrained independently while the child's feet still bear load.
            # Use the actual vertical recovery to pace the crouch and lift.
            self.u=.035+.712*(.8*wave+.2*(1-self.descent)*ramp(.43,.80,wave))
        elif self.name in ('hug','shoulder'):
            self.u=.027+.962*phase
        else:self.u=wave
        return self.u

    def spine(self,root,trunk,pelvis,lean,tilt,hunt):
        v,d=self.v,self.dev
        if self.name=='wait':
            shift=self.weight
            root[0]=.037*shift
            root[2]=-.009+.006*tanh(d[2]*53)
            pelvis=ry(-d[6]*.22)@rz(.004*shift)
            lean+=.024*tanh(10*d[4])
            trunk=ry(-.4*d[5])@rx(lean)@rz(-.7*d[3])
            hunt+=(.085 if self.case=="wait4" else .22)*tanh(19*d[7])
        elif self.motion:
            lean=(.21 if self.i else .026)+.047*tanh(6*d[4])
            if self.name=='run':lean=self.v[4]
            trunk=ry(-.7*v[5])@rx(lean)@rz(-.51*v[3])
            tilt=.074+.28*d[4]
            hunt=-.32*v[5]
        elif self.name=='lift':
            if not self.i:
                root[0]+=.45*d[0]
                tilt+=.14*self.descent
            else: tilt-=.16
        else:
            strength=.22 if self.name=='shoulder' else .05
            root[0]+=strength*.078*tanh(8*d[0])
            root[2]+=strength*.048*tanh(8*d[2])
            trunk=trunk @ ry(-strength*d[5])@rz(-.14*d[3])@rx(strength*d[4])
            hunt+=(.12 if self.name=="shoulder" else .42)*tanh(d[7]*6)
        return root,trunk,pelvis,lean,tilt,hunt

    def height(self,y,c,goals):
        if self.name=='lift' and self.i==0:
            return y+.008*ramp(.18,.01,self.u)
        return y

    def back(self,r,trunk):
        pass

    def arm(self,s,p,j,l1,l2,target,pole,pitch,act,angle,roll,curl):
        k=9 if s<0 else 19
        a,b=self.v[k:k+3],self.v[k+3:k+6]
        hand=l1*a+l2*b
        if self.name=='run':
            elbow=radians(np.clip(np.degrees(np.arccos(np.clip(a@b,-1.,1.))),76,103))
            reach=sqrt(l1*l1+l2*l2+2*l1*l2*cos(elbow))
            theta=.04+.92*atan2(hand[2],-hand[1])
            theta=np.clip(theta,-.21,1.28)
            target=p[j]+reach*unit(V([s*(.19+.06*cos(theta)), -cos(theta),sin(theta)]))
            pole=V([s*.35,-sin(theta),-cos(theta)])
            pitch=theta+.85
        if self.name=='wait':
            if self.case=='wait5':
                target=p[j]+V([s*(.068+.024*tanh(a[0])), -.472+.007*self.weight,.055+.063*hand[2]+s*.017*self.weight])
                pitch,angle,roll,curl=.21+.07*self.weight,-s*.09,.1,.22+.068*self.weight
            elif self.case=='wait2':
                target=p[0]+V([-s*.046,.302+s*.060+.004*self.weight,.266-.042*s])
                pitch=1.62+.123*s
                roll=.12
            else:
                target[1]+=.008*tanh(self.dev[k+5]*21)
                if self.case not in ('wait0','wait3','wait4'):curl+=.09*self.weight
        if self.name=='walk' or (self.name=='assist' and (s<0)!=bool(self.i)):
            target=p[j]+V([s*.082,-.448+.035*hand[1],.043+.28*tanh(hand[2]*2.1)])
            act,pitch,curl,roll,angle=1.,.24+hand[2],.23,.06,0.
        if self.name=="hug" and s>0:
            pole[0]+=.94*ramp(.7,1,approach(self.u))
        if self.name=="hug" and s<0:
            pole[0]-=.85*ramp(.7,1,approach(self.u))
        if self.name=='assist':
            if self.i and s<0:
                pole=V([-.2,-1,.25])
            if not self.i and s>0:
                pole=V([.23,-.55,-1.09])
        return target,pole,pitch,act,angle,roll,curl

    def finish(self,w,skin,p):
        if self.case=='wait2':
            from touch import press
            a=(w,skin,p)
            press(a,a,-1,('arm',1),unit(V([.34,-.1,1.])))
            press(a,a,1,('arm',-1),UP)
            press(a,a,-1,('arm',1),unit(V([.34,-.1,1.])))


class Capture(Take):
    def __init__(self,case,seconds=6.,height=None,other=None,profile=None):
        if case not in KEYS or not 3<=seconds<=20:
            raise ValueError('Expected a listed action and 3..20 seconds')
        wait=case.startswith('wait')
        name='wait' if wait else 'walk' if case in ('stairs','slope') else case
        self.case=case
        if profile is None:
            age,shape={'wait5':(8,'man'),'wait4':(80,'man'),'wait3':(28,'woman'),'lift':(31,'mother')}.get(case,(25,'man'))
            profile=Profile(age,shape,height if height is not None or case in ('lift','wait3','wait4','wait5') else 1.70)
        second=Profile(32,'man',other or profile.height) if case in ('shoulder','hug') else None
        super().__init__(name,seconds,profile,second,wait=int(case[-1]) if wait else 0,hem=False)
        if case=='shoulder':self.width=.461*self.scale
        if case=='assist':self.width=.664*self.scale
        for i,(tr,key) in enumerate(zip(self.tracks,KEYS[case])):
            if tr.clips[0].walk:
                cls=Incline if name=='walk' else Recorded
                tr.clips[0].walk=cls(tr.actor,name,key,self.frames/24)
            tr.driver=Driver(self,tr,case,i,key)

    def offset(self,t,u):
        if self.name=='assist':
            return X*self.width-Z*.126
        if self.name=='lift':
            a=lift(u)
            shift=super().offset(0,u)
            shift[2]-=.004*a
            return shift
        return super().offset(t,u)

    def connect(self,frames,audit=False):
        if self.name!='lift':
            result=super().connect(frames,audit)
            if not audit and self.name in ('hug','assist','shoulder'):
                from contact_fit import settle
                from partners import surfaces
                people=[surfaces(sc,f) for sc,f in zip(self.tracks,frames)]
                for i,s,key,n,effort,both in self.links(frames[0].progress):
                    if effort>.9 and (self.name!='assist' or i):
                        area={'hug':'back','assist':'support','shoulder':'upper'}[self.name]
                        settle(people[i],people[1-i],s,area,ramp(.9,1.,effort))
                        from touch import press
                        press(people[i],people[1-i],s,key,n,ramp(.9,1.,effort))
            return result
        adult,child=frames
        c=adult.joints[0].copy()
        spine=adult.joints[4]-c
        a=ramp(.394,.69,adult.progress)
        R=rx((-radians(10)-atan2(spine[2],spine[1]))*a)
        if audit:
            # Evaluate against the same co-moving normals as in the solve.
            self.auditing=adult.contact_frame
            try:return super().connect(frames,True)
            finally:self.auditing=None
        result=super().connect(frames,False)
        adult.contact_frame=R
        # Co-rotate the held child and both arms. Blend over the adult sacrum.
        for v in (child.body,child.joints,adult.joints[1:56]):
            v[:]=(v-c)@R.T+c
        wt=np.where((self.w.labels>=8)&(self.w.labels<56),1.,curve(.82,1.03,self.w.v[:,1]))
        adult.body+=(((adult.body-c)@R.T+c)-adult.body)*wt[:,None]
        return result

    def wrist(self,score,s,p,t,u):
        i=int(score is self.b)
        a=approach(u)
        if self.name=='shoulder' and i==0 and s==1:
            h=self.b.actor.scale
            pos=V([(.274+.012*(1-a))*h,(1.341-.176*(1-a))*h,self.width-(.068+.131*(1-a))*h])
            return pos/self.w.scale-p[0],1.58,-.20,.02,.14,.33,1.
        if self.name=='hug':
            goal,pitch,angle,roll,curl,opp,act=super().wrist(score,s,p,t,u)
            reach=ramp(.81,1,a)
            if s<0:
                goal+=reach*V([.108,-.018,.012])
                pitch=mix(pitch,.57,reach)
                angle=mix(angle,1.45,reach)
            else:
                goal+=reach*V([-.112,.014,.023])
                pitch=mix(pitch,1.68,reach)
                angle=mix(angle,-1.22,reach)
            return goal,pitch,angle,roll,mix(curl,.108,reach),opp,act
        if self.name=='assist' and s==(1-2*i):
            k=self.scale
            here=p[0,2]*score.actor.scale
            tr=self.a.clips[0].walk
            if i:
                pos=V([(.282+tr.lateral)*self.w.scale,(tr.level+.378)*self.w.scale,here+.003])
                return (pos-self.offset(t,u))/score.actor.scale-p[0],1.69,-1.04,-1.03,.18,.34,1.
            return V([self.width/k-.079,.213,-.277]),1.57,1.11,.0,.27,.32,1.
        return super().wrist(score,s,p,t,u)

    def verify(self,tracks,results,bad):
        from examine import inspect_take
        inspect_take(self,tracks,results,bad)

    def links(self,u):
        if self.name=='shoulder':
            return [(0,1,('upper',-1),unit(X-.41*Z),approach(u),False)]
        links=super().links(u)
        if getattr(self,'auditing',None) is not None:
            return [(i,s,key,self.auditing@n,e,b) for i,s,key,n,e,b in links]
        return links


def action(name='wait0',seconds=6.0):
    return Capture(name,seconds)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('name',choices=KEYS)
    ap.add_argument('out',type=Path)
    ap.add_argument('--seconds',type=float,default=6.)
    ap.add_argument('--height',type=float)
    ap.add_argument('--other',type=float)
    args=ap.parse_args()
    take=Capture(args.name,args.seconds,args.height,args.other)
    print(export(take,args.out,args.out.with_suffix('.csv'))[0])
