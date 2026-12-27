from props import *
from PIL import Image
import ctypes as C
import subprocess,os
from concurrent.futures import ProcessPoolExecutor
lib=C.CDLL(str(ROOT/'src/studio.so'))
ptr=C.c_void_p
lib.render.argtypes=[C.c_int]*2+[C.c_float]*3+[C.c_int]*2+[ptr]*2+[C.c_int]+[ptr]*4
lib.render.restype=None
class View:
    def __init__(self,g):
        self.g=g;self.jobs=[]
        ns=0;colors=[];attrs=[];mats=[];faces=[]
        for key in g.g:
            p,f,c,k=g.merged(key)
            self.jobs.append((key,ns,p))
            colors.append(c);mats.append(k);faces.append(f+ns)
            attrs.append((p[f]@V([[1,0,0],[0,1,0],[.39,.13,0]])).astype('f'))
            ns+=len(p)
        self.raw=np.empty((ns,3),'f')
        self.color=np.ascontiguousarray(np.vstack(colors),'f')
        self.f=np.vstack(faces).astype('i')
        self.attrs=np.vstack(attrs).astype('f')
        self.k=np.concatenate(mats).astype('i')
    def frame(self,i,w=592,h=400,aa=0,angle=None):
        g=self.g
        for key,j,p in self.jobs:
            a,r=g.transform[key]
            q=p*g.stretch[key][i] if key in g.stretch else p
            self.raw[j:j+len(q)]=q@r[i].T+a[i]
        arg=self.g.m.view if angle is None else angle
        deg,cy,cz,span,tilt,cx=arg
        v=((self.raw-[cx,cy,cz])@ry(-deg*pi/180).T)@rx(tilt).T
        v=np.ascontiguousarray(v,'f')
        out=np.empty((h,w,3),'B')
        lib.render(w,h,span,cy,tilt,aa,len(v),v.ctypes.data,self.color.ctypes.data,len(self.f),self.f.ctypes.data,
                   self.attrs.ctypes.data,self.k.ctypes.data,out.ctypes.data)
        return out
def shot(k,out,smoke=False):
    a=Motion(Action(k));g=furnished(a)
    v=View(g)
    if smoke:
        for j,u in enumerate([.025,.53,.934]):
            im=Image.fromarray(v.frame(round(u*(a.m.n-1)),456,310))
            im.save(out/(k+str(j)+'.jpg'),quality=95)
    else:
        path=out/(chr(65+DEMO.index(k))+'.mp4')
        with subprocess.Popen(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','592x400',
                 '-framerate',str(a.m.fps),'-i','-','-an','-c:v','libx264','-pix_fmt','yuv420p','-threads','1',
                 '-crf','18','-preset','fast','-movflags','+faststart','-n',str(path)],stdin=subprocess.PIPE) as pipe:
            for j in range(a.m.n):pipe.stdin.write(v.frame(j).tobytes())
            pipe.stdin.close()
        if pipe.returncode:raise RuntimeError(k,'encoder failed')
    print(k,flush=True)
def run(out,jobs,test=False):
    out.mkdir(exist_ok=True,parents=True)
    with ProcessPoolExecutor(max_workers=4) as pool:
        for f in [pool.submit(shot,k,out,test) for k in jobs]:f.result()
if __name__=='__main__':
    run(Path(sys.argv[1]),sys.argv[3:] or (list(INDEX) if sys.argv[2]=='test' else DEMO),sys.argv[2]=='test')
