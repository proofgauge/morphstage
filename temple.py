"""Same camera for both hairlines. Loads two exported sets, not images."""
import argparse,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import portrait as P
def run(a):
    P.scene(406,390,a.samples)
    P.setup(62,'morning',.17)
    P.point(P.G.camera,(.069,.009,.022))
    a.dest.mkdir(parents=True,exist_ok=True)
    for label,folder in [('before',a.before),('after',a.after)]:
        for k in a.cast:
            with np.load(folder/k/'near.npz',allow_pickle=False) as f:mesh=P.install(dict(f),maps=folder/k)
            P.shot(a.dest/(label+'_'+k+'.png'));P.clear(mesh)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for k in ('before','after','dest'):ap.add_argument(k,type=Path)
    ap.add_argument('--cast',default='AF');ap.add_argument('--samples',type=int,default=15)
    run(ap.parse_args(sys.argv[sys.argv.index('--')+1:]))
