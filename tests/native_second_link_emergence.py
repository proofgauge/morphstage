"""One second-link source-elevation extension when 2r lies in that span.

No change to prior source-elevation rule. Rigidly turn the first two links
together to meet the source-face exposure plane. Blend displacement with
a single clamped vector Hermite return to the immutable first source knot.
"""
import numpy as np
import native_continuous_clearance as continuous
import native_root_transition_math as shape
import native_dense_contact_math as base
import native_source_emergence as prior

def rotate(v,axis,theta):
    return v*np.cos(theta)+np.cross(axis,v)*np.sin(theta)+axis*np.dot(v,axis)*(1.-np.cos(theta))

def propose(path,radii,original,source_tri,normal,canonical):
    p=np.asarray(path,np.float32);rad=np.asarray(radii)
    old=p.astype(float);orig=np.asarray(original,float)
    tri=np.asarray(source_tri,float);n=np.asarray(normal,float);root=np.asarray(canonical,float)
    if (p.shape!=(85,3) or rad.shape!=(85,) or orig.shape!=p.shape or tri.shape!=(3,3)
        or n.shape!=(3,) or root.shape!=(3,) or not all(np.isfinite(x).all() for x in (old,rad,orig,tri,n,root))
        or np.any(rad<=0.) or abs(np.linalg.norm(n)-1.)>1.e-6
        or np.linalg.norm(old[0]-root)>5.e-7 or not np.array_equal(p[0],orig[0])):
        raise ValueError("Invalid canonical source, radius or actual unit normal; HOLD")
    lengths=np.linalg.norm(np.diff(old,axis=0),axis=1);arc=np.r_[0.,np.cumsum(lengths)]
    if np.any(lengths<=1.e-8):return p.copy(),dict(status="collapsed_HOLD")
    s0=2.*float(rad[0])
    info=dict(first_link_m=float(lengths[0]),second_link_m=float(lengths[1]),
              second_end_arc_m=float(arc[2]),exposure_arc_m=s0)
    if not (arc[1]+1.e-6<s0<arc[2]-1.e-6):
        return p.copy(),dict(status="boundary_not_inside_second_span_HOLD",**info)
    a=float((s0-arc[1])/lengths[1]);d1=old[1]-old[0];d2=old[2]-old[1]
    # Exact boundary vector, at its original physical arc position. Turning
    # both links rigidly preserves that arc and its interpolated radius.
    boundary=d1+a*d2;chord=float(np.linalg.norm(boundary))
    r_s=float(rad[1]*(1.-a)+rad[2]*a)
    g0=float(np.dot(old[0]-tri[0],n));offset=float(np.dot(boundary,n))
    source_clearance=g0+offset-r_s
    goal=r_s+continuous.EPS+continuous.numeric_margin(old,tri)+prior.TARGET_EXTRA_M
    need=(goal-g0)/chord
    info.update(second_fraction=a,boundary_chord_m=chord,actual_radius_m=r_s,
                old_source_clearance_m=source_clearance,source_root_gap_m=g0,
                first_angle_deg=shape._angle(d1,n),second_angle_deg=shape._angle(d2,n),
                old_boundary_elevation_deg=shape._angle(boundary,n))
    if not -1.<need<1.:return p.copy(),dict(status="boundary_plane_unreachable_HOLD",**info)
    theta=float(np.arcsin(need));old_theta=float(np.arcsin(np.clip(offset/chord,-1.,1.)))
    delta=theta-old_theta
    if delta<=0.:return p.copy(),dict(status="already_meets_local_plane_HOLD",**info)
    t=boundary-n*offset;norm=float(np.linalg.norm(t))
    if norm<=1.e-8:return p.copy(),dict(status="undefined_local_azimuth_HOLD",**info)
    axis=np.cross(t/norm,n);axis/=np.linalg.norm(axis)
    D1,D2=rotate(d1,axis,delta),rotate(d2,axis,delta)
    # Recheck source-face finite projection rather than assuming the
    # infinite plane is the actual contact surface at the new exposure.
    exp=old[0]+D1+a*D2;ab=tri[1]-tri[0];ac=tri[2]-tri[0]
    face=np.cross(ab,ac);nn=float(np.dot(face,face))
    if nn<=1.e-28:return p.copy(),dict(status="degenerate_source_face_HOLD",**info)
    v=exp-tri[0];u=float(np.dot(np.cross(v,ac),face)/nn);w=float(np.dot(np.cross(ab,v),face)/nn)
    if min(u,w,1.-u-w)<=1.e-8:return p.copy(),dict(status="source_face_boundary_HOLD",**info)
    # C1 displacement on the two-link prefix: rigid rotation preserves the
    # mutual turn of links. At arc2, the vector Hermite starts from the exact
    # position difference and exact change in the second link's unit tangent.
    # At the first immutable interior source knot it has value=derivative=0.
    disp=(D1+D2)-(d1+d2);slope=(D2-d2)/lengths[1]
    L=float(arc[12]-arc[2])
    if L<=1.e-6:return p.copy(),dict(status="too_short_for_clamped_return_HOLD",**info)
    a2=np.clip((arc-arc[2])/L,0.,1.)
    h00=2.*a2**3-3.*a2*a2+1.;h10=a2**3-2.*a2*a2+a2
    displacement=h00[:,None]*disp[None,:]+L*h10[:,None]*slope[None,:]
    displacement[0]=0.;displacement[1]=D1-d1;displacement[2]=disp
    displacement[12:]=0.
    q=(old+displacement).astype(np.float32);q[0]=p[0];q[12:]=p[12:]
    ok,*shape_values=shape.assess_shape(orig,q.astype(float),n,True)
    orig_R=float(np.min(prior.local_curvature_radii(old[:13])))
    new_R=float(np.min(prior.local_curvature_radii(q[:13].astype(float))))
    R_floor=max(10.*float(np.max(rad[:13])),min(.001,.5*orig_R))
    actual_lengths=np.linalg.norm(np.diff(q[:3].astype(float),axis=0),axis=1)
    length_delta=float(np.max(np.abs(actual_lengths-lengths[:2])))
    original_turn=base.turns(old[:3])[0];new_turn=base.turns(q[:3].astype(float))[0]
    turn_delta=float(abs(new_turn-original_turn))
    info.update(status="proposed",required_boundary_elevation_deg=float(np.degrees(theta)),
        common_rotation_deg=float(np.degrees(delta)),
        new_first_angle_deg=shape._angle(q[1].astype(float)-q[0].astype(float),n),
        new_second_angle_deg=shape._angle(q[2].astype(float)-q[1].astype(float),n),
        predicted_boundary_clearance_m=float(np.dot(exp-tri[0],n)-r_s),
        source_projection_min_barycentric=min(u,w,1.-u-w),first_two_length_delta_m=length_delta,
        first_two_turn_delta_deg=turn_delta,old_curvature_min_m=orig_R,new_curvature_min_m=new_R,
        curvature_floor_m=R_floor,shape=[float(x) for x in shape_values],
        root_exact=bool(np.array_equal(q[0],p[0])),all_knots_exact=bool(np.array_equal(q[::12],p[::12])),
        outside_prefix_exact=bool(np.array_equal(q[12:],p[12:])))
    if (not ok or new_R<R_floor or length_delta>1.e-7 or turn_delta>.1 or not info["root_exact"]
        or not info["all_knots_exact"] or not info["outside_prefix_exact"] or not np.isfinite(q).all()):
        info["status"]="shape_or_curvature_HOLD"
        return p.copy(),info
    return q,info
