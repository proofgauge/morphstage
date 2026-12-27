"""Angles in degrees, linear offsets relative to head height, durations in seconds."""
from math import sin,cos,pi,exp,floor
import numpy as np
from dataclasses import dataclass,asdict
import csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FPS=24
MOODS=('sad','surprise','think','hold','relief','pray')
VOWELS={'rest':'SIL SP PAU','seal':'P B M','wide':'IY IH EY EH Y AY AE','teeth':'F V TH DH S Z SH ZH CH JH T D N L',
        'round':'W UW UH OW OY AO AW R ER','open':'AA AH K G NG HH'}
VISES={s:key for key,row in VOWELS.items() for s in row.split()}
def ease(v):
    v=max(0.,min(1.,v))
    return v*v*v*(10+v*(-15+6*v))
def ramp(t,a,b):return ease((t-a)/(b-a))
def pulse(t,a,d,up,down):
    return ramp(t,a,a+up)*(1-ramp(t,a+up+d,a+up+d+down))

def beats(age,seed):
    # Quantized peaks give each blink a fully covered frame. 14 single peaks
    # plus one second closure. Equal event times across arbitrary call order.
    rng=np.random.default_rng(seed)
    span=1+.24*max(0,min(1,(age-25)/50))
    slots=[1.17,5.68,10.2,13.9,17.5,22.2,26,30.5,33.9,39,42,46.8,51,56.2]
    which=1
    for i,t in enumerate(slots):
        w=span*rng.uniform(.92,1.12)
        f=round(FPS*(t+(rng.uniform(-.65,.65) if i>1 else 0.)))
        yield f/FPS,w
        if i==which:yield (f+round(10*span))/FPS,w*.9

def load_phones(path):
    rows=[]
    with Path(path).open(encoding='utf8') as f:
        for r in csv.DictReader(f):
            a,b=float(r['start']),float(r['end'])
            ph=r['phone'].upper().rstrip('012')
            if ph not in VISES or not 0<=a<b or (rows and rows[-1][1]>a):raise ValueError(f'invalid phone {r}')
            rows.append((a,b,ph))
    if not rows:raise ValueError('empty phones')
    return rows

def lips(t,rows):
    # Raised overlapping windows allow the next articulation to start early.
    from collections import defaultdict
    m=defaultdict(float)
    for a,b,ph in rows:
        if t<a-.15 or t>b+.14:continue
        typ=VISES[ph]
        lead=.090 if typ in ('seal','round') else .066
        w=pulse(t,a-lead,b-a,lead,.076)
        if typ=='seal':w*=4.8
        if typ=='teeth' and ph not in ('F','V'):w*=.64
        m[typ]+=w
    # Keep both lips together across the full measured closure interval.
    seal=min(1.,m.get('seal',0.)/4.8)
    for k in list(m):
        if k!='seal':m[k]*=1.-seal
    w=sum(m.values())
    m['rest']+=max(0.,1-w)
    return tuple(m[k]/max(1,w) for k in VOWELS)

@dataclass(frozen=True)
class Controls:
    yaw:float=0.
    pitch:float=0.
    roll:float=0.
    eye_x:float=0.
    eye_y:float=0.
    focus_m:float=1.7
    blink:float=0.
    sad:float=0.
    surprise:float=0.
    smile:float=0.
    prayer:float=0.
    pinch:float=0.
    press:float=0.
    squint:float=0.
    nose:float=0.
    shoulder:float=0.
    chest:float=0.
    mouth:tuple=(1.,0.,0.,0.,0.,0.)
    def row(self):
        a=asdict(self);w=a.pop('mouth');a.update(dict(zip(VOWELS,w)))
        return a

class Track:
    def __init__(self,mood='wait',age=30,strength=.87,seed=26,breath='rest',phones=()):
        if mood not in (*MOODS,'wait','speak','read','base'):raise ValueError(mood)
        if not 0<=strength<=1 or not 18<=age<=100:raise ValueError('strength 0..1, age 18..100')
        if breath not in ('rest','cold','after','tired'):raise ValueError('breath')
        self.mood=mood;self.breath=breath;self.phones=phones;self.strength=strength
        self.old=max(0,min(1,(age-24)/48))
        self.slow=1+.27*self.old
        self.blinks=tuple(beats(age,seed))
        self.phase=seed*.618
    def __call__(self,t):
        if not np.isfinite(t) or t<0:raise ValueError(t)
        m=self.mood
        if m=='base':return Controls()
        span=self.slow;v=t/span
        a=self.strength*(1-.11*self.old)
        k=a*ramp(v,.32,1.48)*(1-.22*ramp(v,2.6,3.65))
        g=t%60
        blink=max(pulse(g,b-.096*w,.029*w,.096*w,.155*w) for b,w in self.blinks)
        # Delayed head tracking and quick return to the start of the next line.
        x=y=yaw=pitch=roll=0.;dist=1.8
        sad=shock=smile=prayer=pinch=press=squint=0.
        f=t%8
        if m=='wait':
            def path(q,slow):
                A=ramp(q,1.04,1.04+slow)
                B=ramp(q,3.05,3.05+slow)
                C=ramp(q,5.55,5.55+slow)
                D=ramp(q,6.99,6.99+slow)
                return 18*A-23*B-11*C+16*D,5*A-17*B+14*C-2*D
            x,y=path(f,.141*span)
            u,w=path(f-.164*span,.55*span)
            yaw=.61*u*a;pitch=.57*w*a;roll=-.106*u*a
            x=x*a-yaw;y=y*a-pitch
            dist=1.6+9*pulse(f,1,.96,.37,.61)+12*pulse(f,5.4,.97,.3,.46)
        elif m=='read':
            line=t%2.
            x=-10+sum(4*ramp(line,.24+.29*j,.356+.29*j) for j in range(5))-20*ramp(line,1.78,2.)
            row=t%8
            y=-9-sum(1.8*ramp(row,i-.22,i) for i in (2,4,6))+5.4*ramp(row,7.73,8)
            pitch=-10.;dist=.48
            yaw=-1.55+3.1*ramp(line,.2,1.75)-3.1*ramp(line,1.75,2.)
        elif m=='sad':
            sad=.8*k;pitch=-8*k;roll=5*k;y=-11*k;x=-4*k
        elif m=='surprise':
            k=a*ramp(v,.31,.60)*(1-.31*ramp(v,1.18,2.7))
            shock=k;pitch=6*k;y=3*k;x=6*k;yaw=4*ramp(v,.5,.87)*a
        elif m=='think':
            pinch=k;roll=-10*k;yaw=-9*k;pitch=-3*k
            squint=.53*k;x=15*ramp(v,.26,.53)*a;y=12*k;press=k*.19
        elif m=='hold':
            press=k;pinch=.73*k;squint=.53*k;pitch=6*k
            yaw=6*k;x=-11*k;y=-4*k
        elif m=='relief':
            smile=.79*k;pitch=4.2*k-6*pulse(v,.42,.29,.42,.57)*a
            blink=max(blink,pulse(v,.51,.29,.34,.45)*a)
            roll=3.4*k;y=-2*k
        elif m=='pray':
            prayer=k;pitch=-20*k;y=-8*k
            blink=max(blink,ramp(v,.44,1.03)*min(1.,1.37*a))
        elif m=='speak':
            yaw=2.4*sin(t*2.4)*a;pitch=1.5*sin(t*4.2)*a
        P=self.phase
        speed,mag={'cold':(1.86,.72),'tired':(2.25,1.7),'after':(3.35,1.25),'rest':(4.31,1.)}[self.breath]
        q=2*pi*t/(speed*span)+.15*sin(1.7*t)+P
        u=(.75-.25*cos(q))*sin(q)
        shiver=0.
        if self.breath=='after':u+=.54*sum(pulse(f,h,.04,.21,.23) for h in (.63,1.22,3.38,3.96))
        if self.breath=='cold':shiver=.15*sin(2*pi*4.1*t)*(.54+.46*cos(3*t))
        if m=='relief':u-=.93*pulse(v,.64,.69,.84,1.)
        if m=='hold':u*=1-.93*k
        u*=mag
        if m=='speak':mouth=lips(t,self.phones)
        else:mouth=Controls.mouth
        return Controls(yaw+.53*sin(2.2*t+P),pitch+.54*u+.33*cos(1.8*t),roll+.33*sin(1.51*t),
            x+.46*sin(5.6*t)+.22*sin(8*t),y+.26*sin(4.11*t),dist,blink,
            sad,shock,smile,prayer,pinch,press,squint,
            .00164*u,.0105*(u+shiver),.0196*u,mouth)
