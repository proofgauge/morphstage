"""Finite-radius continuous linear-span proof on actual posed head triangles.

Only dense explicit POLY output has this exact span geometry. Each shaft
radius interpolates linearly, verified from Blender evaluation. Geometry
is in metres, stored float32 then promoted to float64. A 0.1um uncertainty
band is conservative: near-touch remains unresolved, never accepted.
"""
import numpy as np

EPS=1.e-7
PARAM_EPS=1.e-9

def at_arc(p,r,arc):
    ds=np.linalg.norm(np.diff(p,axis=0),axis=1)
    s=np.r_[0.,np.cumsum(ds)]
    j=min(int(np.searchsorted(s,arc,side="right")-1),len(s)-2)
    u=(arc-s[j])/ds[j]
    return p[j]*(1.-u)+p[j+1]*u,r[j]*(1.-u)+r[j+1]*u,j

def restrict(lo,hi,c,d):
    """Intersect each t interval with c+d*t >= 0."""
    nz=np.abs(d)>1.e-15
    k=np.divide(-c,d,out=np.zeros_like(c),where=nz)
    lo=np.where(nz&(d>0),np.maximum(lo,k),lo)
    hi=np.where(nz&(d<0),np.minimum(hi,k),hi)
    hi=np.where(~nz&(c<0.),-1.,hi)
    return lo,hi

def feature_min(a,b,lo,hi,r0,dr):
    """Exactly minimize ||a+t*b|| - (r0+t*dr) on each affine feature interval."""
    valid=lo<=hi
    lo,hi=np.clip(lo,0.,1.),np.clip(hi,0.,1.)
    aa=(b*b).sum(axis=1);ab=(a*b).sum(axis=1)
    t0=np.divide(-ab,aa,out=lo.copy(),where=aa>1.e-24)
    rho=np.linalg.norm(a+b*t0[:,None],axis=1)
    root=np.sqrt(aa*np.maximum(aa-dr*dr,0.))
    stationary=t0+np.divide(dr*rho,root,out=np.zeros_like(t0),where=root>1.e-24)
    stationary=np.clip(stationary,lo,hi)
    stationary=np.where(np.abs(dr)<np.sqrt(aa),stationary,lo)
    t=np.column_stack((lo,hi,stationary))
    delta=a[:,None,:]+b[:,None,:]*t[:,:,None]
    gap=np.linalg.norm(delta,axis=2)-r0-dr*t
    ix=np.argmin(gap,axis=1);row=np.arange(len(a))
    return np.where(valid,gap[row,ix],np.inf),t[row,ix]

def feature_clearance(tri,p,q,r0,r1,*,expand=PARAM_EPS):
    """Min clearance and its t per triangle, enumerating feasible feature projections.

    The closest point to a nondegenerate triangle lies on a vertex or is the
    perpendicular projection to an edge interior or face interior. We minimize
    all such features over the complete line span. Slightly extending edge/face
    parameter intervals is conservative for a SAFE result.
    """
    n=len(tri)
    d=q-p;dr=float(r1-r0)
    zero=np.zeros(n);one=np.ones(n)
    best=np.full(n,np.inf);times=np.zeros(n)
    def merge(a,b,l,h):
        gap,t=feature_min(a,b,l,h,r0,dr)
        pick=gap<best;best[pick]=gap[pick];times[pick]=t[pick]
    b=np.broadcast_to(d,(n,3))
    for i in range(3):
        merge(p-tri[:,i],b,zero,one)
    for i,j in ((0,1),(1,2),(2,0)):
        a=p-tri[:,i];e=tri[:,j]-tri[:,i];den=(e*e).sum(1)
        nz=den>1.e-24
        c=np.divide((a*e).sum(1),den,out=zero.copy(),where=nz)
        k=np.divide((b*e).sum(1),den,out=zero.copy(),where=nz)
        low,high=restrict(zero,one,c+expand,k)
        low,high=restrict(low,high,1.+expand-c,-k)
        high=np.where(nz,high,-1.)
        merge(a-e*c[:,None],b-e*k[:,None],low,high)
    a=p-tri[:,0];ab=tri[:,1]-tri[:,0];ac=tri[:,2]-tri[:,0]
    normal=np.cross(ab,ac);norm2=(normal*normal).sum(1)
    nz=norm2>1.e-28
    # Degenerate/sliver near the numeric area limit cannot certify a pass.
    unit=np.divide(normal,np.sqrt(norm2)[:,None],out=np.zeros_like(normal),where=nz[:,None])
    def coord(x):
        u=np.divide((np.cross(x,ac)*normal).sum(1),norm2,out=zero.copy(),where=nz)
        v=np.divide((np.cross(ab,x)*normal).sum(1),norm2,out=zero.copy(),where=nz)
        return u,v
    u0,v0=coord(a);u1,v1=coord(b)
    low,high=restrict(zero,one,u0+expand,u1)
    low,high=restrict(low,high,v0+expand,v1)
    low,high=restrict(low,high,1.+expand-u0-v0,-u1-v1)
    high=np.where(nz,high,-1.)
    merge(unit*(a*unit).sum(1)[:,None],unit*(b*unit).sum(1)[:,None],low,high)
    return best,times,~nz

class ActualTriangles:
    def __init__(self,asset,posed):
        mask=np.asarray(asset["masks"]["skin"],bool)&np.asarray(asset["masks"]["head"],bool)
        f=np.asarray(asset["indices"],np.int64).reshape(-1,3)
        self.faces=f[mask[f].all(1)]
        self.tri=np.asarray(posed,np.float64)[self.faces]
        self.lo=self.tri.min(1);self.hi=self.tri.max(1)
    def span(self,p,q,r0,r1):
        # Any excluded triangle is farther than max(radius)+EPS along at
        # least one Cartesian axis, throughout the entire line span.
        R=max(r0,r1)+EPS
        m=np.minimum(p,q)-R;M=np.maximum(p,q)+R
        ids=np.flatnonzero(np.all((self.lo<=M)&(self.hi>=m),axis=1))
        if len(ids)==0:return "safe",None,None
        T=self.tri[ids]
        lower,t,degenerate=feature_clearance(T,p,q,r0,r1)
        k=int(np.argmin(lower));at=float(t[k]);x=p+(q-p)*at;r=r0+(r1-r0)*at
        # Independently compute true point-to-finite-triangle distance at the
        # minimizing t using closed/clamped edges and a valid face projection.
        a,b,c=T[k];ab,ac=b-a,c-a;n=np.cross(ab,ac);nn=float(np.dot(n,n))
        dist=min(float(np.linalg.norm(x-y)) for y in T[k])
        for a1,b1 in ((a,b),(b,c),(c,a)):
            e=b1-a1;ell=float(np.dot(e,e))
            if ell>1.e-24:
                u=np.clip(np.dot(x-a1,e)/ell,0.,1.)
                dist=min(dist,float(np.linalg.norm(x-a1-u*e)))
        if nn>1.e-28:
            z=x-a
            u=float(np.dot(np.cross(z,ac),n)/nn);v=float(np.dot(np.cross(ab,z),n)/nn)
            if u>=0. and v>=0. and u+v<=1.:
                dist=min(dist,float(abs(np.dot(z,n))/np.sqrt(nn)))
        actual=dist-r
        if actual< -EPS:return "collision",at,actual
        if np.any(degenerate) or lower[k]<=EPS:return "uncertain",at,float(lower[k])
        return "safe",at,float(lower[k])

    def root_hits(self,p,q):
        # Exact float64 oriented line/triangle intersections over the complete
        # first stored segment, including the legacy root-ray exclusion zone.
        # A near-boundary numerical ambiguity is separately returned.
        m=np.minimum(p,q)-EPS;M=np.maximum(p,q)+EPS
        ids=np.flatnonzero(np.all((self.lo<=M)&(self.hi>=m),axis=1))
        T=self.tri[ids];ab=T[:,1]-T[:,0];ac=T[:,2]-T[:,0]
        n=np.cross(ab,ac);nn=(n*n).sum(1)
        d=q-p;den=n@d;num=((T[:,0]-p)*n).sum(1)
        ok=(nn>1.e-28)&(np.abs(den)>1.e-20)
        t=np.divide(num,den,out=np.zeros_like(den),where=ok)
        x=p+d*t[:,None]-T[:,0]
        u=np.divide((np.cross(x,ac)*n).sum(1),nn,out=np.zeros_like(nn),where=ok)
        v=np.divide((np.cross(ab,x)*n).sum(1),nn,out=np.zeros_like(nn),where=ok)
        hit=ok&(t>=0.)&(t<=1.)&(u>=0.)&(v>=0.)&(u+v<=1.)
        out=[]
        for k in np.flatnonzero(hit):
            out.append((int(ids[k]),float(t[k]),bool(den[k]>0.),float(min(u[k],v[k],1.-u[k]-v[k]))))
        return out

def inspect_continuous(triangles,proxy_surface,p,r,root_face,root_normal):
    p=p.astype(float);r=r.astype(float)
    ds=np.linalg.norm(np.diff(p,axis=0),axis=1);arc=np.r_[0.,np.cumsum(ds)]
    if np.any(ds<=1.e-8):raise ValueError("Collapsed evaluated native centreline")
    root_margin=float(2.*r[0])
    # Radius is only exempt at <=2r; every other span starts *exactly* at the
    # boundary, using continuity from above. No larger exclusion.
    radius_counts=np.zeros(3,int);prox=np.zeros(3,int);middle=np.zeros(3,int)
    first_bad=None;worst=None;bad_source=[]
    names={"safe":0,"uncertain":1,"collision":2}
    hits=triangles.root_hits(p[0],p[1])
    root_rounding=[];root_unexpected=[]
    for face,t,outbound,bary_margin in hits:
        s=float(t*ds[0]);same=set(triangles.faces[face])==set(root_face)
        # Do not count numerical root-plane rounding as a physical PASS.
        # Report it in addition to the existing root-coordinate gate.
        if same and s<=5.e-7 and outbound:
            root_rounding.append(s)
        else:root_unexpected.append((s,same,outbound,bary_margin))
    outside_neg=0;centers_uncertain=0;center_collisions=0;min_signed=float("inf")
    # Existing root-ray segment starts at 10um. Check its full span here too;
    # exact sub-10um root hits are separately recorded above.
    if ds[0]>1.e-5:
        firsttag,_,_=triangles.span(p[0]+(p[1]-p[0])*(1.e-5/ds[0]),p[1],0.,0.)
        centers_uncertain+=firsttag!="safe"
    # Near the actually attached root, any triangle other than its declared
    # source face that cannot be separated by EPS is independently uncertain.
    minp=np.minimum(p[0],p[1])-EPS;maxp=np.maximum(p[0],p[1])+EPS
    ids=np.flatnonzero(np.all((triangles.lo<=maxp)&(triangles.hi>=minp),axis=1))
    other=[k for k in ids if set(triangles.faces[k])!=set(root_face)]
    if other:
        clear,_,degen=feature_clearance(triangles.tri[other],p[0],p[1],0.,0.)
        centers_uncertain+=int(np.any(degen)|(np.min(clear)<=EPS))
    for j in range(1,len(p)):
        n,g,_=proxy_surface.gap(p[j]);min_signed=min(min_signed,g)
        outside_neg+=int(g< -1.e-7)
        # A radius-zero exact triangle-distance test on all non-first spans.
        # Contact/tangent within EPS means uncertainty; after-root intersection
        # is not silently assumed absent because control signs are positive.
        if j>1:
            tag,_,_=triangles.span(p[j-1],p[j],0.,0.)
            centers_uncertain+=tag!="safe"
            if triangles.root_hits(p[j-1],p[j]):center_collisions+=1
        if arc[j]<=root_margin:continue
        u=max(0.,(root_margin-arc[j-1])/ds[j-1])
        u=min(u,1.);point=p[j-1]*(1.-u)+p[j]*u;radius=r[j-1]*(1.-u)+r[j]*u
        tag,t,gap=triangles.span(point,p[j],radius,r[j]);k=names[tag]
        radius_counts[k]+=1
        if tag!="safe":
            s=float(arc[j-1]+(u+(1.-u)*(0. if t is None else t))*ds[j-1])
            (prox if s<.001 else middle)[k]+=1
            current=(s,gap,j,tag)
            if first_bad is None:first_bad=current
            if worst is None or (gap is not None and gap<worst[1]):worst=current
    return dict(radius_spans=radius_counts.tolist(),prox_events=prox.tolist(),mid_events=middle.tolist(),
        root_storage_crossings_um=[x*1.e6 for x in root_rounding],
        root_other_hits=[list(x) for x in root_unexpected],negative_dense_signed=outside_neg,
        centerline_uncertain=centers_uncertain,centerline_intersection_spans=center_collisions,
        centerline_min_signed_m=min_signed if np.isfinite(min_signed) else None,
        first_bad=first_bad,worst=worst,source_departure_dot=float(np.dot(p[1]-p[0],root_normal)))
