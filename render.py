from pathlib import Path
import ctypes as ct
import time
from PIL import Image
from model import *
ROOT=Path(__file__).resolve().parent
def ptr(a):
    return ct.c_void_p(a.ctypes.data)
class Engine:
    def __init__(self):
        self.lib=ct.CDLL(str(ROOT/'raster.so'))
    def draw(self,v,f,eye,target,span,scale,w=1024,h=640,samples=3,quality=1,mask=0):
        eye,target=V(eye),V(target)
        forward=unit(target-eye)
        right=unit(np.cross(forward,[0,0,1]))
        up=np.cross(right,forward)
        cam=np.float32(np.r_[eye,forward,right,up,span/np.linalg.norm(target-eye),scale,0])
        assert v.dtype=='f' and f.dtype=='i' and v.flags.c_contiguous and f.flags.c_contiguous
        out=np.empty((h,w,3),np.uint8)
        self.lib.draw(len(v),ptr(v),len(f),ptr(f),ptr(cam),w,h,samples,quality,mask,ptr(out))
        return Image.fromarray(out)

    def animal(self,obj,t=0,view='angle',gait='walk',speed=1.1,seconds=4,**opts):
        v,f,r=obj.evaluate(t,gait,speed,seconds)
        scale=obj.s.height
        target=V([r['travel']+.115,0,.651])
        d,span={'side':([.043,-4.4,.229],2.548),'front':([4.11,-.091,.268],2.703),
                'track':([1.189,-4.53,.4],2.767),'angle':([2.818,-3.715,.477],2.467),'face':([1.128,-1.393,.228],.811)}[view]
        if view=='face':
            target=r['poll']+r['head']@[.094,0,.017]
        elif view=='side' and opts.get('w',1024)/opts.get('h',640)>1.65:
            span=2.798
        if view=='front' and obj.s.name=='sheep':target[2]=.598
        if obj.s.name=='donkey':
            if view=='face':
                span=1.269
                target[2]+=.066
            else:
                if view=='angle':d=[2.185,-3.984,1.223]
                target[2]=.771
                span=2.81 if view not in ('track','side') else 3.042
                if view=='front':
                    target[2]=.704
                    span=3.187
                if obj.load=='rider':
                    target[2]=.934
                    span=3.637
        if obj.s.name=='lion':
            if view=='face':
                span=1.056
                d=[1.68,-1.051,.167]
                target=r['poll']+r['head']@[.124,0,-.012]
            else:
                target[0]=r['travel']
                target[2]=.585 if view=='front' else .644
                span={'side':3.263,'angle':3.031,'track':3.252,'front':3.071}[view]
        return self.draw(v,f,(target+d)*scale,target*scale,span*scale,scale,**opts)
def tests(animal,sub="test",gait="walk",speed=1.1):
    dest=ROOT/"out"/sub
    dest.mkdir(exist_ok=True,parents=True)
    engine=Engine()
    for view in ['side','front','angle','face']:
        t=time.perf_counter()
        engine.animal(animal,.241,view,gait,speed,w=768,h=480,samples=3).save(dest/(view+'.jpg'),quality=94)
        print(view,round(time.perf_counter()-t,3),flush=True)
if __name__=='__main__':
    tests(Animal())
