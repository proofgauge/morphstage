"""Head v8 live adapter. Keep GNM topology and actor dimensions."""
import os,sys,types
from targets import *
sys.path[:0]=[str(ROOT/'work'/d) for d in ('head','body')]
import head,anatomy,acting,optics,rig,score
from anatomy import ease as smooth

# Pass through the cast's own hex colours without consulting measured swatches.
def casting(key,table=None):
    raw=types.ModuleType('swatches')
    raw.measured=lambda h:h
    prior=sys.modules.get('swatches')
    try:
        sys.modules['swatches']=raw
        return head.actor(key,**({'table':table} if table else {}))
    finally:
        if prior is None:sys.modules.pop('swatches')
        else:sys.modules['swatches']=prior

def triangles(q):
    if q.shape[1]==4:q=np.vstack((q[:,[0,1,2]],q[:,[0,2,3]]))
    return np.ascontiguousarray(q,dtype='i')

def fixtures(actor,seconds=8):
    w=rig.Body(height=1.708,age=actor.d['age'],weight=65,seed=actor.d['seed'],gnm=actor.path)
    return [frame.body for frame in score.Score(w,[('wait',seconds)])]

class Actor:
    def __init__(self,key,table=None,gnm=None):
        self.path=Path(gnm or os.environ.get('GNM_DIR',ROOT/'assets/gnm'))
        b=self.b=head.Base(self.path)
        d=casting(key,table)
        self.key=key
        # The original neutral and topology are retained as the reference.
        raw=head.make(b,d)
        rest,c=head.shape(b,d,head.pose_values('quiet'))
        self.d=dict(d,_sockets=c,_repose=optics.repose(b,d,rest,c),_soft=1.)
        self.c=c
        level=c.mean(0)+np.array([0.,0.,Controls.focus_m*1000])
        angles=np.rad2deg(np.arcsin(anatomy.unit(level-c)[:,1]))
        self.neutral=head.shape(b,self.d,head.pose_values('quiet'),angles)[0][b.ix]
        self.H=float(rest[b.ix,1].max()-rest[23226,1])
        self.neck=smooth(*((-163,-116) if d['sex']=='F' else (-150,-106)),b.canonical[:,1])[:,None]
        self.neck[raw['neck_index']]=0
        self.base_rgb=raw['skin_rgb']
        self.strand_faces=b.f[raw['root_faces']]
        self.weights=raw['root_bary']
        # Reduced groom for preview only. Keep all eyebrows and lashes.
        sel=self.sel=(raw['kind']>=3)|(np.arange(len(raw['kind']))%5==0)
        self.hue=raw['hair_rgb'].reshape(len(sel),-1,3)[sel].reshape(-1,3)
        h=raw['hair'].reshape(len(sel),-1,2,3)[sel]
        f=(h[:,:,1]-h[:,:,0])*.5
        g=1.+.67*(raw['kind'][sel]<3)[:,None,None]
        h=np.stack((h.mean(2)-g*f,h.mean(2)+g*f),2).reshape(len(h),-1,3)
        self.offset=(h-raw['strands'][sel,:1])*1000
        inds=np.arange(self.offset.size//3,dtype='i').reshape(len(h),-1,2)
        q=np.stack([inds[:,:-1,0],inds[:,1:,0],inds[:,1:,1],inds[:,:-1,1]],-1)
        self.htri=triangles(q.reshape(-1,4))
        self.arch={}
        self.tone={}
        for what in ['teeth','tongue','water','eye']:
            self.arch[what]=triangles(raw[what+'_faces'])
            self.tone[what]=raw[what+'_rgb']
        self.teeth=(raw['teeth'].astype(float)-raw['origin'])*1000
        self.throat=(raw['tongue'].astype(float)-raw['origin'])*1000
        self.tongue_ids=np.unique(b.mouth)
        self.n=len(self.tongue_ids)
        self.fibres=raw['kind'][sel]
        self.face_top=np.argmax(self.neutral[:,1])
        self.chin=np.searchsorted(b.ix,23226)
        self.prepare()
    def prepare(self):
        # Extra expressions and breath use the undeformed material chart.
        x,y,z=self.b.canonical.T
        a=abs(x);side=np.sign(x)
        def g(u,v,rx,ry):return np.exp(-((a-u)/rx)**2-((y-v)/ry)**2)*smooth(-10,12,z)
        # Lifting the brow stretches the upper lid. Release its attachment
        # locally on closure while retaining the higher brow and fixed globe.
        self.lid_zone=(smooth(20.,13.,abs(a-31.))*smooth(14.,7.,abs(y))*smooth(0.,8.,z))[:,None]
        self.pinch=np.stack([-side*.012*g(19,19,18,10),
                        -.017*g(18,19,20,9)+.006*g(47,19,14,9),
                        .004*g(15,23,18,8)],1)
        self.press=np.stack([-side*.006*g(24,-70,14,9),
               -.012*np.tanh((y+70)*.4)*g(9,-70,20,10)+.006*g(8,-86,19,11),
               -.011*g(9,-68,21,8)+.008*g(11,-83,19,10)],1)
        self.nose=g(14,-42,6,7)[:,None]*np.stack([side,.54*np.ones_like(x),.32*np.ones_like(x)],1)
        self.chest=smooth(-545,-324,self.b.p[:,1])*smooth(-104,-219,self.b.p[:,1])*smooth(-40,24,self.b.p[:,2])*smooth(206,111,abs(self.b.p[:,0]))
        self.shoulder=smooth(-711,-267,self.b.p[:,1])*smooth(-79,-159,self.b.p[:,1])*smooth(32,126,abs(self.b.p[:,0]))
    def local(self,s):
        # No change to the neutral head. Rotate the two eyes about fixed sockets.
        x,y=np.deg2rad([s.eye_x,s.eye_y])
        target=self.c.mean(0)+np.array([sin(x)*cos(y),sin(y),cos(x)*cos(y)])*s.focus_m*1000
        look=np.rad2deg(np.arcsin(anatomy.unit(target-self.c)[:,1]))
        d=self.d
        mouth=np.array([s.mouth[list(VOWELS).index(v)] for v in acting.VISEMES])
        # Respect seals at bilabial consonants. The combined shape can also be
        # used during an expression instead of snapping between labelled poses.
        params=(mouth@acting.SHAPES)*.90
        values=np.array([s.sad,s.surprise,0.,s.smile,s.prayer,1.-s.mouth[0],s.blink,s.squint,1.])
        strength=values[5]
        cfg=dict(d,_mouth=params/max(1.e-10,strength))
        v,c=head.shape(self.b,cfg,values,look)
        if s.surprise and s.blink>.62:
            release=values.copy()
            release[1]=0.
            free,_=head.shape(self.b,cfg,release,look)
            weight=self.lid_zone*smooth(.62,.99,s.blink)
            v[self.b.ix]+=(free[self.b.ix]-v[self.b.ix])*weight
        aperture=v[self.b.ix]
        skin=aperture+self.H*(s.pinch*self.pinch+s.press*self.press+s.nose*self.nose)
        eyes=optics.eyes(c,d,target)
        water=head.waterline(self.b,v,c,d,s.blink)
        part=5.28*s.surprise+params[0]
        teeth=self.teeth.copy();teeth[len(teeth)//2:]-=[0,.95*part,.28*part]
        tongue=self.throat.copy();tongue[:self.n]=v[self.tongue_ids]
        for j,w in enumerate([.7,.6,.25,.23,.18]):
            tongue[self.n+37*j:self.n+37*(j+1)]-=[0,part*w,0]
        return dict(skin=skin,eye=eyes['eye'],eye_rgb=eyes['eye_rgb'],teeth=teeth,tongue=tongue,
                    water=water['water'],centres=c,axes=anatomy.unit(target-c),target=target)
    def bind(self,s,pose,p):
        b=self.b
        world=pose.copy()
        R,scale,o=b.body_pose(world)
        world+=.001*scale*self.H*(s.chest*self.chest[:,None]*R[2]+s.shoulder*self.shoulder[:,None]*R[1])
        M=head.rot(s.yaw,-s.pitch,s.roll)
        pivot=np.array([0.,-134.,-65.])
        o=o+(pivot-pivot@M)@R*(.001*scale)
        R=M@R
        if self.d['sex']=='F' and self.d['hair']!='under':
            o+=np.array([0.,.0135-.005*smooth(33.,78.,self.d['age']),0.])@R*scale
        def transform(v):return v@R*(.001*scale)+o
        skin=self.neck*transform(p['skin'])+(1.-self.neck)*world[b.ix]
        world[b.ix]=skin
        for k in ['eye','water','teeth','tongue','centres','target']:p[k]=transform(p[k])
        p.update(skin=skin,body=world,rotation=R,axes=p['axes']@R,scale=scale)
        return p
    def groom(self,p):
        root=np.einsum('nij,ni->nj',p['skin'][self.strand_faces[self.sel]],self.weights[self.sel])
        return (root[:,None]+(self.offset.reshape(-1,3)@p['rotation']).reshape(self.offset.shape)*(.001*p['scale'])).reshape(-1,3)
