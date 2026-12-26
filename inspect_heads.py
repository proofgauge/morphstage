"""Independent archive checks, plus frontal sampled blink visibility and neck tests."""
import csv, sys, argparse, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from anatomy import HOME, ZERO, Base, EMOTIONS, actor, unit
from head import make, PIECES, rot
from motion import check_roots
from pigment import paint

def depth(v,f,c,rx=58,ry=36):
    # Crop a front orthographic view around each eye. Pixel pitch 0.2 mm.
    if f.shape[1]==4:f=np.vstack((f[:,[0,1,2]],f[:,[0,2,3]]))
    p=(v-c)*5000.
    spans=p[f]
    a=np.array([rx,ry])
    lo=np.maximum(-a,np.ceil(spans[:,:,:2].min(1))).astype(int)
    hi=np.minimum(a,np.floor(spans[:,:,:2].max(1))).astype(int)
    w,h=np.maximum(hi-lo+1,0).T
    sz=w*h
    idx=np.repeat(np.arange(len(f)),sz)
    loc=np.arange(sz.sum())-np.repeat(np.cumsum(sz)-sz,sz)
    x=lo[idx,0]+loc%w[idx];y=lo[idx,1]+loc//w[idx]
    q=spans[:,0];b=spans[:,1]-q;r=spans[:,2]-q
    det=b[:,0]*r[:,1]-b[:,1]*r[:,0]
    dx=x-q[idx,0];dy=y-q[idx,1]
    with np.errstate(invalid='ignore',divide='ignore'):
        m=(dx*r[idx,1]-dy*r[idx,0])/det[idx]
        n=(dy*b[idx,0]-dx*b[idx,1])/det[idx]
    valid=(m>=-1e-5)&(n>=-1e-5)&(m+n<=1.00001)&np.isfinite(m+n)
    res=np.full((2*ry+1,2*rx+1),-np.inf)
    ii=idx[valid]
    z=q[ii,2]+b[ii,2]*m[valid]+r[ii,2]*n[valid]
    np.maximum.at(res,(y[valid]+ry,x[valid]+rx),z)
    return res
def visible(o):
    out=[]
    for c in o['centres']:
        s=depth(o['skin'],o['skin_faces'],c)
        e=depth(o['eye'],o['eye_faces'],c)
        out.append(int(np.sum((e>s)&(e>0))))
    return out
def geometry(obj,b):
    tri=0
    for name in PIECES:
        if name not in obj:continue
        p=obj[name];f=obj[name+'_faces'];uv=obj[name+'_uv'];rgb=obj[name+'_rgb']
        if f.min()<0 or f.max()>=len(p) or uv.shape!=(len(p),2) or rgb.shape!=p.shape:raise ValueError(name)
        if not all(np.isfinite(a).all() for a in (p,uv,rgb)):raise ValueError('non-finite '+name)
        tri+=len(f)*(f.shape[1]-2)
    if 'fold_tri' in obj:
        from folds import refined
        m=refined(obj)
        if not np.isfinite(m['skin']).all() or m['skin_faces'].max()>=len(m['skin']):raise ValueError('fine skin')
        tri+=len(m['skin_faces'])-len(b.f)
    if tri!=int(obj['triangles']) or tri>(50000 if obj['far'] else 500000):raise ValueError('LOD')
    if not np.array_equal(obj['skin'][obj['neck_index']],b.rest[b.seam]):raise ValueError('neck')
    u=obj['skin_corner_uv']
    if u.min()<0 or u.max()>1 or u.shape!=(len(b.f),3,2):raise ValueError('chart')
    if check_roots(obj)>.001 or not np.all(obj['radii']>0) or not np.all(obj['strand_radii']>0):raise ValueError('strand roots')
    return tri
def aim(obj):
    c=obj['centres'].astype(float)
    n=40 if obj['far'] else 88
    centre=obj['eye'].reshape(2,-1,3)[:,:n].astype(float).mean(1)
    # Derive direction from the generated iris geometry, not from stored axes.
    axis=unit(centre-c)
    expected=unit(obj['target'].astype(float)-c)
    return np.degrees(np.arccos(np.clip((axis*expected).sum(1),-1,1))).max()
def check(gnm,folder,cast,dest):
    b=Base(gnm)
    rows=[]
    for key in cast:
        d=actor(key);base=folder/key
        with np.load(base/'near.npz',allow_pickle=False) as f:near=dict(f)
        with np.load(base/'far.npz',allow_pickle=False) as f:far=dict(f)
        n=geometry(near,b);r=geometry(far,b)
        skin=paint(np.array([[0.,-79.,-143.],[0.,-71.,-38.]]),d)[0]
        if skin[0,0]<.80*d['skin'][0] or skin[1,0]>.65*d['skin'][0]:raise ValueError('nape/oral mask')
        # The reduced curves should be a true subset of the near guides.
        anchor=lambda o:np.column_stack([o['root_faces'],o['root_bary']])
        lookup={tuple(a):i for i,a in enumerate(anchor(near))}
        idx=np.array([lookup[tuple(a)] for a in anchor(far)])
        if not np.allclose(far['strands'],near['strands'][idx,::2],rtol=0,atol=5e-7):raise ValueError('LOD guide drift')
        eye=visible(near)
        blink=visible(make(b,d,blink=1))
        maxerr=max(aim(near),aim(far))
        for p in ((-.636,1.61,1.31),(.636,1.61,1.31),(0,1.043,1.31)):
            m=make(b,d,target=p,far=True)
            maxerr=max(maxerr,aim(m))
        scale=1.057;M=rot(21.,14.,-5.)
        world=((b.rest-ZERO)@M*scale+ZERO+[.053,-.04,.036]).astype('f')
        target=(np.array([0.,1.59,1.32])-ZERO)@M*scale+ZERO+[.053,-.04,.036]
        moved=make(b,d,body=world,target=target,far=True)
        delta=np.abs(moved['skin'][moved['neck_index']]-world[b.seam]).max()
        if delta>0 or maxerr>.01 or min(eye)<100:raise ValueError((key,delta,maxerr,eye))
        row=[key,n,r,len(near['strands']),len(far['strands']),len(b.seam),0,round(float(delta)*1000.,6),round(float(check_roots(near)),7),round(float(maxerr),6),*eye,*blink]
        print(row,flush=True);rows.append(row)
    with Path(dest).open('w',newline='',encoding='utf8') as fp:
        w=csv.writer(fp);w.writerow(['id','near_triangles','far_triangles','near_fibres','far_fibres','neck_vertices','rest_seam_error_mm','moved_seam_error_mm','root_error_mm','max_target_error_deg','open_samples_R','open_samples_L','closed_samples_R','closed_samples_L']);w.writerows(rows)
    if any(max(row[-2:]) for row in rows):raise ValueError('visible eye behind a closed lid')
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    ap.add_argument('--gnm',type=Path,default=HOME/'assets/gnm')
    ap.add_argument('--cast',default='ABCDEFGLJNHK')
    ap.add_argument('--out',type=Path,default=Path('geometry.csv'))
    a=ap.parse_args()
    check(a.gnm,a.folder,a.cast,a.out)
