"""Pure diagnostics for the same fixed native strands and fixed opening.

No geometry, diameter, radius, body, bind, steering, or production change.
No rim absence is inferred from a missing witness.
"""
import numpy as np
from .hair_follicle_opening_research import TOP_RADIUS,LOW_RADIUS,DEPTH,SEGMENTS,cross2

def unit(x):
    l=float(np.linalg.norm(x))
    if l<=1.e-12 or not np.isfinite(l):raise ValueError("Degenerate vector; HOLD")
    return np.asarray(x,dtype=np.float64)/l

def angle(a,b):
    return float(np.degrees(np.arctan2(np.linalg.norm(np.cross(a,b)),np.dot(a,b))))

def _frame(p,r,opening):
    p=np.asarray(p,np.float64);r=np.asarray(r,np.float64)
    if p.ndim!=2 or p.shape[1]!=3 or len(p)<2 or r.shape!=(len(p),) or not np.isfinite(p).all() or not np.isfinite(r).all() or np.any(r<=0):
        raise ValueError("Invalid finite native input; HOLD")
    d=p[1]-p[0];L=float(np.linalg.norm(d));t=unit(d)
    n=opening.normal;c=opening.center;k=float(np.dot(t,n));Hvec=t-k*n;H=float(np.linalg.norm(Hvec))
    if L<=1.e-8 or k<=0. or H<=1.e-8:raise ValueError("Outside oblique outward first-span diagnostic scope; HOLD")
    forward=Hvec/H;cross=unit(np.cross(n,forward));slope=float((r[1]-r[0])/L)
    return dict(p0=p[0],r0=float(r[0]),r1=float(r[1]),L=L,t=t,k=k,H=H,n=n,c=c,forward=forward,cross=cross,slope=slope)

def finite_disk_footprint(points,radii,opening):
    """Exact extents of the first linear/conical span intersected by face plane."""
    f=_frame(points,radii,opening);p=f["p0"];c=f["c"];n=f["n"];k=f["k"];H=f["H"];r=f["r0"];sl=f["slope"];L=f["L"]
    z=float(np.dot(p-c,n));u=float(np.dot(p-c,f["forward"]));v=float(np.dot(p-c,f["cross"]))
    dlo=k+sl*H;dhi=k-sl*H
    if min(dlo,dhi)<=0.:raise ValueError("Unexpected taper/angle inequality; HOLD")
    lo=max(0.,(-r*H-z)/dlo);hi=min(L,(r*H-z)/dhi)
    if hi<lo:raise ValueError("Empty first-span plane footprint; HOLD")
    def mid(s):return u+(s+z*k)/H
    # Half-width squared = radius(s)^2 - (z+k*s)^2/H^2.
    a=sl*sl-(k/H)**2;b=2.*(r*sl-z*k/(H*H));d=r*r-(z/H)**2
    choices=[lo,hi]
    if a<0. and lo< -b/(2.*a)<hi:choices.append(-b/(2.*a))
    half2=max(a*s*s+b*s+d for s in choices)
    if half2<0.:
        raise ValueError("Invalid footprint width; HOLD")
    half=float(np.sqrt(half2))
    return dict(first_span_length_um=L*1e6,departure_angle_deg=float(np.degrees(np.arcsin(np.clip(k,-1.,1.)))),
       occupied_arc_um=[lo*1e6,hi*1e6],forward_interval_um=[mid(lo)*1e6,mid(hi)*1e6],
       cross_interval_um=[(v-half)*1e6,(v+half)*1e6],infinite_axis_ellipse_half_length_um=r/k*1e6,
       radius_um=r*1e6,source_root_signed_um=z*1e6)

def _rim_polygon(opening):
    theta=np.arange(SEGMENTS)*2.*np.pi/SEGMENTS
    return TOP_RADIUS*np.column_stack((np.cos(theta),np.sin(theta)))

def _point_test(x,f,guard):
    p=f["p0"];t=f["t"];s=float(np.dot(x-p,t));L=f["L"]
    # Finite oriented disks occupy only 0<=s<=L, not spherical endcaps.
    if s< -guard or s>L+guard:
        return dict(tag="outside_first_span",arc_um=s*1e6,disk_inside_margin_um=None)
    if s<=guard or s>=L-guard:
        return dict(tag="uncertain_domain",arc_um=s*1e6,disk_inside_margin_um=None)
    q=x-p-s*t;radius=f["r0"]+s*f["slope"];margin=radius-float(np.linalg.norm(q))
    return dict(tag="definite" if margin>guard else "clear_at_point" if margin< -guard else "uncertain",
       arc_um=s*1e6,disk_inside_margin_um=margin*1e6,disk_radius_um=radius*1e6)

def rim_direction_points(source,opening,points,radii,source_vertex_normals,guard):
    f=_frame(points,radii,opening);ring=_rim_polygon(opening);ed=np.roll(ring,-1,axis=0)-ring
    c=f["c"];n=f["n"];vnorm=np.asarray(source_vertex_normals,np.float64)
    if vnorm.shape!=(3,3) or not np.isfinite(vnorm).all():raise ValueError("Invalid smooth normals")
    tri=(np.asarray(source,np.float64)-c)@opening.basis.T
    matrix=np.stack((tri[1]-tri[0],tri[2]-tri[0]),axis=1)
    results={}
    for name,di in (("forward",f["forward"]),("backward",-f["forward"]),("cross_left",f["cross"]),("cross_right",-f["cross"])):
        d=di@opening.basis.T
        den=cross2(ed,d);const=cross2(ed,-ring);eligible=den<0.
        if not np.any(eligible):raise ValueError("Invalid aperture polygon ray")
        bounds=np.where(eligible,const/np.where(eligible,-den,1.),np.inf)
        i=int(np.argmin(bounds));limit=float(bounds[i]);local=limit*d;x=c+local@opening.basis
        if abs(float(cross2(ed[i],local-ring[i])))>1.e-16:raise ValueError("Rim point not on actual polygon segment; HOLD")
        result=_point_test(x,f,guard)
        b=np.linalg.solve(matrix,local-tri[0]);weights=np.array([1.-b.sum(),b[0],b[1]])
        if np.any(weights<0.):raise ValueError("Aperture exceeded actual source triangle; HOLD")
        smooth=unit(weights@vnorm)
        result.update(rim_distance_um=limit*1e6,edge_index=i,plane_height_nm=float(np.dot(x-c,n))*1e9,
          smooth_vs_geometric_deg=angle(smooth,n),departure_using_shading_normal_deg=float(np.degrees(np.arcsin(np.clip(np.dot(f["t"],smooth),-1.,1.)))))
        results[name]=result
    return results

def rim_edges_first_span(opening,points,radii,guard):
    """Finite straight-segment vs every entire actual polygon rim edge.

    The perpendicular-distance squared minus the linear disk-radius squared
    is a quadratic over each rim edge after clipping to valid axis extent.
    Report definite witnesses only, not a general curved-rim clearance.
    """
    f=_frame(points,radii,opening);ring=opening.center+_rim_polygon(opening)@opening.basis
    p=f["p0"];t=f["t"];L=f["L"];r=f["r0"];sl=f["slope"]
    records=[]
    for i,(a,b) in enumerate(zip(ring,np.roll(ring,-1,axis=0))):
        d=b-a;s0=float(np.dot(a-p,t));ds=float(np.dot(d,t));s1=s0+ds
        if max(s0,s1)<-guard or min(s0,s1)>L+guard:
            records.append(dict(edge=i,tag="outside_first_span"));continue
        if abs(ds)<1.e-15:
            if not 0.<=s0<=L:
                records.append(dict(edge=i,tag="uncertain_domain"));continue
            lo=0.;hi=1.
        else:
            xa=-s0/ds;xb=(L-s0)/ds
            lo=max(0.,min(xa,xb));hi=min(1.,max(xa,xb))
            if hi<lo:
                records.append(dict(edge=i,tag="uncertain_domain"));continue
        a0=a-p-s0*t;a1=d-ds*t
        r0=r+sl*s0;r1=sl*ds
        A=float(np.dot(a1,a1)-r1*r1);B=float(2.*(np.dot(a0,a1)-r0*r1));C=float(np.dot(a0,a0)-r0*r0)
        choices=[lo,hi]
        if A>0. and lo< -B/(2.*A)<hi:choices.append(-B/(2.*A))
        z=min(choices,key=lambda j:A*j*j+B*j+C);x=a+z*d
        qmin=float(A*z*z+B*z+C)
        pt=_point_test(x,f,guard)
        if pt["tag"]=="definite":tag="definite"
        # Q is distance^2-radius^2. This conservative positive threshold
        # bounds radial distance from the radius envelope on the whole edge.
        elif qmin>guard*(2.*max(f["r0"],f["r1"])+guard)+1.e-18:tag="clear_relative_first_span"
        else:tag="uncertain"
        records.append(dict(edge=i,tag=tag,witness_side="forward" if np.dot(x-f["c"],f["forward"])>0. else "backward",
           qmin_um2=qmin*1e12,edge_parameter=z,**{k:v for k,v in pt.items() if k!="tag"}))
    return records
