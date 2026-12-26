"""Build a small set of regression poses without changing the rest exports."""
import sys,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from head import Base,HOME,make,actor
import numpy as np
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('out',type=Path)
    ap.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    a=ap.parse_args()
    b=Base(a.gnm)
    for k in 'ABCDEFGLJNHK':
        d=actor(k)
        tests=dict(gentle=dict(mood='joy',soft=True),joy=dict(mood='joy'))
        if k in 'AGK':tests.update(blink=dict(blink=1.),down=dict(target=(0.,1.06,1.35)),front=dict(target=(0.,1.604,1.40)))
        for name,conf in tests.items():
            folder=a.out/('mouth' if name in ('gentle','joy') else 'lids')/k
            folder.mkdir(parents=True,exist_ok=True)
            np.savez(folder/(name+'.npz'),**make(b,d,**conf))
