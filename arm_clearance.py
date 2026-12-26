"""Compare upper-arm vertex distances in a directory made by baselines.py."""
import argparse
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from wardrobe import ac,read
from wear import surf

def run(args):
    ac.GNM_DIR=args.gnm
    w=ac.Playback()
    index=np.where(np.isin(w.labels,[9,33]))[0]
    for k,f in [('walk',3),('sit',33),('prayer',42),('pick',32),('clasp',24)]:
        src=args.folder/(k+'-body.npz')
        if not src.exists():continue
        b=read(src)
        samples=range(len(b)) if k=='walk' else [f]
        out=[]
        for prefix in ('diagnostic-v1-','v3-',''):
            with np.load(args.folder/(prefix+k+'.npz'),allow_pickle=False) as z:
                values=[]
                vv=z['robe_vertices'];q=z['robe_faces']
                for i in samples:
                    tree=surf(vv[i],q)
                    values.extend(tree.find_nearest(tuple(p))[3] for p in b[i,index])
            out.append(np.round(np.quantile(values,[.5,.9])*1000,1).tolist())
        print(k,len(samples),len(index),out,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('--gnm',type=Path,default=ac.GNM_DIR)
    run(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
