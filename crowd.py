#!/usr/bin/env python3
"""Create a reproducible, metric crowd, key poses and a silent 24 fps sample."""
from src.cast import *
from pathlib import Path
from functools import lru_cache
import argparse,ctypes as C,subprocess,time,tempfile,os
from PIL import Image

VIEWS=['front','back','top','close']
def ptr(a):return C.c_void_p(a.ctypes.data)
@lru_cache(1)
def load():
    build=HERE/'work';build.mkdir(exist_ok=True)
    lib=build/'stage.so'
    src=HERE/'src'
    if not lib.exists() or any(f.stat().st_mtime>lib.stat().st_mtime for f in [src/'render.cpp',*src.glob('*.hpp')]):
        with tempfile.TemporaryDirectory(dir=build) as tmp:
            p=Path(tmp)/'stage.so'
            subprocess.run([os.getenv('CXX','c++'),'-std=c++17','-O3','-fopenmp','-shared','-fPIC',str(src/'render.cpp'),'-o',str(p)],check=True)
            p.replace(lib)
    obj=C.CDLL(str(lib));obj.render.restype=None
    return obj

class Cast:
    def __init__(self,k,n,seed,frames,look=None,places=None,threads=4):
        self.mode=MOODS.index(k);self.n=n;self.threads=threads
        self.look=look or [[0,1.2,0],[0,1.56,-9],[0,1.65,19],[2,1.68,-22]][self.mode]
        self.actors,self.people=assign(k,n,seed,places,self.look)
        self.profiles=profile(self.actors)
        self.motion=motion(self.actors,k,frames,self.look)
        self.lib=load()
    def ref(self,i):return self.n,self.mode,ptr(self.people),ptr(self.motion[i]),ptr(self.profiles)
    def frame(self,i,view,width,aa):
        im=np.empty((width*9//16,width,3),'B')
        self.lib.render(*self.ref(i),VIEWS.index(view),width,im.shape[0],aa,self.threads,ptr(im))
        return im
    def save(self,d):
        d.mkdir(parents=True,exist_ok=True)
        (d/'people.json').write_text(json.dumps(dict(mood=MOODS[self.mode],fps=24,space='Z up, metres',
            look_y_up=self.look,profiles=FIELDS,keys=KEYS,actors=self.actors),default=lambda z:z.item(),indent=1))
        np.savez_compressed(d/'poses.npz',keys=self.motion,profiles=self.people,folds=self.profiles)

    @classmethod
    def restore(cls,d,threads=4):
        data=json.loads((d/'people.json').read_text())
        obj=cls.__new__(cls)
        obj.mode=MOODS.index(data['mood']);obj.actors=data['actors']
        obj.n=len(obj.actors);obj.look=data['look_y_up']
        obj.lib=load();obj.threads=threads
        with np.load(d/'poses.npz',allow_pickle=False) as saved:
            obj.people,obj.profiles,obj.motion=[np.ascontiguousarray(saved[k],dtype='f') for k in ('profiles','folds','keys')]
        if (obj.people.shape!=(obj.n,len(FIELDS)) or obj.motion.shape[1:]!=(obj.n,len(KEYS)) or
                obj.profiles.shape!=(obj.n,17,64) or not all(np.isfinite(v).all() for v in (obj.people,obj.motion,obj.profiles))):
            raise ValueError('Invalid character or pose buffer')
        return obj

    def inspect(self,i,detail,width,history=None):
        out=np.zeros((self.n,12),'f')
        self.lib.examine.restype=None
        self.lib.examine(*self.ref(i),detail,width,self.threads,ptr(out),
                         *([None,None,0,0] if history is None else [ptr(history[0]),ptr(history[1]),history.shape[1],i]))
        return out

def encode(c,d,view,width,aa):
    command=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{width}x{width*9//16}',
             '-r','24','-i','-','-an','-c:v','libx264','-pix_fmt','yuv420p','-crf','17','-preset','fast',
             '-threads','2','-movflags','+faststart',str(d)]
    start=time.perf_counter()
    with subprocess.Popen(command,stdin=subprocess.PIPE) as proc:
        for i in range(len(c.motion)):proc.stdin.write(c.frame(i,view,width,aa))
        proc.stdin.close()
        if proc.wait():raise RuntimeError('Encoder failed')
    return time.perf_counter()-start

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--place',type=Path)
    parser.add_argument('--people',type=int)
    parser.add_argument('--mood',choices=MOODS,default='listen')
    parser.add_argument('--seed',type=int,default=5)
    parser.add_argument('--seconds',type=float,default=4)
    parser.add_argument('--look',help='x,height,y in metres')
    parser.add_argument('--view',choices=VIEWS)
    parser.add_argument('--pixels',type=int,default=960)
    parser.add_argument('--aa',type=int,choices=[1,2,3],default=2)
    parser.add_argument('--threads',type=int,default=4)
    parser.add_argument('--data-only',action='store_true')
    parser.add_argument('out',type=Path)
    args=parser.parse_intermixed_args()
    if args.pixels%32 or not 160<=args.pixels<=2560:parser.error('Use a width divisible by 32 between 160 and 2560')
    k=MOODS.index(args.mood)
    n=[80,60,40,300][k] if args.people is None else args.people
    if n<1 or not 1<=args.threads<=64 or not 1/24<=args.seconds<=600:parser.error('Invalid count, threads or duration')
    look=[float(v) for v in args.look.split(',')] if args.look else None
    if look is not None and (len(look)!=3 or not np.isfinite(look).all()):parser.error('Expected three finite target coordinates')
    seats=json.loads(args.place.read_text()) if args.place else None
    c=Cast(args.mood,n,args.seed,round(args.seconds*24),look,seats,args.threads)
    c.save(args.out)
    if not args.data_only:
        view=args.view or ['close','front','back','front'][k]
        elapsed=encode(c,args.out/'preview.mp4',view,args.pixels,args.aa)
        print(f'{n} actors, {len(c.motion)} frames in {elapsed:.2f} s')

if __name__=='__main__':main()
