"""One bounded root-lift family, solved from measured witnesses.

No replacement of actual triangles, no widening of the root exception,
no relocation of the true root. The impossibility witness below concerns
the old vertex-normal plane on a fixed arclength sample, not the true skin.
"""
import numpy as np
import native_dense_contact_math as base
import native_root_transition_math as rt

def s_of(p):
    return np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]

def nearest_plane_ball_certificate(proxy,p,r):
    root=p[0].astype(float); h=proxy.query(root[None,:])
    d=proxy.positions-root;d2=(d*d).sum(axis=1);owner=int(np.argmin(d2))
    dv=proxy.positions-proxy.positions[owner];norm=np.linalg.norm(dv,axis=1);valid=norm>1.e-12
    if not h.near[0] or not np.any(valid):
        return dict(proven=False)
    duplicates_agree=np.allclose(proxy.normals[~valid],h.normal[0],rtol=0.,atol=1.e-8)
    bisector=float(np.min((d2[valid]-d2[owner])/(2.*norm[valid])))
    s0=float(2.*r[0]+1.e-6)
    # Point at arclength s0 must lie inside the root's radius-s0 ball.
    # Fixed knot two guarantees it cannot occur beyond the first 24 segments.
    root_gap=float(h.signed[0]);upper=root_gap+s0*float(np.linalg.norm(h.normal[0]))
    r_floor=float(np.min(r[:25]));dist=float(np.linalg.norm(p[24]-root))
    proven=duplicates_agree and dist>s0+1.e-7 and bisector>s0+1.e-7 and upper+1.e-7<r_floor
    return dict(proven=bool(proven),s_m=s0,voronoi_m=bisector,root_gap_m=root_gap,
        upper_gap_m=upper,physical_radius_floor_m=r_floor,
        deficit_m=r_floor-upper if proven else None)

def fixed_arc_probe(surface,proxy,p,r):
    """Additional common 1um-after-emergence test, not a new root exemption."""
    pp=p.astype(float);s=s_of(pp);start=float(2.*r[0]+1.e-6)
    distance=np.r_[start,np.linspace(start,.001,100)[1:]]
    k=np.minimum(np.searchsorted(s,distance,side="right")-1,len(s)-2)
    w=(distance-s[k])/(s[k+1]-s[k])
    points=pp[k]*(1.-w[:,None])+pp[k+1]*w[:,None]
    radius=(1.-w)*r[k]+w*r[k+1]
    q=proxy.query(points)
    proxy_bad=q.near&(q.signed<radius)
    true_gap=np.array([surface.gap(x)[1] for x in points])
    return np.array([np.count_nonzero(true_gap< -1.e-7),
        np.count_nonzero(true_gap<radius),np.count_nonzero(proxy_bad)],int)

def solve_root_lift(surface,proxy,p,r,root_normal,orig):
    p=np.asarray(p,np.float32);old=p.astype(float);src=orig.astype(float);n=root_normal.astype(float)
    s=s_of(old)
    witness=nearest_plane_ball_certificate(proxy,p,r)
    if witness["proven"]:
        return p.copy(),dict(reason="fixed_arc_proxy_impossible",witness=witness)
    # Width is derived from the local sampling scale; no amplitude sweep.
    width=3.*s[1];stop=min(float(s[24]),.012)
    u=np.clip(s/stop,0.,1.)
    basis=width*(-np.expm1(-s/width))*(1.-u*u*(3.-2.*u))**2
    basis[0]=0.;basis[24:]=0.
    cap=min(60.,rt._angle(src[1]-src[0],n)+30.)
    vf=old[1]-old[0];height=float(np.dot(vf,n))
    tang=float(np.linalg.norm(vf-height*n))
    hi=min((tang*np.tan(np.radians(cap))-height)/basis[1],
           .00075/max(basis[12],1.e-12),.008/basis.max())
    if hi<=0.:
        return p.copy(),dict(reason="departure_bound",hi=float(hi))
    lam=0.;q=p.copy()
    # Use measured nearest-plane deficits, each update monotonically increases
    # the minimal slope. Re-query real geometry after each such linearization.
    for attempt in range(3):
        dense=q.astype(float);arc=s_of(dense);required=0.;worst=None
        def take(i,u,gap,radius,normal,kind):
            nonlocal required,worst
            if gap>=radius:return
            amount=float((basis[i]*(1-u)+basis[i+1]*u)*np.dot(n,normal))
            if amount<=1.e-12:
                required=float("inf");worst=kind;return
            step=float((radius-gap+1.e-6)/amount)
            if step>required:required=step;worst=kind
        h=proxy.query(dense[:25])
        for j in range(1,25):
            if arc[j]<=2*r[0]:continue
            if h.near[j]:take(j-1,1.,h.signed[j],r[j],h.normal[j],"proxy vertex")
            normal,gap,_=surface.gap(dense[j])
            if normal is not None:take(j-1,1.,gap,r[j],normal,"triangle vertex")
        for j in range(1,25):
            for z in (.25,.5,.75):
                if arc[j-1]*(1-z)+arc[j]*z<=2*r[0]:continue
                point=dense[j-1]*(1-z)+dense[j]*z
                normal,gap,_=surface.gap(point)
                if normal is not None:take(j-1,z,gap,r[j-1]*(1-z)+r[j]*z,normal,"triangle radius")
        # Supplemental fixed arc points prevent defeating root tests merely
        # by relocating sampled positions relative to the follicle.
        ds=np.linspace(float(2.*r[0]+1.e-6),.001,100)
        k=np.minimum(np.searchsorted(arc,ds,side="right")-1,len(arc)-2)
        w=(ds-arc[k])/(arc[k+1]-arc[k])
        points=dense[k]*(1.-w[:,None])+dense[k+1]*w[:,None];rd=r[k]*(1.-w)+r[k+1]*w
        hh=proxy.query(points)
        for j in range(len(ds)):
            if hh.near[j]:take(k[j],w[j],hh.signed[j],rd[j],hh.normal[j],"fixed arc proxy")
            nn,gap,_=surface.gap(points[j])
            if nn is not None:take(k[j],w[j],gap,rd[j],nn,"fixed arc triangle")
        if required==0.:
            physical=base.inspect(surface,proxy,q[:25],r[:25],n,False)[0]
            extra=fixed_arc_probe(surface,proxy,q,r)
            if not physical.any() and not extra.any():
                return q,dict(reason="accepted",slope=lam,hi=hi,iterations=attempt)
            return p.copy(),dict(reason="remaining_non_plane_event",sampled=physical.tolist(),fixed=extra.tolist())
        lo=lam+required
        if lo>hi or not np.isfinite(lo):
            return p.copy(),dict(reason="family_departure_upper_exceeded",lo=float(lo),hi=float(hi),worst=worst)
        q=(old+n[None,:]*(lo*basis[:,None])).astype(np.float32)
        q[0]=p[0];q[24:]=p[24:]
        ok,*stats=rt.assess_shape(src,q.astype(float),n,True)
        if not ok:
            return p.copy(),dict(reason="shape_bound",lo=float(lo),hi=float(hi),stats=stats,worst=worst)
        lam=lo
    physical=base.inspect(surface,proxy,q[:25],r[:25],n,False)[0]
    extra=fixed_arc_probe(surface,proxy,q,r)
    if not physical.any() and not extra.any():return q,dict(reason="accepted",hi=hi,slope=lam,iterations=3)
    return p.copy(),dict(reason="residual_after_3_witness_updates",sampled=physical.tolist(),fixed=extra.tolist(),slope=lam,hi=hi)

def all_possible_nearest_planes(proxy, root, r0, radius_floor, fixed_second_distance):
    """Conservative Voronoi-ball support bound, including nearest-vertex changes.

    For any actual nearest vertex j in B(root,s), it must be at least as near
    as the root owner i. Thus its i/j bisector must intersect that ball.
    Include all vertices satisfying this necessary condition, even vertices
    whose full Voronoi cells cannot actually reach the ball. For each such
    plane, g_j(root)+s*||n_j|| upper-bounds its support anywhere in the ball.
    No ray, tangent, orientation or curve shape assumption is needed.
    """
    p=np.asarray(root,np.float64)
    s=float(2.*r0+1.e-6)
    d=proxy.positions-p;d2=(d*d).sum(1);i=int(np.argmin(d2))
    dv=np.linalg.norm(proxy.positions-proxy.positions[i],axis=1)
    possible=(dv<=1.e-12)|((d2-d2[i])<=2.*s*dv+1.e-10)
    # Extra margin in the candidate set errs toward including more planes.
    vv=proxy.positions[possible];nn=proxy.normals[possible]
    gaps=((p-vv)*nn).sum(1)
    upper=gaps+s*np.linalg.norm(nn,axis=1)
    valid=(len(upper)>0 and fixed_second_distance>s+1.e-7
           and float(np.max(np.sqrt(((p-vv)**2).sum(1))))+s<.024)
    cap=float(upper.max())
    return dict(proven=bool(valid and cap+1.e-7<radius_floor),possible_planes=int(possible.sum()),
        s_m=s,upper_gap_m=cap,radius_floor_m=float(radius_floor),deficit_m=float(radius_floor-cap))
