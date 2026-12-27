from move import *
from collections import defaultdict

def color(c):
    return (np.frombuffer(bytes.fromhex(c),np.uint8)/255.)**2.2 if isinstance(c,str) else V(c)
dark='372923';skin='c88559';hair='362721';wood='a05d32';edge='65361f';ivory='ebd69f'
blue='2d6d84';green='5f754b';red='a44325';brass='dfae44';clay='c06537';stone='9f9586';grey='717073'
@lru_cache(None)
def facets(m,n):
    j=np.arange(m*n).reshape(m,n)[:-1,:-1].reshape(-1,1)
    return np.vstack((j+[0,1,n+1],j+[0,n+1,n])).astype('i')
def lin(a,b,n):return np.linspace(a,b,n+1)

class Shapes:
    def __init__(self,motion):
        self.g=defaultdict(list)
        self.a=motion
        self.m=m=motion.m
        self.transform={}
        self.stretch={}
        for n,(p,r) in m.objects.items():self.node(n,p,r)
        self.node('stage',[0,0,0])
        self.rng=np.random.default_rng(40)
        self.body(motion)
        if motion.partner:self.body(motion.partner,64)
    def node(self,key,p,r=I,d=None):
        self.transform[key]=self.m.vec(p),self.m.mat(r)
        if d is not None:self.stretch[key]=self.m.vec(d)
        return key
    def add(self,key,p,f,c,k=0):
        v=V(p).reshape(-1,3);color0=np.broadcast_to(color(c),p.shape).reshape(-1,3)
        self.g[key].append((v,f,color0,k))
    def grid(self,key,p,c,k=0):
        self.add(key,p,facets(*p.shape[:2]),c,k)
    def box(self,key,o,d,c=wood,k=0,M=I):
        u=np.roll(np.eye(3),1,axis=0)
        v=[]
        for j in range(3):
            for s in [-1,1]:
                y=u[(j+1)%3];z=u[(j+2)%3]*s
                a=u[j]*s
                v.extend([a-y-z,a+y-z,a-y+z,a+y+z])
        f=(np.arange(6)[:,None,None]*4+facets(2,2)).reshape(-1,3)
        self.add(key,(V(v)*d*.5)@M.T+o,f,c,k)
    def ball(self,key,o,r,c,k=0,n=12,M=I):
        u,v=np.meshgrid(lin(0,2*pi,n),lin(-1.5707,1.5707,max(5,n//2)))
        p=xyz(np.cos(u)*np.cos(v),np.sin(v),np.sin(u)*np.cos(v))
        self.grid(key,(p*r)@M.T+o,c,k)
    def trunk(self,key,o,axis,profiles,c,k=0,n=14,fold=0):
        u,v=np.meshgrid(lin(0,2*pi,n),V(profiles)[:,0])
        w=profiles[0]
        a=V(profiles)[:,1,None];b=V(profiles)[:,2,None] if len(w)>2 else a
        d=1+fold*np.sin(13*u+1.7*np.sin(v*8+u))
        p=xyz(np.cos(u)*a*d,v,np.sin(u)*b*d)
        self.grid(key,p@align(Y,axis).T+o,c,k)
    def stick(self,key,a,b,r,c,k=0,n=10,r2=None,cap=True):
        d=V(b)-a;h=np.linalg.norm(d)
        r2=r if r2 is None else r2
        pr=[(0,.00001),(0,r),(h,r2),(h,.00001)] if cap else [(h*v,(1-v)*r+v*r2) for v in lin(0,1,6)]
        self.trunk(key,a,d,pr,c,k,n)
    def link(self,key,p,q,r,c,k=0,n=9):
        p=self.m.vec(p);q=self.m.vec(q)
        d=q-p
        self.node(key,p,alignv(Y,d),xyz(1,np.linalg.norm(d,axis=1),1))
        self.stick(key,[0,0,0],Y,r,c,k,n)
    def body(self,b,offset=0):
        for j in range(64):self.node(j+offset,b.p[:,j],b.r[:,j])
        tint='3c5278' if offset else b.m.actor.coat
        low='403c40' if b.m.key in ('phone','car','point') else ('70443c' if not offset else '443b49')
        self.ball(offset,[0,-.01,0],[.185,.131,.139],low,1,22)
        self.trunk(offset+1,[0,0,0],Y,[(-.127,.169,.128),(-.023,.158,.123),(.082,.156,.12),(.153,.165,.126)],tint,2,32,.022)
        self.trunk(offset+1,[0,0,0],Y,[(-.055,.164,.13),(-.011,.163,.133)],edge,1,28)
        self.box(offset+1,[0,-.035,.134],[.059,.033,.009],brass,4)
        self.ball(offset+2,[0,.039,.005],[.171,.139,.132],tint,2,24)
        self.trunk(offset+3,[0,0,0],Y,[(-.081,.17,.126),(.066,.196,.143),(.114,.204,.132),
                  (.167,.197,.102),(.205,.093,.082),(.208,.032,.053)],tint,2,36,.018)
        self.trunk(offset+3,[0,0,0],Y,[(.176,.127,.094),(.21,.093,.085),(.223,.071,.067)],ivory,2,26)
        for s in [-1,1]:self.stick(offset+3,[s*.084,.189,.073],[0,.109,.136],.008,ivory,1)
        self.ball(offset+4,[0,.038,.015],[.062,.127,.063],skin)
        j=offset+5
        self.ball(j,[0,.047,-.021],[.091,.126,.112],skin,0,28)
        self.ball(j,[0,-.006,.038],[.069,.071,.061],skin,0,22)
        self.ball(j,[0,.097,.073],[.055,.031,.031],skin,0,24)
        self.ball(j,[0,.032,.101],[.018,.028,.023],skin,0,14)
        self.ball(j,[0,.109,-.032],[.099,.086,.114],hair,0,24)
        self.ball(j,[0,.044,-.074],[.091,.106,.083],hair,0,18)
        self.stick(j,[-.021,-.023,.096],[.021,-.023,.096],.0024,'753e31')
        for i in [-1,1]:
            self.ball(j,[i*.088,.035,-.012],[.016,.027,.019],skin)
            self.ball(j,[i*.039,.062,.081],[.012,.006,.008],dark)
            self.stick(j,[i*.023,.077,.082],[i*.054,.08,.071],.004,hair)
            self.ball(j,[i*.079,.076,-.028],[.017,.048,.043],hair)
        for s,k,j in SIDES:
            for l,prof in [(k,[(-.013,.083),(.16,.094),(.361,.071),(.414,.063)]),
                         (k+1,[(-.046,.063),(.148,.073),(.321,.053),(.389,.047)])]:
                self.trunk(offset+l,[0,0,0],B[l+1]-B[l],prof,low,1,19)
            self.ball(offset+k+1,[0,0,0],[.069,.072,.069],low,1,16)
            foot=offset+k+2
            self.ball(foot,[0,-.022,.031],[.061,.056,.107],edge,0,18)
            self.ball(foot,[0,-.041,.104],[.064,.036,.082],edge,0,18)
            self.box(foot,[0,-.0695,.05],[.112,.017,.217],dark)
            a=offset+j
            self.ball(a+1,[0,0,0],[.085,.083,.086],tint,2,16)
            self.trunk(a+1,[0,0,0],B[j+2]-B[j+1],[(-.017,.076),(.084,.081),(.182,.067),(.276,.058)],tint,2,23,.043)
            self.ball(a+2,[0,0,0],[.061,.062,.061],tint,2,14)
            self.trunk(a+2,[0,0,0],B[j+3]-B[j+2],[(-.019,.057),(.06,.059),(.115,.048),(.239,.032),(.266,.026)],skin,0,17)
            self.trunk(a+2,[0,0,0],B[j+3]-B[j+2],[(-.016,.061),(.066,.068),(.081,.065)],tint,2,19,.04)
            self.trunk(a+2,[0,0,0],B[j+3]-B[j+2],[(.063,.069),(.098,.064)],ivory,1,18)
            h,frame,q=palm(s)
            self.ball(h+offset,frame@V([.0,-.007,.046]),[.018,.042,.059],skin,0,22,frame)
            self.ball(h+offset,[0,0,0],[.024,.026,.028],skin,0,14)
            for i in range(5):
                a=h+1+i*4;rad=RADIUS[i]
                for f in range(a,a+4):
                    self.ball(offset+f,[0.,0.,0.],rad,skin,0,10)
                    if f<a+3:self.stick(offset+f,[0,0,0],B[f+1]-B[f],rad,skin,0,12,cap=False)
                if i!=0:self.stick(offset+h,frame@V([0.,q[i*4,1]*.881,.048]),B[a]-B[h],rad*1.17,skin,0,10,cap=False)
    def merged(self,key):
        v=[];f=[];rgb=[];k=[];off=0
        for p,t,c,m in self.g[key]:
            v.append(p);f.append(t+off);rgb.append(c);k.extend([m]*len(t));off+=len(p)
        return np.vstack(v).astype('f'),np.vstack(f).astype('i'),np.vstack(rgb).astype('f'),np.array(k,'i')
