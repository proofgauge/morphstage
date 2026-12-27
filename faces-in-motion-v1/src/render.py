import ctypes as ct
from functools import lru_cache
from PIL import Image
from perform import *

lib=ct.CDLL(str(ROOT/'src/stage.so'))
I,F,P=ct.c_int,ct.c_float,ct.c_void_p
lib.paint.argtypes=[I,I,I,I,P,P,P,P,P,P,F,P,F,P]
lib.check.argtypes=[I,I,P,P,P,P,I,I,P,P]
lib.paint.restype=lib.check.restype=None
def arr(x):return np.ascontiguousarray(x,dtype='f')
def ptr(v):return v.ctypes.data
def lidtest(actor,r):
    v=arr(r['skin']);f=actor.b.f;u=arr(r['eye']);e=actor.arch['eye'];c=arr(r['centres'])
    metrics=np.empty((2,4),'f')
    lib.check(len(v),len(f),ptr(v),ptr(f),ptr(u),ptr(e),len(u),len(e),ptr(c),ptr(metrics))
    return metrics

@lru_cache(maxsize=8)
def backdrop(w,h):
    x=np.linspace(-1,1,w,dtype='f')[None,:];y=np.linspace(-1,1,h,dtype='f')[:,None]
    light=np.exp(-1.5*(x+.46)**2-.95*(y+.6)**2)
    hue=light[...,None]*np.array([56,48,23],dtype='f')+[30,39,42]
    # A quiet plaster wall with shallow vertical reveals to one side.
    hue+=((x<-.76)*-11+(x<-.82)*6)[...,None]
    return hue.astype('uint8')

class Stage:
    def __init__(self,a,pose):
        self.a=a
        b=a.b;x,y,z=b.p.T
        # A woven, high-neck tunic over the body frame. Keep the GNM frame intact.
        self.tunic=smooth(-107,-153,y)*smooth(-853,-668,y)
        self.hem=smooth(-807,-874,y)
        self.cuff=smooth(83,141,abs(x))*smooth(-190,-516,y)
        self.coat=(y<-138)&(y>-832)
        self.normal=b.read('normals')
        rgb=np.tile(anatomy.linear(a.d['skin'])*.94,(len(x),1))
        rgb[b.ix]=a.base_rgb
        dye={'B':[.055,.112,.125],'G':[.31,.085,.043],'K':[.073,.126,.133]}.get(a.key,[.15,.089,.055])
        pattern=np.cos(.144*x+.006*y+np.sin(y*.023))*np.cos(.037*y+.021*x)
        self.loft=(self.tunic*(1+.39*pattern+.52*np.sin(.068*x+.31*np.sin(y*.09))))[:,None]
        cloth=np.tile(dye,(len(x),1))*(1.+.14*pattern[:,None])
        self.chart=arr(y+.0033*np.minimum(75,abs(x))**2*smooth(-96,-21,z))
        rgb*=1.06
        self.coat=(y<-96)&(y>-832)
        rgb[self.coat]=cloth[self.coat]
        rgb[(y<-79)&(y>-100)]=anatomy.linear(a.d['skin'])*.96
        self.neck=arr(anatomy.linear(a.d['skin'])*.96)
        rgb[(y<=-806)&(abs(x)<203)]=[.064,.047,.046]
        self.rgb=rgb
        R,scale,o=b.body_pose(pose)
        self.height=scale*a.H*.001
        self.centre=o+np.array([0.,.0,-.067])@R
        self.faces=None
    def arrays(self,p):
        a=self.a
        cloth=p['body']+.007*self.loft*self.normal
        blocks=[(cloth,a.b.skin,self.rgb,0)]
        for k,i in [('eye',1),('teeth',2),('tongue',2),('water',4)]:
            blocks.append((p[k],a.arch[k],p.get(k+'_rgb',a.tone[k]),i))
        blocks.append((a.groom(p),a.htri,a.hue,3))
        if self.faces is None:
            fs=[];offset=0;labels=[]
            for v,f,c,i in blocks:
                assert len(v)==len(c) and f.max()<len(v) and f.min()>=0
                fs.append(f+offset);offset+=len(v)
                ids=np.full(len(v),i,'i')
                if i==0:ids[self.coat]=5
                labels.append(ids)
            self.faces=np.ascontiguousarray(np.vstack(fs),'i')
            self.ids=np.concatenate(labels)
        return arr(np.concatenate([b[0] for b in blocks])),arr(np.concatenate([b[2] for b in blocks]))
    def draw(self,arrays,size=.35,yaw=0,w=400,h=560,ss=2):
        w*=ss;h*=ss
        v,c=arrays
        buf=backdrop(w,h).copy()
        px=h*size/self.height
        centre=arr(self.centre+[0,-h*(.5-min(.38,.155+size*.61))/px,0])
        f=self.faces
        lib.paint(w,h,len(v),len(f),ptr(v),ptr(f),ptr(c),ptr(self.ids),ptr(self.chart),ptr(self.neck),px,ptr(centre),np.deg2rad(yaw),ptr(buf))
        return Image.fromarray(buf).resize((w//ss,h//ss),Image.Resampling.BOX)
