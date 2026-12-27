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
    'worker':('b98150','63584d','77382b','d3ac73'),
    'elder':('887c6f','a78762','ab9479','5a4b40'),
    'noble':('d7be99','894431','844636','a66b40'),
    'woman':('425c70','763b31','d7be96','a87a4c'),
    'child':('bf823d','764631','594235','73432c')
}

def rgb(s):
    return (np.frombuffer(bytes.fromhex(s),np.uint8)/255.)**2.2


def swatch(role,key):
    a,b,c,d=SWATCHES[role]
    return dict(robe=a,mantle=b,hood=c,veil=c,belt='5e3824',tail='754225')[key]


def attributes(role,key,part):
    v,q,t = part
    dye = np.tile(rgb(swatch(role,key)),(len(v),1))
    attr = np.zeros((*t.shape[:2],3),np.float32)
    wear = np.zeros(len(v))
    a,b,c,d = SWATCHES[role]
    attr[:,:,:2] = t*[1.47,1.43]
    material = 1 if role=='elder' else 2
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
        if role=='worker':
            dye[~arms & ((i==SKIRT+BAND-3)|(i==SKIRT+BAND-4))] = rgb(c)
        if role=='elder':
            knees = np.exp(-((np.abs((col+N/2)%N-N/2)-8)/4.2)**2-((i-BAND-30)/4.2)**2)
            elbow = np.exp(-((ar-19)/5.8)**2-((ac-.81*CIRC)/13.)**2)
            wear = np.where(arms,.60*elbow,.67*knees)
            wear[trim] += .26
        attr[-SLEEVE*CIRC*2:,:,:2] *= [.31,.447]
    if key in ('belt','tail'):
        material=3
        attr[:,:,:2] *= [.66,.17]
    if key=='mantle':
        u,vv=coords(q,t,len(v)).T
        dye[(vv<.015)|(vv>.98)|(u<.01)|(u>.991)]*=.63
        dye[(vv>.021)&(vv<.034)|(vv>.958)&(vv<.969)]*=.69
        attr[:,:,:2]*=[1.71,.93]
    if key in ('hood','veil'):
        u,vv=coords(q,t,len(v)).T
        dye[(u<.018)|(u>.982)] = rgb(d)
        attr[:,:,:2]*=.57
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
    old=w.role in ('elder',)
    hair=rgb('b4aaa0' if old else '493328')
    brow=soft(.009,.004,abs(y-.098+2*(x-.03)**2))*soft(.061,.041,x)*soft(.006,.022,x)
    beard=soft(.016,-.006,y+.006-1.1*x)*soft(.068,.045,x)*soft(.032,.068,z)
    lips=soft(.010,.004,abs(y+.012))*soft(.032,.020,x)
    crown=soft(.04,.02,z-.95*(y-.13))*soft(.01,.08,y)
    if w.role=='child':
        crown=soft(.114,.130,y+.49*(.09-z)+.004*np.sin(x*237+z*48))*soft(.012,.064,y)
        brow*=.50
        hair=rgb('3f2d23')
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
