"""Fixed material-space sport hem display candidate; physical solver unchanged."""
from __future__ import annotations

import numpy as np


def build_plan(asset,top,bottom):
    from .sport_folded_collar import _edges_and_loops
    ts=np.asarray(top["sources"],int); bs=np.asarray(bottom["sources"],int)
    pos=asset["positions"].astype(np.float64)
    tm={s:i for i,s in enumerate(ts)}; bm={s:i for i,s in enumerate(bs)}
    tris,_,loops=_edges_and_loops(top["indices"],len(ts))
    shared = set(ts) & set(bs)
    candidates = [loop for loop in loops if all(source in shared for source in ts[loop])]
    if len(candidates) != 1:
        raise ValueError("Expected one shirt-opening loop supported by shorts")
    waist = candidates[0]
    n=asset["manifest"]["jointNames"];j=asset["joint_bind"]
    y=float(j[n.index("hips"),1])+.45*float(j[n.index("spine_1"),1]-j[n.index("hips"),1])
    # Unique local donor triangles from the official skin connectivity around
    # the original waist opening. Never change or render body triangles.
    spatial=np.asarray(asset["parts"]["skin"],int).reshape(-1,3)
    active=(pos[spatial,1]>=y)
    keep=active.any(1)&~active.all(1)&np.isin(spatial,ts[waist]).any(1)
    old_faces={tuple(sorted(row)) for row in ts[tris]}
    patch=np.array([t for t in spatial[keep] if tuple(sorted(t)) not in old_faces],int)
    missing=np.array(sorted(set(patch.flatten())-set(ts)),int)
    if any(s not in bm for s in missing):raise ValueError("Missing lower material support")
    overlap=np.array(sorted(set(ts)&set(bs)),int)
    donors=np.empty((len(missing),4),int); weight=np.empty((len(missing),4),float)
    for i,source in enumerate(missing):
        dist=np.linalg.norm(pos[overlap]-pos[source],axis=1)
        rows=np.argsort(dist,kind='stable')[:4]
        donors[i]=overlap[rows]; w=1./np.maximum(1e-8,dist[rows])**2;weight[i]=w/w.sum()
    ext=np.array([bm[s] for s in missing],int)
    ot=np.array([[tm[s] for s in row] for row in donors],int).reshape(-1,4)
    ob=np.array([[bm[s] for s in row] for row in donors],int).reshape(-1,4)
    orig=len(ts); full=np.r_[ts,missing]; index={s:i for i,s in enumerate(full)}
    tmps=np.array([[index[s] for s in t] for t in patch],int).reshape(-1,3)
    augmented=np.concatenate((tris,tmps))
    # Clip with one canonical edge record per source edge. The resulting
    # material interpolation weights are fixed before morph/wind/pose.
    edge_keys={}; cut=[]; fac=[]; material_face=[]
    guide_y=pos[full,1]
    for fid,tri in enumerate(augmented):
        above=guide_y[tri]>=y
        if above.all():fac.append(tuple(tri));material_face.append(fid);continue
        if not above.any():continue
        polygon=[]
        for k in range(3):
            u,v=int(tri[k-1]),int(tri[k])
            if above[k-1] != above[k]:
                a,b=sorted((u,v))
                idx=edge_keys.get((a,b))
                if idx is None:
                    idx=len(full)+len(cut);edge_keys[a,b]=idx
                    ratio=(y-guide_y[a])/(guide_y[b]-guide_y[a])
                    cut.append((a,b,ratio))
                polygon.append(idx)
            if above[k]:polygon.append(v)
        for k in range(1,len(polygon)-1):fac.append((polygon[0],polygon[k],polygon[k+1]));material_face.append(fid)
    faces=np.array(fac,np.uint32)
    if len(faces)==0:raise ValueError("Empty shirt")
    # Mesh includes unchanged upper rows and unused hidden physical supports;
    # only triangles are rendered. No edits to the original layers.
    _,__,display_loops=_edges_and_loops(faces,len(full)+len(cut))
    if len(display_loops)!=len(loops):raise ValueError("Display opening count changed")
    cut_loops=[l for l in display_loops if np.all(l>=len(full))]
    if len(cut_loops)!=1: raise ValueError("Not one continuous waist edge")
    return dict(ext=ext,ot=ot,ob=ob,weight=weight,cut=np.array(cut),faces=faces,loop=cut_loops[0],waist=waist,
                augmented=augmented,source_face=np.array(material_face),top_count=len(ts),patch_count=len(patch))

def apply_plan(p,t,b):
    ext=b[p["ext"]]+np.sum(p["weight"][:,:,None]*(t[p["ot"]]-b[p["ob"]]),axis=1)
    mat=np.concatenate((t,ext));x,y,f=p["cut"].T
    new=(1-f[:,None])*mat[x.astype(int)]+f[:,None]*mat[y.astype(int)]
    return np.concatenate((mat,new)).astype(t.dtype)
