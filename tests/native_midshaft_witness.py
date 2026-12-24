"""One witness-constrained midshaft bump, source knots and root unchanged.

This is an isolated finite-triangle geometry hypothesis for the three
actual nonproximal failure rows. No old proxy, root or user control change.
"""
import numpy as np
import native_dense_contact_math as base
import native_root_transition_math as shape
import native_source_emergence as emergence
import native_continuous_clearance as continuous

TARGET_MARGIN_M=1.e-6

def witnesses(triangles,surface,p,r):
    """Locate actual finite-span and signed real-face contacts, not old vertex proxy."""
    p=np.asarray(p,np.float64);r=np.asarray(r,np.float64)
    arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    result=[]
    pad=continuous.EPS+continuous.numeric_margin(p)+TARGET_MARGIN_M
    def add(k,t,kind,euclidean=None):
        x=p[k]*(1.-t)+p[k+1]*t
        radius=float(r[k]*(1.-t)+r[k+1]*t)
        s=float(arc[k]*(1.-t)+arc[k+1]*t)
        if s<=.003:return  # this hypothesis never edits proximal root geometry
        normal,gap,_=surface.gap(x)
        if normal is None or not np.isfinite(normal).all() or not np.isfinite(gap):
            raise ValueError("Contact witness lacks valid actual triangle normal")
        normal=np.asarray(normal,np.float64);length=np.linalg.norm(normal)
        if length<.5:raise ValueError("Invalid actual triangle direction")
        normal/=length
        # Actual nearest face normal is the authored outward direction.
        # Retain the signed projected approach where it is more conservative
        # than the unsigned Euclidean collision witness, particularly when
        # the centreline has already entered the surface.
        need=max(radius-gap,-euclidean if euclidean is not None else 0.)+pad
        if need>0.:
            result.append(dict(k=int(k),t=float(t),normal=normal,need=float(need),arc=s,
                projected_gap=float(gap),kind=kind,euclidean=euclidean,radius=radius))
    for k in range(0,len(p)-1):
        if arc[k+1]<=.003:continue
        tag,t,gap=triangles.span(p[k],p[k+1],r[k],r[k+1])
        if tag!="safe" and t is not None:add(k,t,"continuous_"+tag,gap)
        for face,t,out,bary in triangles.root_hits(p[k],p[k+1]):
            add(k,t,"actual_center_intersection",0.)
        # Existing signed true-facet point and quarter samples remain
        # meaningful directional witnesses, not a replacement for min d-r.
        for t in (.25,.5,.75,1.):
            x=p[k]*(1.-t)+p[k+1]*t
            radius=float(r[k]*(1.-t)+r[k+1]*t)
            normal,gap,_=surface.gap(x)
            if gap<radius:add(k,t,"projected_true_facet")
    return result

def propose(triangles,surface,path,radii,original,root_normal,canonical):
    p=np.asarray(path,np.float32);r=np.asarray(radii)
    old=p.astype(np.float64);orig=np.asarray(original,np.float64)
    n=np.asarray(root_normal,np.float64);anchor=np.asarray(canonical,np.float64)
    if (p.shape!=(85,3) or r.shape!=(85,) or orig.shape!=p.shape or n.shape!=(3,) or anchor.shape!=(3,)
        or not all(np.isfinite(x).all() for x in (old,r,orig,n,anchor))
        or np.any(r<=0.) or abs(np.linalg.norm(n)-1.)>1.e-6
        or np.linalg.norm(old[0]-anchor)>5.e-7 or not np.array_equal(p[0],orig[0])):
        raise ValueError("Invalid canonical root, finite shaft or actual normal; HOLD")
    arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(old,axis=0),axis=1))]
    if np.any(np.diff(arc)<=1.e-8):return p.copy(),dict(status="collapsed_HOLD")
    obs=witnesses(triangles,surface,old,r)
    if not obs:return p.copy(),dict(status="no_actual_middle_witness_HOLD")
    spans=sorted(set(w["k"]//12 for w in obs))
    # This one minimal hypothesis only handles one bounded interior span.
    if len(spans)!=1 or spans[0]<2 or spans[0]>=6:
        return p.copy(),dict(status="multiple_or_endpoint_spans_HOLD",spans=spans)
    sp=spans[0];lo=12*sp;hi=lo+12
    if arc[lo]<=.003:return p.copy(),dict(status="root_region_HOLD")
    u=np.clip((arc-arc[lo])/(arc[hi]-arc[lo]),0.,1.)
    basis=16.*u*u*(1.-u)**2  # clamped value and derivative at both immutable knots
    normals=np.array([w["normal"] for w in obs]);depth=np.array([w["need"] for w in obs])
    direction=(normals*depth[:,None]).sum(0);length=float(np.linalg.norm(direction))
    if length<=1.e-12:return p.copy(),dict(status="opposed_witness_normals_HOLD")
    direction/=length;dot=normals@direction
    gains=np.array([basis[w["k"]]*(1.-w["t"])+basis[w["k"]+1]*w["t"] for w in obs])*dot
    if np.any(gains<=1.e-9):
        return p.copy(),dict(status="fixed_knot_or_opposed_normal_HOLD",span=sp,min_gain=float(gains.min()))
    requirement=depth/gains
    j=int(np.argmax(requirement));amplitude=float(requirement[j])
    if amplitude>.008:return p.copy(),dict(status="displacement_bound_HOLD",amplitude_m=amplitude)
    q=(old+basis[:,None]*amplitude*direction[None,:]).astype(np.float32)
    q[:lo+1]=p[:lo+1];q[hi:]=p[hi:]
    ok,*shape_values=shape.assess_shape(orig,q.astype(float),n,True)
    old_R=float(np.min(emergence.local_curvature_radii(old[lo:hi+1])))
    new_R=float(np.min(emergence.local_curvature_radii(q[lo:hi+1].astype(float))))
    R_floor=max(10.*float(np.max(r[lo:hi+1])),min(.001,.5*old_R))
    info=dict(status="proposed",span=sp,witness_count=len(obs),worst_constraint_arc_m=obs[j]["arc"],
        maximum_required_clearance_m=float(depth.max()),amplitude_m=amplitude,
        min_direction_dot=float(dot.min()),shape=[float(x) for x in shape_values],
        curvature_old_m=old_R,curvature_new_m=new_R,curvature_floor_m=R_floor,
        all_knots_exact=bool(np.array_equal(q[::12],p[::12])),
        outside_span_exact=bool(np.array_equal(q[:lo+1],p[:lo+1]) and np.array_equal(q[hi:],p[hi:])))
    if (not ok or not info["all_knots_exact"] or not info["outside_span_exact"]
        or new_R<R_floor or not np.isfinite(q).all()):
        info["status"]="shape_or_curvature_HOLD";return p.copy(),info
    return q,info
