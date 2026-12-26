"""Eyebrow to upper-cheek crop, so exposed teeth cannot signal a smile."""
from pathlib import Path
import sys,argparse
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np,portrait as P
p=argparse.ArgumentParser()
for key in ['poses','kit','dest']:p.add_argument(key,type=Path)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
a.dest.mkdir(exist_ok=True,parents=True)
P.scene(324,163,12)
P.shawl();P.setup(0,'morning',.072);P.point(P.G.camera,(0.,-.113,-.006))
for k in 'ACE':
    for name in ('quiet','gentle','happy'):
        with np.load(a.poses/k/(name+'.npz')) as f:m=P.install(dict(f),maps=a.kit/k)
        P.shot(a.dest/(k+'_'+name+'.png'));P.clear(m)
