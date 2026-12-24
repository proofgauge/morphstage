"""HOLD 004: one fixed endpoint-C2 ankle bridge across prior sole exchange.

No source samples, clock, rotations, root, support IDs or floor limits are
adjusted. Actual weighted skin/ROM are checked strictly; the interpolation
and its two near-floor bearing points are simulations, not force evidence.
This is not a production gait solver.
"""
from __future__ import annotations
import json
import math
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blender"))
from lib.hold_bvh_intake import HOLD_REFERENCES, parse_hold_reference
from lib.gnm_io import apply_morphs, load_gnm_asset
from lib.hold_support_transfer_diagnostic import (
    FIRST, LAST, LEFT_LAST, RIGHT_FIRST, SIDES, _source_and_maps, _targets, _fit_lists,
    provisional_foot_vectors, explicit_marker_states)
from lib.hold_support_roll_diagnostic import (
    diagnose_support_roll, _vectors_for, _small_so3, one_minimum_transfer,
    constrained_gap_minimum_jerk, _pelvis_rejections)
from lib.hold_constrained_retarget_diagnostic import (
    _source_frames, _partial_pose_frame, FLOOR, FLOOR_TOL_L, ANCHOR_RESIDUAL_L, SLIP_L_S)
from lib.hold_gnm_transfer_diagnostic import _yaw_matrix
from lib.constrained_retarget_prototype import (
    LegCandidate, choose_continuous, hinge_reach_angles, align_vectors,
    axis_rotation, rotation_distance)
from lib.retarget_math_prototype import RetargetError, decode_semantic_angles, _limits
from lib.plant import foot_masks
from lib.lbs import linear_blend_skin


def skew_log(A, B, dt):
    """Analytic generator of the old relative geodesic, radians/second."""
    C=np.asarray(A).T@np.asarray(B)
    s=.5*(C-C.T)
    sn=float(np.linalg.norm([s[2,1],s[0,2],s[1,0]]))
    ang=math.atan2(sn,float((np.trace(C)-1.)/2.))
    if ang>math.pi/2 or not np.isfinite(dt) or dt<=0:
        raise RetargetError("ambiguous geodesic derivative")
    return np.zeros((3,3)) if sn<1e-12 else s*(ang/(sn*dt))


def vector_jet(args, L0, L1, R0, R1, u, dt):
    """Position, velocity, acceleration of the previous geometry seed.

    Analytic derivatives, not finite-difference fitting of source data.
    The true full-weight runtime mesh is checked separately.
    """
    p,w,ankle,toe=args
    L=_small_so3(L0,L1,u); R=_small_so3(R0,R1,u)
    kl=skew_log(L0,L1,dt); kr=skew_log(R0,R1,dt)
    v=p-ankle+((p-toe)@(L.T-np.eye(3)))*w[:,None]
    dv=((p-toe)@kl.T@L.T)*w[:,None]
    ddv=((p-toe)@(kl@kl).T@L.T)*w[:,None]
    return (v@R.T,(v@kr.T+dv)@R.T,
            (v@(kr@kr).T+2*dv@kr.T+ddv)@R.T)


def quintic_bridge(a, b, dt):
    """Unique polynomial with position, velocity, acceleration at each end."""
    a,b=np.asarray(a,dtype=np.float64),np.asarray(b,dtype=np.float64)
    if a.shape!=(3,3) or b.shape!=(3,3) or not np.isfinite([a,b]).all() or not np.isfinite(dt) or dt<=0:
        raise ValueError("invalid Hermite endpoint jets")
    c=np.zeros((6,3));c[0]=a[0];c[1]=a[1]*dt;c[2]=.5*a[2]*dt**2
    e=np.stack((b[0]-c[:3].sum(axis=0),b[1]*dt-c[1]-2*c[2],
                b[2]*dt**2-2*c[2]))
    c[3:]=np.linalg.solve(np.array([[1.,1.,1.],[3.,4.,5.],[6.,12.,20.]]),e)
    return c


def eval_jet(c,u,dt):
    return np.stack((sum(c[i]*u**i for i in range(6)),
        sum(i*c[i]*u**(i-1) for i in range(1,6))/dt,
        sum(i*(i-1)*c[i]*u**(i-2) for i in range(2,6))/dt**2,
        sum(i*(i-1)*(i-2)*c[i]*u**(i-3) for i in range(3,6))/dt**3))


def continuous_leg(side,data,rom,hip,ankle,pelvis,footR,prefs,c0,c1,u):
    """Continue the two incumbent branch parameters, not a new grid search.

    The old fit endpoints must have one unambiguous hinge root; retain the
    existing native knee ROM and semantic hip/foot limits. Interpolate the
    incumbent twist without a new one-degree lattice selection at subticks.
    """
    tn=data["tn"];bind=data["bind"]
    h,k,f=[bind[tn[side+"_"+name]] for name in ("leg","knee","foot")]
    upper,lower,axis=k-h,f-k,data["tf"][side+"_knee"][:,0]
    d=pelvis.T@(ankle-hip)
    roots=hinge_reach_angles(upper,lower,axis,float(np.linalg.norm(d)),_limits(rom,side+"_knee")[0])
    if len(roots)!=1:raise RetargetError("continuous diagnostic requires one unambiguous knee branch")
    angle=roots[0]; knee=axis_rotation(axis,angle); seg=upper+knee@lower
    initial=align_vectors(prefs[0]@seg,d)@prefs[0]
    delta=(c1.twist_rad-c0.twist_rad+math.pi)%math.tau-math.pi
    if abs(delta)>=math.pi/2:raise RetargetError("ambiguous incumbent twist")
    twist=c0.twist_rad+u*delta
    r=axis_rotation(d,twist)@initial
    foot=(pelvis@r@knee).T@footR
    def sem(name,R):
        x=decode_semantic_angles(name,R,rom)
        return (x.flex,x.yaw,x.roll)
    sh,sf=sem(side+"_leg",r),sem(side+"_foot",foot)
    err=float(np.linalg.norm(hip+pelvis@r@seg-ankle))
    if err>2e-8:raise RetargetError("continuous branch ankle reconstruction")
    return LegCandidate(r,knee,foot,math.degrees(angle),sh,sf,twist,err,
        tuple(rotation_distance(a,b) for a,b in zip((r,knee,foot),prefs,strict=True)))


def diagnose(clip,asset):
    previous=diagnose_support_roll(clip,asset)
    if not previous["conditional_discrete_and_one_subtick_numeric_pass"]:
        return {"baseline_gate":False,"previous_support":previous,"accepted":False}
    _,tn,local,meta,votes=_source_and_maps(clip,asset)
    state=explicit_marker_states(votes,FIRST,LAST)
    data=_source_frames(clip,asset,"right")
    ticks=np.arange(FIRST,LAST+1);dt=clip.frame_time_s;rom=asset["rig"]["rom"]
    masks=dict(zip(SIDES,foot_masks(apply_morphs(asset,{})),strict=True))
    targets,spec,_=_targets(data,asset,local,masks,ticks)
    vectors,args=_vectors_for(data,asset,local,spec,ticks)
    ar,L,R=args["right"]
    def interp(a,b,u):
        return provisional_foot_vectors(*ar,_small_so3(L[a],L[b],u),_small_so3(R[a],R[b],u))
    ids,old,station,_,_=spec["right"]
    j,new,alpha,q,old_report=one_minimum_transfer(vectors["right"],old,RIGHT_FIRST-FIRST,
        FLOOR_TOL_L*data["lengths"]["right"],interp)
    begin,end=int(ticks[j-1]),int(ticks[j])
    if (begin,end)!=(2946,2947):raise RetargetError("unexpected candidate interval")
    new_station=station+(q[new]-q[old]);new_station[1]=FLOOR
    targets["right"][0][j:]=new_station-vectors["right"][j:,new]
    gap0=LEFT_LAST+1-FIRST;gap1=RIGHT_FIRST-1-FIRST
    for s in SIDES:
        lower=FLOOR-vectors[s][gap0:gap1+1,:,1].min(axis=1)
        x,_=constrained_gap_minimum_jerk(targets[s][0],gap0,gap1,lower)
        targets[s]=(x,targets[s][1])
    cs,diag=_fit_lists(data,asset,targets,ticks)
    if _pelvis_rejections(data,asset,ticks) or not all(c for s in SIDES for c in cs[s]):
        raise RetargetError("baseline measured pose changed")
    seq={s:choose_continuous(cs[s],dt) for s in SIDES}
    def jet(u):
        return vector_jet(ar,L[j-1],L[j],R[j-1],R[j],u,dt)
    def goal_jet(u,idx,anchor):
        z=np.stack(jet(u))[:,idx,:]
        out=-z;out[0]+=anchor;return out
    before=goal_jet(alpha,old,station);after=goal_jet(alpha,new,new_station)
    # At the neighboring original source knots (still same piecewise SO(3)
    # interpolation), quantify derivative mismatches that this local bridge
    # does not change. These are not part of the one candidate's continuity.
    incoming=-np.stack(vector_jet(ar,L[j-2],L[j-1],R[j-2],R[j-1],1.,dt))[:,old,:]
    outgoing=-np.stack(vector_jet(ar,L[j],L[j+1],R[j],R[j+1],0.,dt))[:,new,:]
    a=goal_jet(0.,old,station);b=goal_jet(1.,new,new_station)
    coef=quintic_bridge(a,b,dt)
    endpoint_error=np.max(np.abs(np.stack((eval_jet(coef,0.,dt)[:3]-a,eval_jet(coef,1.,dt)[:3]-b))),axis=(0,2))
    if not np.all(endpoint_error<[1e-10,1e-8,1e-6]):raise RetargetError("Hermite endpoint mismatch")
    # Actual shared endpoint poses from the complete old 36 measured samples.
    both=np.flatnonzero(masks["left"]|masks["right"])
    local_masks={s:masks[s][both] for s in SIDES}
    subset={"positions":asset["positions"][both],"morphs":{k:v[both] for k,v in asset["morphs"].items()},
            "correctives":{k:v[both] for k,v in asset["correctives"].items()}}
    bone_pairs=[(tn[s+"_"+x],tn[s+"_"+y]) for s in SIDES
        for x,y in (("leg","knee"),("knee","foot"),("foot","toe_base"))]
    tri=np.asarray(asset["indices"]).reshape(-1,3)
    remap=np.full(len(asset["positions"]),-1,dtype=int);remap[both]=np.arange(len(both))
    foot_tri=remap[tri[np.all(masks["right"][tri],axis=1)]]
    src_n=data["names"];bind=data["bind"]
    floor_tol=FLOOR_TOL_L*data["lengths"]["right"]
    us=np.unique(np.r_[np.linspace(0.,1.,129),alpha])
    def one_pose(u,ankle_goal):
        root=(1-u)*data["root"][begin]+u*data["root"][end]
        pelvis=_small_so3(data["pelvis"][begin],data["pelvis"][end],u)
        decode_semantic_angles("hips",_yaw_matrix(data["yaw"]).T@pelvis,rom)
        rworld={s:_small_so3(data["world"][s+"_foot"][begin],data["world"][s+"_foot"][end],u) for s in SIDES}
        cont={}
        for s in SIDES:
            hip=root+pelvis@(bind[tn[s+"_leg"]]-bind[tn["hips"]])
            goal=ankle_goal if s=="right" else (1-u)*targets[s][0][j-1]+u*targets[s][0][j]
            prefs=[_small_so3(data["prefs"][s+"_"+name][begin],data["prefs"][s+"_"+name][end],u)
                   for name in ("leg","knee","foot")]
            cont[s]=[continuous_leg(s,data,rom,hip,goal,pelvis,rworld[s],prefs,seq[s][j-1],seq[s][j],u)]
        wp,wr,cor=_partial_pose_frame(dict(data,root=root[None],pelvis=pelvis[None]),asset,cont,0,0)
        for s in SIDES:
            f,t=[tn[s+"_"+n] for n in ("foot","toe_base")]
            wr[t]=wr[f]@_small_so3(local[s][begin],local[s][end],u)
        skin=linear_blend_skin(apply_morphs(subset,{},cor),asset["joint_bind"],asset["skin_index"][both],
            asset["skin_weight"][both],wp.astype(np.float32),wr.astype(np.float32)).astype(np.float64)
        if not np.isfinite(skin).all():raise RetargetError("nonfinite true weighted feet")
        f={s:skin[local_masks[s]] for s in SIDES}
        pts=f["right"][[old,new]]
        floor={s:float(f[s][:,1].min()-FLOOR) for s in SIDES}
        ft=skin[foot_tri];near=np.all(np.abs(ft[:,:,1]-FLOOR)<floor_tol,axis=1)
        area=.5*np.linalg.norm(np.cross(ft[:,1]-ft[:,0],ft[:,2]-ft[:,0]),axis=1)
        bone_err=max(abs(float(np.linalg.norm(wp[x]-wp[y])-np.linalg.norm(bind[x]-bind[y]))) for x,y in bone_pairs)
        # Exact endpoints versus previously solved actual pose.
        enderr=0.
        if u in (0.,1.):
            ii=j-1 if u==0. else j;ff=begin if u==0. else end
            ow,orr,oc=_partial_pose_frame(data,asset,seq,ii,ff)
            enderr=float(max(np.max(np.abs(wp-ow)),np.max(np.abs(wr[[tn[s+"_"+n] for s in SIDES for n in ("leg","knee","foot")]]-
                orr[[tn[s+"_"+n] for s in SIDES for n in ("leg","knee","foot")]]))))
        return dict(points=pts,floor=floor,bone=bone_err,area=float(area[near].sum()),enderr=enderr,
            pose={s:np.array([*cont[s][0].semantic_hip,cont[s][0].knee_flex_deg,*cont[s][0].semantic_foot]) for s in SIDES},
            ankle={s:wp[tn[s+"_foot"]].copy() for s in SIDES})
    report={}
    for mode in ("piecewise_fixed","one_interval_C2"):
        rows=[];failed=[];goals=[]
        for u in us:
            jj=goal_jet(u,old,station) if u<=alpha else goal_jet(u,new,new_station)
            g=jj[0] if mode=="piecewise_fixed" else eval_jet(coef,u,dt)[0]
            goals.append(g)
            try:rows.append(one_pose(float(u),g))
            except RetargetError as e:failed.append([float(u),str(e)]);rows.append(None)
        if failed:
            report[mode]={"actual_samples":len(us)-len(failed),"rejected":failed,"gates_pass":False}
            continue
        pts=np.stack([r["points"] for r in rows])
        fl={s:np.array([r["floor"][s] for r in rows]) for s in SIDES}
        use_new=us>alpha
        who=use_new.astype(int);chosen=pts[np.arange(len(us)),who]
        anchor=np.stack((station,new_station))[who]
        err=np.linalg.norm(chosen-anchor,axis=1);gap=np.abs(chosen[:,1]-FLOOR)
        # Use uniform 129 grid for finite differences (do not straddle station-ID switch).
        measures=[]
        for k,condition in enumerate((~use_new,use_new)):
            sub=np.flatnonzero(condition)
            if len(sub)>1:
                v=np.linalg.norm(np.diff(pts[sub,k][:,[0,2]],axis=0),axis=1)/(np.diff(us[sub])*dt)
                measures.append(float(v.max()))
        vslip=max(measures)
        uniform=np.flatnonzero(np.isin(us,np.linspace(0.,1.,129)))
        step=dt/128.
        ankle={s:np.stack([r["ankle"][s] for r in rows])[uniform] for s in SIDES}
        angles={s:np.stack([r["pose"][s] for r in rows])[uniform] for s in SIDES}
        def diffs(v):
            return [float(np.max(np.linalg.norm(np.diff(v,n=n,axis=0),axis=1))/step**n) for n in (1,2,3)]
        actual_points_floor=bool(max(gap)<floor_tol)
        gate={"right_stance_floor":bool(max(np.abs(fl["right"]))<floor_tol),
            "right_active_point_floor":actual_points_floor,
            "fixed_station_anchor":bool(max(err)/data["lengths"]["right"]<=ANCHOR_RESIDUAL_L),
            "same_station_horizontal_slip":vslip/data["lengths"]["right"]<=SLIP_L_S,
            "both_nonpenetration":all(float(fl[s].min())/data["lengths"][s]>=-FLOOR_TOL_L for s in SIDES),
            "all_legacy_ROM_reach":True,"endpoint_pose_same":max(r["enderr"] for r in rows)<2e-7,
            "bone_length_residual":max(r["bone"] for r in rows)<2e-8}
        # Actual ankle values are calculated from double precision FK. A
        # sub-tick derivative is not comparable to a source 120Hz third
        # difference; report it separately rather than silently change
        # the previously accepted 120Hz ratio 1.15.
        report[mode]={"actual_samples":len(us),"gates":gate,"gates_pass":all(gate.values()),
            "right_floor_min_max_m":[float(fl["right"].min()),float(fl["right"].max())],
            "left_floor_min_max_m":[float(fl["left"].min()),float(fl["left"].max())],
            "active_point_floor_abs_max_m":float(gap.max()),"active_station_error_max_m":float(err.max()),
            "actual_active_same_station_horizontal_speed_m_s":vslip,
            "strict_near_floor_triangle_area_min_max_m2":[min(r["area"] for r in rows),max(r["area"] for r in rows)],
            "max_weighted_floor_error_u":float(us[np.argmax(np.abs(fl["right"]))]),
            "max_bone_length_residual_m":max(r["bone"] for r in rows),
            "max_endpoint_pose_component_error":max(r["enderr"] for r in rows),
            "subtick_ankle_fd_velocity_acceleration_jerk":{s:diffs(ankle[s]) for s in SIDES},
            "subtick_joint_semantic_fd_velocity_acceleration_jerk_deg":{s:diffs(angles[s]) for s in SIDES},
            "max_ankle_goal_delta_from_piecewise_m":float(np.linalg.norm(np.stack(goals)-
                np.stack([goal_jet(u,old,station)[0] if u<=alpha else goal_jet(u,new,new_station)[0] for u in us]),axis=1).max())}
    # Independent analytic velocity and acceleration at the seam and germs.
    # The geometry gap has a transverse root; exact rigid support-ID switch
    # cannot be differentiable for this fixed interpolation. Only one finite
    # tolerance bridge was tested (not proof all alternatives impossible).
    dense=np.linspace(0.,1.,1025)
    bridge_jets=np.stack([eval_jet(coef,u,dt) for u in dense])
    source=data["source_world"][FIRST:LAST+1,src_n["RightFoot"]]
    def fdm(x,n):
        return float(np.linalg.norm(np.diff(x,n=n,axis=0),axis=1).max()/dt**n)
    return {"baseline_gate":True,"previous_numeric_pass_36":True,"previous_marker_uncertainty":state,
        "source_sha256":clip.sha256,"source_clock_s":dt,"root_and_rotations_unchanged":True,
        "source_frame_interval":[begin,end],"interpolation_is_not_measured":True,
        "seam_fraction":alpha,"old_fixed_point_to_new_distance_m":float(np.linalg.norm(q[new]-q[old])),
        "piecewise_seam_position_jump_m":float(np.linalg.norm(after[0]-before[0])),
        "piecewise_seam_velocity_jump_m_s":float(np.linalg.norm(after[1]-before[1])),
        "piecewise_seam_vertical_velocity_jump_m_s":float(after[1,1]-before[1,1]),
        "piecewise_seam_acceleration_jump_m_s2":float(np.linalg.norm(after[2]-before[2])),
        "one_interval_C2_endpoint_jet_error":endpoint_error.tolist(),
        "adjacent_knot_unmodified_velocity_jump_m_s":[float(np.linalg.norm(a[1]-incoming[1])),float(np.linalg.norm(outgoing[1]-b[1]))],
        "adjacent_knot_unmodified_acceleration_jump_m_s2":[float(np.linalg.norm(a[2]-incoming[2])),float(np.linalg.norm(outgoing[2]-b[2]))],
        "prior_120Hz_weighted_old_phase":previous["old_phase_weighted_blocks"],
        "prior_120Hz_weighted_new_phase":previous["new_phase_weighted_blocks"],
        "one_interval_C2_analytic_max_vel_acc_jerk":np.max(np.linalg.norm(bridge_jets[:,1:,:],axis=2),axis=0).tolist(),
        "source_120Hz_ankle_fd_vel_acc_jerk":[fdm(source,n) for n in (1,2,3)],
        "legacy_floor_tol_m":floor_tol,"legacy_anchor_fraction":ANCHOR_RESIDUAL_L,"legacy_slip_fraction_s":SLIP_L_S,
        "old_120Hz_guard_unchanged":"all 36 measured ticks identical; prior source-relative ankle jerk <= 1.15",
        "continuous_source_orientation_derivatives_at_measured_knots_unrated":True,
        "target_toe_ROM_unrated":not meta["right"]["target_has_declared_toe_ROM"],
        "physical_ground_pressure_unobserved":True,"results":report,"accepted":False}


def main():
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference_file",type=Path);p.add_argument("verified_gnm_pack",type=Path)
    a=p.parse_args();size=HOLD_REFERENCES["004"][0]
    if a.reference_file.stat().st_size!=size:p.error("expected pinned HOLD 004")
    with a.reference_file.open("rb") as f:clip=parse_hold_reference(f.read(size+1),"004")
    print(json.dumps(diagnose(clip,load_gnm_asset(a.verified_gnm_pack)),indent=2,allow_nan=False))
if __name__=="__main__":main()
