"""Additional contact over the underside of the chin and the turning nape."""
import numpy as np
from mathutils.bvhtree import BVHTree
from anatomy import ease,unit,normal

def exterior(b,m):
    # A closed oral cavity is part of the same GNM skin. In neutral space
    # identify buried jaw roots once, before computing inertial state.
    tri=b.f[m['root_faces']]
    anchors=np.einsum('nij,ni->nj',b.canonical[tri],m['root_bary'])
    x,y,z=anchors.T
    lower=np.flatnonzero(np.isin(m['kind'],[1,2])&(y>-106)&(np.abs(x)<45))
    mesh=BVHTree.FromPolygons(b.canonical.tolist(),b.f.tolist(),all_triangles=True)
    mask=np.ones(len(x),bool)
    for k in lower:
        point=anchors[k]
        axis=unit(np.array([point[0]*.009,-.19,1.]))
        depth=mesh.ray_cast(tuple(point+axis*90.),tuple(-axis),100.)[3]
        if depth is not None and depth<87.:mask[k]=False
        if -90.<y[k]<-62. and np.dot(b.norm[tri[k]].mean(0),axis)<-.09:mask[k]=False
    # At the underside of the chin the strand must depart along the rotated
    # follicle normal, not the fixed vertical direction of the neck.
    return mask

def apply(m,mask):
    n=len(mask);nodes=m['strands'].shape[1]
    for k in ['strands','strand_radii','radii','fibre_color','root_faces','root_bary','kind']:
        m[k]=m[k][mask]
    for k in ('hair','hair_rgb','hair_uv'):
        m[k]=m[k].reshape(n,-1,m[k].shape[-1])[mask].reshape(-1,m[k].shape[-1])
    f=np.arange(len(m['hair']),dtype='i').reshape(-1,nodes,2)
    faces=np.stack([f[:,:-1,0],f[:,:-1,1],f[:,1:,1],f[:,1:,0]],-1).reshape(-1,4)
    m['triangles']-=2*(len(m['hair_faces'])-len(faces))
    m['hair_faces']=faces

def lift(base,m):
    face=base.f
    skin=m['skin']
    vertex_n=normal(skin,face)
    lo=base.canonical[face,1].min(1)
    area=face[lo<-52.]
    tree=BVHTree.FromPolygons(skin.tolist(),area.tolist(),all_triangles=True)
    tri=skin[area].astype(float)
    X=tri[:,1]-tri[:,0];Y=tri[:,2]-tri[:,0]
    Z=np.cross(X,Y)
    Z/=np.maximum(np.sum(Z*Z,1)[:,None],1.e-20)
    dual=np.stack([np.cross(Y,Z),np.cross(Z,X)],1)
    original=m['strands']
    y=(original-m['origin'])@m['rotation'][1]
    use=np.flatnonzero((m['kind']==1)&(y.min(1)<-.065))
    p=original[use].astype(float)
    w=m['radii'][use]
    s=np.cumsum(np.linalg.norm(np.diff(p,axis=1,prepend=p[:,:1]),axis=2),axis=1)
    n=unit(np.einsum('nij,ni->nj',vertex_n[base.f[m['root_faces'][use]]],m['root_bary'][use]))
    # Match the actual moving root facet where the under-jaw is highly curved.
    a,b,c=skin[face[m["root_faces"][use]]].transpose(1,0,2)
    raw=unit(np.cross(b-a,c-a))
    n=unit(n+ease(-.092,-.12,y[use,:1])*1.6*raw)
    align=(p-p[:,:1])*n[:,None]
    root=np.maximum(0.,np.minimum(s*.93,.0036)-align.sum(2))*ease(.023,.009,s)
    root*=ease(-.071,-.090,y[use,:1])
    p+=root[:,:,None]*n[:,None]
    def delta(q,r,length):
        sub=((q-m['origin'])@m['rotation'][1])
        a,b=np.nonzero((sub<-.068)&(length>0.00002))
        out=np.zeros_like(q)
        if not len(a):return out
        pts=q[a,b]
        hits=[tree.find_nearest(pt) for pt in pts.tolist()]
        j=np.fromiter((h[2] for h in hits),int,count=len(hits))
        surface=np.asarray([tuple(h[0]) for h in hits])
        uv=np.einsum('nij,nj->ni',dual[j],surface-tri[j,0])
        weights=np.column_stack([1.-uv.sum(1),uv])
        n=unit(np.einsum('nij,ni->nj',vertex_n[area[j]],weights))
        v=pts-surface
        depth=(v*n).sum(1)
        # A separate collar test handles the lower boundary of the open mesh.
        u=ease(-.068,-.091,sub[a,b])*ease(.029,.016,np.linalg.norm(v,axis=1))
        clearance=(r[a,b]+.00205)*np.minimum(1.,length[a,b]/.0031)
        out[a,b]=n*(u*np.maximum(0.,clearance-depth))[:,None]
        return out
    shift=delta(p,w,s)
    # Check the middle of a long strip before distributing its correction.
    long=np.flatnonzero(s[:,-1]>.026)
    if len(long):
        def halfway(t):return .5*(t[long,1:]+t[long,:-1])
        mid=delta(halfway(p),halfway(w),halfway(s))
        shift[long,1:]+=.31*mid
        shift[long,:-1]+=.31*mid
    shift[:,0]=0.
    # Spread contact along neighbouring samples, keeping the actual root fixed.
    for _ in range(3):
        avg=.47*(shift[:,2:]+shift[:,:-2])
        core=shift[:,1:-1]
        core[:]=np.where(np.sum(core*core,2,keepdims=True)<np.sum(avg*avg,2,keepdims=True),avg,core)
    # At an obtuse turn the next facet can overhang an otherwise clean
    # root. Direct the first few millimetres through the exterior wedge.
    ids=np.flatnonzero(y[use,0]<-.103)
    if len(ids):
        local=face[m['root_faces'][use[ids]]]
        origins=p[ids,0]
        q=p[ids]+shift[ids]
        # Sample the incident facets as planes, independently of strand length.
        tris=skin[face]
        fn=unit(np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]))
        lookup={}
        for j in np.flatnonzero(lo<-95.):
            for vi in face[j]:lookup.setdefault(int(vi),[]).append(j)
        for ix,vertices in enumerate(local):
            ns=np.unique([j for v in vertices for j in lookup.get(int(v),())])
            normals=fn[ns]
            h=np.sum(normals*(origins[ix]-tris[ns,0]),axis=1)
            cosine=normals@raw[ids[ix]]
            ok=(h>=-.00015)&(h<.0022)&(cosine>-.38)
            if not np.any(ok):continue
            active=normals[ok];h=h[ok]
            u=ids[ix]
            v=q[ix]-origins[ix]
            for _ in range(2):
                diff=np.minimum(.003,s[u]*.32)[:,None]-h[None]-v@active.T
                j=diff.argmax(1)
                v+=active[j]*(np.maximum(0.,diff.max(1))*ease(.022,.006,s[u]))[:,None]
            shift[u,1:]=v[1:]+origins[ix]-p[u,1:]
    shift+=p-original[use]
    m['hair'].reshape(*original.shape[:2],2,3)[use]+=shift[:,:,None,:]
    original[use]+=shift
    return np.linalg.norm(shift,axis=2).max(initial=0)*1000.

def free_strip(m):
    # Test the entire exposed part. Only clip the 1.6 mm skin insertion where
    # a finite-width ribbon straddles its own root face.
    p=m['strands']
    mesh=m['hair'].reshape(*p.shape[:2],2,3)
    dist=np.cumsum(np.linalg.norm(np.diff(p,axis=1,prepend=p[:,:1]),axis=2),axis=1)
    first,step=np.nonzero(dist[:,1:]>.0016)
    f=np.maximum(0.,(.0016-dist[first,step])/np.maximum(1e-10,dist[first,step+1]-dist[first,step]))
    start=mesh[first,step]
    tip=mesh[first,step+1]
    a=start+f[:,None,None]*(tip-start)
    return np.concatenate([a,tip[:,::-1]],axis=1).reshape(-1,3),np.arange(len(a)*4).reshape(-1,4)
def comb(base,m):
    # Support function of the turning head in horizontal sections. Follow
    # local neck orientation rather than the back of a static head.
    guides=m['strands']
    ix=np.flatnonzero(m['kind']==0)
    R=m['rotation']
    def local(v):return ((v-m['origin'])@R.T)*1000.
    skin=local(m['skin'])
    skin=skin[(skin[:,1]<5)&(base.canonical[:,1]>-142)]
    y=np.arange(-220.,31.,2.)
    angles=np.arange(48)*(2*np.pi/48)
    axes=np.stack([np.sin(angles),np.cos(angles)],1)
    support=np.full((len(y),len(axes)),-250.)
    np.maximum.at(support,np.clip(np.rint((skin[:,1]-y[0])*.5).astype(int),0,len(y)-1),skin[:,[0,2]]@axes.T)
    for i in range(1,len(y)):support[i]=np.maximum(support[i],support[i-1]-1.37)
    for i in range(len(y)-2,-1,-1):support[i]=np.maximum(support[i],support[i+1]-1.37)
    for _ in range(3):support[1:-1]=np.maximum(support[1:-1],.5*(support[:-2]+support[2:]))
    p=local(guides[ix]);s=np.linalg.norm(p-p[:,:1],axis=2)
    ii,jj=np.nonzero((p[:,:,1]<-34)&(s>1.))
    selected=p[ii,jj]
    u=np.clip(.5*(selected[:,1]-y[0]),0,len(y)-1.01)
    j=u.astype(int)
    roof=support[j]+(u-j)[:,None]*(support[j+1]-support[j])
    # Sample radial displacement relative to the local neck centre.
    xz=selected[:,[0,2]]
    center=(roof@axes)/24.
    direction=unit(xz-center)
    dots=direction@axes.T
    offset=(roof+4.4-xz@axes.T)/np.maximum(.14,dots)
    delta=np.maximum(0.,np.where(dots<.25,np.inf,offset).min(1))
    delta*=ease(-34.,-81.,selected[:,1])*ease(-211.,-156.,selected[:,1])*ease(1.,27.,s[ii,jj])
    shift=np.zeros(p.shape)
    shift[ii,jj,0]=direction[:,0]*delta
    shift[ii,jj,2]=direction[:,1]*delta
    for _ in range(3):
        avg=.457*(shift[:,2:]+shift[:,:-2])
        core=shift[:,1:-1]
        core[:]=np.where(np.sum(core*core,2,keepdims=True)<np.sum(avg*avg,2,keepdims=True),avg,core)
    shift=shift@R*.001
    m['hair'].reshape(*guides.shape[:2],2,3)[ix]+=shift[:,:,None,:]
    guides[ix]+=shift
    return np.linalg.norm(shift,axis=2).max(initial=0)*1000.
