"""Deterministic third LOD for background casting. All budgets in triangles."""
from pathlib import Path
import numpy as np
from anatomy import normal
from pigment import regions
def reduce(base,far,d):
    # Cluster in rest space. Keep the eyes and mouth denser, all 136 seam points
    # distinct, and the map constant when this head speaks or blinks.
    p=base.canonical
    x,y,z=p.T
    centre=(abs(x)<51)&(y<30)&(y>-84)&(z>5.)
    eye=(abs(abs(x)-31)<16)&(abs(y)<9)&(z>5.)
    lip_zone=(abs(x)<29)&(abs(y+70)<10)&(z>9.)
    split=np.where(lip_zone,1+(base.lower[base.ix]>.5).astype(int),0)
    grid=np.floor(p/np.where((eye|lip_zone)[:,None],3.,np.where(centre[:,None],6.,10.8))).astype(int)
    seam=far['neck_index']
    grid[seam,0]=1000+np.arange(len(seam))
    _,cluster=np.unique(np.column_stack((grid,centre,eye,split)),axis=0,return_inverse=True)
    cluster=cluster.ravel()
    faces=cluster[base.f]
    keep=(faces!=np.roll(faces,1,axis=1)).all(1)
    faces=faces[keep]
    _,i=np.unique(np.sort(faces,axis=1),axis=0,return_index=True)
    faces=faces[i]
    counts=np.bincount(cluster)[:,None]
    def avg(src):
        return np.stack([np.bincount(cluster,weights=c) for c in src.T],1)/counts
    # At 70-110 px, sample the broad masses below the individual locks on
    # the clustered surface. Never modify the full-size face or the seam.
    scalp,jaw,lip=regions(p,d)
    shade=far['skin_rgb'].copy()
    surface=far['skin'].copy()
    nz=normal(p,base.f)
    def tint(mask,weight,kinds):
        c=far['fibre_color'][np.isin(far['kind'],kinds)]
        if len(c):
            a=np.clip(mask*weight,0.,1.)[:,None]
            shade[:]=shade*(1.-a)+a*np.median(c,axis=0)
    # Smoothly vary undercoat with strands and broaden the highlight.
    tint(scalp,1.03,[0])
    tint(np.maximum(jaw,lip),.53 if d['beard']=='short' else .87,[1,2])
    displacement=nz*scalp[:,None]*dict(curl=8.4,straight=5.1,thin=3.).get(d['hair'],4.)
    beard=jaw[:,None]*dict(short=.8,regular=5.,long=11.,salt=5.).get(d['beard'],0.)
    displacement+=(nz+[0,-1.2,0])*beard
    displacement[seam]=0.
    shade*=1.-.38*scalp[:,None]
    surface+=displacement@far['rotation']*(.001*far['scale'])
    r=dict(skin=avg(surface),skin_faces=faces,skin_rgb=avg(shade),skin_uv=avg(far['skin_uv']),
           neck_index=cluster[seam],neck_source_index=far['source_index'][seam],skin_cluster=cluster,
           actor=far['actor'],target=far['target'],axes=far['axes'],centres=far['centres'],
           origin=far['origin'],rotation=far['rotation'],scale=far['scale'],far=far['far'],tiny=np.array(True))
    r['skin_corner_uv']=r['skin_uv'][faces]
    # Keep the limbus, both pupil edges and the forward half of the sclera.
    rings=[0,2,3,5,8,9,10,13,14,15,18,21,22]
    ix=np.arange(len(far['eye'])).reshape(2,-1,40)
    ix=ix[:,[j for j in rings if j<ix.shape[1]],::4]
    h=np.arange(ix.size).reshape(ix.shape);j=np.roll(h,-1,axis=2)
    r['eye_faces']=np.stack((h[:,:-1],h[:,1:],j[:,1:],j[:,:-1]),-1).reshape(-1,4)
    for k in ('eye','eye_rgb','eye_uv'):r[k]=far[k][ix.ravel()]
    for k in ('teeth','teeth_uv','teeth_faces','teeth_rgb'):r[k]=far[k]
    room=10000-len(faces)-2*(len(r['eye_faces'])+len(r['teeth_faces']))
    budget=room//4
    if budget<540:raise ValueError('unexpected topology')
    # Stable thinning by kind and index. Retain the tip, middle and root.
    n=len(far['kind']);ids=np.linspace(0,n-1,min(budget,n),dtype=int)
    pick=np.arange(n*12).reshape(n,6,2)[ids][:,[0,2,5]].ravel()
    mid=far['strands'][ids][:,[0,2,5]]
    offsets=far['hair'][pick].reshape(len(ids),3,2,3)-mid[:,:,None,:]
    locks=np.isin(far['kind'][ids],[0,1])
    gain=np.where(locks,1.43,1.38)[:,None,None,None]
    # Move the guides by their own root's shell displacement.
    shift=np.einsum("nij,ni->nj",displacement[base.f[far['root_faces'][ids]]],far['root_bary'][ids])
    root_move=shift@far['rotation']*(.001*far['scale'])
    mid+=root_move[:,None,:]*np.array([.91,.78,.46])[None,:,None]
    k=far['kind'][ids]
    if d['hair'] in ['curl','straight','thin']:
        curl=k==0
        mid[curl]=mid[curl,:1]+.72*(mid[curl]-mid[curl,:1])
    r['hair']=(mid[:,:,None,:]+offsets*gain).reshape(-1,3)
    r['hair_rgb']=far['hair_rgb'][pick];r['hair_uv']=far['hair_uv'][pick]
    f=np.arange(len(ids)*6).reshape(-1,3,2)
    r['hair_faces']=np.stack([f[:,:-1,0],f[:,:-1,1],f[:,1:,1],f[:,1:,0]],-1).reshape(-1,4)
    r['guide_index']=ids
    r['triangles']=np.array(sum(len(v)*(v.shape[1]-2) for k,v in r.items() if k.endswith('_faces')))
    if int(r['triangles'])>10000 or not np.array_equal(r['skin'][r['neck_index']],far['skin'][seam]):
        raise ValueError('background budget or seam')
    return {k:np.asarray(v,dtype={'i':np.int32,'f':np.float32}.get(v.dtype.kind,v.dtype)) for k,v in r.items()}
