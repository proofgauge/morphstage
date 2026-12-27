"""Reusable attached skin pieces. Stride, posture and support are evaluated in motion."""
from motion import *
from coat import *
from equid import *
from feline import *

class Animal:
    def __init__(self,kind='sheep',age=3,weight=55,wool=.7,dirty=.4,seed=5,lod=1,female=False,load='none'):
        self.seed=seed
        self.lod=lod
        self.female=female
        self.load=load
        if kind=='sheep':
            self.s=sheep(age,weight)
            self.color=V([.572,.489,.36])
            self.base=(sheepskin,neck_skin,sheep_face,hoof)
        elif kind=='donkey':
            self.s=donkey(age,weight)
            self.color=dun*1.11
            self.base=(donkey_body,donkey_neck,donkey_face,hoof)
            if load!='none':
                self.s.duty=(.655,.649)
                g=Skin(seed+201,lod)
                equipment(g,load)
                self.tack=g.finish()
        elif kind=='lion':
            self.s=lion(age,weight,female)
            self.color=tan*.948
            self.base=(torso,neck if female else ruff,cat_face,paw)
            g=Skin(seed+212,lod)
            mandible(g)
            self.jaw=g.finish()
            g=Skin(seed,lod)
            canines(g)
            self.teeth=g.finish()
        else:
            raise ValueError(kind)
        self.pieces=[]
        for i,creator in enumerate(self.base):
            g=Skin(seed+31*i,lod)
            if i<3:
                creator(g,self.s,dirty,wool*(.61 if self.s.young else 1))
            else:
                creator(g,self.s)
            self.pieces.append(g.finish())
        self.ears={}
        for side in [-1,1]:
            g=Skin(seed+side+179,lod)
            if kind=='lion':rounded_ear(g,side)
            else:ear(g,kind,side)
            self.ears[side]=g.finish()
    def tail_points(self,r,t):
        v=np.linspace(0,1,self.s.vertebrae[-1]+1)
        pts=np.stack([-.526-.174*v+.035*v**2,.071*v*np.sin(4*t+v*3),.838-.375*v],1)
        if self.s.name=='donkey':
            pts=np.stack([-.48-.136*v**.42+.074*v**4,.153*v*np.sin(3.142*t-4.22*v),.903-.627*v+.053*v*np.cos(3*t)],1)
            pts[:,2]+=.282*v*r['fold']
            pts[:,1]+=.19*v*r['fold']
        if self.s.name=='lion':
            v2=v*v
            pts=np.stack([-.608-.462*v+.092*np.sin(5*v)*v,
                          v*(.179*np.sin(t*3.36-v*4.2)+.201*r['fold']),
                          .865-.773*v+.283*v**6+.061*np.sin(t*3.514-v*4)*v2],1)
            pts[:,2]+=(.163+.544*max(0,-r['tilt'][0,2])/.383)*v*r['fold']
        return pts@r['tilt'].T+r['center']
    def tail(self,r,t):
        pts=self.tail_points(r,t)
        v=np.linspace(0,1,len(pts))
        g=Skin(self.seed,self.lod)
        if self.s.name=='lion':
            g.path(pts,.047-.031*v,tan*.836,17)
            end=frame(pts[-1]-pts[-3])
            g.oval(pts[-1],[.039,.039,.091],charcoal,end,k=24)
            for j in range(max(10,int(48*self.lod))):
                a=pts[-1]+end@[.032*cos(8*j),.032*sin(8*j),0]
                g.path([pts[-3],a,a+end[:,2]*g.r(.044,.102)],[.016,.009,.001],charcoal*g.r(.469,1.49),6)
            return g.finish()
        if self.s.name=='donkey':
            donkey_tail(g,pts)
            return g.finish()
        g.path(pts,(.066-.049*v)*(1-v**8)+.001,bone*.655,13)
        if self.s.name=='sheep':
            for j in (2,6,11,15):
                g.oval(pts[j],[.087-.003*j,.071-.0026*j,.139-.004*j],bone*.702,ry(.29),16)
        return g.finish()
    def skin(self,r,t):
        s=self.s
        out=[transform(self.pieces[0],r['center'],r['tilt'])]
        d=r['poll']-r['neck']
        axis=rz(r['yaw'])@ry(-np.arctan2(d[2],np.hypot(*d[:2])))
        out.append(transform(self.pieces[1],r['neck'],axis))
        head=r['head']
        out.append(transform(self.pieces[2],r['poll'],head))
        for side in [-1,1]:
            a=side*(.247+.144*sin(t*3.1+side*1.361)+.281*max(0,cos(6.2*t+side))**13)
            rot=head@rx(a)
            attach=[-.023,.047*side,.022]
            if self.s.name=='donkey':
                attach=[-.029,.035*side,.071]
                rot=rz(r['yaw'])@ry(-.217+.143*side+.109*sin(3.8*t+side)+r['graze']*.714)@rx(.77*a+.936*side)
            elif self.s.name=='lion':
                attach=[.062,.108*side,.109]
                rot=rz(r['yaw'])@rz(a*.647)@rx(-.44*a)
            out.append(transform(self.ears[side],r['poll']+head@attach,rot))
        out.append(self.tail(r,t))
        for key,leg in r['legs'].items():
            fo=key[1]=='F'
            side=1 if key[0]=='L' else -1
            out.append(limb(s,r,fo,side,leg,self.lod,self.color))
            out.append(transform(self.pieces[3],leg[0]))
        if self.s.name=='lion':
            pivot=V([.088,0,-.109])
            jaw=ry(.864*r['roar']-.146)
            out.append(transform(self.teeth,r['poll']+head@[0,0,.066*(1-r['roar'])],head))
            out.append(transform(self.jaw,r['poll']+head@(pivot-jaw@pivot),head@jaw))
        if self.load!='none':
            out.append(transform(self.tack,r['center'],r['tilt']))
            if self.load=='rider':
                g=Skin(self.seed,self.lod)
                reins(g,r)
                out.append(g.finish())
                p,f=person(t,self.lod,True)
                p[:,:3]/=s.height
                out.append(transform((p,f),r['center']+r['tilt']@SEAT,r['tilt']@ry(.037*sin(r['phase']*2))))
        v,f=join(out)
        # Compress soft tissue against the ground; rigid feet retain their flat soles.
        if r['fold']>0:
            for part in (0,1,5):
                start=sum(len(a[0]) for a in out[:part])
                z=v[start:start+len(out[part][0]),2]
                soft=z<.075
                z[soft]=.075*np.exp((z[soft]-.075)/.075)
        return v,f
    def evaluate(self,t,gait='walk',speed=1.1,seconds=4,offset=0):
        r=pose(self.s,t,gait,speed,seconds,offset)
        v,f=self.skin(r,t)
        v[:,:3]*=self.s.height
        return v,f,r
