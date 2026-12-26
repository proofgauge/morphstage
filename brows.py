"""World-space brow clearance against the final draw surface in Blender."""
import argparse,csv,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from folds import refined
from mathutils.bvhtree import BVHTree
import numpy as np

def gap(path):
    with np.load(path,allow_pickle=False) as f:
        m=refined({k:f[k] for k in f.files if k.startswith("fold_") or k in ('strands','kind','skin','skin_faces','skin_corner_uv')})
    t=BVHTree.FromPolygons(m['skin'].tolist(),m['skin_faces'].tolist(),all_triangles=True)
    strands=m['strands'][m['kind']==3]
    vals=np.array([t.find_nearest(q)[3] for q in strands.reshape(-1,3).tolist()]).reshape(strands.shape[:-1])*1000.
    return [len(vals),*np.round([vals[:,0].max(),np.quantile(vals,.95),vals.max()],5)]

def run(a):
    with a.out.open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f);w.writerow(['actor','frame','brows','max_root_to_surface_mm','p95_mm','max_mm'])
        for folder,pattern in [(a.kit,'*/near.npz'),(a.cast,'*/near.npz'),(a.poses,'*/*.npz')]:
            files=sorted(folder.glob(pattern))
            if not files:raise FileNotFoundError(folder)
            for file in files:w.writerow([file.parent.name,file.stem,*gap(file)])

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('kit','cast','poses'):p.add_argument(name,type=Path)
    p.add_argument('--out',type=Path,default=Path('brows.csv'))
    run(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
