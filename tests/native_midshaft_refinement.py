"""One deterministic finite-span witness update to the clamped midshaft family.

The starting shape is rebuilt from the unchanged root-only baseline.
An initial local-plane candidate is connected to a second *measured*
Euclidean witness (if any) only once. No grid/tuning/old proxy forces.
"""
import numpy as np
import native_midshaft_witness as middle
import native_root_transition_math as shape
import native_source_emergence as curvature

def propose(triangles,surface,path,radii,original,root_normal,canonical):
    p=np.asarray(path,np.float32);old=p.astype(float);r=np.asarray(radii)
    first,info=middle.propose(triangles,surface,p,r,original,root_normal,canonical)
    if info["status"]!="proposed":
        return first,dict(status="first_stage_HOLD",first=info)
    obs=middle.witnesses(triangles,surface,first.astype(float),r)
    if not obs:return first,dict(status="first_stage_no_residual",first=info)
    # Only the actual post-first-stage finite-span/contact witnesses determine
    # the additional increment. The original clamped span, direction, radius
    # and knots are fixed; no optimization on the old vertex-plane proxy.
    sp=int(info["span"]);lo=12*sp;hi=lo+12
    if any(w["k"]//12!=sp for w in obs):
        return first,dict(status="residual_outside_same_span_HOLD",first=info)
    if not any(w["kind"].startswith("continuous_") or w["kind"]=="actual_center_intersection" for w in obs):
        return first,dict(status="only_sampled_residual_HOLD",first=info)
    raw=middle.witnesses(triangles,surface,old,r)
    directions=np.array([w["normal"] for w in raw])
    depths=np.array([w["need"] for w in raw])
    direction=(directions*depths[:,None]).sum(0);norm=float(np.linalg.norm(direction))
    if norm<=1.e-12:return first,dict(status="undefined_existing_direction_HOLD",first=info)
    direction/=norm
    arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(old,axis=0),axis=1))]
    u=np.clip((arc-arc[lo])/(arc[hi]-arc[lo]),0.,1.)
    basis=16.*u*u*(1.-u)**2
    normals=np.array([w["normal"] for w in obs]);dot=normals@direction
    gains=np.array([basis[w["k"]]*(1.-w["t"])+basis[w["k"]+1]*w["t"] for w in obs])*dot
    if np.any(gains<=1.e-9):
        return first,dict(status="residual_fixed_knot_or_opposed_normal_HOLD",first=info,min_gain=float(gains.min()))
    req=np.array([w["need"] for w in obs])/gains
    witness=obs[int(np.argmax(req))]
    increment=float(req.max());total=float(info["amplitude_m"])+increment
    detail=dict(status="second_measured_proposed",first=info,residual_witness_count=len(obs),
        residual_arc_m=witness["arc"],residual_before_clearance_m=witness["euclidean"],
        residual_required_lift_m=witness["need"],minimum_alignment=float(dot.min()),
        additional_amplitude_m=increment,total_amplitude_m=total)
    if total>.008:
        detail["status"]="residual_displacement_bound_HOLD"
        return first,detail
    # Construct from the original stored path plus the deterministic total,
    # rather than accumulating quantization or moving the root.
    q=(old+basis[:,None]*total*direction[None,:]).astype(np.float32)
    q[:lo+1]=p[:lo+1];q[hi:]=p[hi:]
    n=np.asarray(root_normal,float)
    ok,*values=shape.assess_shape(np.asarray(original,float),q.astype(float),n,True)
    Rmin=float(np.min(curvature.local_curvature_radii(q[lo:hi+1].astype(float))))
    floor=float(info["curvature_floor_m"])
    detail.update(shape=[float(x) for x in values],curvature_min_m=Rmin,curvature_floor_m=floor,
        all_knots_exact=bool(np.array_equal(q[::12],p[::12])),
        outside_span_exact=bool(np.array_equal(q[:lo+1],p[:lo+1]) and np.array_equal(q[hi:],p[hi:])))
    if not ok or Rmin<floor or not np.isfinite(q).all() or not detail["all_knots_exact"] or not detail["outside_span_exact"]:
        detail["status"]="residual_shape_HOLD";return first,detail
    # No third step, even if the actual Blender readback still fails.
    return q,detail
