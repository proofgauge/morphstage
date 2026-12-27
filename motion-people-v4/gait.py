"""Cyclic resampling of measured motion with stance-space constraints."""
from functools import lru_cache
from math import cos, sin, pi, sqrt, atan, tan, radians, tanh
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline
from rig import V, SIDES, UP, ry, rz, ramp, mix
from stride import Travel

@lru_cache(None)
def recording(key):
    with np.load(Path(__file__).with_name("curves.npz"),allow_pickle=False) as archive:
        return archive[key].astype(float)


@lru_cache(None)
def cycle(key):
    data=recording(key)
    # Remove travel and lateral drift, retain residual acceleration.
    t=np.arange(len(data))/len(data)
    raw=data.copy()
    raw[:,:3]-=t[:,None]*(data[-1,:3]-data[0,:3])*(len(data)/(len(data)-1))
    raw[:,:3]-=raw[:,:3].mean(0)
    # Subtract a periodic splice error, only in the final and initial few samples.
    n=max(4,len(data)//10)
    slope=(raw[1]-raw[0]+raw[-1]-raw[-2])/2
    delta=raw[0]-raw[-1]-slope
    u=np.linspace(0,1,n+1)[:-1]
    raw[:n]-=(.5*(1-u)**2)[:,None]*delta
    raw[-n:]+=(.5*(1-u[::-1])**2)[:,None]*delta
    return CubicSpline(np.r_[t,1.],np.vstack([raw,raw[0]]),bc_type="periodic")

class Recorded(Travel):
    def pelvis(self,s,t):
        v=self.read(s,t)
        yaw=-v[6]*.85
        sway=sin(pi*t)*s
        return V([v[0]*.91,0.,0.]),ry(yaw) @ rz(-.016*sway),yaw,sway

    def read(self,s,t):
        return self.signal(((t+(s<0)+self.offset)/2)%1)

    def __init__(self,w,name,key,T):
        self.signal=cycle(key)
        self.offset=1 if key=='113_19' else 0
        self.duration=T
        super().__init__(w,name)
        if self.run:
            # Even number of footfalls, close to the recorded gait, at 24 Hz.
            frames=round(24*T)
            # Choose a sampled number of whole strides. Avoid synchronising
            # airtime to a single frame on short integral strides.
            counts=range(2*int(T/.357/2),2*int(T/.28/2)+2,2)
            def rate(n):
                phases=np.arange(frames)*n%frames/frames
                flight=((phases>.735)&(phases<.984)).mean()
                return abs(T/n-.32)+.18*abs(.25-flight)+(0 if .2<=flight<=.30 else 5)+(2 if T/n>.354 or T/n<.294 else 0)
            n=min(counts,key=rate)
            self.speed=3.2
            self.dt=T/n
            self.step=self.speed*self.dt/w.scale
            self.push_curve=[28,41,26.4,19.4,19.3,23,28]
            self.width=.083
            self.plan()
            return
        self.dt=T/(2*round(T/(1.28 if key=='113_19' else 1.12)))
        self.lift_end=1.
        self.pitch=.46 if key=='113_19' else (.47 if key=='74_15' else .43)
        self.step=self.pitch/w.scale
        self.speed=self.pitch/self.dt
        self.grade=tan(radians(10)) if key=='74_15' else 0.
        self.roll=-atan(self.grade)
        self.riser=.133 if key=='113_19' else 0.
        self.rise=(self.riser+self.pitch*self.grade)/w.scale
        self.z0=.064 if self.riser else 0.
        self.nodes=np.array([[0.,0.],[0.,self.speed*T]])
        self.count=round(T/self.dt)
        self.width=.104+.01*w.old
        # Determine the pelvis location where the old and new stance caps coincide.
        self.bridge={}
        for s in [-1,1]:
            L, _, _=self.state(s,0.)
            def err(z):
                return self.cap_y(s,-z,L,0)-self.cap_y(-s,-z-self.step,L,-self.rise)
            from scipy.optimize import brentq
            self.bridge[s]=brentq(err,-.74,.1)

    def state(self,s,u):
        v=self.read(s,u)
        lateral=.018*s*sin(pi*u)+.39*v[0]
        rot=ry(-.038*tanh(10*v[6]))
        return (lateral,rot),v,s*sin(pi*u)

    def cap_y(self,s,dz,L,y):
        lat,rot=L
        j=self.bones[s]
        hip=rot@(self.actor.b[j]-self.actor.b[0])
        a,b=self.lengths[s]
        dx=s*self.width-lat-hip[0]
        return y+self.shoe[s].at(0)[1]/cos(self.roll)-hip[1]+sqrt(max(.001,a*a+b*b+2*a*b*cos(radians(8.6))-dx**2-(dz-hip[2])**2))

    def single(self,s,t,center):
        pos,yaw,a,lift=super().single(s,t,center)
        u=np.clip((t-self.lift_end)/(2-self.lift_end),0,1)
        obs=self.read(s,t)[15 if s<0 else 25]
        lift=(.119+.018*tanh((obs+.67)*6))*sin(pi*u)**1.23
        pos[2]-=.079*sin(pi*u)**2
        return pos,yaw,a,lift

    def sample(self,t):
        if self.run:
            return super().sample(t)
        phase=t/self.dt
        k=int(phase+1e-9)
        u=max(0.,phase-k)
        s=1 if k%2==0 else -1
        L,v,sway=self.state(s,u)
        self.lateral,self.angles_now=L
        z=mix(self.bridge[s],self.step+self.bridge[-s],u)+.14*v[2]*sin(pi*u)**2
        center=V([0.,0.,k*self.step+z])
        self.level=self.cap_y(s,-z,L,k*self.rise)
        self.level+=sin(pi*u)**2*.0009*tanh(70*v[1])
        # The floor in these coordinates is evaluated at the ankle projection.
        def anchor(sign,step,ground):
            return V([sign*self.width,ground,step*self.step])
        rear=15 if s==1 else 25
        # Use recorded ankle timing and asymmetric clearance. Keep the foot on
        # its tread until its lowest toe can clear the next riser.
        x=ramp(.18 if self.riser else .03,.97,u)
        blend=sin(pi*u)**2
        x+=blend*.066*tanh((v[rear+1]-.02)*4)
        alt=(.047+.026*tanh((v[rear]+.765)*10))*sin(pi*u)**1.12
        swing=(k-1+2*x)
        if self.riser:
            height=(k-1+ramp(.0,.231,u)+ramp(.26,.575,u))*self.rise
        else:height=swing*self.rise
        alt+=.007*sin(pi*u)**.65
        alt=max(alt,self.level-self.cap_y(-s,(2*x-1)*self.step-z,L,height))
        foot={s:(anchor(s,k,k*self.rise),0,self.roll,0.),
              -s:(anchor(-s,swing,height),0,self.roll,alt)}
        return center,0.,foot,1.,sway,-s*cos(pi*u)*.26,-v[6]*.45


class Incline(Recorded):
    def terrain(self,points):
        z=points[:,2]
        if self.riser:
            return np.floor((z-self.z0)/self.pitch+.5)*self.riser
        return z*self.grade

    def height(self,w,side,j,rot):
        return self.shoe[side].at(0)[1]/cos(self.roll)
