"""Author in metres, Z up."""
from form import *
from math import atan2
X,Y,Z=np.eye(3)
q=.50
CUT,OAK,TAR,FLAX,FLAT,LEAF,WICK,DARK,GOLD,WOOD,CLAY,BRONZE,SHADE,CLOTH,RED=range(15)
stone=V([.79,.72,.612])
marble=V([.982,.973,.94])
gold=V([.984,.625,.188])
cedar=V([.24,.102,.042])
roof=V([.44,.218,.117])
ochre=V([.712,.36,.101])
void=V([.041,.023,.016])
verd=V([.13,.178,.061])
dark=V([.142,.112,.087])
red=V([.349,.039,.018])
# Unit box with seam-split normals, ordered so its faces are front-facing outside.
D=np.array([[X,Y,Z],[X,-Y,-Z],[Y,Z,X],[-Y,Z,-X],[-X,Z,Y],[X,Z,-Y]])
cc=np.array([[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])
B=(cc@D).reshape(-1,3)*.5
N=np.repeat(D[:,2,:],4,axis=0)
F=(np.arange(6)[:,None,None]*4+np.array([[0,1,2],[0,2,3]])).reshape(-1,3)
class Model(Scene):
    def __init__(self,seed=31):
        super().__init__(seed)
        self.batch=defaultdict(list)
    def brick(self,label,o,dim,c=stone,k=FLAT,ang=0,axes=None):
        self.batch[label,k].append((o,dim,np.broadcast_to(c,(3,)),yaw(ang) if axes is None else axes))
    def flush(self):
        for (name,k),batch in self.batch.items():
            o,d,c,a=map(np.asarray,zip(*batch));assert d.min()>0
            local=B*d[:,None,:];p=local@a+o[:,None,:]
            n=N@a
            uv=np.sum(local[:,:,None,:]*np.repeat(D[:,:2,:],4,axis=0)[None,:,:,:],axis=3)/SPAN[k]
            uv+=self.r.uniform(0,3,(len(c),1,2))
            col=c[:,None,:]*np.ones((1,24,1))
            v=np.concatenate([p,n,uv,col],axis=2).reshape(-1,11)
            f=F+24*np.arange(len(c))[:,None,None]
            self.add(name,k,(v,f.reshape(-1,3)))
        self.batch.clear()
    def items(self):
        self.flush()
        yield from super().items()
    def ball(self,label,o,radii,c=stone,n=14,k=FLAT):super().ball(label,k,o,radii,c,n=n)
    def profile(self,name,o,rz,c,k=FLAT,n=16,flute=0,offset=0):
        r,z=V(rz).T
        a,h=np.meshgrid(lin(0,2*pi,n)+offset,z)
        radius=r[:,None]*(1+flute*cos(16*a))
        self.grid(name,k,xyz(radius*cos(a),radius*sin(a),h)+o,a*r.max(),np.broadcast_to(np.arange(len(z))[:,None],a.shape)*.082,c)
    def bar(self,name,start,end,r,c,k=FLAT,n=8,r2=None):
        e=unit(V(end)-start)
        u=unit(np.cross(e,Y if abs(e[2])>.7 else Z))
        a,z=np.meshgrid(lin(0,2*pi,n),[0.,1.])
        p=V(start)+z[...,None]*(V(end)-start)
        radius=r if r2 is None else (r+(r2-r)*z)[...,None]
        p=p+(cos(a)[...,None]*u+sin(a)[...,None]*np.cross(e,u))*radius
        self.grid(name,k,p,a*r,z*np.linalg.norm(V(end)-start),c)
    def beam(self,name,a,b,w,h,c=cedar,k=OAK):
        a=V(a);b=V(b);u=unit(b-a)
        v=unit(np.cross(Z if abs(u[2])<.96 else Y,u))
        self.brick(name,(a+b)/2,[np.linalg.norm(b-a),w,h],c,k,axes=V([u,v,np.cross(u,v)]))
    def loop(self,name,o,a,b,r,c,k=FLAT,n=36,t=7):
        u,v=np.meshgrid(lin(0,2*pi,n),lin(0,2*pi,t))
        rad=cos(u)[...,None]*a+sin(u)[...,None]*b
        z=unit(np.cross(a,b))
        p=o+rad+r*(cos(v)[...,None]*unit(rad)+sin(v)[...,None]*z)
        self.grid(name,k,p,u*r*7,v*r,c)
oak=V([.52,.229,.072])
pine=V([.708,.442,.209])
walnut=V([.211,.079,.025])
black=V([.046,.034,.026])
iron=V([.174,.163,.146])
lead=V([.267,.279,.29])
vellum=V([.875,.734,.495])
burg=V([.288,.034,.029])
moss=V([.088,.168,.129])
