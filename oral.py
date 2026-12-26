"""Count visible enamel by crown in a frontal 0.2 mm sampling of posed local geometry."""
import sys,argparse,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from inspect_heads import depth

def sample(folder,out):
    rows=[]
    for file in sorted(folder.glob('*/*.npz')):
        with np.load(file,allow_pickle=False) as m:
            def points(k):return (m[k].astype(float)-m['origin'])@m['rotation'].T/float(m['scale'])
            c=np.array([0.,-.07,.026])
            def raster(v,f):return depth(v,f,c,176,95)
            surface=np.maximum(raster(points('skin'),m['skin_faces']),raster(points('tongue'),m['tongue_faces']))
            v=points('teeth');f=m['teeth_faces']
            if len(v)!=24*72:raise ValueError('use near')
            teeth=np.stack([raster(v,f[f[:,0]//72==i]) for i in range(24)])
            front=teeth.max(0)
            counts=np.sum((teeth==front)&(front>surface)&(front>-175),axis=(1,2))
            rows.append([file.parent.name,file.stem,np.count_nonzero(counts[:12]),np.count_nonzero(counts[12:]),*counts])
    if not rows:raise FileNotFoundError(folder)
    with out.open('w',encoding='utf8',newline='') as fp:
        w=csv.writer(fp);w.writerow(['actor','pose','upper','lower']+['tooth_%02d'%i for i in range(24)]);w.writerows(rows)
    for row in rows:print(*row[:4],sum(row[4:]))
    if any(sum(row[4:]) for row in rows if row[1]=='gentle'):raise ValueError('visible teeth')
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    ap.add_argument('--out',type=Path,default=Path('oral.csv'))
    a=ap.parse_args();sample(a.folder,a.out)
