"""Attach a near or far head to a matching GNM 4.0 frame for drawing.
Keep the original archive for hair binding. Never draw both head layers.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from folds import refined

def join(frame,idx_skin,raw):
    source=raw['source_index']
    coarse=raw['skin_faces']
    head_ids=raw['replace_skin_faces']
    faces=np.asarray(idx_skin).reshape(-1,3)
    frame=np.asarray(frame)
    if frame.shape!=(37105,3) or not np.isfinite(frame).all():raise ValueError('GNM frame')
    if not np.array_equal(faces[head_ids],source[coarse]):raise ValueError('different topology')
    seam=raw['neck_index']
    if np.max(abs(frame[source[seam]]-raw['skin'][seam]))>1e-6:raise ValueError('different animation frame')
    draw=refined(raw)
    n=len(source);p=draw['skin']
    xyz=np.vstack([frame,p[n:]])
    xyz[source]=p[:n]
    mapping=np.r_[source,np.arange(len(frame),len(xyz),dtype=np.int32)]
    active=np.ones(len(faces),bool);active[head_ids]=False
    return dict(points=xyz,body_faces=faces[active],body_face_ids=np.flatnonzero(active),
                head_faces=mapping[draw['skin_faces']],head_uv=draw['skin_corner_uv'],
                head_index=mapping,head_rgb=draw['skin_rgb'],head_roughness=draw['skin_rough'])

def audit(kit,gnm,out):
    import csv
    from anatomy import Base
    b=Base(gnm)
    def edges(tri):
        a=np.stack([tri,np.roll(tri,-1,axis=1)],axis=-1).reshape(-1,2)
        # Undirected boundary and non-manifold multiplicities must not change.
        e,c=np.unique(np.sort(a,axis=1),axis=0,return_counts=True)
        return np.column_stack([e[c!=2],c[c!=2]])
    reference=edges(b.faces)
    paths=sorted([*kit.glob('*/near.npz'),*kit.glob('*/far.npz')])
    if not paths:raise FileNotFoundError(kit)
    with out.open('w',encoding='utf8',newline='') as fp:
        w=csv.writer(fp);w.writerow(['actor','lod','added_points','head_triangles','seam_mm','edge_changes'])
        for path in paths:
            with np.load(path,allow_pickle=False) as f:m=dict(f)
            a=join(b.rest,b.skin,m)
            h=a['head_faces']
            delta=np.max(np.abs(a['points'][b.seam]-b.rest[b.seam]))
            if delta or not np.array_equal(reference,edges(h)):raise ValueError(('boundary',path))
            if h.max()>=len(a['points']) or a['head_uv'].shape!=(len(h),3,2):raise ValueError('UV or index')
            w.writerow([path.parent.name,path.stem,len(a['points'])-len(b.rest),len(h),delta*1000.,0])
    print(len(paths),'stitched heads')
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('kit',type=Path)
    p.add_argument('--gnm',type=Path,required=True)
    p.add_argument('--out',type=Path,default=Path('seams.csv'))
    a=p.parse_args();audit(a.kit,a.gnm,a.out)
