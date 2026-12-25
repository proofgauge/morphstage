"""One pelvis-relative knee-hinge swivel at the fixed 17 cm stance.

Clinical axes are NOT available in the source. Use a declared proxy for
the approximately transverse knee hinge direction observed in quiet
standing, preserving native pelvis lateral and native fixed toe heading.
The single chord-axial adjustment is analytic, chosen before any mesh
crossing result. No twist lattice search or fitting to collision results.
The original fixed-zero branch is obtained using the unchanged solver.
"""
from __future__ import annotations
import argparse,hashlib,json,math,sys
from dataclasses import replace
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from lib.hold_bvh_intake import HOLD_REFERENCES,parse_hold_reference
from lib.hold_constrained_retarget_diagnostic import SOURCE_WEIGHTS,_partial_pose_frame
from lib.gnm_io import load_gnm_asset
from lib.authored_one_step_diagnostic import IK_RESIDUAL
from lib.motion import SIGN
from lib.retarget_math_prototype import RetargetError,decode_semantic_angles,validate_target_layout,_limits
from lib.constrained_retarget_prototype import unit,axis_rotation,rotation_distance
from diagnose_registered_reach_height import source_configuration,setup_registered_route
from diagnose_station_width_probe import registered_width_geometry,build_skin
from diagnose_lateral_transfer_probe import assemble,fit_all
from diagnose_quiet_stance_width import shift_quiet_pair,inspect_static
from diagnose_plantar_area import PlantarRegionGeometry
from arm_source_contact import face_categories

SIDES=("left","right")


def projected_swivel(chord,normal,target):
    """Unique principal rotation of normal's projection to target's.

    This does not alter the normal component parallel to chord. Therefore
    it aligns projected azimuth, not necessarily full 3D anatomy. Reject
    degeneracy/nonfinite/ambiguous antiparallel rather than invent an axis.
    The inputs are geometry proxies, not clinical axes.
    """
    n=unit(chord);a=unit(normal);b=unit(target)
    ap=unit(a-n*(n@a));bp=unit(b-n*(n@b))
    cos=float(ap@bp);sin=float(n@np.cross(ap,bp))
    if cos<0. and abs(sin)<1e-9:raise RetargetError("antiparallel projection ambiguity")
    q=math.atan2(sin,cos)
    after=axis_rotation(n,q)@ap
    if not np.isfinite(q) or np.linalg.norm(after-bp)>1e-8:
        raise RetargetError("projected hinge correction does not reconstruct")
    return q


def planar_difference_deg(a,b,up):
    y=unit(up);u=unit(a-y*(y@a));v=unit(b-y*(y@b))
    return math.degrees(math.atan2(float(y@np.cross(u,v)),float(u@v)))


def frame(d,new,root,seq):
    return _partial_pose_frame(dict(tn=d["tn"],bind=d["bind"],root=root-d["delta"],
        pelvis=np.eye(3)[None],lengths=d["lengths"]),new,seq,0,0)


def orientation_metrics(d,new,raw,root,seq,side):
    wp,wr,_=frame(d,new,root,seq);s=side;t=d["tn"];b=d["bind"]
    h,k,f=[t[s+"_"+name] for name in ("leg","knee","foot")]
    g=PlantarRegionGeometry(new,raw,d["neutral"],s,d["masks"][s])
    a=d["tf"][s+"_knee"][:,0];lat=d["tf"]["hips"][:,0];up=d["tf"]["hips"][:,1]
    kn=wr[h]@a # rig hinge normal expressed by the proximal rotation
    foot=wr[f]@g.axis;foot_lat=np.cross(up,foot)
    chord=unit(wp[f]-wp[h]);offset=wp[k]-wp[h];radial=offset-chord*(chord@offset)
    # Fixed endpoints and fixed flexion imply a circle locus for knee
    # position. This is only a geometric upper bound, not allowable ROM.
    theta=projected_swivel(chord,kn,lat)
    c=seq[s][0]
    return {"geometry_proxy_hinge_azimuth_vs_pelvis_lateral_deg":planar_difference_deg(lat,kn,up),
        "geometry_proxy_hinge_azimuth_vs_foot_lateral_deg":planar_difference_deg(foot_lat,kn,up),
        "neutral_hinge_azimuth_vs_pelvis_lateral_deg":planar_difference_deg(lat,a,up),
        "neutral_hinge_azimuth_vs_native_foot_lateral_deg":planar_difference_deg(np.cross(up,g.axis),a,up),
        "remaining_projected_chord_swivel_alignment_deg":math.degrees(theta),
        "model_femur_semantic_flex_yaw_roll_deg":list(c.semantic_hip),
        "model_ankle_semantic_flex_yaw_roll_deg":list(c.semantic_foot),
        "model_knee_flex_deg":float(c.knee_flex_deg),"knee_joint_world_XYZ_m":wp[k].tolist(),
        "knee_chord_radius_m":float(np.linalg.norm(radial)),
        "proximal_segment_relative_X_m":float(offset[0]),"femur_shank_NOT_anatomical_torsion":True,
        "declaration":"model proximal hinge normal and ankle-to-toe-base geometry only"}


def one_analytic_candidate(side,d,root,goal,zero):
    t=d["tn"];b=d["bind"];h,k,f=[b[t[side+"_"+v]] for v in ("leg","knee","foot")]
    H=root[0]+h-d["mid"];A=goal[0];chord=A-H
    a=d["tf"][side+"_knee"][:,0];lat=d["tf"]["hips"][:,0]
    # Zero is the unchanged rated solver. No new angular lattice queried.
    turn=projected_swivel(chord,zero.hip_rotation@a,lat)
    r=axis_rotation(chord,turn)@zero.hip_rotation
    K=zero.knee_rotation
    F=(r@K).T # requested world foot orientation exactly I, unchanged
    residual=float(np.linalg.norm(H+r@((k-h)+K@(f-k))-A))
    oldk=H+zero.hip_rotation@(k-h);newk=H+r@(k-h)
    out={"predefined_swivel_deg":math.degrees(turn),
        "analytic_ankle_error_m":residual,"knee_world_delta_m":(newk-oldk).tolist(),
        "knee_world_delta_norm_m":float(np.linalg.norm(newk-oldk)),
        "hip_rotation_delta_deg":math.degrees(rotation_distance(zero.hip_rotation,r)),
        "foot_rotation_delta_deg":math.degrees(rotation_distance(zero.foot_rotation,F)),
        "same_knee_rotation_exact":True,"target_world_foot_orientation_unchanged":True}
    if not np.isfinite(residual) or residual>IK_RESIDUAL:raise RetargetError("ankle reconstruction changed")
    try:
        sh=decode_semantic_angles(side+"_leg",r,d["rom"])
        sf=decode_semantic_angles(side+"_foot",F,d["rom"])
    except RetargetError as ex:
        out["ROM_rejected"]=str(ex)
        return None,out
    out["ROM_rejected"]=None
    return replace(zero,hip_rotation=r,foot_rotation=F,
        semantic_hip=(sh.flex,sh.yaw,sh.roll),semantic_foot=(sf.flex,sf.yaw,sf.roll),
        twist_rad=turn,ankle_error_m=residual,
        source_deviation_rad=tuple(rotation_distance(R,np.eye(3)) for R in (r,K,F))),out


def pair_metrics(pairs,mesh,tri,labels,wp,d):
    cross=[(i,j) for i,j in pairs if {labels[i],labels[j]}=={"left_leg","right_leg"}]
    legs=[(i,j) for i,j in pairs if labels[i].endswith("_leg") or labels[j].endswith("_leg")]
    count={};h=[];fraction=[]
    hid=np.mean([wp[d["tn"][s+"_leg"],1] for s in SIDES])
    kid=np.mean([wp[d["tn"][s+"_knee"],1] for s in SIDES])
    for i,j in legs:
        tag="/".join(sorted((str(labels[i]),str(labels[j]))));count[tag]=count.get(tag,0)+1
    for i,j in cross:
        # Diagnostic face-pair centroid Y, not intersection point/extent.
        y=float(mesh[tri[[i,j]],1].astype(float).mean())
        h.append(y);fraction.append((y-kid)/(hid-kid))
    return {"all_strict_pairs":len(pairs),"leg_associated_pairs":len(legs),"cross_leg_pairs":len(cross),
        "leg_associated_family_counts":count,"cross_leg_face_pair_centroid_height_range_m":[min(h),max(h)] if h else None,
        "cross_leg_face_pair_centroid_fraction_between_mean_knee_and_hip":[min(fraction),max(fraction)] if h else None}


def diagnose(clip,asset,model):
    new,raw,shape=source_configuration(clip,asset,model);d=setup_registered_route(asset,new)
    if shape["single_coefficient"]!=-0.025362037122249603:raise RetargetError("registered identity changed")
    root,g0,s0,co,sup=assemble(d);root=root[:1].copy();g0={s:g0[s][:1].copy() for s in SIDES};s0={s:s0[s][:1].copy() for s in SIDES}
    geom,*_=registered_width_geometry(d,new,raw,g0,s0);goal,site,delta,W=shift_quiet_pair(geom,g0,s0)
    if not np.array_equal(root[0],np.array([0.,.8823470768407092,0.])) or delta!=-.08606208205223083 or W!=.20097350150346757:
        raise RetargetError("prior fixed stance geometry did not reproduce")
    zero,info=fit_all(d,root,goal)
    if not all(zero[s][0] is not None for s in SIDES):raise RetargetError("previous stance zero not rated")
    lay=validate_target_layout(new["rig"]);rom=d["rom"]
    if set(lay.missing_rom)!={"left_toe_base","right_toe_base"}:raise RetargetError("unexpected ROM scope")
    decode_semantic_angles("hips",np.eye(3),rom)
    reject=[k for k in rom if k not in {"hips",*(s+"_"+j for s in SIDES for j in ("leg","knee","foot"))}
        and (k not in SIGN or not all(a<=0.<=b for a,b in _limits(rom,k)))]
    candidate={};adjust={}
    for s in SIDES:
        C,report=one_analytic_candidate(s,d,root,goal[s],zero[s][0]);candidate[s]=[C];adjust[s]=report
    result={"accepted":False,"one_static_pose_only":True,"actual_fixed_quiet_width_and_foot_source_shape_unchanged":True,
        "root_model_hip_midpoint_XYZ_m":root[0].tolist(),"neutral_mid_envelope_width_m":W,"only_chord_swivel_candidate":True,
        "exact_native_foot_rotation_and_material_anchors":True,"neutral_other_ROM_rejects":reject,
        "predeclared_analytic_adjustments":adjust,"old_zero_ROM":info,"old_orientation":{s:orientation_metrics(d,new,raw,root,zero,s) for s in SIDES},
        "clinical_landmarks_masses_force_and_torsion_unknown":True}
    tri=new["indices"].reshape(-1,3);tri=tri[np.all(new["masks"]["skin"][tri],axis=1)];labels=np.asarray(face_categories(new,tri))
    p=d["neutral"][tri].astype(float);ar=.5*np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)
    w=np.zeros(len(d["neutral"]),float);np.add.at(w,tri.reshape(-1),np.repeat(ar/3,3));w/=w.sum()
    old,P=inspect_static(d,new,raw,root,goal,site,zero,tri,labels,w)
    m0=build_skin(d,new,root,zero,0);p0,r0,c0=frame(d,new,root,zero)
    result["old"]=old;result["old_pairs"]=pair_metrics(P,m0,tri,labels,p0,d)
    if result["old_pairs"]["all_strict_pairs"]!=279 or result["old_pairs"]["cross_leg_pairs"]!=38:
        raise RetargetError("previous quiet stance pair identities/counts not reproduced")
    if reject or not all(candidate[s][0] is not None for s in SIDES):return result
    row,Q=inspect_static(d,new,raw,root,goal,site,candidate,tri,labels,w)
    m1=build_skin(d,new,root,candidate,0);p1,r1,c1=frame(d,new,root,candidate)
    result["candidate"]=row;result["candidate_pairs"]=pair_metrics(Q,m1,tri,labels,p1,d)
    result["candidate_orientation"]={s:orientation_metrics(d,new,raw,root,candidate,s) for s in SIDES}
    result["additional_pairs"]=pair_metrics(Q-P,m1,tri,labels,p1,d)
    result["removed_pairs"]=pair_metrics(P-Q,m0,tri,labels,p0,d)
    result["remaining_shared_pairs"]=len(P&Q)
    result["knee_corrective_weights_exact"]=all(c0[k]==c1[k] for k in ("flex_knee_l","flex_knee_r"))
    result["existing_corrective_weight_changes"]={k:[c0[k],c1[k]] for k in c0 if c0[k]!=c1[k]}
    # Compare all ordinary non-leg controls, not an unrelated body warp.
    affected={d["tn"][s+"_"+v] for s in SIDES for v in ("leg","knee","foot","toe_base")}
    other=[j for j in range(len(p0)) if j not in affected]
    result["all_non_leg_joint_world_positions_and_rotations_exact"]=bool(np.array_equal(p0[other],p1[other]) and np.array_equal(r0[other],r1[other]))
    result["finite_exact_both_foot_contact_gate"]=all(f["exact_floor_coplanar_area_m2"]>0. for f in row["feet"].values())
    result["natural_stance_or_gait_accepted"]=False
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference_file_for_rest_geometry_only",type=Path)
    p.add_argument("verified_gnm_pack",type=Path);p.add_argument("official_weights",type=Path)
    a=p.parse_args();size=HOLD_REFERENCES["004"][0]
    if a.reference_file_for_rest_geometry_only.stat().st_size!=size:p.error("expected pinned HOLD 004")
    with a.reference_file_for_rest_geometry_only.open("rb") as f:clip=parse_hold_reference(f.read(size+1),"004")
    with a.official_weights.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=SOURCE_WEIGHTS:raise ValueError("official weights hash mismatch")
    from gnm.shape import gnm_numpy
    model=gnm_numpy.GNM.from_custom_file(str(a.official_weights))
    print(json.dumps(diagnose(clip,load_gnm_asset(a.verified_gnm_pack),model),indent=2,allow_nan=False))
if __name__=="__main__":main()
