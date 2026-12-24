"""Measured HOLD 004 vs independent authored step: gait-cause audit only.

Never re-time, speed-match by interpolation, invent contact or return poses.
When no 2-second matched capture exists, say so; compare same-speed quiet
intervals and descriptive unmatched motion separately.
"""
from __future__ import annotations

import numpy as np

from .hold_constrained_retarget_diagnostic import _source_frames, SOURCE_WEIGHTS
from .hold_bvh_intake import reference_id_for_clip,evaluate_native_fk
from .hold_source_analysis import SOLE_NAMES
from .hold_toe_uncertainty_diagnostic import marker_votes
from .hold_gnm_transfer_diagnostic import _frames
from .authored_one_step_diagnostic import one_step_plan,diagnose_authored_one_step,material_reference,ROOT_LOWERING
from .gnm_io import apply_morphs
from .plant import foot_masks
from .retarget_math_prototype import RetargetError

SIDES=("left","right")
U=np.array([0.,1.,0.])
# Ours, deliberately a computational positional proxy, not human segment
# mass, body COM, COP, force or a dynamics/stability threshold.
PROXY_WEIGHTS={"pelvis":.20,"trunk":.25,"head":.10,"thigh_l":.08,"thigh_r":.08,
               "shank_l":.05,"shank_r":.05,"foot_l":.015,"foot_r":.015,
               "upper_arm_l":.04,"upper_arm_r":.04,"forearm_l":.04,"forearm_r":.04}


def _q(x):
    a=np.asarray(x,dtype=np.float64)
    return [float(k) for k in np.quantile(a,[0.,.5,1.])]


def _speed(p,dt):
    return np.linalg.norm(np.diff(p[:,[0,2]],axis=0),axis=1)/dt


def choose_speed_window(source_root,dt,ours_root,ours_dt):
    """All original 240-interval windows, no pose metric in selection.

    Fixed engineering match requirement: .25m chord within .025m,
    chord/arc>=.95, peak speed within .05m/s, velocity-profile RMSE<=.05,
    first/last .2s maximum <=.05. These are ours comparison tolerances,
    not clinical criteria. No source clock rewrite.
    """
    p=np.asarray(source_root,dtype=np.float64)
    q=np.asarray(ours_root,dtype=np.float64)
    if (p.ndim!=2 or q.shape!=(241,3) or p.shape[1]!=3 or len(p)<241 or
            not np.isfinite(p).all() or not np.isfinite(q).all() or
            not np.isfinite([dt,ours_dt]).all() or min(dt,ours_dt)<=0):
        raise ValueError("invalid fixed-clock comparison arrays")
    s=_speed(p,dt);v=_speed(q,ours_dt)
    w=np.lib.stride_tricks.sliding_window_view(s,len(v))
    arc=w.sum(1)*dt
    chord=np.linalg.norm(p[len(v):][:,[0,2]]-p[:-len(v)][:,[0,2]],axis=1)
    ratio=chord/np.maximum(arc,1e-12)
    rmse=np.sqrt(np.mean((w-v[None])**2,axis=1))
    peak=w.max(1);ends=np.maximum(w[:,:24].max(1),w[:,-24:].max(1))
    d=float(np.linalg.norm(q[-1,[0,2]]-q[0,[0,2]]))
    distances=(np.abs(chord-d)<=.025)&(ratio>=.95)
    criteria=distances&(np.abs(peak-v.max())<=.05)&(rmse<=.05)&(ends<=.05)
    def describe(i):
        return {"source_ticks":[int(i),int(i+len(v))],"duration_s":len(v)*dt,
                "speed_profile_RMSE_m_s":float(rmse[i]),"root_chord_m":float(chord[i]),
                "root_arc_m":float(arc[i]),"chord_arc":float(ratio[i]),
                "mean_speed_m_s":float(w[i].mean()),"peak_speed_m_s":float(peak[i]),
                "max_first_last_24_interval_speed_m_s":float(ends[i])}
    nearest=int(np.argmin(rmse))
    good=np.flatnonzero(criteria)
    closest=good[np.argmin(rmse[good])] if len(good) else None
    return {"candidate_count":len(w),"strict_match_count":int(criteria.sum()),
            "distance_and_straightness_count":int(distances.sum()),
            "ours_duration_s":len(v)*ours_dt,"source_duration_s":len(v)*dt,
            "ours_speed_m_s":[float(v.min()),float(v.mean()),float(v.max())],
            "ours_chord_m":d,"nearest_speed_only_not_accepted":describe(nearest),
            "matched":describe(closest) if closest is not None else None}


def hull_distance(points,point):
    """Unsigned distance to point/line/convex hull, meters, plus hull size.

    A sparse estimated marker hull is not actual support polygon. No points
    means unknown. No in/out inference from pressure or a mass estimate.
    """
    p=np.asarray(points,dtype=np.float64);q=np.asarray(point,dtype=np.float64)
    if p.ndim!=2 or p.shape[1]!=2 or q.shape!=(2,) or not np.isfinite(p).all() or not np.isfinite(q).all():
        raise ValueError("invalid geometric hull")
    if not len(p):return None,0,False
    pts=sorted(set(tuple(x) for x in p))
    if len(pts)==1:return float(np.linalg.norm(q-pts[0])),1,False
    def cross(a,b,c):
        return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    def half(points):
        out=[]
        for x in points:
            while len(out)>=2 and cross(out[-2],out[-1],x)<=1e-14:out.pop()
            out.append(x)
        return out
    h=np.array(half(pts)[:-1]+half(pts[::-1])[:-1],dtype=np.float64)
    if len(h)==1:return float(np.linalg.norm(q-h[0])),1,False
    a=h;b=np.roll(h,-1,axis=0);d=b-a
    t=np.clip(np.sum((q-a)*d,axis=1)/np.maximum(np.sum(d*d,axis=1),1e-30),0.,1.)
    dist=float(np.min(np.linalg.norm(q-(a+t[:,None]*d),axis=1)))
    inside=len(h)>=3 and bool(np.all([cross(x,y,q)>=-1e-12 for x,y in zip(a,b,strict=True)]))
    return 0. if inside else dist,len(h),inside


def _local(R,v):
    return np.einsum("nji,nj->ni",R,v)


def _sag(R,v):
    q=_local(R,v)
    return np.rad2deg(np.arctan2(q[:,2],-q[:,1]))


def _knee(h,k,f):
    u=k-h;v=f-k
    d=np.linalg.norm(u,axis=1)*np.linalg.norm(v,axis=1)
    if np.any(d<1e-10):raise ValueError("degenerate lower segment")
    return np.rad2deg(np.arccos(np.clip(np.sum(u*v,axis=1)/d,-1.,1.)))


def _corr(a,b):
    if np.std(a)<1e-8 or np.std(b)<1e-8:return None
    return float(np.corrcoef(a,b)[0,1])


def proxy_center(body):
    """Same explicit invented weights over corresponding segment midpoints."""
    seg={"pelvis":body["hips"],"trunk":.5*(body["hips"]+body["neck"]),
         "head":body["head"]}
    for s in SIDES:
        x=s[0]
        for label,a,b in (("thigh","hip","knee"),("shank","knee","ankle"),
                          ("foot","heel","toe"),("upper_arm","shoulder","elbow"),
                          ("forearm","elbow","wrist")):
            seg[label+"_"+x]=.5*(body[s+"_"+a]+body[s+"_"+b])
    if set(seg)!=set(PROXY_WEIGHTS) or abs(sum(PROXY_WEIGHTS.values())-1.)>1e-12:
        raise ValueError("invalid proxy specification")
    return sum((seg[k]*w for k,w in PROXY_WEIGHTS.items()),start=np.zeros_like(body["hips"]))


def metrics(body,R,dt,support_points,stance_labels):
    p=body["hips"];n=len(p)
    if len(R)!=n or len(support_points)!=n or len(stance_labels)!=n:
        raise ValueError("incomplete metric window")
    # Fixed root chord analysis coordinate, not pose retarget. At near stop
    # (<5cm travel), mean local forward direction is the stated alternative.
    chord=(p[-1]-p[0]).copy();chord[1]=0.
    if np.linalg.norm(chord)<.05:
        chord=R[:,:,2].mean(0);chord[1]=0.
    forward=chord/np.linalg.norm(chord);lat=np.cross(U,forward)
    projection=(p-p[0])@lat
    yaw=np.unwrap(np.arctan2(R[:,0,2],R[:,2,2]))
    pitch=np.rad2deg(np.arctan2(R[:,1,2],np.hypot(R[:,0,2],R[:,2,2])))
    roll=np.rad2deg(np.arctan2(R[:,1,0],np.hypot(R[:,0,0],R[:,2,0])))
    proxy=proxy_center(body)
    hull=[];count=[];inside=[]
    for x,q in zip(support_points,proxy[:,[0,2]],strict=True):
        d,k,f=hull_distance(x,q);hull.append(d);count.append(k);inside.append(f)
    eligible=[i for i,x in enumerate(count) if x>=3]
    report={"frames":n,"duration_s":(n-1)*dt,"root_horizontal_speed_interval_m_s":_q(_speed(p,dt)),
            "root_xz_chord_m":float(np.linalg.norm((p[-1]-p[0])[[0,2]])),
            "pelvis_vertical_m":_q(p[:,1]),"pelvis_vertical_span_m":float(np.ptp(p[:,1])),
            "pelvis_horizontal_cross_chord_m":_q(projection),
            "pelvis_yaw_span_deg":float(np.rad2deg(np.ptp(yaw))),
            "pelvis_pitch_deg":_q(pitch),"pelvis_roll_deg":_q(roll),
            "proxy_height_m":_q(proxy[:,1]),
            "support_label_counts":{s:stance_labels.count(s) for s in sorted(set(stance_labels))},
            "marker_or_material_hull_vertex_counts":{str(x):count.count(x) for x in sorted(set(count))},
            "proxy_hull_known_ticks":sum(x is not None for x in hull),
            "proxy_distance_to_known_geometric_hull_m":_q([x for x in hull if x is not None]) if any(x is not None for x in hull) else None,
            "proxy_inside_nonzero_area_geometric_hull_ticks":sum(inside[i] for i in eligible),
            "nonzero_area_geometric_hull_ticks":len(eligible),
            "proxy_single_support_distance_m":_q([d for d,s in zip(hull,stance_labels,strict=True) if d is not None and s in SIDES]) if any(d is not None and s in SIDES for d,s in zip(hull,stance_labels,strict=True)) else None,
            "sides":{}}
    thighs={};arms={}
    for s in SIDES:
        h,k,f=[body[s+"_"+j] for j in ("hip","knee","ankle")]
        th=k-h;arm=body[s+"_elbow"]-body[s+"_shoulder"]
        foot=body[s+"_toe"]-body[s+"_heel"]
        local=_local(R,th);lf=_local(R,foot)
        thighs[s]=_sag(R,th);arms[s]=_sag(R,arm)
        report["sides"][s]={"knee_geometry_deg":_q(_knee(h,k,f)),
            "hip_sagittal_segment_deg":_q(thighs[s]),
            "hip_frontal_segment_deg":_q(np.rad2deg(np.arctan2(local[:,0],-local[:,1]))),
            "foot_heel_toe_pitch_deg":_q(np.rad2deg(np.arctan2(foot[:,1],np.linalg.norm(foot[:,[0,2]],axis=1)))),
            "foot_heel_toe_direction_relative_pelvis_deg":_q(np.rad2deg(np.arctan2(lf[:,0],lf[:,2]))),
            "toe_minus_heel_height_m":_q(foot[:,1]),
            "upper_arm_sagittal_segment_deg":_q(arms[s]),
            "upper_arm_sagittal_span_deg":float(np.ptp(arms[s]))}
    for s,other in (("left","right"),("right","left")):
        report["sides"][s]["arm_sagittal_vs_ipsilateral_thigh_corr"]=_corr(arms[s],thighs[s])
        report["sides"][s]["arm_sagittal_vs_opposite_thigh_corr"]=_corr(arms[s],thighs[other])
    return report


def _source_body(data,p):
    n=data["names"]
    body={k:p[:,n[v]] for k,v in (("hips","Hips"),("neck","Neck"),("head","Head"))}
    for s in SIDES:
        for dst,src in (("hip","UpLeg"),("knee","Leg"),("ankle","Foot"),
                        ("heel","SoleHeel_Estimated"),("toe","SoleToe_Estimated"),
                        ("shoulder","Arm"),("elbow","ForeArm"),("wrist","Hand")):
            body[s+"_"+dst]=p[:,n[s.capitalize()+src]]
    return body


def _source_support(data,body,votes):
    points=[];labels=[]
    for i,rr in enumerate(votes):
        pair=np.array([body[s+"_"+a][i,[0,2]] for s in SIDES for a in ("heel","toe")])
        good=rr==12
        points.append(pair[good])
        l,r=bool(good[:2].any()),bool(good[2:].any())
        labels.append("double" if l and r else "left" if l else "right" if r else "unknown")
    return points,labels


def _subset_report(body,R,dt,points,labels,lo,hi):
    sl=slice(lo,hi+1)
    return metrics({k:x[sl] for k,x in body.items()},R[sl],dt,points[sl],labels[sl])


def _fixed_foot_markers(positions,mask,ankle):
    p=positions[mask]
    low,patch,_,_=material_reference(p,ankle)
    front=p[patch,2]>=np.quantile(p[patch,2],.75)
    ids=patch[front]
    toe=int(ids[np.argmin(p[ids,1])])
    return low,toe,patch


def _local_rotation_dynamics(rotations,dt):
    """Diagnostic angular log increments in parent-local coordinates.

    Not a torque/force measurement or new threshold. The time grid is
    unchanged and increments are computed from proper local matrices.
    """
    R=np.asarray(rotations,dtype=np.float64)
    if (R.ndim!=3 or R.shape[1:]!=(3,3) or len(R)<4 or not np.isfinite(R).all()
            or not np.isfinite(dt) or dt<=0):
        raise ValueError("invalid local rotation series")
    if np.max(np.abs(np.swapaxes(R,1,2)@R-np.eye(3)))>2e-6 or np.max(np.abs(np.linalg.det(R)-1.))>2e-6:
        raise ValueError("local rotation series must be proper")
    rel=R[1:]@np.swapaxes(R[:-1],1,2)
    skew=.5*np.column_stack((rel[:,2,1]-rel[:,1,2],rel[:,0,2]-rel[:,2,0],rel[:,1,0]-rel[:,0,1]))
    sin=np.linalg.norm(skew,axis=1);cos=(np.trace(rel,axis1=1,axis2=2)-1.)/2.
    angle=np.arctan2(sin,cos)
    if np.any((sin<1e-10)&(cos<0.)):
        raise RetargetError("ambiguous near-pi angular increment")
    factor=np.divide(angle,sin,out=np.ones_like(angle),where=sin>1e-10)
    w=np.rad2deg(skew*factor[:,None])/dt
    return {"angular_velocity_deg_s":float(np.linalg.norm(w,axis=1).max()),
            "angular_acceleration_deg_s2":float(np.linalg.norm(np.diff(w,axis=0),axis=1).max()/dt),
            "angular_jerk_deg_s3":float(np.linalg.norm(np.diff(w,n=2,axis=0),axis=1).max()/dt**2),
            "not_joint_torque_or_acceptance_gate":True}


def _authored_body(asset, *, reachable_height=False, zero_twist_branch=False, selection_observer=None, lateral_transfer=False):
    route,plan,t=one_step_plan()
    tn={v:i for i,v in enumerate(asset["rig"]["jointNames"])}
    rest=apply_morphs(asset,{})
    tf=_frames(asset["joint_bind"],tn,False,U)
    masks=dict(zip(SIDES,foot_masks(rest),strict=True))
    marker={s:_fixed_foot_markers(rest,masks[s],asset["joint_bind"][tn[s+"_foot"]]) for s in SIDES}
    body={k:[] for k in ("hips","neck","head")}
    for s in SIDES:
        for x in ("hip","knee","ankle","heel","toe","shoulder","elbow","wrist"):
            body[s+"_"+x]=[]
    Rs=[];points=[];labels=[]
    local_rots={s+"_"+j:[] for s in SIDES for j in ("leg","knee","foot")}
    parents=asset["joint_parent"]
    def observe(i,t0,wp,wr,feet):
        for k in ("hips","neck","head"):body[k].append(wp[tn[k]])
        Rs.append(wr[tn["hips"]]@tf["hips"])
        for name in local_rots:
            j=tn[name];local_rots[name].append(wr[parents[j]].T@wr[j])
        sam=plan.at(t0);labels.append(sam["support"]);patch=[]
        for s in SIDES:
            for dst,src in (("hip","leg"),("knee","knee"),("ankle","foot"),
                            ("shoulder","arm"),("elbow","elbow"),("wrist","hand")):
                body[s+"_"+dst].append(wp[tn[s+"_"+src]])
            h,toe,ids=marker[s]
            body[s+"_heel"].append(feet[s][h]);body[s+"_toe"].append(feet[s][toe])
            if sam["feet"][s]["state"]=="stance":patch.extend(feet[s][ids][:,[0,2]])
        points.append(np.asarray(patch,dtype=np.float64).reshape(-1,2))
    diag=diagnose_authored_one_step(asset,sample_observer=observe,reachable_height=reachable_height,
                                    zero_twist_branch=zero_twist_branch,selection_observer=selection_observer,
                                    lateral_transfer=lateral_transfer)
    if len(Rs)!=241:
        if reachable_height:
            return None,None,None,None,diag
        raise RetargetError("expected unchanged scoped candidate numeric gate")
    if not reachable_height and not diag["partial_kinematic_gate"]:
        raise RetargetError("expected unchanged scoped candidate numeric gate")
    diag["local_angular_increment_dynamics"]={k:_local_rotation_dynamics(v,1./120.)
                                                for k,v in local_rots.items()}
    return {k:np.array(v) for k,v in body.items()},np.array(Rs),points,labels,diag


def geometric_root_lowering_witness(body):
    """Counterfactual distance law only, not new IK or modified actor."""
    out={}
    for s in SIDES:
        h,k,f=[body[s+"_"+x][0].astype(np.float64) for x in ("hip","knee","ankle")]
        u=np.linalg.norm(k-h);v=np.linalg.norm(f-k)
        values={}
        for label,hh in (("current",h),("without_authored_50mm_lowering",h+np.array([0.,ROOT_LOWERING,0.]))):
            d=float(np.linalg.norm(f-hh));cos=(d*d-u*u-v*v)/(2.*u*v)
            values[label]={"hip_ankle_distance_m":d,"segment_sum_m":float(u+v),
                           "extension_margin_m":float(u+v-d),
                           "geometric_knee_bend_deg":float(np.rad2deg(np.arccos(cos))) if -1.<=cos<=1. else None,
                           "not_an_IK_or_ROM_validation":True}
        out[s]=values
    return out


def audit_gait_cause(clip,asset):
    if reference_id_for_clip(clip)!="004" or asset["manifest"]["sourceWeightsSha256"]!=SOURCE_WEIGHTS:
        raise RetargetError("expected original 004 and official target")
    data=_source_frames(clip,asset,"right")
    native,_=evaluate_native_fk(clip)
    votes=marker_votes(native[:,[data["names"][x] for x in SOLE_NAMES]],clip.frame_time_s,
                       data["cal"].leg_length_native,data["cal"].stationary_floor_native)
    sb=_source_body(data,data["source_world"]);sr=data["pelvis"]@data["tf"]["hips"]
    sp,sl=_source_support(data,sb,votes)
    ab,ar,ap,al,diag=_authored_body(asset);dt=clip.frame_time_s;adt=1./120.
    match=choose_speed_window(sb["hips"],dt,ab["hips"],adt)
    quiet=data["cal"].frames;lo=quiet[0];hi=lo+30
    if hi>quiet[1]:raise RetargetError("no half-open same-duration quiet sample window")
    near=match["nearest_speed_only_not_accepted"]["source_ticks"]
    # Same bins of actual one-interval horizontal speeds, no resampling.
    # Non-contiguous intervals are not same gait phases; correlation of
    # disconnected samples is not treated as a periodic gait metric.
    a_speed=_speed(ab["hips"],adt);s_speed=_speed(sb["hips"],dt)
    bins=[]
    for low,high in ((0.,.05),(.05,.15),(.15,.25)):
        # Half-open disjoint bins, with the final .25 endpoint inclusive
        # up to float64 arithmetic error in the authored speed.
        stop=high+1e-12 if high==.25 else high
        aa=np.flatnonzero((a_speed>=low)&(a_speed<stop))
        ss=np.flatnonzero((s_speed>=low)&(s_speed<stop))
        row={"speed_bin_m_s":[low,high],"source_interval_count":len(ss),"ours_interval_count":len(aa),"not_matched_gait_phase":True}
        for s in SIDES:
            for label,body,ix in (("source",sb,ss),("ours",ab,aa)):
                k=_knee(*[body[s+"_"+x][ix] for x in ("hip","knee","ankle")])
                row[label+"_"+s+"_knee_geometry_deg"]=_q(k) if len(k) else None
        bins.append(row)
    return {
        "source_sha256":clip.sha256,"source_to_target_morphology_scale":data["scale"],
        "source_original_dt_s":dt,"ours_dt_s":adt,"no_source_time_edit":True,
        "support_source_is_unanimous_marker_proxies_not_contact_truth":True,
        "authored_support_is_fixed_patch_not_measured_force":True,
        "COM_proxy_weights_ours_not_human_mass":PROXY_WEIGHTS,
        "matched_two_second_window":match,
        "quiet_source_ticks":[lo,hi],"quiet_source_marker_reference_ticks":list(quiet),
        "same_nominal_quiet_duration_source":_subset_report(sb,sr,dt,sp,sl,lo,hi),
        "same_nominal_quiet_duration_ours":_subset_report(ab,ar,adt,ap,al,0,30),
        "source_nearest_speed_window_not_equivalent":_subset_report(sb,sr,dt,sp,sl,*near),
        "source_predeclared_walk_cycle_2859_3003_unmatched_speed":_subset_report(sb,sr,dt,sp,sl,2859,3003),
        "authored_full_step":metrics(ab,ar,adt,ap,al),
        "unpaired_actual_speed_bin_knee_geometry":bins,
        "initial_root_lowering_geometric_witness":geometric_root_lowering_witness(ab),
        "authored_partial_numeric_pass":diag["partial_kinematic_gate"],
        "full_natural_dynamic_gait_accepted":False}
