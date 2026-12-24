"""Finite-radius continuous linear-span proof on actual posed head triangles.

Only dense explicit POLY output has this exact span geometry. Each shaft
radius interpolates linearly, verified from Blender evaluation. Geometry
is in metres, stored float32 then promoted to float64. A 0.1um uncertainty
band plus a separate numeric guard is conservative: near-touch remains unresolved, never accepted.
"""
import numpy as np
from fractions import Fraction

EPS=1.e-7
PARAM_EPS=1.e-9
NUMERIC_MARGIN_M=1.e-9  # exact-band roundoff is HOLD, never a SAFE margin
MAX_COORD_M=1.e5  # same explicit magnitude guard as the existing scalp input


def numeric_margin(*xs):
    return max(NUMERIC_MARGIN_M,64.*np.finfo(np.float64).eps*max(1.,*[float(np.max(np.abs(x))) for x in xs if np.size(x)]))


def checked_span(p,q,r0,r1):
    p,q=np.asarray(p,np.float64),np.asarray(q,np.float64)
    a=np.asarray((r0,r1),np.float64)
    if p.shape!=(3,) or q.shape!=(3,) or a.shape!=(2,) or not np.isfinite(p).all() or not np.isfinite(q).all() or not np.isfinite(a).all() or np.any(a<0.) or np.max(np.abs(p))>MAX_COORD_M or np.max(np.abs(q))>MAX_COORD_M or np.max(a)>MAX_COORD_M:
        raise ValueError("Invalid finite segment/radius; contact verdict HOLD")
    return p,q,float(a[0]),float(a[1])


def exact_plane_side(p,tri):
    """Exact oriented determinant sign for the stored binary float coordinates.

    Only source-root adjudication needs this rational fallback, not the
    millions of ordinary distance queries. No epsilon classifies a positive
    root crossing as an allowed zero-distance attachment.
    """
    def sub(x,y):return [a-b for a,b in zip(x,y)]
    pts=[[Fraction(float(a)) for a in v] for v in np.vstack((tri,p))]
    e=sub(pts[1],pts[0]);f=sub(pts[2],pts[0]);q=sub(pts[3],pts[0])
    n=[e[1]*f[2]-e[2]*f[1],e[2]*f[0]-e[0]*f[2],e[0]*f[1]-e[1]*f[0]]
    return sum(x*y for x,y in zip(q,n))


def source_root_status(p,q,tri):
    ab,ac=tri[1]-tri[0],tri[2]-tri[0]
    n=np.cross(ab,ac);norm=float(np.linalg.norm(n))
    edge=max(float(np.dot(ab,ab)),float(np.dot(ac,ac)),float(np.dot(ac-ab,ac-ab)))
    if norm<=1.e-14 or norm<edge*1.e-8:
        return "degenerate_source_triangle",None
    nn=n/norm;z=p-tri[0]
    u=float(np.dot(np.cross(z,ac),n)/(norm*norm))
    v=float(np.dot(np.cross(ab,z),n)/(norm*norm))
    if u<-PARAM_EPS or v<-PARAM_EPS or u+v>1.+PARAM_EPS:
        return "root_projection_outside_declared_face",None
    s0=exact_plane_side(p,tri);s1=exact_plane_side(q,tri)
    rise=float(np.dot(q-p,nn))
    if s0<0 and s1>0:
        # Includes a root rounding crossing no matter how tiny. An actual
        # source-plane crossing at arc>0 is never labeled exact t=0 contact.
        length=float(np.linalg.norm(q-p));t=float(-s0/(s1-s0))
        z=(p+(q-p)*t)-tri[0]
        u=float(np.dot(np.cross(z,ac),n)/(norm*norm))
        v=float(np.dot(np.cross(ab,z),n)/(norm*norm))
        if u<0. or v<0. or u+v>1.:
            return "source_inside_leaves_face_uncertain",None
        return "source_inside_then_out",length*t
    if s0<0:return "source_starts_inside",None
    if s1<=s0 or rise<=numeric_margin(p,q,tri):
        return "source_tangent_inward_or_near_parallel",None
    # Exact source attachment (s0==0) followed by strictly outward departure,
    # or a source root represented infinitesimally outside the face. The
    # separate canonical barycentric-root coordinate gate remains mandatory.
    return "outward",None

def at_arc(p,r,arc):
    p=np.asarray(p,np.float64);r=np.asarray(r,np.float64)
    if p.ndim!=2 or p.shape[1]!=3 or len(p)<2 or r.shape!=(len(p),) or not np.isfinite(p).all() or not np.isfinite(r).all() or np.any(r<0.) or not np.isfinite(arc) or arc<0. or np.max(np.abs(p))>MAX_COORD_M or np.max(r)>MAX_COORD_M:
        raise ValueError("Invalid finite arc path")
    ds=np.linalg.norm(np.diff(p,axis=0),axis=1)
    s=np.r_[0.,np.cumsum(ds)]
    if np.any(ds<=0.) or arc>s[-1]:raise ValueError("Invalid requested arc extent or collapsed span")
    j=min(int(np.searchsorted(s,arc,side="right")-1),len(s)-2)
    u=(arc-s[j])/ds[j]
    return p[j]*(1.-u)+p[j+1]*u,r[j]*(1.-u)+r[j+1]*u,j

def restrict(lo,hi,c,d):
    """Intersect each t interval with c+d*t >= 0."""
    nz=d!=0.
    with np.errstate(over="ignore"):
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
    p,q,r0,r1=checked_span(p,q,r0,r1)
    tri=np.asarray(tri,np.float64)
    if tri.ndim!=3 or tri.shape[1:]!=(3,3) or len(tri)==0 or not np.isfinite(tri).all() or np.max(np.abs(tri))>MAX_COORD_M or not np.isfinite(expand) or expand<0.:
        raise ValueError("Invalid finite triangle batch; HOLD")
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
    edge_max=np.maximum.reduce([(ab*ab).sum(1),(ac*ac).sum(1),((ac-ab)**2).sum(1)])
    nz=(norm2>1.e-28)&(np.sqrt(norm2)>edge_max*1.e-8)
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
        posed=np.asarray(posed,np.float64)
        if posed.ndim!=2 or posed.shape[1]!=3 or not len(posed) or not np.isfinite(posed).all() or np.max(np.abs(posed))>MAX_COORD_M:
            raise ValueError("Invalid finite posed vertices; HOLD")
        skin,head=(np.asarray(asset["masks"][x]) for x in ("skin","head"))
        if any(x.shape!=(len(posed),) or not np.all((x==0)|(x==1)) for x in (skin,head)):
            raise ValueError("Invalid head/skin masks; HOLD")
        mask=skin.astype(bool)&head.astype(bool)
        raw=np.asarray(asset["indices"])
        if raw.dtype.kind not in "iu" or raw.size%3 or np.any(raw<0) or np.any(raw>=len(posed)):
            raise ValueError("Invalid actual triangle indices; HOLD")
        f=raw.astype(np.int64).reshape(-1,3)
        self.faces=f[mask[f].all(1)]
        if not len(self.faces):raise ValueError("Actual head skin has no triangles; HOLD")
        self.tri=posed[self.faces]
        self.numeric_margin=numeric_margin(posed)
        self.face_map={}
        for k,face in enumerate(self.faces):
            self.face_map.setdefault(tuple(sorted(int(i) for i in face)),[]).append(k)
        self.lo=self.tri.min(1);self.hi=self.tri.max(1)
    def span(self,p,q,r0,r1):
        # Any excluded triangle is farther than max(radius)+EPS along at
        # least one Cartesian axis, throughout the entire line span.
        p,q,r0,r1=checked_span(p,q,r0,r1)
        guard=EPS+max(self.numeric_margin,numeric_margin(p,q))
        R=max(r0,r1)+guard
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
        edge=np.maximum.reduce([np.dot(ab,ab),np.dot(ac,ac),np.dot(ac-ab,ac-ab)])
        if nn>1.e-28 and np.sqrt(nn)>edge*1.e-8:
            z=x-a
            u=float(np.dot(np.cross(z,ac),n)/nn);v=float(np.dot(np.cross(ab,z),n)/nn)
            if u>=0. and v>=0. and u+v<=1.:
                dist=min(dist,float(abs(np.dot(z,n))/np.sqrt(nn)))
        actual=dist-r
        if actual< -guard:return "collision",at,actual
        if np.any(degenerate) or lower[k]<=guard:return "uncertain",at,float(lower[k])
        return "safe",at,float(lower[k])

    def root_hits(self,p,q):
        # Exact float64 oriented line/triangle intersections over the complete
        # first stored segment, including the legacy root-ray exclusion zone.
        # A near-boundary numerical ambiguity is separately returned.
        p,q,_,_=checked_span(p,q,0.,0.)
        guard=EPS+max(self.numeric_margin,numeric_margin(p,q))
        m=np.minimum(p,q)-guard;M=np.maximum(p,q)+guard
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
    p=np.asarray(p,np.float64);r=np.asarray(r,np.float64);root_normal=np.asarray(root_normal,np.float64)
    if p.ndim!=2 or p.shape[1]!=3 or len(p)<2 or r.shape!=(len(p),) or root_normal.shape!=(3,) or not np.isfinite(p).all() or not np.isfinite(r).all() or np.any(r<=0.) or not np.isfinite(root_normal).all() or np.linalg.norm(root_normal)<.5 or np.max(np.abs(p))>MAX_COORD_M or np.max(r)>MAX_COORD_M:
        raise ValueError("Invalid finite native audit input; HOLD")
    ds=np.linalg.norm(np.diff(p,axis=0),axis=1);arc=np.r_[0.,np.cumsum(ds)]
    if np.any(ds<=1.e-8):raise ValueError("Collapsed evaluated native centreline")
    root_margin=float(2.*r[0])
    # Radius is only exempt at <=2r; every other span starts *exactly* at the
    # boundary, using continuity from above. No larger exclusion.
    radius_counts=np.zeros(3,int);prox=np.zeros(3,int);middle=np.zeros(3,int)
    first_bad=None;worst=None
    names={"safe":0,"uncertain":1,"collision":2}
    key=tuple(sorted(int(k) for k in root_face))
    if key not in triangles.face_map or len(triangles.face_map[key])!=1:
        raise ValueError("Missing or ambiguous declared actual root face; HOLD")
    source=triangles.tri[triangles.face_map[key][0]]
    normal=np.cross(source[1]-source[0],source[2]-source[0])
    cos=float(np.dot(normal,root_normal))/max(np.linalg.norm(normal)*np.linalg.norm(root_normal),1.e-30)
    if cos<.999:
        raise ValueError("Source face and supplied root normal disagree; HOLD")
    source_status,root_cross=source_root_status(p[0],p[1],source)
    root_rounding=[];root_unexpected=[]
    if root_cross is not None:
        if root_cross<=5.e-7:root_rounding.append(root_cross)
        else:root_unexpected.append((root_cross,True,True,None))
    hits=triangles.root_hits(p[0],p[1])
    for face,t,outbound,bary_margin in hits:
        same=set(triangles.faces[face])==set(root_face)
        # Source-plane events are independently resolved by exact signed
        # determinants. Only exact t=0 source contact followed by outward
        # motion is permitted; no generic root-hit skip.
        if not same:root_unexpected.append((float(t*ds[0]),False,outbound,bary_margin))
    outside_neg=0;centers_uncertain=int(source_status!="outward");center_collisions=0;min_signed=float("inf")
    guard=EPS+max(triangles.numeric_margin,numeric_margin(p))
    # Full first segment, even if shorter than the old 10um ray offset:
    # exact source-plane adjudication above and continuous distance to every
    # other candidate triangle, including coplanar or degenerate ones.
    minp=np.minimum(p[0],p[1])-guard;maxp=np.maximum(p[0],p[1])+guard
    ids=np.flatnonzero(np.all((triangles.lo<=maxp)&(triangles.hi>=minp),axis=1))
    other=[k for k in ids if set(triangles.faces[k])!=set(root_face)]
    if other:
        clear,_,degen=feature_clearance(triangles.tri[other],p[0],p[1],0.,0.)
        centers_uncertain+=int(np.any(degen)|(np.min(clear)<=guard))
    for j in range(1,len(p)):
        n,g,_=proxy_surface.gap(p[j])
        if np.isnan(g) or np.isneginf(g) or (n is not None and not np.isfinite(n).all()):
            raise ValueError("Invalid signed triangle witness; HOLD")
        min_signed=min(min_signed,g)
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
        root_other_hits=[list(x) for x in root_unexpected],root_source_status=source_status,negative_dense_signed=outside_neg,
        centerline_uncertain=centers_uncertain,centerline_intersection_spans=center_collisions,
        centerline_min_signed_m=min_signed if np.isfinite(min_signed) else None,
        first_bad=first_bad,worst=worst,source_departure_dot=float(np.dot(p[1]-p[0],root_normal)))


def continuous_hold(result):
    """One fail-closed verdict; observed root rounding is not silently excluded."""
    return bool(result["radius_spans"][1] or result["radius_spans"][2] or result["root_source_status"]!="outward" or result["root_storage_crossings_um"] or result["root_other_hits"] or result["centerline_intersection_spans"] or result["centerline_uncertain"] or result["negative_dense_signed"] or result["source_departure_dot"]<=0.)
