"""Fixed head, three eye targets. Keep the same framing and exposure."""
import argparse,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import portrait as P

def render(a):
    P.scene(590,230,a.samples)
    P.shawl()
    P.setup(0,a.light,.073)
    P.point(P.G.camera,(0.,-.107,-.0015))
    for tag in a.poses.split(','):
        path=a.folder/a.actor/(tag+'.npz')
        with np.load(path,allow_pickle=False) as f:items=P.install(dict(f),maps=a.maps/a.actor)
        P.shot(a.dest/(a.actor+'_'+tag+'.png'))
        P.clear(items)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for k in ('folder','maps','dest'):ap.add_argument(k,type=Path)
    ap.add_argument('--samples',type=int,default=18)
    ap.add_argument('--light',default='sky')
    ap.add_argument('--actor',default='A')
    ap.add_argument('--poses',default='up,level,down')
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.dest.mkdir(parents=True,exist_ok=True)
    render(a)
