import sys,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import portrait as P
import numpy as np
def load(path,maps):
    with np.load(path,allow_pickle=False) as arc:return P.install(dict(arc),maps=maps)
def shoot(poses,data,dest,cast,size,samples,mode,angle,span,pattern):
    P.scene(*size,samples);P.shawl()
    P.setup(angle,mode,span)
    dest.mkdir(parents=True,exist_ok=True)
    for key in cast:
        names=sorted((poses/key).glob(pattern))
        if not names:raise FileNotFoundError((poses,key,pattern))
        for pose in names:
            parts=load(pose,data/key)
            P.shot(dest/(key+'_'+pose.stem+'.png'))
            P.clear(parts)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for k in ['poses','data','dest']:ap.add_argument(k,type=Path)
    ap.add_argument('--cast',default='A');ap.add_argument('--size',type=int,nargs=2,default=(290,332))
    ap.add_argument('--samples',type=int,default=9);ap.add_argument('--light',default='morning')
    ap.add_argument('--angle',type=float,default=0);ap.add_argument('--span',type=float,default=.34)
    ap.add_argument('--glob',default='*.npz')
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    shoot(a.poses,a.data,a.dest,a.cast,a.size,a.samples,a.light,a.angle,a.span,a.glob)
