"""One geometric source-face emergence candidate, opt-in offline proof only.

Does not loosen any contact or shape gate. Old proxy incompatibility remains
a veto irrespective of this candidate's actual exposed-radius results.
"""
import numpy as np
import native_dense_contact_math as base
import native_root_transition_math as root_shape
import native_continuous_clearance as continuous

TARGET_EXTRA_M=1.e-6   # stricter geometry target, NOT a wider root exception


def local_curvature_radii(path):
    d=np.diff(path,axis=0)
    a=np.linalg.norm(d[:-1],axis=1);b=np.linalg.norm(d[1:],axis=1)
    chord=np.linalg.norm(path[2:]-path[:-2],axis=1)
    cross=np.linalg.norm(np.cross(d[:-1],d[1:]),axis=1)
    return np.divide(.5*a*b*chord,cross,out=np.full_like(a,np.inf),where=cross>1.e-15)


def propose(path,radii,original,source_tri,normal,canonical):
    """One source-normal elevation, one clamped Hermite return to existing shaft.

    Keep the first segment's original length while turning it in its original
    azimuth; the rest of the proximal transition blends back to the untouched
    first original knot. The local circle curvature of the resulting dense
    curve and all earlier shape bounds are checked. There is no search over
    angles, widths, or contact thresholds.
    """
    p=np.asarray(path,np.float32);rad=np.asarray(radii)
    old=p.astype(np.float64);orig=np.asarray(original,np.float64)
    tri=np.asarray(source_tri,np.float64);n=np.asarray(normal,np.float64)
    root=np.asarray(canonical,np.float64)
    if (p.shape!=(85,3) or rad.shape!=(85,) or orig.shape!=p.shape or tri.shape!=(3,3)
        or n.shape!=(3,) or root.shape!=(3,) or not all(np.isfinite(x).all() for x in (old,rad,orig,tri,n,root))
        or np.any(rad<=0.) or np.linalg.norm(n)<.999999 or np.linalg.norm(n)>1.000001
        or np.linalg.norm(old[0]-root)>5.e-7 or not np.array_equal(p[0],orig[0])):
        raise ValueError("Invalid canonical source, finite shaft or root normal; HOLD")
    ds=np.linalg.norm(np.diff(old,axis=0),axis=1);arc=np.r_[0.,np.cumsum(ds)]
    if np.any(ds<1.e-8):return p.copy(),dict(status="collapsed_input_HOLD")
    s0=2.*float(rad[0])
    # This single family targets the known boundary failure within the first
    # stored span. Different localization must not be forced into it.
    if arc[1]<=s0+1.e-6:return p.copy(),dict(status="boundary_not_first_span_HOLD")
    r0=float(rad[0]);r_at_s=float(rad[0]+(rad[1]-rad[0])*(s0/ds[0]))
    root_gap=float(np.dot(old[0]-tri[0],n))
    goal=r_at_s+continuous.EPS+continuous.numeric_margin(old,tri)+TARGET_EXTRA_M
    need=(goal-root_gap)/s0
    if not -1.<need<1.:return p.copy(),dict(status="required_normal_component_unreachable_HOLD",ratio=need)
    required_deg=float(np.degrees(np.arcsin(need)))
    d=old[1]-old[0];unit=d/ds[0];current_deg=root_shape._angle(d,n)
    allowed=min(60.,root_shape._angle(orig[1]-orig[0],n)+30.)
    if required_deg>allowed:return p.copy(),dict(status="departure_angle_exceeds_original_bound_HOLD",required_deg=required_deg,allowed_deg=allowed)
    if current_deg>=required_deg:return p.copy(),dict(status="existing_departure_not_simple_plane_deficit_HOLD",required_deg=required_deg)
    tangent=unit-n*np.dot(unit,n);norm=float(np.linalg.norm(tangent))
    if norm<1.e-6:return p.copy(),dict(status="undefined_source_azimuth_HOLD")
    tangent/=norm
    theta=np.radians(required_deg);target=tangent*np.cos(theta)+n*np.sin(theta)

    # Ensure plane projection of the target exposure point stays inside the
    # actual finite triangle; otherwise this local plane constraint is not a
    # valid model of the intended follicle surface patch.
    exp=old[0]+s0*target
    ab=tri[1]-tri[0];ac=tri[2]-tri[0];face=np.cross(ab,ac);nn=float(np.dot(face,face))
    if nn<=1.e-28:return p.copy(),dict(status="degenerate_source_face_HOLD")
    v=exp-tri[0];u=float(np.dot(np.cross(v,ac),face)/nn);w=float(np.dot(np.cross(ab,v),face)/nn)
    if min(u,w,1.-u-w)<=1.e-8:return p.copy(),dict(status="source_boundary_projection_HOLD",barycentric_min=min(u,w,1.-u-w))

    # B(s)=s throughout the first stored segment. Then cubic Hermite returns
    # to B=B'=0 exactly at the already-authored first interior knot.
    stop=float(arc[12]);a=float(arc[1]);L=stop-a
    if L<=1.e-6:return p.copy(),dict(status="short_transition_HOLD")
    B=arc.copy();k=np.clip((arc-a)/L,0.,1.)
    cubic=a*(2.*k**3-3.*k**2+1.)+L*(k**3-2.*k**2+k)
    B[2:]=cubic[2:];B[12:]=0.
    new=(old+(target-unit)[None,:]*B[:,None]).astype(np.float32)
    new[0]=p[0];new[12:]=p[12:]
    shape=root_shape.assess_shape(orig,new.astype(float),n,True)
    # Even stronger invariant than the prior movable-first-knot variant:
    # all source control positions (including knot1) stay exact.
    unchanged_knots=np.array_equal(new[::12],p[::12])
    unchanged_shaft=np.array_equal(new[12:],p[12:])
    old_R=float(np.min(local_curvature_radii(old[:13])))
    new_R=float(np.min(local_curvature_radii(new[:13].astype(float))))
    # An authored curvature safeguard in addition to the old 12° added-turn
    # and arc bounds: no new sharp bend tighter than ten shaft radii, or half
    # the old smallest proximal curvature radius capped at 1mm.
    R_floor=max(10.*float(np.max(rad[:13])),min(.001,.5*old_R))
    new_first=float(np.linalg.norm(new[1].astype(float)-new[0].astype(float)))
    root_len_error=abs(new_first-ds[0])
    detail=dict(status="proposed",current_deg=current_deg,required_deg=required_deg,
        actual_deg=root_shape._angle(new[1].astype(float)-new[0].astype(float),n),
        allowed_deg=allowed,radius_boundary_m=r_at_s,source_root_gap_m=root_gap,
        predicted_source_clearance_m=s0*np.sin(theta)+root_gap-r_at_s,
        curvature_original_m=old_R,curvature_new_m=new_R,curvature_floor_m=R_floor,
        root_link_length_delta_m=root_len_error,shape=tuple(float(x) for x in shape[1:]),
        unchanged_knots=bool(unchanged_knots),unchanged_shaft=bool(unchanged_shaft))
    if (not shape[0] or not unchanged_knots or not unchanged_shaft or new_R<R_floor
        or root_len_error>1.e-7 or not np.isfinite(new).all() or
        not np.array_equal(new[0],p[0])):
        detail["status"]="shape_or_curvature_HOLD"
        return p.copy(),detail
    return new,detail
