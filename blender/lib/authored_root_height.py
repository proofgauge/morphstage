"""Continuous geometric reach-derived root height for one authored step.

No source capture or measured COM. The default original route XZ, world
footfall references, clock, ankle goals and knee ROM are unchanged. One
explicit independent lateral-transfer option retains path Z/time/goals,
changes pelvis X relative to that path, and uses new conservative X bounds. Continuity and
geometric reach can be certified for the prescribed analytic targets;
other joint ROM, actual weighted contact and jerk still require sampling.
"""
from __future__ import annotations

import math
import numpy as np

from .retarget_math_prototype import RetargetError

SOFTMIN_M=.001  # ours geometric height envelope smoothing, not anatomy
RESERVE_M=.001  # ours reserve below exact reach upper bound, not threshold


def hinge_distance_interval(upper,lower,axis,limit_deg):
    """Exact extrema of squared two-link reach across existing hinge ROM."""
    u=np.asarray(upper,dtype=np.float64);v=np.asarray(lower,dtype=np.float64)
    n=np.asarray(axis,dtype=np.float64)
    if (u.shape!=(3,) or v.shape!=(3,) or n.shape!=(3,) or
            not all(np.isfinite(a).all() for a in (u,v,n)) or
            len(limit_deg)!=2 or not np.isfinite(limit_deg).all() or
            not 0.<=limit_deg[0]<=limit_deg[1]<=180.):
        raise ValueError("invalid existing hinge geometry")
    lengths=[float(np.linalg.norm(z)) for z in (u,v,n)]
    if not np.isfinite(lengths).all() or min(lengths)<=1e-9:
        raise ValueError("invalid finite hinge lengths")
    n=n/lengths[2]
    par=n*(n@v);perp=v-par
    c=float(u@u+v@v+2.*(u@par))
    a=float(2.*(u@perp));b=float(2.*(u@np.cross(n,v)))
    if not np.isfinite([a,b,c]).all():raise ValueError("nonfinite hinge coefficients")
    lo,hi=np.deg2rad(limit_deg)
    phase=math.atan2(b,a)
    critical=[lo,hi]+[phase+j*math.pi for j in range(-2,3) if lo<=phase+j*math.pi<=hi]
    values=[c+a*math.cos(x)+b*math.sin(x) for x in critical]
    if min(values)<-1e-12 or not np.isfinite(values).all():
        raise RetargetError("invalid analytic hinge distance")
    return math.sqrt(max(0.,min(values))),math.sqrt(max(0.,max(values)))


def height_interval(root_xz,ankle,hip_offset,distances):
    """Vertical root range with hip above ankle, fixed horizontal goal."""
    x=np.asarray(root_xz,dtype=np.float64);a=np.asarray(ankle,dtype=np.float64)
    h=np.asarray(hip_offset,dtype=np.float64)
    lo,hi=distances
    if (x.shape!=(2,) or a.shape!=(3,) or h.shape!=(3,) or
            not all(np.isfinite(z).all() for z in (x,a,h)) or
            not np.isfinite(distances).all() or not 0.<=lo<=hi):
        raise ValueError("invalid root-height geometry")
    horizontal=x+h[[0,2]]-a[[0,2]]
    d2=float(horizontal@horizontal)
    if not np.isfinite([d2,hi*hi,lo*lo]).all() or d2>=hi*hi:
        raise RetargetError("no finite positive-height hip reach")
    base=float(a[1]-h[1])
    out=(base+math.sqrt(max(0.,lo*lo-d2)),base+math.sqrt(hi*hi-d2))
    if not np.isfinite(out).all():raise RetargetError("nonfinite geometric height")
    return out


def lower_soft_min(upper):
    """Smooth lower approximation of min, never above either input."""
    a=np.asarray(upper,dtype=np.float64)
    if a.shape!=(2,) or not np.isfinite(a).all():raise ValueError("invalid two-side height caps")
    m=float(a.min())
    delta=(a-m)/SOFTMIN_M
    if not np.isfinite(delta).all():raise ValueError("nonfinite soft-min difference")
    out=m-SOFTMIN_M*math.log(float(np.exp(-delta).sum()))-RESERVE_M
    if not math.isfinite(out):raise ValueError("nonfinite softened height")
    return out


def derive_reachable_height(route,plan,times,bind,tn,tf,refs,goals,rom,*,floor,lift,lateral_transfer=False):
    """One prespecified height curve and conservative all-time reach proof.

    The exact authored route is +Z and both neutral feet remain flat.
    Root s(t) and the swing-polynomial horizontal/reference and height
    bounds are known in closed form. Min of both upper reach caps with
    smooth-lower approximation is below them at every t. A global lower
    bound, derived without sampling, proves it stays above both minimum
    reach caps. This is only geometric C1 height/reach, not physical gait.
    """
    from .authored_one_step_diagnostic import _targets, FLOOR, LIFT, RATE
    events=plan.events
    if (len(route.primitives)!=1 or route.primitives[0]["kind"]!="line"
            or tuple(route.primitives[0]["p0"])!=(0.,0.)
            or tuple(route.primitives[0]["p1"])!=(0.,.25)
            or len(events)!=1 or events[0].side!="left"
            or events[0].previous.position!=(.1,0.,0.)
            or events[0].target.position!=(.1,0.,.25)
            or plan.record()["initial"]["right"]["position"]!=(-.1,0.,0.)
            or floor!=FLOOR or lift!=LIFT or route.duration_s!=2.
            or abs(events[0].lift_time_s-.95)>1e-12 or abs(events[0].land_time_s-1.75)>1e-12
            or not np.array_equal(times,np.arange(241,dtype=np.float64)/RATE)):
        raise RetargetError("unsupported continuous one-step proof domain")
    expected,_,_=_targets(plan,times,refs)
    if any(not np.array_equal(goals[s],expected[s]) for s in ("left","right")):
        raise RetargetError("unchanged analytic ankle goals required for continuous proof")
    root=np.array([route.at(float(t))["position"] for t in times],dtype=np.float64)
    if type(lateral_transfer) is not bool:
        raise ValueError("explicit lateral-transfer research flag required")
    root_x_range=(0.,0.)
    if lateral_transfer:
        from .authored_lateral_transfer import lateral_offset
        root[:,0]+=lateral_offset(route,plan,times)
        root_x_range=(-.1,0.)
    specs={}; global_upper_floor=[];global_lower_ceiling=[]
    bounds=np.empty((len(times),2,2),dtype=np.float64)
    for col,s in enumerate(("left","right")):
        h,k,f=[bind[tn[s+"_"+j]] for j in ("leg","knee","foot")]
        off=h-bind[tn["hips"]]
        limits=hinge_distance_interval(k-h,f-k,tf[s+"_knee"][:,0],rom[s+"_knee"]["flex"])
        g=goals[s]
        if g.shape!=(len(times),3) or not np.isfinite(g).all():
            raise RetargetError("invalid unchanged ankle path")
        for i in range(len(times)):
            bounds[i,col]=height_interval(root[i,[0,2]],g[i],off,limits)
        # For all analytic t: root X in root_x_range, Z in [0,.25].
        # The fixed horizontal swing quintic maps [0,1] -> [0,1]
        # monotonically; vertical bump is in [0,lift]. Right stance
        # reference is constant. Each horizontal coordinate is bounded;
        # box-corner max is conservative even when extrema occur apart.
        ao=np.asarray(refs[s][2],dtype=np.float64)
        ax=.1 if s=="left" else -.1
        zmax=.25 if s=="left" else 0.
        ay0=floor+ao[1];ay1=ay0+(lift if s=="left" else 0.)
        xmin=root_x_range[0]+off[0]-(ax+ao[0])
        xmax=root_x_range[1]+off[0]-(ax+ao[0])
        zmin=off[2]-(zmax+ao[2]);zmax_delta=.25+off[2]-ao[2]
        hmax=math.hypot(max(abs(xmin),abs(xmax)),max(abs(zmin),abs(zmax_delta)))
        if hmax>=limits[1]:
            raise RetargetError("continuous horizontal upper bound exceeds geometric reach")
        low_upper=ay1-off[1]+limits[0]
        high_lower=ay0-off[1]+math.sqrt(limits[1]**2-hmax**2)
        global_upper_floor.append(high_lower);global_lower_ceiling.append(low_upper)
        specs[s]={"hinge_reach_distance_interval_m":list(limits),
                  "continuous_conservative_horizontal_distance_upper_m":hmax,
                  "continuous_root_min_bound_ceiling_m":low_upper,
                  "continuous_root_max_bound_floor_m":high_lower,
                  "sampled_lower_height_range_m":[float(bounds[:,col,0].min()),float(bounds[:,col,0].max())],
                  "sampled_upper_height_range_m":[float(bounds[:,col,1].min()),float(bounds[:,col,1].max())]}
    # Smooth lower approximation: min(highs)-tau*ln2-reserve <= y <=
    # min(highs)-reserve. The lower limit of y is globally above every
    # interval's lower reach limit. All square roots are strictly positive
    # in the upper cap. Given route C1, optional lateral DOF C2, and swing C2, height is C1.
    y_floor=min(global_upper_floor)-SOFTMIN_M*math.log(2.)-RESERVE_M
    lo_ceiling=max(global_lower_ceiling)
    if not np.isfinite([y_floor,lo_ceiling]).all() or y_floor<=lo_ceiling:
        raise RetargetError("no continuous lower-reach certificate")
    heights=np.array([lower_soft_min(row[:,1]) for row in bounds])
    low_margin=heights-bounds[:,:,0].max(1)
    high_margin=bounds[:,:,1].min(1)-heights
    if low_margin.min()<0. or high_margin.min()<RESERVE_M-1e-12:
        raise RetargetError("sampled reach contradicts certificate")
    return heights,{"method":"smooth lower approximation of exact analytic two-leg reach ceilings",
        "analytic_height_C1_given_original_route_C1_and_swing_C2":True,
        "continuous_geometric_reach_certificate":True,
        "continuous_lower_margin_certificate_m":float(y_floor-lo_ceiling),
        "continuous_upper_margin_reserve_m":RESERVE_M,
        "softmin_scale_m_ours":SOFTMIN_M,
        "sampled_lower_margin_min_m":float(low_margin.min()),
        "sampled_upper_margin_min_m":float(high_margin.min()),
        "height_range_m":[float(heights.min()),float(heights.max())],
        "sides":specs,"not_continuous_other_joint_ROM_or_skin_or_dynamic_balance":True}
