"""One measurement-derived repair of the 36-frame continuous HOLD candidate.

Two material points can exchange the modeled bearing role only at their
interpolated common minimum. Unknown marker frames keep no inferred contact;
their two ankle paths minimize third differences subject to nonpenetration.
The source clock/root, mapped orientations, existing ROM and all older test
limits are unchanged. No final actor pose or external data output.
"""
from __future__ import annotations

import math
import numpy as np

from .hold_support_transfer_diagnostic import (
    FIRST, LAST, LEFT_LAST, RIGHT_FIRST, SIDES, _source_and_maps,
    _targets, _fit_lists, _measure_block, _runs, explicit_marker_states,
    provisional_foot_vectors)
from .hold_constrained_retarget_diagnostic import (
    FLOOR, FLOOR_TOL_L, ANCHOR_RESIDUAL_L, SLIP_L_S, SOURCE_WEIGHTS,
    _source_frames, _partial_pose_frame)
from .constrained_retarget_prototype import (
    axis_rotation, fit_leg_candidates, choose_continuous, rotation_distance)
from .hold_gnm_transfer_diagnostic import split_stage_heading
from .retarget_math_prototype import RetargetError, decode_semantic_angles
from .gnm_io import apply_morphs
from .plant import foot_masks
from .lbs import linear_blend_skin


def _range(v):
    return [float(np.min(v)),float(np.max(v))]


def _small_so3(A,B,u):
    """One declared sub-tick interpolation of observed orientations.

    Relative geodesic, no replacement at original samples. Reject large
    angular ambiguity rather than manufacture intermediate motion.
    """
    a=np.asarray(A,dtype=np.float64); b=np.asarray(B,dtype=np.float64)
    for R in (a,b):
        if (R.shape!=(3,3) or not np.isfinite(R).all() or
                np.max(np.abs(R.T@R-np.eye(3)))>2e-6 or abs(np.linalg.det(R)-1)>2e-6):
            raise RetargetError("expected proper rotations")
    if not np.isfinite(u) or not 0 <= u <= 1:
        raise RetargetError("invalid sub-tick fraction")
    if u==0:return a.copy()
    if u==1:return b.copy()
    C=a.T@b
    skew=.5*np.array([C[2,1]-C[1,2], C[0,2]-C[2,0], C[1,0]-C[0,1]])
    sin=float(np.linalg.norm(skew)); cos=float((np.trace(C)-1.)/2.)
    angle=math.atan2(sin,cos)
    if angle>math.pi/2:raise RetargetError("sub-tick angular ambiguity")
    if sin<1e-12:return a.copy()
    return a@axis_rotation(skew/sin,u*angle)


def constrained_gap_minimum_jerk(base, unknown_first, unknown_last, lower_y):
    """Exact small convex least-squared-third-difference problem.

    Fix all measured-tick target values outside [first,last] exactly.
    Only Y has lower bounds; X/Z are ordinary least squares. Enumerate the
    at most 2**9 active bound sets; retain a KKT-certified global optimum.
    No adjustment times, source-root edits or threshold fitting.
    """
    v=np.asarray(base,dtype=np.float64)
    b=np.asarray(lower_y,dtype=np.float64)
    if v.ndim!=2 or v.shape[1]!=3 or not 7<=len(v)<=128:
        raise ValueError("unsupported bounded gap trajectory")
    n=len(v)
    if (not np.isfinite(v).all() or
            not 3<=unknown_first<=unknown_last<n-3 or
            not 1<=unknown_last-unknown_first+1<=9 or
            b.shape!=(unknown_last-unknown_first+1,) or not np.isfinite(b).all()):
        raise ValueError("unsupported bounded gap problem")
    ii=np.arange(unknown_first,unknown_last+1)
    D=np.diff(np.eye(n),n=3,axis=0)
    M=D[:,ii]; H=M.T@M
    fixed=v.copy();fixed[ii]=0.
    rhs=-M.T@(D@fixed)
    solution=fixed.copy()
    solution[ii]=np.linalg.solve(H,rhs)
    y_rhs=rhs[:,1]
    best=None
    for mask in range(1<<len(ii)):
        act=np.array([bool(mask & (1<<j)) for j in range(len(ii))])
        free=~act; yy=np.empty(len(ii));yy[act]=b[act]
        if np.any(free):
            yy[free]=np.linalg.solve(H[np.ix_(free,free)],
                y_rhs[free]-H[np.ix_(free,act)]@yy[act])
        grad=H@yy-y_rhs
        if (np.any(yy<b-1e-11) or np.any(grad[act]<-1e-10) or
                np.any(np.abs(grad[free])>1e-10)):
            continue
        obj=float(yy@H@yy-2*y_rhs@yy)
        if best is None or obj<best[0]:best=(obj,yy.copy(),act.copy(),grad.copy())
    if best is None:raise RetargetError("no KKT-certified bounded gap optimum")
    solution[ii,1]=best[1]
    if not np.array_equal(solution[:unknown_first],v[:unknown_first]) or not np.array_equal(
            solution[unknown_last+1:],v[unknown_last+1:]):
        raise RetargetError("fixed samples changed")
    def loss(x):return float(np.sum((D@x)**2))
    return solution,{"unknown_ticks":len(ii),"active_Y_lower_bound_count":int(best[2].sum()),
        "bound_min_clearance_m":float(np.min(solution[ii,1]-b)),
        "max_change_to_prior_m":float(np.linalg.norm(solution-v,axis=1).max()),
        "prior_third_difference_squared_sum_m2":loss(v),
        "new_third_difference_squared_sum_m2":loss(solution),
        "free_gradient_abs_max":float(np.max(np.abs(best[3][~best[2]]),initial=0.)),
        "active_negative_gradient_max":float(max(0.,-np.min(best[3][best[2]],initial=0.)))}


def one_minimum_transfer(vectors, old, first_index, tol, at_fraction):
    """Solve a single change of lowest material ID without position jump.

    Find exactly one observed lowest-ID change, and the common-minimum
    instant in its declared interpolation. No repeated reassignment.
    """
    v=np.asarray(vectors,dtype=np.float64)
    if (v.ndim!=3 or v.shape[-1]!=3 or len(v)<3 or
            not np.isfinite(v).all() or not 0<=old<v.shape[1] or
            not 0<=first_index<len(v)-2 or not np.isfinite(tol) or tol<=0):
        raise ValueError("invalid bearing vectors")
    minimum=np.argmin(v[first_index:,:,1],axis=1)
    changes=np.flatnonzero(np.diff(minimum))+first_index+1
    if minimum[0]!=old or len(changes)!=1:
        raise RetargetError("expected exactly one observed minimum-ID change")
    j=int(changes[0]);new=int(minimum[j-first_index])
    def difference(u):
        q=np.asarray(at_fraction(j-1,j,u),dtype=np.float64)
        if q.shape!=v.shape[1:] or not np.isfinite(q).all():
            raise RetargetError("invalid interpolated geometry")
        return float(q[new,1]-q[old,1]),q
    aa,bb=0.,1.
    d0,q0=difference(0.);d1,q1=difference(1.)
    if (not np.allclose(q0,v[j-1],atol=1e-10,rtol=0) or
            not np.allclose(q1,v[j],atol=1e-10,rtol=0) or d0<=0 or d1>=0):
        raise RetargetError("observed heights do not bracket contact switch")
    # This local root is derived from the declared geodesic, not a
    # manufactured force timing. A sampled monotonicity check guards ambiguity.
    samples=[difference(u)[0] for u in np.linspace(0.,1.,17)]
    if np.any(np.diff(samples)>=0):raise RetargetError("ambiguous sub-tick bearing crossing")
    for _ in range(45):
        mid=.5*(aa+bb);dm,_=difference(mid)
        if dm>0:aa=mid
        else:bb=mid
    alpha=.5*(aa+bb);diff,q=difference(alpha)
    gap=float(max(q[old,1],q[new,1])-q[:,1].min())
    if abs(diff)>1e-10 or gap>tol:
        raise RetargetError("crossing points are not both at geometric minimum")
    return j,new,alpha,q,{"relative_height_before_after_m":[d0,d1],
        "difference_at_crossing_m":diff,"max_crossing_clearance_m":gap,
        "point_separation_at_crossing_m":float(np.linalg.norm(q[new]-q[old])),
        "subtick_fraction_since_previous_sample":alpha}


def _vectors_for(data,asset,local,spec,ticks):
    base=apply_morphs(asset,{})
    out={};args={}
    for s in SIDES:
        ids,_,_,_,_=spec[s];bind=data["bind"];tn=data["tn"]
        f,t=[tn[s+"_"+k] for k in ("foot","toe_base")]
        w=np.sum(asset["skin_weight"][ids]*(asset["skin_index"][ids]==t),axis=1)
        x=base[ids].astype(np.float64); rot=data["world"][s+"_foot"][ticks]
        toe_rot=local[s][ticks]
        a=(x,w,bind[f],bind[t])
        args[s]=(a,toe_rot,rot)
        out[s]=np.array([provisional_foot_vectors(*a,L,R)
                         for L,R in zip(toe_rot,rot,strict=True)])
    return out,args


def _pelvis_rejections(data,asset,ticks):
    _,rel=split_stage_heading(data["pelvis"][data["first"]:data["last"]+1],
                             data["root"][data["first"]],data["root"][data["last"]])
    rejected=[]
    for i in ticks:
        try:decode_semantic_angles("hips",rel[i-data["first"]],asset["rig"]["rom"])
        except RetargetError:rejected.append(int(i))
    return rejected


def _subtick(data,asset,local,targets,spec_old,spec_new,ticks,j,alpha,q,vectors,args,candidates,masks,dt):
    """Inspect genuine weighted common point at the declared interpolation.

    Source quantities inside this one sub-tick are explicitly interpolated,
    not additional measurements. No synthetic sample is inserted into the
    real sample timeline or later reported as measured.
    """
    a0,a1=int(ticks[j-1]),int(ticks[j]);bind=data["bind"];tn=data["tn"]
    root=(1-alpha)*data["root"][a0]+alpha*data["root"][a1]
    pelvic=_small_so3(data["pelvis"][a0],data["pelvis"][a1],alpha)
    # Global stage-heading split fixed by source cycle.
    from .hold_gnm_transfer_diagnostic import _yaw_matrix
    try:decode_semantic_angles("hips",_yaw_matrix(data["yaw"]).T@pelvic,asset["rig"]["rom"])
    except RetargetError:return {"actual_weighted":False,"pelvis_ROM_valid":False}
    rom=asset["rig"]["rom"];solutions={};foot_rot={};leaf_rot={}
    for s in SIDES:
        h,k,f=[bind[tn[s+"_"+key]] for key in ("leg","knee","foot")]
        hip=root+pelvic@(h-bind[tn["hips"]])
        ar,leafs,rots=args[s]
        foot_rot[s]=_small_so3(rots[j-1],rots[j],alpha)
        leaf_rot[s]=_small_so3(leafs[j-1],leafs[j],alpha)
        goals,_=targets[s]
        ankle=(1-alpha)*goals[j-1]+alpha*goals[j]
        if s=="right":
            ankle=spec_old[s][2]-q[spec_old[s][1]]
        prefs=[_small_so3(data["prefs"][s+"_"+key][a0],
                          data["prefs"][s+"_"+key][a1],alpha)
               for key in ("leg","knee","foot")]
        sols,count=fit_leg_candidates(s,k-h,f-k,data["tf"][s+"_knee"][:,0],
            pelvic,hip,ankle,foot_rot[s],prefs,rom)
        if not sols:return {"actual_weighted":False,"side_rejected":s,"reach_exists":bool(count)}
        # Select one branch consistent with incumbent full measured sequence;
        # never change the measured-tick branches for sub-tick convenience.
        prior=choose_continuous(candidates[s],dt)
        def con(c,a):
            return sum(rotation_distance(x,y) for x,y in zip(
                (c.hip_rotation,c.knee_rotation,c.foot_rotation),
                (a.hip_rotation,a.knee_rotation,a.foot_rotation),strict=True))
        c=min(sols,key=lambda q:con(q,prior[j-1])+con(q,prior[j]))
        solutions[s]=[c]
    d=dict(data,root=root[None],pelvis=pelvic[None])
    wp,wr,cor=_partial_pose_frame(d,asset,solutions,0,0)
    for s in SIDES:
        foot,toe=[tn[s+"_"+key] for key in ("foot","toe_base")]
        wr[toe]=wr[foot]@leaf_rot[s]
    both=np.flatnonzero(masks["left"]|masks["right"])
    subset={"positions":asset["positions"][both],
            "morphs":{k:v[both] for k,v in asset["morphs"].items()},
            "correctives":{k:v[both] for k,v in asset["correctives"].items()}}
    rest=apply_morphs(subset,{},cor)
    sk=linear_blend_skin(rest,asset["joint_bind"],asset["skin_index"][both],
                        asset["skin_weight"][both],wp.astype(np.float32),wr.astype(np.float32))
    if not np.isfinite(sk).all():raise RetargetError("nonfinite weighted sub-tick feet")
    right=sk[masks["right"][both]];left=sk[masks["left"][both]]
    ro,rs=spec_old["right"],spec_new["right"]
    delta=[float(np.linalg.norm(right[pp[1]]-pp[2])) for pp in (ro,rs)]
    gap=[float(abs(right[pp[1],1]-FLOOR)) for pp in (ro,rs)]
    rmin=float(right[:,1].min()-FLOOR);lmin=float(left[:,1].min()-FLOOR)
    L=data["lengths"]["right"]
    return {"actual_weighted":True,"interpolated_not_measured":True,
            "both_legs_existing_ROM_valid":True, "old_new_station_errors_m":delta,
            "old_new_floor_gaps_m":gap,"right_surface_floor_m":rmin,"left_surface_floor_m":lmin,
            "both_points_floor_and_anchor":max(delta)/L<=ANCHOR_RESIDUAL_L and max(gap)/L<FLOOR_TOL_L,
            "stance_floor":abs(rmin)/L<FLOOR_TOL_L,
            "both_nonpenetration":rmin/L>=-FLOOR_TOL_L and lmin/data["lengths"]["left"]>=-FLOOR_TOL_L}


def diagnose_support_roll(clip,asset,frame_callback=None,visual_frames=(),support_trace_callback=None):
    selected=tuple(visual_frames)
    if (len(selected)>8 or len(set(selected))!=len(selected) or
            any(type(i) is not int or not FIRST<=i<=LAST for i in selected) or
            bool(selected)!=(frame_callback is not None)):
        raise ValueError("invalid optional local-only visual callback selection")
    names,tn,local,meta,votes=_source_and_maps(clip,asset)
    state=explicit_marker_states(votes,FIRST,LAST)
    if state["no_marker_votes"]!=list(range(LEFT_LAST+1,RIGHT_FIRST)):
        raise RetargetError("unknown marker interval changed")
    data=_source_frames(clip,asset,"right")
    masks=dict(zip(SIDES,foot_masks(apply_morphs(asset,{})),strict=True))
    ticks=np.arange(FIRST,LAST+1);dt=clip.frame_time_s
    baseline,spec,seed=_targets(data,asset,local,masks,ticks)
    vectors,args=_vectors_for(data,asset,local,spec,ticks)
    ar,L,R=args["right"]
    def interp(a,b,u):
        return provisional_foot_vectors(*ar,_small_so3(L[a],L[b],u),_small_so3(R[a],R[b],u))
    old=spec["right"][1];station=spec["right"][2];length=data["lengths"]["right"]
    j,new,alpha,q,roll=one_minimum_transfer(vectors["right"],old,RIGHT_FIRST-FIRST,
                                          FLOOR_TOL_L*length,interp)
    new_station=station+(q[new]-q[old]);new_station[1]=FLOOR
    closure=float(np.linalg.norm((station-q[old])-(new_station-q[new])))
    if closure>=1e-9:raise RetargetError("seam requires a discontinuous ankle")
    ids=spec["right"][0];tri=np.asarray(asset["indices"]).reshape(-1,3)
    both_tri=int(np.sum(np.sum((tri==ids[old])|(tri==ids[new]),axis=1)==2))
    roll.update(real_sample_frames=[int(ticks[j-1]),int(ticks[j])],
                interpolated_time_from_first_sample_s=(j-1+alpha)*dt,
                geometric_ankle_goal_closure_m=closure,
                common_mesh_edge_triangles=both_tri,
                never_reassign_point_within_each_phase=True,
                not_measured_pressure_or_continuous_contact_patch=True)
    # Change right contact only after the one crossing. Preserve every
    # previous point target in each earlier declared phase as appropriate.
    revised={s:(baseline[s][0].copy(),baseline[s][1]) for s in SIDES}
    revised["right"][0][j:]=new_station-vectors["right"][j:,new]
    gap0=LEFT_LAST+1-FIRST;gap1=RIGHT_FIRST-1-FIRST
    gap_report={}
    for s in SIDES:
        lower=FLOOR-vectors[s][gap0:gap1+1,:,1].min(axis=1)
        target,help=constrained_gap_minimum_jerk(revised[s][0],gap0,gap1,lower)
        revised[s]=(target,revised[s][1]);gap_report[s]=help
    # Full measured-tick IK solved once with these goals. No patch-up or
    # tuning when any gate fails.
    candidates,diag=_fit_lists(data,asset,revised,ticks)
    bad_pelvis=_pelvis_rejections(data,asset,ticks)
    joint_ok=np.array([bool(candidates["left"][i] and candidates["right"][i]) and t not in bad_pelvis
                       for i,t in enumerate(ticks)])
    blocks=_runs(joint_ok,FIRST)
    oo=dict(spec,right=(ids,old,station,RIGHT_FIRST,int(ticks[j-1])))
    nn=dict(spec,right=(ids,new,new_station,int(ticks[j]),LAST))
    report={"source_sha256":clip.sha256,"target_weights_sha256":SOURCE_WEIGHTS,
            "window":[FIRST,LAST],"marker_uncertainty":state,"root_source_clock_ROM_changed":False,
            "no_contact_enforced_in_unknown":True,"geometry_roll":roll,"minimum_jerk_gap":gap_report,
            "existing_joint_feasibility":diag,"pelvis_ROM_rejections":bad_pelvis,
            "full_measured_timeline_joint_valid":bool(joint_ok.all()),
            "valid_blocks_not_stitched":[list(b) for b in blocks],
            "old_phase_weighted_blocks":[_measure_block(data,asset,local,oo,b,masks,candidates,dt) for b in blocks],
            "new_phase_weighted_blocks":[_measure_block(data,asset,local,nn,b,masks,candidates,dt) for b in blocks],
            "toe_clinical_ROM_validated":False,"physical_transfer_or_gait_accepted":False}
    if joint_ok.all():
        report["weighted_subtick"]=_subtick(data,asset,local,revised,oo,nn,ticks,j,alpha,q,vectors,args,
                                            candidates,masks,dt)
    def passes(block):
        return block.get("weighted_evaluated",False) and all(
            side["nonpenetration"] and side["source_relative_ankle_jerk_guard_1_15"] and
            all(side.get("conditional_support",{}).get("gates",{}).values())
            for side in block["sides"].values())
    sub=report.get("weighted_subtick",{})
    report["conditional_discrete_and_one_subtick_numeric_pass"]=bool(
        joint_ok.all() and len(blocks)==1 and
        all(passes(b) for k in ("old_phase_weighted_blocks","new_phase_weighted_blocks") for b in report[k])
        and sub.get("actual_weighted") and sub.get("both_legs_existing_ROM_valid") and
        sub.get("both_points_floor_and_anchor") and sub.get("stance_floor") and sub.get("both_nonpenetration"))
    report["local_corrected_visual_frames_emitted"]=0
    report["local_support_trace_frames_emitted"]=0
    if frame_callback is not None and report["conditional_discrete_and_one_subtick_numeric_pass"]:
        seq={s:choose_continuous(candidates[s],dt) for s in SIDES}
        for i in selected:
            wp,wr,cor=_partial_pose_frame(data,asset,seq,i-FIRST,i)
            for s in SIDES:
                foot,toe=[tn[s+"_"+key] for key in ("foot","toe_base")]
                wr[toe]=wr[foot]@local[s][i]
            p=wp.astype(np.float32);r=wr.astype(np.float32)
            p.flags.writeable=False;r.flags.writeable=False
            frame_callback(i,(i-FIRST)*dt,p,r,dict(cor))
            report["local_corrected_visual_frames_emitted"]+=1
    if support_trace_callback is not None and report["conditional_discrete_and_one_subtick_numeric_pass"]:
        # Exact gated pose; only local foot surfaces and material-reference
        # metadata are handed to the explicitly supplied diagnostic callback.
        seq={s:choose_continuous(candidates[s],dt) for s in SIDES}
        both=np.flatnonzero(masks["left"]|masks["right"])
        region={s:masks[s][both] for s in SIDES}
        subset={"positions":asset["positions"][both],
                "morphs":{k:v[both] for k,v in asset["morphs"].items()},
                "correctives":{k:v[both] for k,v in asset["correctives"].items()}}
        for k,i in enumerate(ticks):
            i=int(i)
            wp,wr,cor=_partial_pose_frame(data,asset,seq,k,i)
            for s in SIDES:
                foot,toe=[tn[s+"_"+key] for key in ("foot","toe_base")]
                wr[toe]=wr[foot]@local[s][i]
            sk=linear_blend_skin(apply_morphs(subset,{},cor),asset["joint_bind"],asset["skin_index"][both],
                                asset["skin_weight"][both],wp.astype(np.float32),wr.astype(np.float32))
            feet={s:sk[region[s]].astype(np.float64) for s in SIDES}
            ankles={s:wp[tn[s+"_foot"]].copy() for s in SIDES}
            root=wp[tn["hips"]].copy()
            for ary in [root,*feet.values(),*ankles.values()]:
                if not np.isfinite(ary).all():raise RetargetError("nonfinite local support trace")
                ary.flags.writeable=False
            state=None
            if FIRST<=i<=LEFT_LAST:
                state=("left_conditional","left",oo["left"][1],oo["left"][2].copy())
            elif RIGHT_FIRST<=i<int(ticks[j]):
                state=("right_old_conditional","right",oo["right"][1],oo["right"][2].copy())
            elif int(ticks[j])<=i<=LAST:
                state=("right_new_conditional","right",nn["right"][1],nn["right"][2].copy())
            if state is not None:state[3].flags.writeable=False
            support_trace_callback(i,k*dt,root,feet,ankles,state)
            report["local_support_trace_frames_emitted"]+=1
    return report
