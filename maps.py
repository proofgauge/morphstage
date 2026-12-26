"""Generate three ordinary PNG texture maps in neutral head UV space."""
import struct, zlib
from pathlib import Path
import numpy as np
from anatomy import ease
from pigment import paint, regions

def png(path,data):
    def chunk(k,b):
        return struct.pack('>I',len(b))+k+b+struct.pack('>I',zlib.crc32(k+b)&0xffffffff)
    n,m=data.shape[:2]
    mode=2 if data.ndim==3 else 0
    rows=np.clip(255*data+.5,0,255).astype('u1').reshape(n,-1)
    pixels=np.pad(rows,((0,0),(1,0))).tobytes()
    b=bytes.fromhex('89504e470d0a1a0a')+chunk(b'IHDR',struct.pack('>IIBBBBB',m,n,8,mode,0,0,0))
    path.write_bytes(b+chunk(b'IDAT',zlib.compress(pixels,4))+chunk(b'IEND',b''))

def chart(base):
    # The source OBJ-equivalent point UV folds across the inner lip and occipital seam.
    # Put straddling triangles into a private strip using loop UVs, keeping welds intact.
    uv=base.uv[base.f].copy()
    uv[:,:,0]*=.855
    du=uv[:,1]-uv[:,0];dv=uv[:,2]-uv[:,0]
    mask=(np.ptp(uv,axis=1)>.096).any(1)|(abs(du[:,0]*dv[:,1]-du[:,1]*dv[:,0])<1e-10)
    index=np.arange(mask.sum())
    cols=9
    step=min(.0148,.99/(1+np.ceil(len(index)/cols)))
    corner=np.stack([.858+step*(index%cols),.003+step*(index//cols)],1)
    uv[mask]=corner[:,None,:]+step*np.array([[.12,.12],[.88,.13],[.13,.88]])
    return uv

def atlas(base,res):
    tri=chart(base)*[res,-res]+[-.5,res-.5]
    lo=np.maximum(0,np.ceil(tri.min(1))).astype(int)
    hi=np.minimum(res-1,np.floor(tri.max(1))).astype(int)
    w,h=np.maximum(hi-lo+1,0).T
    sz=w*h
    ij=np.flatnonzero(sz)
    a=tri[:,0];b=tri[:,1]-a;c=tri[:,2]-a
    det=b[:,0]*c[:,1]-b[:,1]*c[:,0]
    pos=np.zeros((res,res,3),np.float32);ok=np.zeros((res,res),bool)
    for ix in np.array_split(ij,1+sz.sum()//260000):
        if not len(ix):continue
        q=sz[ix]
        idx=np.repeat(ix,q)
        loc=np.arange(q.sum())-np.repeat(np.cumsum(q)-q,q)
        x=lo[idx,0]+loc%w[idx];y=lo[idx,1]+loc//w[idx]
        du=x-a[idx,0];dv=y-a[idx,1]
        m=(du*c[idx,1]-dv*c[idx,0])/det[idx]
        n=(dv*b[idx,0]-du*b[idx,1])/det[idx]
        mask=(m>=-1e-6)&(n>=-1e-6)&(m+n<=1.000001)
        x=x[mask];y=y[mask];ix=idx[mask]
        m=m[mask,None];n=n[mask,None]
        p,r,s=base.canonical[base.f[ix]].transpose(1,0,2)
        pos[y,x]=p+m*(r-p)+n*(s-p)
        ok[y,x]=True
    for k in range(5):
        for off,axis in ((1,0),(-1,0),(1,1),(-1,1)):
            add=np.roll(ok,off,axis)&~ok
            y,x=np.where(add)
            pos[y,x]=pos[(y-off*(axis==0))%res,(x-off*(axis==1))%res]
            ok[y,x]=True
    return pos,ok

def noise(p,w,seed):
    # Continuous value noise, so folds and the back seam share the same freckles.
    a=p/w+[seed*.747,seed*.719,seed*.051]
    i=np.floor(a)
    t=a-i;t=t*t*(3-2*t)
    f=i[:,0]*173+i[:,1]*73+i[:,2]*367
    val=0.
    for u in range(8):
        x,y,z=u%2,u//2%2,u//4
        q=np.sin((f+173*x+73*y+367*z)*.1761+seed*3.1)*43758.5453
        s=q-np.floor(q)-.5
        val+=s*(t[:,0] if x else 1-t[:,0])*(t[:,1] if y else 1-t[:,1])*(t[:,2] if z else 1-t[:,2])
    return val*5.
def detail(p,d):
    x,y,z=p.T;a=abs(x-.2)
    skin,rough=paint(p,d)
    age=np.clip((d['age']-19)/50,0,1)
    seed=d['seed']
    grain,pores,med,big,wide=[noise(p,w,seed+i*3) for i,w in enumerate([.35,.88,2.2,5.7,14.])]
    front=ease(-22,10,z)
    def g(X,Y,W,H):return np.exp(-((a-X)/W)**2-((y-Y)/H)**2)*front
    def line(centre,width):return np.exp(-((y-centre+.105*pores+.155*med)/width)**2)
    soft=1.-.5*g(31,0,13,7)
    nose=g(5,-27,16,21)+g(25,-23,14,14)
    chin=regions(p,d)[1]
    # Two distinct scales of pigmentation independent of pore relief. Keep the
    # capillaries broad enough to survive a downsample of the colour texture.
    freckles=ease(1.18,2.3,med+.31*pores+.45*big)*front
    solar=ease(.86,1.94,big+.24*med+.22*wide)*ease(-16,13,z)
    flecks=ease(1.02,1.84,pores+.36*grain)*ease(-63,-8,z)
    pits=ease(.63,1.83,pores+.27*grain)*soft
    exposed=np.minimum(1.,g(44,-27,20,21)+g(20,31,38,24)+g(4,-29,16,15))
    melanin=(med*.008+big*.010+wide*.010)*(.95+.27*age)
    skin+=melanin[:,None]*[.77,1.,1.04]
    skin+=((big*.009+wide*.007+med*.005)*(.68+exposed*.32))[:,None]*[1.,-.37,-.28]
    stain=freckles*(.012+.029*age)+solar*(.006+.016*age)+flecks*(.018+.032*age)
    skin-=(stain*(.41+.82*exposed))[:,None]*[1.,.94,.84]
    skin+=(.012*pores+.015*grain-.047*pits)[:,None]
    # Sparse shaved follicles scatter above the denser cheek locks.
    edge=ease(.002,.19,chin)*ease(.75,.14,chin)
    skin-=(ease(.65,1.56,grain)*(chin*.115+edge*.16))[:,None]
    u=(a-31)/14.
    fold=line(7.4-4.88*u**2+.53*u,.61)*g(31,5,14,8)
    fold+=.48*line(-10.4+4.2*u**2-.49*u,.60)*g(31,-8,13,6)
    fold+=.37*line(-13.5+6.65*u**2,.56)*g(31,-11,14,7)
    # Fine breaks in the forehead, lateral canthus and nasolabial fold.
    def trough(s):
        return np.exp(-s*s)-.33*np.exp(-((abs(s)-1.58)/.91)**2)
    brow=0
    for j,(h,w) in enumerate([(24.,.72),(30.,.86),(37.5,.82),(45.,.67)]):
        track=y-h+.0018*(a-20)**2-1.05*np.cos(.124*x+.23*j)+.59*np.sin(x*.21+.83*j)
        interrupted=.71+.29*np.sin(.085*x+1.9*j+seed*.8)+.08*med
        brow+=trough((track+.115*pores+.13*med)/(w+.32*age))*interrupted*g(9,h,36,9)
    radial=0
    for j in range(3):
        t=y+1.8+j*2.8-(a-45)*(.25-j*.26)+.24*med
        radial+=trough(t/(.65+.19*age))*g(50,-4,10,10)*ease(41,47,a)
    nasal=trough((a-(16-.49*(y+40))+.27*med)/(1.28+.32*age))*g(24,-54,11,17)
    neck=0.
    for j,h in enumerate((-124.,-134.,-146.)):
        track=y-h-.0029*a*a+.82*np.sin(.163*x+seed+.84*j)+.125*med
        neck+=trough(track/1.22)*ease(-72,-25,z)*ease(52,29,a)*(.8+.19*np.cos(x*.13+j))
    lip=g(0,-69,20,8)
    mouth=line(-70.+1.42*np.sin(np.clip(a/23,0,1)*np.pi),.82)*g(0,-69,24,4)
    skin-=(.015*fold+.165*mouth)[:,None]*[1.,.85,.70]
    eye_rim=line(3.27-5.05*u*u+.57*u,1.09)*g(31,2.3,13,9)
    skin-=eye_rim[:,None]*[.06,.056,.047]
    skin+=lip[:,None]*np.sin(x*3.34+med*.65)[:,None]*.022
    rough+=.044*pores+.036*grain+.024*big+.027*med+.018*(fold+nasal)-.025*nose
    depth=.53+.031*med+.032*big+.029*pores+.042*grain-(.124+.026*age)*pits*(1.+nose*.28)
    relief=((.012+.038*age)*brow+(.014+.097*age)*radial+(.061+.196*age)*nasal+.093*fold+(.018+.067*age)*neck)*d.get('wrinkles',1.)
    depth-=relief+lip*.07*np.cos(x*3.34+.67*med)+.19*mouth
    return np.column_stack([skin,np.clip(rough,.2,.84),depth])
def bake(base,d,folder,res=1536,cache=None):
    folder=Path(folder);folder.mkdir(exist_ok=True,parents=True)
    pos,ok=atlas(base,res) if cache is None else cache
    maps=np.empty((res,res,5),np.float32)
    maps[:]=[*d['skin'],.51,.5]
    y,x=np.where(ok)
    for i in range(0,len(x),90000):
        u,v=y[i:i+90000],x[i:i+90000]
        maps[u,v]=detail(pos[u,v].astype(float),d)
    for channel,name in [(slice(3),'color'),(3,'roughness'),(4,'height')]:
        png(folder/('skin_'+name+'.png'),maps[:,:,channel])
