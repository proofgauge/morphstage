"""Adaptive, edge-conforming refinement of local crease bands.

All original skin indices, body replacement indices, and hair bindings survive.
Only the draw mesh is expanded. fold_parent records each new point's two parents.
"""
import numpy as np
from anatomy import unit,ease

def plan(b):
    if hasattr(b,'fine_plan'):return b.fine_plan
    from maps import chart
    p=b.canonical;f=b.f.copy();uv=chart(b);owner=np.arange(len(f))
    parents=[]
    for step in range(2):
        edges,idx=np.unique(np.sort(np.stack((f,np.roll(f,-1,axis=1)),axis=-1).reshape(-1,2),1),axis=0,return_inverse=True)
        x,y,z=p[edges].mean(1).T;a=abs(x)
        forehead=(z>3)&(a<43-step*5)&(y>22)&(y<49)
        temple=(a>43)&(a<55)&(z>1)&(y>-13)&(y<3)
        fold=(abs(a-16+.49*(y+40))<4.6)&(y>-72)&(y<-41)&(z>13)
        throat=(a<38)&(z>-57)&(y<-121)&(y>-147)
        use=forehead if step else forehead|temple|fold|throat
        use&=np.linalg.norm(p[edges[:,1]]-p[edges[:,0]],axis=1)>(1.43 if step else 1.53)
        index=np.full(len(edges),-1);index[use]=np.arange(use.sum())+len(p)
        mids=index[idx].reshape(-1,3)
        miduv=.5*(uv+np.roll(uv,-1,axis=1))
        parents.append(edges[use]);p=np.vstack([p,p[edges[use]].mean(1)])
        code=(mids>=0)@[1,2,4]
        vs=[];tex=[];orig=[]
        for n in range(8):
            sel=code==n
            if not sel.any():continue
            start={1:0,2:1,4:2,3:0,6:1,5:2}.get(n,0)
            a0,b0,c0=np.roll(np.arange(3),-start)
            loc=[a0,b0,c0,3+a0,3+b0,3+c0]
            val=np.column_stack([f[sel],mids[sel]])[:,loc]
            attr=np.concatenate([uv[sel],miduv[sel]],1)[:,loc]
            mapping={0:[[0,1,2]],1:[[0,3,2],[3,1,2]],
                     2:[[0,3,2],[3,1,4],[3,4,2]],
                     3:[[0,3,5],[3,1,4],[5,4,2],[3,4,5]]}[int(n).bit_count()]
            for sub in mapping:
                vs.append(val[:,sub]);tex.append(attr[:,sub]);orig.append(owner[sel])
        f=np.vstack(vs);uv=np.vstack(tex);owner=np.concatenate(orig)
    assert f.min()>=0
    count=np.bincount(owner);child=count[owner]>1
    b.fine_plan=(p,parents,np.flatnonzero(count>1),f[child],uv[child])
    return b.fine_plan

def build(b,d,v,values):
    p,parents,remove,extra,tex=plan(b)
    points=v
    for edge in parents:points=np.vstack([points,points[edge].mean(1)])
    x,y,z=p.T;a=abs(x-.25)
    sad,shock,fear,smile,pray,speak,blink,squint,talk=values
    years=np.clip((d['age']-25)/45.,0.,1.)
    phase=(d['seed']%131)*.15
    def groove(u):
        return np.exp(-u*u)-.29*np.exp(-((abs(u)-1.65)/.92)**2)
    # Low relief with flanking ridges. Vary length, phase and width separately.
    depth=np.zeros(len(x))
    for j,(h,w,amp,reach) in enumerate([(25,.93,.61,29),(31,1.08,1.,40),(38.7,1.14,.88,35),(45.1,1.03,.57,26)]):
        curve=h-1.95*np.cos(x*.11+.31*j)+.4*np.sin(x*.263+phase+.7*j)+.015*x+.0007*x*x
        gate=ease(reach+6,reach-5,abs(x-1.5*np.sin(j+phase)))*ease(-2,9,z)
        arc=.83+.17*np.cos(x*.163+j*1.73+phase)
        depth+=amp*gate*arc*groove((y-curve)/w)*(.03+1.21*years**1.16+.47*shock+.29*fear+.12*sad)
    for j in range(3):
        dist=y+1.6+3.15*j-(a-44)*(.23-j*.3)+.46*np.cos(.55*x)
        depth+=groove(dist/.92)*ease(41,46,a)*ease(57,50,a)*ease(-9,5,z)*(.43*years+.35*smile+.18*squint)
    nas=a-(16-.49*(y+40))+.52*np.sin(y*.26)
    depth+=groove(nas/1.62)*ease(-39,-51,y)*ease(-79,-62,y)*ease(10,20,z)*(.17*years+.26*smile)
    for j,h in enumerate((-124.,-134.,-146.)):
        track=y-h-.0029*a*a+.82*np.sin(.163*x+phase+.84*j)
        depth+=groove(track/1.55)*ease(-69,-26,z)*ease(46,23,a)*(.04+.74*years)*ease(-151,-138,y)
    depth*=np.clip(d.get('wrinkles',1.),0.,1.45)
    # Use the artist's displacement in millimetres, independent of texture scale.
    depth*=ease(-155,-143,y)*ease(54,48,y)
    depth[np.searchsorted(b.ix,b.seam)]=0
    direction=unit(np.column_stack([.76*x/55.,np.clip(y/190.,-.42,.39),np.ones(len(x))]))
    pts=points-np.clip(depth,-.41,1.23)[:,None]*direction
    # The coarse skin remains the attachment cage. Place original and added
    # samples in one compact displacement array for the draw surface.
    ids=np.flatnonzero((y<55)&(z>-75)&(y>-155)&(a<64))
    return dict(fold_parent=np.vstack(parents),fold_replace=remove,fold_tri=extra,fold_uv=tex,
                fold_index=ids,fold_offset=pts[ids]-points[ids])

def refined(m):
    if 'fold_tri' not in m:return m
    a=dict(m)
    parent=m['fold_parent']
    size=len(m['skin'])
    for key in ('skin','skin_rgb','skin_rough','skin_uv'):
        if key not in m:continue
        old=m[key]
        full=np.empty((size+len(parent),)+old.shape[1:],old.dtype)
        full[:size]=old
        pos=0
        while pos<len(parent):
            ready=np.flatnonzero((parent[pos:]>=size+pos).any(1))
            end=len(parent) if len(ready)==0 else pos+int(ready[0])
            if end==pos:raise ValueError('cyclic refinement')
            full[size+pos:size+end]=full[parent[pos:end]].mean(1)
            pos=end
        a[key]=full
    a['skin'][m['fold_index']]+=m['fold_offset']
    keep=np.ones(len(m['skin_faces']),bool);keep[m['fold_replace']]=False
    a['skin_faces']=np.vstack([m['skin_faces'][keep],m['fold_tri']])
    a['skin_corner_uv']=np.concatenate([m['skin_corner_uv'][keep],m['fold_uv']])
    for key in tuple(a):
        if key.startswith('fold_'):del a[key]
    return a
