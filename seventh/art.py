"""Linear colours, abrasion masks and material-space UV for the studio."""
from functools import lru_cache
from pathlib import Path
import ctypes as ct
import numpy as np
from PIL import Image
from actors import rx,ry,soft
from .cut import N,BAND,SKIRT,SLEEVE,CIRC,pattern
from .check import triangles

lib = ct.CDLL(str(Path(__file__).with_name('light.so')))
ptr = ct.c_void_p
lib.render.argtypes = [ct.c_int]*2+[ct.c_float]*3+[ct.c_int]*2+[ptr]*2+[ct.c_int]+[ptr]*4
lib.render.restype = None

SWATCHES = {
    'monk':('594638','41352c','493b31','ead7af'),
    'bishop':('f6ead4','a17a45','f5eed9','ddd1af'),
    'emperor':('e3d3ac','661e40','a87536','bc9156'),
    'official':('ab7560','e3dbc6','663445','a47443'),
    'soldier':('a64e32','335657','d9ad6d','d2a86b')
}
GOLD='bb904a'


def rgb(s):
    return (np.frombuffer(bytes.fromhex(s),np.uint8)/255.)**2.2


def swatch(role,key):
    a,b,c,d=SWATCHES[role]
    return dict(robe=a,mantle=b,hood=c,stole=c,belt='472c1f',tail='573222',
                shoes='221e1f' if role=='soldier' else '49342c',pin=GOLD,beard='b7b0a8')[key]


def attributes(role,key,part):
    v,q,t = part
    dye = np.tile(rgb(swatch(role,key)),(len(v),1))
    attr = np.zeros((*t.shape[:2],3),np.float32)
    wear = np.zeros(len(v))
    a,b,c,d = SWATCHES[role]
    attr[:,:,:2] = t*[1.47,1.43]
    material = 1 if role=='monk' else 2
    if key=='robe' and len(v)==len(pattern()[1]):
        keep=pattern()[1]
        offset=keep-(BAND+SKIRT+1)*N
        i=keep//N
        col=keep%N
        ar=offset%(SLEEVE*CIRC)//CIRC
        ac=offset%CIRC
        arms=offset>=0
        trim=arms & ((ar>=SLEEVE-3)|(ar==SLEEVE-5))
        dye[trim] = rgb(d)
        edge=~arms&((i<2)|(i==SKIRT+BAND-1))
        dye[edge] *= .66
        dye[~arms&(i==SKIRT+BAND)] *= .79
        if role=='soldier':
            dye[~arms & ((i==SKIRT+BAND-3)|(i==SKIRT+BAND-4))] = rgb(c)
        if role=='monk':
            knees = np.exp(-((np.abs((col+N/2)%N-N/2)-8)/4.2)**2-((i-BAND-30)/4.2)**2)
            elbow = np.exp(-((ar-19)/5.8)**2-((ac-.81*CIRC)/13.)**2)
            wear = np.where(arms,.60*elbow,.67*knees)
            wear[trim] += .26
        attr[-SLEEVE*CIRC*2:,:,:2] *= [.31,.447]
    if key=='mantle' and role in ('soldier','official','emperor'):
        u,vv=coords(q,t,len(v)).T
        dye[(u<.009)|(u>.991)|(vv<.015)] *= .63
        if role!='soldier':
            patch=(u<.174)&(vv>.504)&(vv<.738)
            dye[patch] = rgb(c)
            border=(u<.016)|(u>.156)|(vv<.522)|(vv>.721)
            dye[patch&border]=rgb(d)
            dye[patch&((abs(u-.024)<.005)|(abs(u-.146)<.005))]*=.64
    if key=='shoes':
        u,vv=coords(q,t,len(v)).T
        dye[vv<.22]*=.46
        dye[vv>.95]*=1.38
    if key in ('belt','tail','shoes'):
        material=3
        attr[:,:,:2] *= [.66,.17]
    if key=='pin':
        material=4
    if key=='beard':
        u,vv=coords(q,t,len(v)).T
        dye*=((.55+.31*vv)+.074*np.sin(198*u+vv)+.091*np.sin(55*u-2*vv)+.055*np.cos(124*u+3*vv))[:,None]
        attr[:,:,:2]*=.087
        material=1
    if key=='stole':
        u,vv=coords(q,t,len(v)).T
        dye[(u<.1)|(u>.9)] = rgb('b99554')
        dye[(vv<.028)|(vv>.972)] = rgb('84432e')
        attr[:,:,0]*=.07
    if key=='mantle':
        u,vv=coords(q,t,len(v)).T
        dye[vv<.015]*=.68
        dye[(vv>.023)&(vv<.032)]*=.80
    if key=='hood':
        u,vv=coords(q,t,len(v)).T
        dye[(u<.007)|(u>.993)] = rgb('77614c')
        attr[:,:,:2]*=.46
    attr[:,:,2]=wear[q]
    return dye.astype(np.float32),attr,material


def coords(q,t,n):
    out=np.empty((n,2))
    out[q]=t
    return out


@lru_cache(None)
def skin(w):
    # Preserve GNM geometry, using the local rest frame for hair and eyebrows.
    v=w.rest
    col=np.tile(rgb('b5876a'),(len(v),1))
    x,y,z=(v-w.b[5]).T
    x=abs(x)
    head=w.labels==5
    old=w.role in ('monk','bishop')
    hair=rgb('b4aaa0' if old else '493328')
    brow=soft(.009,.004,abs(y-.098+2*(x-.03)**2))*soft(.061,.041,x)*soft(.006,.022,x)
    beard=soft(.016,-.006,y+.006-1.1*x)*soft(.068,.045,x)*soft(.032,.068,z)
    lips=soft(.010,.004,abs(y+.012))*soft(.032,.020,x)
    crown=soft(.04,.02,z-.95*(y-.13))*soft(.01,.08,y)
    if old:
        crown*=soft(.154,.115,y)*soft(.05,.015,z)
    amount=head*np.maximum.reduce([crown,brow*(z>.062),beard*(1-lips) if old else 0*beard])
    var=np.random.default_rng(933).uniform(.77,1.15,(len(v),1))
    col+=amount[:,None]*(var*hair-col)
    col[w.a['masks']['eye']]=rgb('b6a89a')
    col[w.a['masks']['iris']]=rgb('39281f')
    return col.astype('f')


class Studio:
    def __init__(self,w):
        self.w=w
        self.cache={}

    def scene(self,m,parts,extras):
        items=[(m.body,self.w.faces,skin(self.w),None,0)]
        for name,part in parts.items():
            v,q,t=part
            key=name,len(v),len(q)
            if key not in self.cache:
                self.cache[key]=attributes(m.role,name,part)
            items.append((v,q,*self.cache[key]))
        for v,q,dye in extras:
            items.append((v,q,np.tile(rgb(dye),(len(v),1)),None,0))
        offset=0
        pts,colors,faces,tex,ids=[],[],[],[],[]
        for v,q,dye,t,mat in items:
            f=triangles(q)
            pts.append(v)
            colors.append(dye)
            if f.max()>=len(v) or v.shape!=(len(dye),3) or v.shape!=dye.shape:
                raise ValueError('invalid scene mesh or colours')
            faces.append(f+offset)
            offset+=len(v)
            ids.append(np.full(len(f),mat,np.int32))
            tex.append(np.zeros((len(f),3,3),np.float32) if t is None else
                       t[:,[0,1,2,0,2,3]].reshape(-1,3,3))
        return tuple(np.concatenate(x) for x in (pts,colors,faces,tex,ids))


def draw(scene,angle,center=(0,.86,0),span=2.,width=600,height=960,tilt=.105,quality=1):
    points,col,faces,uv,mats=scene
    rotation=rx(tilt)@ry(np.deg2rad(-angle))
    v=np.ascontiguousarray((points-center)@rotation.T,dtype=np.float32)
    c,f,t,d=[np.ascontiguousarray(a,k) for a,k in zip((col,faces,uv,mats),('f','i','f','i'))]
    out=np.empty((height,width,3),np.uint8)
    lib.render(width,height,span,center[1],tilt,quality,len(v),v.ctypes.data,c.ctypes.data,
               len(f),f.ctypes.data,t.ctypes.data,d.ctypes.data,out.ctypes.data)
    return Image.fromarray(out)
