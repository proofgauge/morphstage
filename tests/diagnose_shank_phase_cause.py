"""Separate source mapping, morphology, fixed-anchor IK and rated ROM.

One exact continuous-twist alternative seeks the measured sagittal shank
angle while keeping source root, pelvis, time, old foot orientations,
station material IDs, ankle goals, target segment lengths and all old ROM
fixed. Analytical circle-plane roots remove the 1-degree lattice as an
explanation. No force inference, root translation or shape change.
"""
from __future__ import annotations
import argparse,json,math,sys
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
from lib.hold_bvh_intake import HOLD_REFERENCES,parse_hold_reference
from lib.gnm_io import load_gnm_asset,apply_morphs
from lib.hold_constrained_retarget_diagnostic import (
    FLOOR,FLOOR_TOL_L,_source_frames,_partial_pose_frame)
from lib.hold_support_transfer_diagnostic import (
    FIRST,LAST,LEFT_LAST,RIGHT_FIRST,SIDES,_source_and_maps,_targets,_fit_lists,
    _measure_block,_runs,provisional_foot_vectors)
from lib.hold_support_roll_diagnostic import (
    diagnose_support_roll,_vectors_for,_small_so3,one_minimum_transfer,
    constrained_gap_minimum_jerk,_pelvis_rejections)
from lib.hold_gnm_transfer_diagnostic import _yaw_matrix
from lib.constrained_retarget_prototype import (
    LegCandidate,axis_rotation,hinge_reach_angles,align_vectors,unit,choose_continuous,rotation_distance)
from lib.retarget_math_prototype import RetargetError,decode_semantic_angles,_limits
from lib.motion import SIGN
from lib.plant import foot_masks
from lib.lbs import linear_blend_skin

UP=np.array([0.,1.,0.])


def span(v):
    x=np.asarray(v,dtype=np.float64)
    return [float(x.min()),float(x.max())]


def shank_angle(v,heading):
    v=np.asarray(v,dtype=np.float64);forward=np.asarray(heading,dtype=np.float64)
    if (v.shape!=(3,) or forward.shape!=(3,) or not np.isfinite([v,forward]).all() or
        abs(forward@UP)>1e-8 or abs(np.linalg.norm(forward)-1.)>1e-8 or
        np.hypot(v@forward,v@UP)<=1e-10):
        raise RetargetError("invalid sagittal shank vector")
    return math.atan2(float(v@forward),float(v@UP))


def circle_plane_twists(center,U,V,normal):
    """All periodic roots of n.(C + U cos t + V sin t)=0.

    Reject a coincident planar circle (infinite roots, requiring a distinct
    optimization); return no roots if the plane misses the circle. This
    avoids a sampled twist grid or arbitrary orientation adjustment.
    """
    C,U,V,n=map(lambda k:np.asarray(k,dtype=np.float64),(center,U,V,normal))
    if any(k.shape!=(3,) or not np.isfinite(k).all() for k in (C,U,V,n)) or np.linalg.norm(n)<1e-10:
        raise RetargetError("invalid circle-plane coefficients")
    c=float(n@C);a=float(n@U);b=float(n@V);r=math.hypot(a,b)
    if r<1e-12:
        if abs(c)<1e-12:raise RetargetError("coincident shank plane: infinitely many twist roots")
        return ()
    x=-c/r
    if abs(x)>1+1e-10:return ()
    # Roundoff only at tangency, not a user-angle/ROM clamp.
    angle=math.acos(min(1.,max(-1.,x)))
    center_angle=math.atan2(b,a)
    out=[]
    for th in (center_angle+angle,center_angle-angle):
        th=(th+math.pi)%math.tau-math.pi
        if abs(c+a*math.cos(th)+b*math.sin(th))>1e-9:raise RetargetError("analytical root residual")
        if not any(abs((th-other+math.pi)%math.tau-math.pi)<1e-9 for other in out):out.append(th)
    return tuple(out)


def unconstrained_circle(hip,ankle,lu,ll,heading,source_angle):
    """Exact lower direction feasibility with both fixed segment lengths.

    Geometry sphere intersection first, before any hip/foot ROM or hinge.
    A source sagittal inclination plane is necessary but not sufficient;
    supplementary downward-pointing directions are rejected separately.
    """
    H,A=map(lambda x:np.asarray(x,dtype=np.float64),(hip,ankle))
    e=unit(H-A);d=float(np.linalg.norm(H-A))
    a=(ll*ll+d*d-lu*lu)/(2*d)
    rad2=ll*ll-a*a
    if rad2<-1e-10:return {"reachable":False}
    r=math.sqrt(max(0.,rad2));C=a*e
    # use the sagittal plane normal in a numerically stable trig form
    n=math.cos(source_angle)*heading-math.sin(source_angle)*UP
    nperp=n-e*(n@e)
    f=float(C@heading);fr=r*np.linalg.norm(heading-e*(heading@e))
    y=float(C@UP);yr=r*np.linalg.norm(UP-e*(UP@e))
    signed=float(C@n);spread=r*np.linalg.norm(nperp)
    return {"reachable":True,"free_shank_forward_component_range_m":[f-fr,f+fr],
        "free_shank_up_component_range_m":[y-yr,y+yr],
        "sagittal_plane_intersection_possible":bool(abs(signed)<=spread+1e-10),
        "sagittal_plane_min_abs_residual_m":max(0.,abs(signed)-spread)}


def raw_semantics(name,R,rom):
    """Expose all out-of-range values for evidence; never a pose decoder."""
    cos_y=math.hypot(float(R[0,0]),float(R[1,0]))
    if cos_y<=2e-6:return {"singular":True,"violations":["singular"]}
    xyz=(math.atan2(R[2,1],R[2,2]),math.atan2(-R[2,0],cos_y),math.atan2(R[1,0],R[0,0]))
    names=("flex","yaw","roll");vals={};bad=[]
    for field,ang,sign,(lo,hi) in zip(names,xyz,SIGN[name],_limits(rom,name),strict=True):
        if sign==0:
            vals[field]=None
            if abs(ang)>1e-6:bad.append(field+":unrepresentable")
        else:
            value=math.degrees(ang/sign);vals[field]=value
            if value<lo or value>hi:bad.append(field+":outside_ROM")
    return {"angles_deg":vals,"violations":bad}


def exact_source_sagittal_candidates(side,upper,lower,axis,pelvis,hip,ankle,footR,prefs,rom,heading,source_angle):
    """Same old analytic hinge reach, exact continuous-twist phase instead of lattice.

    This solves at most two twists per old hinge root. The existing semantic
    decoder/limits determine feasibility; no clamp. Original ankle pose and
    source clock are never changed or simulated post-skin.
    """
    delta=pelvis.T@(ankle-hip)
    roots=hinge_reach_angles(upper,lower,axis,float(np.linalg.norm(delta)),_limits(rom,side+"_knee")[0])
    n=math.cos(source_angle)*heading-math.sin(source_angle)*UP
    e=unit(ankle-hip);cands=[];report=[]
    for angle in roots:
        knee=axis_rotation(axis,angle);seg=upper+knee@lower
        initial=align_vectors(prefs[0]@seg,delta)@prefs[0]
        W=pelvis@initial@upper
        C=hip-ankle+e*(e@W);U=W-e*(e@W);V=np.cross(e,U)
        for twist in circle_plane_twists(C,U,V,n):
            r=axis_rotation(delta,twist)@initial
            foot=(pelvis@r@knee).T@footR
            K=hip+pelvis@r@upper
            angular_dev=abs((shank_angle(K-ankle,heading)-source_angle+math.pi)%math.tau-math.pi)
            poserr=float(np.linalg.norm(hip+pelvis@r@seg-ankle))
            if poserr>2e-8:raise RetargetError("exact candidate violates ankle goal")
            row={"twist_deg":math.degrees(twist),"knee_flex_deg":math.degrees(angle),
                "shank_deviation_deg":math.degrees(angular_dev),"anchor_fk_error_m":poserr,
                "hip":raw_semantics(side+"_leg",r,rom),"foot":raw_semantics(side+"_foot",foot,rom),
                "rated_ROM_failures":[]}
            if angular_dev>1e-8:
                row["rated_ROM_failures"].append("supplementary shank plane solution")
            dec=[]
            for name,R in ((side+"_leg",r),(side+"_foot",foot)):
                try:
                    t=decode_semantic_angles(name,R,rom);dec.append((t.flex,t.yaw,t.roll))
                except RetargetError as exc:row["rated_ROM_failures"].append(str(exc))
            if not row["rated_ROM_failures"]:
                cands.append(LegCandidate(r,knee,foot,math.degrees(angle),dec[0],dec[1],twist,poserr,
                    tuple(rotation_distance(a,b) for a,b in zip((r,knee,foot),prefs,strict=True))))
            report.append(row)
    return cands,report,len(roots)


def diagnose(clip,asset):
    baseline=diagnose_support_roll(clip,asset)
    if not baseline["conditional_discrete_and_one_subtick_numeric_pass"]:
        return {"accepted":False,"baseline_gate":False,"prior":baseline}
    _,tn,local,meta,votes=_source_and_maps(clip,asset);data=_source_frames(clip,asset,"right")
    ticks=np.arange(FIRST,LAST+1);dt=clip.frame_time_s;bind=data["bind"];sn=data["names"]
    src=data["source_world"];masks=dict(zip(SIDES,foot_masks(apply_morphs(asset,{})),strict=True))
    tg,spec,_=_targets(data,asset,local,masks,ticks);vectors,args=_vectors_for(data,asset,local,spec,ticks)
    ar,L,R=args["right"];ids,old,station,_,_=spec["right"]
    j,new,alpha,q,_=one_minimum_transfer(vectors["right"],old,RIGHT_FIRST-FIRST,
        FLOOR_TOL_L*data["lengths"]["right"],
        lambda a,b,u:provisional_foot_vectors(*ar,_small_so3(L[a],L[b],u),_small_so3(R[a],R[b],u)))
    if tuple(ticks[j-1:j+1])!=(2946,2947):raise RetargetError("old exchange changed")
    new_station=station+(q[new]-q[old]);new_station[1]=FLOOR
    tg["right"][0][j:]=new_station-vectors["right"][j:,new]
    gap0=LEFT_LAST+1-FIRST;gap1=RIGHT_FIRST-1-FIRST
    for s in SIDES:
        tg[s]=(constrained_gap_minimum_jerk(tg[s][0],gap0,gap1,
            FLOOR-vectors[s][gap0:gap1+1,:,1].min(axis=1))[0],tg[s][1])
    oldcs,_=_fit_lists(data,asset,tg,ticks)
    if any(not cs for s in SIDES for cs in oldcs[s]) or _pelvis_rejections(data,asset,ticks):
        raise RetargetError("previous exact chain solve changed")
    seq={s:choose_continuous(oldcs[s],dt) for s in SIDES}
    h,k,f=[tn["right_"+a] for a in ("leg","knee","foot")]
    upper,lower=bind[k]-bind[h],bind[f]-bind[k]
    lu,ll=float(np.linalg.norm(upper)),float(np.linalg.norm(lower))
    heading=_yaw_matrix(data["yaw"])@np.array([0.,0.,1.]);rom=asset["rig"]["rom"]
    ix=[sn["Right"+a] for a in ("UpLeg","Leg","Foot")]
    rows={};exact_lists=[]
    for idx,i in enumerate(ticks):
        i=int(i);S,K,A=src[i,ix]
        us=K-S;ls=A-K;us_len=float(np.linalg.norm(us));ls_len=float(np.linalg.norm(ls))
        source_shank=unit(K-A);theta=shank_angle(source_shank,heading)
        H=data["root"][i]+data["pelvis"][i]@(bind[h]-bind[tn["hips"]])
        ud=data["world"]["right_leg"][i]@upper
        ld=data["world"]["right_knee"][i]@lower
        Kd=H+ud;Ad=Kd+ld
        dir_upper=float(np.linalg.norm(unit(ud)-unit(us)));dir_lower=float(np.linalg.norm(unit(ld)-unit(ls)))
        # Exact decomposition of source-to-target unconstrained FK ankle
        # discrepancy, before any contact constraint or ROM:
        hipoffset=H-S
        lengthoffset=(lu-us_len)*unit(us)+(ll-ls_len)*unit(ls)
        res=float(np.linalg.norm(Ad-A-hipoffset-lengthoffset))
        G=tg["right"][0][idx];wp,wr,_=_partial_pose_frame(data,asset,seq,idx,i)
        if np.linalg.norm(wp[f]-G)>2e-8:raise RetargetError("old actual ankle goal mismatch")
        # Full source proximal shank vector at this fixed ankle forces a
        # particular knee. Upper length compatibility then determined.
        fixedK=G+ll*source_shank;dist=float(np.linalg.norm(fixedK-H))
        upper_error=dist-lu
        # Hypothetical minimum hip translation needed to honor full source
        # lower direction at old ankle; it is NOT applied, because shared
        # root/body/contact/clock are fixed.
        hypothetical_shift=unit(fixedK-H)*upper_error
        lattice=[math.degrees(shank_angle(H+data["pelvis"][i]@c.hip_rotation@upper-G,heading))
                 for c in oldcs["right"][idx]]
        # No source shank-angle assertion in the unknown interval or earlier
        # opposite-stance phase. Only the old right modeled phases tested.
        rs=[]
        if i>=RIGHT_FIRST:
            free=unconstrained_circle(H,G,lu,ll,heading,theta)
            sv=[data["prefs"]["right_"+name][i] for name in ("leg","knee","foot")]
            cands,rs,n=exact_source_sagittal_candidates("right",upper,lower,data["tf"]["right_knee"][:,0],
                data["pelvis"][i],H,G,tg["right"][1][idx],sv,rom,heading,theta)
        else:
            free=None;cands=[seq["right"][idx]];n=None
        exact_lists.append(cands)
        rows[i]={"source_deg":math.degrees(theta),
            "direct_mapped_deg":math.degrees(shank_angle(Kd-Ad,heading)),
            "actual_old_constrained_deg":math.degrees(shank_angle(wp[k]-wp[f],heading)),
            "mapping_upper_lower_unit_direction_error":[dir_upper,dir_lower],
            "source_scaled_lengths_m":[us_len,ls_len],
            "source_to_target_hip_offset_xyz_m":hipoffset,
            "source_to_direct_ankle_position_deviation_xyz_m":Ad-A,
            "source_to_target_length_only_ankle_offset_xyz_m":lengthoffset,
            "unconstrained_difference_decomposition_residual_m":res,
            "old_ankle_goal_minus_source_xyz_m":G-A,
            "old_ankle_goal_minus_unconstrained_target_ankle_xyz_m":G-Ad,
            "exact_full_source_direction_upper_length_error_m":upper_error,
            "hypothetical_minimum_hip_translation_xyz_m_not_applied":hypothetical_shift,
            "free_joint_circle":free,"legacy_lattice_ROM_count":len(lattice),"legacy_lattice_shank_deg_range":span(lattice),
            "exact_sagittal_hinge_roots":n,"exact_sagittal_twist_roots":rs,
            "exact_sagittal_Rated_ROM_valid":len(cands) if i>=RIGHT_FIRST else None}
    selected={s:list(seq[s]) for s in SIDES}
    # Same full incumbent left and early right branches in all cases;
    # choose only from any actually feasible exact-phase candidates.
    valid=np.array([bool(x) for x in exact_lists]);blocks=_runs(valid,FIRST)
    whole=bool(valid.all())
    solved=[]
    # No original claimed "passing" support by stitching partial blocks.
    # Test actual skin only on contiguous geometrically/ROM valid blocks
    # intersecting the new right phase.
    oo=dict(spec,right=(ids,old,station,RIGHT_FIRST,int(ticks[j-1])))
    nn=dict(spec,right=(ids,new,new_station,int(ticks[j]),LAST))
    both_lists={"left":[[c] for c in seq["left"]],"right":exact_lists}
    for lo,hi in blocks:
        if hi<RIGHT_FIRST:continue
        oldb=_measure_block(data,asset,local,oo,(lo,hi),masks,both_lists,dt)
        newb=_measure_block(data,asset,local,nn,(lo,hi),masks,both_lists,dt)
        solved.append({"frames":[lo,hi],"old_gate_weighted":oldb,"new_gate_weighted":newb})
    def summarize(a,b,exact=True):
        p=[rows[i] for i in range(a,b+1)]
        def xyzrange(key):
            x=np.array([t[key] for t in p]);return np.stack([x.min(axis=0),x.max(axis=0)],axis=1).tolist()
        def mag(key):return span([np.linalg.norm(t[key]) for t in p])
        roots=[r for t in p for r in t["exact_sagittal_twist_roots"]]
        failure_counts={}
        for r in roots:
            for fail in r["rated_ROM_failures"]:failure_counts[fail]=failure_counts.get(fail,0)+1
        all_axis_violations={}
        angles={}
        for r in roots:
            for key in ("hip","foot"):
                info=r[key]
                for v in info["violations"]:
                    label=key+":"+v;all_axis_violations[label]=all_axis_violations.get(label,0)+1
                for name,val in info.get("angles_deg",{}).items():
                    if val is not None:angles.setdefault(key+":"+name,[]).append(val)
        return {"frames":[a,b],"source_shank_deg":span([t["source_deg"] for t in p]),
            "unconstrained_mapped_shank_deg":span([t["direct_mapped_deg"] for t in p]),
            "old_constrained_actual_shank_deg":span([t["actual_old_constrained_deg"] for t in p]),
            "mapping_upper_lower_unit_direction_max_error":np.max(
                [t["mapping_upper_lower_unit_direction_error"] for t in p],axis=0).tolist(),
            "source_scaled_lengths_range_m":xyzrange("source_scaled_lengths_m"),
            "unconstrained_difference_decomposition_max_residual_m":max(t["unconstrained_difference_decomposition_residual_m"] for t in p),
            "source_to_target_hip_offset_xyz_range_m":xyzrange("source_to_target_hip_offset_xyz_m"),
            "source_to_target_hip_offset_norm_range_m":mag("source_to_target_hip_offset_xyz_m"),
            "source_to_target_length_only_ankle_offset_xyz_range_m":xyzrange("source_to_target_length_only_ankle_offset_xyz_m"),
            "source_to_target_length_only_ankle_offset_norm_range_m":mag("source_to_target_length_only_ankle_offset_xyz_m"),
            "source_to_direct_ankle_position_deviation_xyz_range_m":xyzrange("source_to_direct_ankle_position_deviation_xyz_m"),
            "old_ankle_goal_minus_source_norm_range_m":mag("old_ankle_goal_minus_source_xyz_m"),
            "old_ankle_goal_minus_unconstrained_target_ankle_xyz_range_m":xyzrange("old_ankle_goal_minus_unconstrained_target_ankle_xyz_m"),
            "old_ankle_goal_minus_unconstrained_ankle_norm_range_m":mag("old_ankle_goal_minus_unconstrained_target_ankle_xyz_m"),
            "exact_full_source_direction_upper_length_error_range_m":span([t["exact_full_source_direction_upper_length_error_m"] for t in p]),
            "hypothetical_min_hip_translation_xyz_ranges_m_not_applied":xyzrange("hypothetical_minimum_hip_translation_xyz_m_not_applied"),
            "legacy_sampled_ROM_candidate_count_range":span([t["legacy_lattice_ROM_count"] for t in p]),
            "legacy_sampled_ROM_shank_angle_total_range_deg":[min(t["legacy_lattice_shank_deg_range"][0] for t in p),
                max(t["legacy_lattice_shank_deg_range"][1] for t in p)],
            "free_circle_source_sagittal_plane_possible_frames":sum(t["free_joint_circle"]["sagittal_plane_intersection_possible"] for t in p) if exact else None,
            "exact_continuous_twist_root_count":len(roots),
            "exact_continuous_twist_root_direction_error_max_deg":max((r["shank_deviation_deg"] for r in roots),default=None),
            "exact_continuous_twist_root_ankle_reconstruction_max_m":max((r["anchor_fk_error_m"] for r in roots),default=None),
            "exact_Rated_ROM_valid_root_count":sum(t["exact_sagittal_Rated_ROM_valid"] for t in p) if exact else None,
            "exact_ROM_valid_frames":sum(bool(t["exact_sagittal_Rated_ROM_valid"]) for t in p) if exact else None,
            "strict_decoder_failures":failure_counts,"all_raw_semantic_axis_violations":all_axis_violations,
            "exact_twist_raw_semantic_angle_ranges_deg":{k:span(v) for k,v in angles.items()}}
    return {"accepted":False,"baseline_actual_weighted_36_pass":True,
        "source_sha256":clip.sha256,"root_pelvis_source_time_and_other_leg_fixed":True,
        "old_ankle_goals_stations_material_ids_and_foot_orientation_fixed":True,
        "source_unknown_contact_not_inferred":True,"target_segment_lengths_m":[lu,ll],
        "candidate_exact_continuous_twist_valid_full_36":whole,
        "candidate_valid_blocks_not_stitched":[list(x) for x in blocks],
        "candidate_actual_weighted_blocks_not_stitched":solved,
        "right_estimated_heel_marker":summarize(2931,2934),
        "right_estimated_toe_marker":summarize(2941,2948),
        "right_old_full_conditional":summarize(RIGHT_FIRST,LAST),
        "nine_unknown_descriptive_only":summarize(2920,2928,False),
        "clinical_toe_ROM_unrated":True,"continuous_full_gait_accepted":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference_file",type=Path);p.add_argument("verified_gnm_pack",type=Path);a=p.parse_args()
    size=HOLD_REFERENCES["004"][0]
    if a.reference_file.stat().st_size!=size:p.error("expected pinned HOLD 004")
    with a.reference_file.open("rb") as f:clip=parse_hold_reference(f.read(size+1),"004")
    print(json.dumps(diagnose(clip,load_gnm_asset(a.verified_gnm_pack)),indent=2,allow_nan=False))
if __name__=="__main__":main()
