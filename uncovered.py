"""Compare silhouettes without hair, beard, skin variation or eye colour cues."""
import sys,argparse,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import portrait as P

def render(folder,out,ids,angles,layout,samples):
    P.scene(*layout,samples)
    P.shawl()
    out.mkdir(parents=True,exist_ok=True)
    # Same eye pigment at every ring. Retain only the differences in geometry.
    common=None
    for k in ids:
        with np.load(folder/k/'near.npz',allow_pickle=False) as f:
            m={key:f[key] for key in f.files if key in ('skin','skin_faces','skin_rgb','skin_corner_uv','eye','eye_faces','eye_rgb','teeth','teeth_faces','teeth_rgb','tongue','tongue_faces','tongue_rgb')}
        if common is None:common=m['eye_rgb'].copy()
        m['eye_rgb']=common
        m['skin_rgb'][:]=[.336,.216,.148]
        m['teeth_rgb'][:]=[.36,.295,.224]
        face=P.install(m)
        for angle in angles:
            lights=P.setup(angle,'morning',.345)
            P.shot(out/(k+'_'+str(angle)+'.png'))
            P.clear(lights)
        P.clear(face)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument("folder",type=Path)
    ap.add_argument("out",type=Path)
    ap.add_argument("--cast")
    ap.add_argument("--table",type=Path,default=Path(__file__).with_name('people.csv'))
    ap.add_argument("--angles",nargs='+',type=int,default=[18])
    ap.add_argument("--size",type=int,nargs=2,default=[278,320])
    ap.add_argument("--samples",type=int,default=12)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    with a.table.open(encoding="utf-8-sig") as f:
        ids=a.cast.split(',') if a.cast else [row['id'] for row in csv.DictReader(f)]
    render(a.folder,a.out,ids,a.angles,a.size,a.samples)
