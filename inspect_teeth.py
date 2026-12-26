"""Find crowns crossing the exposed facial surface in a frontal projection.
The GNM skin includes an oral cavity. Internal contacts are counted separately.
Run in Blender after building the near heads and pose sequences.
"""
from pathlib import Path
import sys,csv,argparse
import numpy as np
from mathutils.bvhtree import BVHTree

def tree(v,f):
    return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=f.shape[1]==3)

def check(path):
    with np.load(path,allow_pickle=False) as a:
        v=a['skin'];f=a['skin_faces']
        axis=a['rotation'][2].astype(float);origin=a['origin'].astype(float)
        shell=tree(v,f)
        contacts=shell.overlap(tree(a['teeth'],a['teeth_faces']))
        if not contacts:return 0,0
        ids=np.unique(np.asarray(contacts)[:,0])
        tris=v[f[ids]]
        center=tris.mean(1)
        normals=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
        candidates=(normals@axis>0)&((center-origin)@axis>.01*float(a['scale']))
        visible=0
        for pt in center[candidates]:
            depth=shell.ray_cast(pt+.07*axis,-axis,.15)[3]
            if depth is not None and depth>.0695:visible+=1
        return len(ids),visible

def audit(a):
    failures=[]
    with a.out.open('w',encoding='utf8',newline='') as fp:
        w=csv.writer(fp);w.writerow(['set','id','pose','contact_faces_including_oral_cavity','exterior_candidates'])
        for label,folder,pattern in [('kit',a.kit,'*/near.npz'),('cast',a.cast,'*/near.npz'),
                                     ('poses',a.poses,'*/*.npz'),('speech',a.speech,'*/frame*.npz')]:
            if not folder:continue
            files=sorted(folder.glob(pattern))
            if not files:raise FileNotFoundError(folder)
            for file in files:
                n,r=check(file)
                w.writerow([label,file.parent.name,file.stem,n,r])
                if r:failures.append((label,file.parent.name,file.stem,r))
            print(label,len(files))
    if failures:raise ValueError(failures[:12])
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('kit',type=Path)
    for k in ('cast','poses','speech'):p.add_argument('--'+k,type=Path)
    p.add_argument('--out',type=Path,default=Path('dental.csv'))
    audit(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
