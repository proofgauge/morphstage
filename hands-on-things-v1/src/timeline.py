"""Actions address a placed actor and independent scene objects. Times are normalized."""
from core import *
from dataclasses import dataclass
from math import ceil
# identifier, label, hand-held or primary prop
ACTIONS=[
 ('open','戸を開ける','door'),('welcome','大きく開き招く','door'),('pause-exit','一度止まって出る','door'),('shut','静かに閉じる','door'),
 ('close','本を閉じる','book'),('read','持ち上げて読む','book'),('embrace','胸に抱く','book'),('reveal','紙を開いて見せる','sheet'),
 ('take','受け取る','book'),('offer','渡す','book'),('underline','行の下に線を引く','pen'),
 ('bring','杯を持って近づく','cup'),('set','皿を置く','dish'),('decline','手のひらを立て断る','cup'),('choose','かごを見て選ぶ','basket'),
 ('rise','杖で立つ','cane'),('kneel','寝台の脇に進み膝をつく','bed'),('bow','地面に額をつける','floor'),('wake','支柱につかまり起きる','post'),
 ('peg','釘に布を掛ける','towel'),('drape','椅子に外套を広げる','cloak'),('shed','肩から滑り落ちる','cape'),
 ('ignite','灯に火をつける','taper'),('draw','水をくむ','pail'),('break','パンを裂く','bread'),('mend','網を繕う','net'),('sort','金貨を並べる','coin'),
 ('phone','電話を取る','phone'),('car','車から降りる','car'),('point','写真を指さす','photo')]
INDEX={k:i for i,(k,_,_) in enumerate(ACTIONS)}
CUTS=[4,11,15,19,22,27,30]
# Two demonstrations per family. Other channels export through the same API.
DEMO=['welcome','pause-exit','read','reveal','set','decline','rise','bow','peg','shed','ignite','break','phone','point']
MOODS={'plain':(1.,.0),'quick':(.814,.082),'hesitant':(1.083,-.036),'weary':(1.126,.113)}
@dataclass(frozen=True)
class Person:
    height:float=1.708
    coat:str='2d666c'
@dataclass(frozen=True)
class Place:
    desk:float=.766
    seat:float=.441
    x:float=0.
    y:float=0.
    z:float=0.
    heading:float=0.
class Action:
    def __init__(self,key,person=Person(),prop=None,place=Place(),speed=1.,mood='plain',fps=60):
        self.key=key;self.actor=person;self.place=place;self.mood=mood
        self.scale=person.height/1.708
        if not 1.48<=person.height<=1.93:raise ValueError('height in m')
        self.prop=ACTIONS[INDEX[key]][2]
        if prop and prop!=self.prop:raise ValueError('expected '+self.prop)
        if not .65<=speed<=1.38:raise ValueError('speed')
        rate,lean=MOODS[mood]
        fps=ceil(fps*max(1.,speed))
        self.fps=fps;self.speed=speed
        self.n=1+round(4.76*fps*rate/speed)
        self.sec=np.arange(self.n)/fps
        q=np.linspace(0,1,self.n)
        self.u=q+(.048*np.sin(2*pi*q) if mood=='hesitant' else -.034*np.sin(pi*q) if mood=='weary' else 0)
        self.lean=lean
        self.desk=place.desk/self.scale
        self.seat=place.seat/self.scale
        self.objects={};self.hands={};self.extra=None
        self.run()
    def vec(self,v):return np.broadcast_to(v,(self.n,3)).astype(float)
    def mat(self,a):return np.broadcast_to(a,(self.n,3,3)).astype(float)
    def add(self,name,at,turn=I):
        self.objects[name]=(self.vec(at),self.mat(turn))
    def hold(self,side,name,k,offset=(0,0,0),window=(0.,1.),turn=I,pose='relaxed'):
        a,b=window
        p,r=self.objects[name]
        self.hands[side]=SimpleNamespace(name=name,k=k,center=p+apply(r,offset),orient=r@turn,a=a,b=b,pose=pose)
    def free(self,s,at,turn=I,pose='relaxed'):
        self.hands[s]=SimpleNamespace(name=None,k='rod',center=self.vec(at),orient=self.mat(turn),a=2,b=-1,pose=pose)
    def walk(self,start,stop,dist,count):
        t=self.u
        self.steps={}
        for i,s in enumerate([-1,1]):
            foot=np.zeros_like(t);lift=foot.copy()
            for j in range(i,count,2):
                a=start+(stop-start)*(j+.07)/count
                b=start+(stop-start)*(j+.935)/count
                f=ramp(t,a,b)
                foot+=(dist*(1 if j in (0,count-1) else 2)/(count-1))*f
                lift+=(.054 if self.key in ('kneel','car') else .072)*np.sin(pi*f)
            self.steps[s]=(foot,lift)
        self.travel=(self.steps[1][0]+self.steps[-1][0])*.5

    def run(self):
        k,t,n=self.key,self.u,self.n
        self.travel=np.zeros(n);self.steps={};self.sit=np.zeros(n);self.knee=self.sit.copy()
        self.bend=.052+.017*np.sin(2*pi*t)
        self.look=.094+0*t;self.pan=0*t;self.shift=0*t;self.lie=0*t
        self.view=(49,.895,.22,1.995,.14,.0)
        self.dof=V([0.,0.,0.])
        d=self.desk
        if k in ['open','welcome','shut','pause-exit']:
            # Pull toward the hinge from the latch side, then step through the aperture.
            opening=1.494 if k!='open' else 1.208
            q=ramp(t,.142,.591 if k=='pause-exit' else .723)
            if k=='shut':q=1-ramp(t,.152,.84)
            theta=-opening*q
            hingept=V([-.437,0,.361])
            # Positive Z on the actor side of an outward-swinging door.
            turn=yaw(theta)
            place=hingept+apply(turn,[.711,1.177,-.083])
            self.add('jamb',hingept);self.add('door',hingept,turn)
            self.add('knob',place)
            self.hold(1,'knob','ball',window=(.137,.602 if k=='pause-exit' else .719 if k=='welcome' else .851))
            # Follow the opening arc with the shoulder closest to the handle.
            self.shift=-.039*q
            self.bend=.181+.125*q
            self.walk(.14,.597 if k=='pause-exit' else (.73 if k!='shut' else .84),.577 if k!='shut' else -.577,5)
            if k=='shut':self.travel+=.577
            self.shift+=.039*ramp(t,.625,.901) if k=='pause-exit' else 0
            if k=='pause-exit':
                self.pan=-.37*np.sin(pi*ramp(t,.595,.77))
                self.after=ramp(t,.713,.855)*.286+ramp(t,.867,1)*.286
                self.travel+=self.after
            if k=='welcome':
                a=ramp(t,.583,.84)
                self.greeting=True
                self.pan=.893*a
                self.view=(-4,1.034,.558,2.374,.174,.065)
            else:self.view=(48,1.026,.52,2.435,.21,0)
        elif k in ['read','embrace','offer','take','close','reveal','underline']:
            self.view=(44,1.186,.226,1.419,.268,0)
            self.look=.391+.26*np.sin(t*pi)
            self.bend+=.129
            if k=='read':
                move=ramp(t,.193,.697)
                p=xyz(0,d+.128+(1.351-d-.128)*move,.397-.039*move)
                self.add('book',p,pitch(-.323*move))
                for s in [-1,1]:self.hold(s,'book','edge',X*s*.129,(.178,1.))
                self.add('desk',[0,d,.614]);self.look+=.68*(1-move)
            if k=='embrace':
                move=ramp(t,.156,.746)
                self.add('book',xyz(0,1.073+.158*move,.436-.193*move),pitch(-.145*move))
                self.bend=.161-.135*move
                for s in [-1,1]:self.hold(s,'book','edge',X*s*.129)
            if k in ['offer','take']:
                f=ramp(t,.068,.934)
                if k=='take':f=1-f
                p=xyz(0,1.142+.116*np.sin(pi*f),.299+.361*f)
                self.add('book',p)
                self.hold(-1,'book','edge',[-.129,.042,0],(.0,.58) if k=='offer' else (.42,1.))
                self.extra=1
                self.view=(77,1.188,.478,1.218,.143,0)
            if k=='reveal':
                f=ramp(t,.153,.776)
                p=xyz(.042+.192*f,1.026+.209*f,.367+.049*f)
                for s in [-1,1]:
                    name='roller'+str(s)
                    self.add(name,p*[s,1,1])
                    self.hold(s,name,'rod')
                self.view=(18,1.263,.254,1.154,.038,0)
            if k=='close':
                f=ramp(t,.153,.77);self.add('desk',[0,d,.524])
                self.add('block',[-.113,d+.038,.401])
                # Hinge on the book spine. Cover travels over the page.
                axis=V([.0,d+.066,.401]);a=roll(pi*f)
                self.add('cover',axis,a)
                self.add('stud',axis+apply(a,[.199,.0,-.151]))
                self.hold(1,'stud','ball',window=(.147,.796))
                self.bend+=.37;self.look+=.457
                self.view=(27,1.055,.286,1.429,.429,0)
            if k=='underline':
                self.add('desk',[0,d,.529])
                self.add('page',[0,d+.004,.371])
                a=ramp(t,.213,.807)
                self.add('pen',xyz(.143-.267*a,d+.091+.057*(1-ramp(t,.071,.196)+ramp(t,.81,.924)),.348),pitch(-.149))
                self.hold(1,'pen','tool')
                self.bend+=.451;self.look+=.636;self.view=(23,.932,.32,.861,.651,0)
        elif k in ['bring','set','decline','choose']:
            self.view=(42,1.071,.359,1.592,.217,0)
            if k=='bring':
                self.walk(.03,.916,1.367,6)
                self.add('cup',xyz(-.188,1.092+.021*np.sin(t*11),self.travel+.344))
                self.hold(-1,'cup','rod');self.view=(66,.90,.79,2.074,.12,0)
            if k=='set':
                f=ramp(t,.174,.688);self.add('desk',[0,d,.647])
                self.add('dish',xyz(0,1.118+(d+.076-1.118)*f,.284+.142*f))
                self.bend+=.39*f;self.look+=.75*f
                for s in [-1,1]:self.hold(s,'dish','cord',s*.213*X,(0,.707))
            if k=='decline':
                self.add('desk',[0,d,.692])
                self.add('cup',[.083,d+.124,.457])
                a=ramp(t,.106,.473)-ramp(t,.797,1)
                self.free(-1,xyz(-.234+.063*a,.978+.386*a,.139+.181*a),pitch(-1.33*a)@roll(-1.49*a),'flat')
                self.pan=.316*np.sin(13*t)*np.sin(pi*t)**2
                self.bend-=.181*a
            if k=='choose':
                self.add('desk',[0,d,.632])
                self.add('basket',[0,d,.462])
                a=ramp(t,.413,.839)
                self.add('apple',xyz(.069+.06*a,d+.172+.326*a,.343-.059*a))
                self.hold(1,'apple','ball',window=(.396,1.))
                self.look+=.926-.624*a
                self.bend+=.389-.235*a;self.pan+=.228*np.sin(10*t)*(1-a)
        else:
            self.other()
    def other(self):
        k=self.key;t=self.u;d=self.desk
        self.view=(47,1.117,.276,1.505,.175,0)
        if k in ['rise','car']:
            f=ramp(t,.177 if k=='rise' else .231,.876)
            self.sit=1-f
            self.bend+=.414*np.sin(pi*f)+.131*(1-f)
            self.add('seat' if k=='rise' else 'vehicle',[0,self.seat,-.293])
            self.view=(61,.868,.0,2.014,.093,0)
            if k=='rise':
                self.add('cane',[-.243,.928,.217])
                self.hold(-1,'cane','staff')
                self.look=.445*(1-f)
                self.free(1,xyz(.193,.688+.208*f,.104+.041*f),pitch(.54+f*.42))
            else:
                self.walk(.697,1,.366,3)
                self.pan=.416*(1-f)
                self.add('door-bar',[-.4,.863,.132])
                self.hold(-1,'door-bar','rod',window=(.09,.647))
                self.view=(29,.878,-.029,2.201,.129,.132)
                self.shift=.173*(1-ramp(t,0,.473))
        if k in ['kneel','bow']:
            if k=='kneel':
                self.walk(.004,.451,.672,4)
                self.add('bed',[.536,.568,1.413])
                f=ramp(t,.461,.885)
                self.view=(112,.833,.72,2.067,.167,0)
                self.bend+=.236*f;self.look+=.417*f
            else:
                f=1+0*t
                self.fold=ramp(t,.083,.842)
                self.bend=.118+2.428*self.fold
                self.view=(74,.638,.16,1.594,.157,0)
            self.knee=f
        if k=='wake':
            self.lie=1-ramp(t,.218,.891)
            self.add('bed',[0,self.seat,-.236],ry(pi/2))
            self.add('post',[-.42,self.seat+.5,-.109])
            self.bend=.114-1.569*self.lie
            self.hold(-1,'post','rod',window=(.276,.842))
            self.view=(66,.793,-.155,1.744,.158,0)
        if k in ['peg','drape','shed']:
            if k=='shed':
                f=ramp(t,.279,.789)
                self.add('mantle',xyz(.102*f,1.379-1.315*f,-.131-.31*f))
                self.bend+=.231*ramp(t,.037,.641)
                self.pan=-.472*f;self.view=(-133,.869,-.126,2.061,.098,0)
                return
            f=ramp(t,.147,.703)
            if k=='peg':
                self.add('rack',[0,1.482,.391])
                self.add('pin',xyz(-.213*(1-f),1.024+.467*f+.147*np.sin(pi*f),.281+.11*f))
                self.hold(-1,'pin','cord',window=(0,.727))
                self.view=(52,1.058,.158,1.53,.1,0)
                self.look=.376-.576*f
            else:
                self.add('chair',[0,self.seat,.541])
                for s in [-1,1]:
                    self.add('hem'+str(s),xyz(s*(.104+.169*f),1.174+(self.seat+.554-1.174)*f+.222*np.sin(pi*f),.264+.145*f))
                    self.hold(s,'hem'+str(s),'cord',window=(0,.761))
                self.bend+=.268*f
                self.view=(-38,.894,.281,2.023,.239,0)
        if k in ['ignite','draw','break','mend','sort']:
            if k not in ('draw','break'):self.add('desk',[0,d,.589])
            self.look+=.547;self.bend+=.176
            if k=='ignite':
                f=ramp(t,.115,.553)-ramp(t,.659,.962)
                self.add('lamp',[.08,d,.417])
                self.add('taper',xyz(-.284+.23*f,1.272+(d+.132-1.272)*f,.231+.186*f),roll(-.97*f))
                self.hold(-1,'taper','tool')
                self.view=(26,1.136,.303,1.017,.154,0)
            if k=='draw':
                f=ramp(t,.087,.482)-ramp(t,.557,.952)
                self.bend+=.609*f;self.look+=.362*f
                self.add('well',[0,.541,.578])
                self.add('pail',xyz(.03,1.219-.411*f,.358+.185*f))
                for s in [-1,1]:self.hold(s,'pail','rod',s*.131*X)
                self.view=(59,.782,.268,1.936,.162,0)
            if k=='break':
                f=ramp(t,.254,.786)
                for s in [-1,1]:
                    name='piece'+str(s)
                    self.add(name,xyz(.124*s+.153*s*f,1.212+.079*np.sin(pi*t)+.046*f*s,.354-.031*f),roll(s*(.21*f+.344*np.sin(f*pi))))
                    self.hold(s,name,'loaf')
                self.view=(18,1.203,.29,1.195,.111,0)
            if k=='mend':
                self.add('net',[0,1.147,.448])
                f=ramp(t,.054,.955);knot=6*pi*f
                self.add('shuttle',xyz(.053+.086*np.cos(knot),1.196+.066*np.sin(knot),.426+.094*np.cos(knot)),pitch(.764+np.sin(knot)*.266))
                self.hold(1,'shuttle','tool')
                self.add('stick',[-.172,1.149,.412])
                self.hold(-1,'stick','rod')
                self.view=(-29,1.183,.32,1.087,.233,0)
            if k=='sort':
                self.bend+=.314;self.look+=.575;self.coins=[]
                for j in range(3):
                    f=ramp(t,.061+.308*j,.227+.308*j)
                    start=V([.169,d+.055,.293+.053*j])
                    end=V([-.151+.088*j,d+.055,.459])
                    p=mix(start,end,f)+np.sin(f*pi)[:,None]*Y*.087
                    self.add('coin'+str(j),p)
                    self.coins.append(p)
                self.view=(36,.842,.377,.779,.931,0)
        if k in ['phone','point']:
            self.add('desk',[0,d,.645])
            if k=='phone':
                f=ramp(t,.179,.821)
                self.add('phone',xyz(-.247+.105*f-.094*np.sin(f*pi),d+.136+(1.511-d-.136)*f,.334-.274*f+.165*np.sin(pi*f)),
                                     yaw(-f*1.31)@pitch(.091*f))
                self.hold(-1,'phone','rod',window=(.16,1.))
                self.bend+=.264*(1-f);self.pan=.117*f;self.look=.928*(1-f)
                self.view=(-24,1.205,.226,1.385,.229,0)
            else:
                self.add('photo',[.074,1.167,.488])
                v=ramp(t,.152,.582)
                self.free(1,xyz(.303-.156*v,1.038+.168*v,.153+.139*v),pitch(-.161*v)@yaw(-.218*v),'point')
                self.view=(-123,1.217,.289,1.127,.174,0)
                self.pan=.09;self.look=.287
