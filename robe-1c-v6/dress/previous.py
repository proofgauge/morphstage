"""Run baseline fitting on the same unmodified vertices as the new garment."""
from pathlib import Path
import sys
import os
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'v5'))
import wardrobe

def main(work,label,look):
    wardrobe.ac.GNM_DIR=Path(os.environ.get('GNM_DIR',str(ROOT/'assets/gnm')))
    w=wardrobe.ac.Playback()
    d=wardrobe.style(ROOT/'v5/wardrobe.csv',int(look))
    data=np.load(work/(label+'-pose.npz'),allow_pickle=False)
    b=data['body']
    # The actor and the v5 pattern are scaled together by the studio.
    print('legacy',label,b.shape)
    parts,_,tab,errors=wardrobe.solve(w,b,d,seat=float(data['chair']))
    print(label,errors)
    if errors:raise ValueError(errors)
    wardrobe.put(work/(label+'-v5.npz'),parts,fps=24,**tab)

if __name__=='__main__':
    folder,tag,key=sys.argv[sys.argv.index('--')+1:]
    main(Path(folder),tag,key)
