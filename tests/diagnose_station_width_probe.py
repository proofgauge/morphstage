"""One width-only source-material anchor audit with old root/time — HOLD.

Human walking width and quiet stance use distinct metrics. A single
predeclared walking width ratio (.13 times modeled native hip-center
height above neutral sole) sets the geometric projected foot-mid-envelope
width. This is not a clinical/greater-trochanter measurement. Only
stationary anchor pair X separation changes, equally and oppositely at
all times. Root X=0, previous Y/Z trajectory, orientation, time,
morphology and material reference IDs remain exact. No candidate
width retuning; previous lateral shift used only in interval diagnosis.
"""
from __future__ import annotations
import argparse,hashlib,json,math,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"blender"))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from lib.hold_bvh_intake import HOLD_REFERENCES,parse_hold_reference
from lib.hold_constrained_retarget_diagnostic import SOURCE_WEIGHTS,FLOOR,FLOOR_TOL_L,_partial_pose_frame
from lib.gnm_io import apply_morphs,load_gnm_asset
from lib.lbs import linear_blend_skin
from lib.authored_one_step_diagnostic import RATE,IK_RESIDUAL,_derivative
from lib.retarget_math_prototype import RetargetError,decode_semantic_angles,validate_target_layout,_limits
from lib.motion import SIGN
from lib.constrained_retarget_prototype import fit_leg_candidates
from diagnose_registered_reach_height import source_configuration,setup_registered_route
from diagnose_lateral_transfer_probe import assemble,lateral_path,fit_all,weighted_blocks,blocks
from diagnose_plantar_area import PlantarRegionGeometry
from diagnose_world_material_anchor_step import span
from arm_source_contact import strict_skin_pairs,face_categories

SIDES=("left","right")
WALK_RATIO=.13 # measured prior group mean; ours applied to model proxy, never tuned


def width_interval(root,hip_offset,original_ankle,lim,w0,sign):
    """Exact width range for two-link hinge reach; lower bound inactive.

    A_x(W)=A_x(W0)+sign*(W-W0)/2. Fixed root & YZ; solve the scalar
    squared-distance inequality without selecting another width.
    If lower reach splits the interval, refuse rather than merge sets.
    """
    R,H,A=[np.asarray(a,dtype=float) for a in (root,hip_offset,original_ankle)]
    lo,hi=lim
    if (any(v.shape!=(3,) or not np.isfinite(v).all() for v in (R,H,A))
        or not np.isfinite([lo,hi,w0]).all() or not 0.<=lo<=hi or w0<=0.
        or sign not in (-1,1)):
        raise ValueError("invalid fixed-width geometry")
    D=R+H-A;yz=float(D[1:]@D[1:])
    if not np.isfinite([yz,lo*lo,hi*hi]).all():raise ValueError("invalid squared distance")
    if yz<lo*lo:raise RetargetError("lower hinge range would split width interval")
    if yz>hi*hi:raise RetargetError("no width can provide rated distance at fixed YZ")
    rad=math.sqrt(hi*hi-yz);center=w0+2.*sign*D[0]
    return center-2.*rad,center+2.*rad


def registered_width_geometry(d,new,raw,goals,sites):
    # Directly measured geometric X extents in original unrotated foot;
    # the X-envelope midpoint is a fixed proxy for a foot midline, not an
    # anatomical heel centre or pressure CoP. Posterior bin midpoint is
    # measured separately as a heel-area proxy.
    f={};center={};heel={};ext={};neutral=d["neutral"];bind=d["bind"];tn=d["tn"]
    floors=[]
    for s in SIDES:
        q=neutral[d["masks"][s]].astype(float);ref=d["refs"][s]
        g=PlantarRegionGeometry(new,raw,neutral,s,d["masks"][s]);posterior=q[g.along<=g.bounds[1]]
        if len(posterior)<3:raise RetargetError("missing geometric rear-foot proxy")
        mid=float(.5*(q[:,0].min()+q[:,0].max()));back=float(.5*(posterior[:,0].min()+posterior[:,0].max()))
        offset=mid-q[ref[0],0]
        center[s]=float(sites[s][0,0]+offset);heel[s]=float(sites[s][0,0]+back-q[ref[0],0])
        ext[s]=q[:,0]+(sites[s][0,0]-q[ref[0],0])
        floors.append(float(q[:,1].min()))
        f[s]={"source_transverse_width_m":g.summary["raw_max_transverse_width_m"],
              "world_X_projected_width_m":float(np.ptp(q[:,0])),
              "source_longitudinal_length_m":g.summary["raw_longitudinal_length_m"],
              "geometric_mid_envelope_X_offset_from_low_material_m":offset,
              "posterior_bin_center_X_offset_from_low_material_m":back-q[ref[0],0]}
    # Native hip joint center vs published greater trochanter height;
    # adjacent but not identical landmarks, report chain length too.
    hip=(bind[tn["left_leg"],1]+bind[tn["right_leg"],1])/2.
    L=hip-float(np.mean(floors))
    body_height=float(neutral[new["masks"]["skin"],1].max()-min(floors))
    chain=sum(d["lengths"].values())/2.
    w0=center["left"]-center["right"]
    hp=float(bind[tn["left_leg"],0]-bind[tn["right_leg"],0])
    aw=float(goals["left"][0,0]-goals["right"][0,0]);sw=float(sites["left"][0,0]-sites["right"][0,0])
    he=heel["left"]-heel["right"];gap=float(np.min(ext["left"])-np.max(ext["right"]))
    if min(L,chain,body_height,w0,hp,aw,sw,he)<=0.:raise RetargetError("degenerate model width")
    W=WALK_RATIO*L
    delta=(W-w0)/2.
    shift={"left":delta,"right":-delta}
    gnew={s:goals[s]+np.array([shift[s],0.,0.]) for s in SIDES}
    snew={s:sites[s]+np.array([shift[s],0.,0.]) for s in SIDES}
    if any(not np.array_equal(gnew[s][:,1:],goals[s][:,1:]) or not np.array_equal(snew[s][:,1:],sites[s][:,1:]) for s in SIDES):
        raise RetargetError("candidate modified other anchor coordinates")
    if abs((center["left"]+delta-center["right"]+delta)-W)>1e-12:
        raise RetargetError("target width not achieved")
    out={"model_native_hip_height_above_sole_m":L,"not_greater_trochanter_surface_landmark":True,
        "model_mean_chain_length_m":chain,"model_skin_height_m":body_height,"model_native_hip_X_width_m":hp,
        "single_candidate_width_ratio_hip_height":WALK_RATIO,"original_width_m":{"mid_envelope":w0,"posterior_heel_proxy":he,
        "ankle_center":aw,"fixed_material_sites":sw},"original_width_over_hip_height_proxy":{"mid_envelope":w0/L,
        "posterior_heel_proxy":he/L,"ankle_center":aw/L,"fixed_material_sites":sw/L,"native_hip_width":hp/L},
        "original_width_over_chain_length":{"mid_envelope":w0/chain,"ankle_center":aw/chain,"fixed_material_sites":sw/chain},
        "original_width_over_hip_width":{"mid_envelope":w0/hp,"ankle_center":aw/hp,"fixed_material_sites":sw/hp},
        "candidate_width_m":{"mid_envelope":W,"posterior_heel_proxy":he+2.*delta,"ankle_center":aw+2.*delta,
        "fixed_material_sites":sw+2.*delta},"symmetric_per_side_anchor_shift_m":shift,
        "fixed_foot_material_reference_and_shape_unchanged":True,"source_foot_geometry":f,
        "neutral_flat_foot_X_gap_old_m":gap,"neutral_flat_foot_X_gap_candidate_m":gap+2.*delta,
        "minimum_width_strictly_separated_flat_foot_X_envelopes_m":w0-gap}
    return out,gnew,snew,w0,W


def interval_report(d,root,goals,w0,W):
    rows={};ii={}
    for s,sign in (("left",1),("right",-1)):
        H=d["bind"][d["tn"][s+"_leg"]]-d["mid"];lim=d["specs"][s]["hinge_reach_distance_interval_m"]
        a=np.array([width_interval(p,H,A,lim,w0,sign) for p,A in zip(root,goals[s],strict=True)])
        ii[s]=a;old=(a[:,0]<=w0)&(a[:,1]>=w0);new=(a[:,0]<=W)&(a[:,1]>=W)
        rows[s]={"old_width_feasible_count":int(old.sum()),"candidate_width_feasible_count":int(new.sum()),
            "candidate_width_failure_runs":[[int(i[0]),int(i[-1])] for i in blocks(~new)],
            "lower_bound_range_m":span(a[:,0]),"upper_bound_range_m":span(a[:,1])}
    lo=np.maximum(ii["left"][:,0],ii["right"][:,0]);hi=np.minimum(ii["left"][:,1],ii["right"][:,1])
    valid=(lo<=W)&(hi>=W);prev=(lo<=w0)&(hi>=w0)
    static=[0,210,240,336,480]
    return {"actual_fixed_YZ_root_X_interval_necessary_only":True,"sides":rows,
        "old_width_both_feasible_count":int(prev.sum()),"candidate_width_both_feasible_count":int(valid.sum()),
        "candidate_width_both_failure_runs":[[int(i[0]),int(i[-1])] for i in blocks(~valid)],
        "all_sample_shared_width_interval_m":[max(0.,float(np.max(lo))),float(np.min(hi))],
        "limiting_max_lower_tick":int(np.argmax(lo)),"limiting_min_upper_tick":int(np.argmin(hi)),
        "static_tick_width_intervals_m":{str(k):[max(0.,float(lo[k])),float(hi[k])] for k in static}}


def build_skin(d,new,root,seq,i):
    data=dict(tn=d["tn"],bind=d["bind"],root=root-d["delta"],
        pelvis=np.repeat(np.eye(3)[None],len(root),axis=0),lengths=d["lengths"])
    p,r,c=_partial_pose_frame(data,new,seq,i,i)
    skin=linear_blend_skin(apply_morphs(new,{},c),new["joint_bind"],new["skin_index"],new["skin_weight"],
                           p.astype(np.float32),r.astype(np.float32))
    if not np.isfinite(skin).all():raise RetargetError("nonfinite actual full skin")
    return skin


def exact_at(d,root,goals,i,s):
    """Prior existing fixed0 candidate at one unchanged sample."""
    bind,tn,tf,rom,mid=d["bind"],d["tn"],d["tf"],d["rom"],d["mid"]
    h,k,f=[bind[tn[s+"_"+j]] for j in ("leg","knee","foot")]
    I=np.eye(3);cs,n=fit_leg_candidates(s,k-h,f-k,tf[s+"_knee"][:,0],I,root[i]+h-mid,goals[s][i],I,(I,I,I),rom)
    fixed=[c for c in cs if abs(c.twist_rad)<1e-14]
    if n!=1 or len(fixed)!=1:raise RetargetError("prior reference not rated")
    return fixed[0]


def skin_clearance(d,new,root,goals_old,seq,valid):
    # Actual whole-leg projected separation is checked at every rated
    # pose. Overlap of X extents is not a true 3D intersection. Then
    # strict nonadjacent skin triangle crossing check from exact prior
    # user-repo arm_source_contact helper on selected static poses and
    # worst projected separation. This does not claim all-time triangle
    # collision clearance.
    tri=new["indices"].reshape(-1,3);tri=tri[np.all(new["masks"]["skin"][tri],axis=1)]
    labels=np.asarray(face_categories(new,tri));legv={s:np.unique(tri[labels==s+"_leg"]) for s in SIDES}
    if any(len(v)<100 for v in legv.values()):raise RetargetError("missing actual leg-category mesh")
    feetgap=[];legsgap=[];ids=np.flatnonzero(valid)
    for i in ids:
        m=build_skin(d,new,root,seq,int(i))
        feetgap.append(float(m[d["masks"]["left"],0].min()-m[d["masks"]["right"],0].max()))
        legsgap.append(float(m[legv["left"],0].min()-m[legv["right"],0].max()))
    if not len(ids):return {"actual_samples":0,"no_invalid_mesh":True}
    # Exact selected pair classification with original full skin triangle
    # identities. The root, affine body shape and shader are identical.
    worst=int(ids[np.argmin(legsgap)]);sel=[]
    for i in sorted(set([0,240,480,worst])):
        if not valid[i]:continue
        current=build_skin(d,new,root,seq,i)
        old={s:[exact_at(d,root,goals_old,i,s)] for s in SIDES}
        baseline=build_skin(d,new,root[i:i+1],old,0)
        P=strict_skin_pairs(baseline,tri);Q=strict_skin_pairs(current,tri)
        def crosslegs(pairs):
            return {(i,j) for i,j in pairs if {labels[i],labels[j]}=={"left_leg","right_leg"}}
        p,q=crosslegs(P),crosslegs(Q)
        sel.append({"tick":i,"original_all_skin_strict_pairs":len(P),"new_all_skin_strict_pairs":len(Q),
            "additional_all_skin_pairs":len(Q-P),"original_cross_leg_strict_pairs":len(p),
            "new_cross_leg_strict_pairs":len(q),"additional_cross_leg_strict_pairs":len(q-p),
            "original_legged_associated_pairs":sum(labels[i].endswith("_leg") or labels[j].endswith("_leg") for i,j in P),
            "new_legged_associated_pairs":sum(labels[i].endswith("_leg") or labels[j].endswith("_leg") for i,j in Q),
            "additional_legged_associated_pairs":sum(labels[i].endswith("_leg") or labels[j].endswith("_leg") for i,j in Q-P)})
    return {"actual_samples":len(ids),"foot_X_separation_range_m":span(feetgap),"leg_category_X_separation_range_m":span(legsgap),
        "all_actual_foot_X_envelopes_separate":bool(min(feetgap)>0.),
        "all_actual_leg_category_X_envelopes_separate":bool(min(legsgap)>0.),
        "leg_projection_overlap_ticks":int(np.sum(np.asarray(legsgap)<=0.)),
        "leg_category_vertices":{s:len(legv[s]) for s in SIDES},
        "strict_triangle_selected_only_not_all_time":sel,
        "negative_X_gap_not_proof_of_3D_intersection":True,
        "strict_interior_noncoplanar_pairs_only_not_tangent_or_proximity":True}


def diagnose(clip,asset,model):
    new,raw,shape=source_configuration(clip,asset,model);d=setup_registered_route(asset,new)
    if shape["single_coefficient"]!=-0.025362037122249603:raise RetargetError("registered shape changed")
    root,g0,s0,co,sup=assemble(d)
    geom,goals,sites,w0,W=registered_width_geometry(d,new,raw,g0,s0)
    # Same previous failed lateral phase only as mathematical diagnosis,
    # not part of the candidate; do not pose it or choose a width from it.
    attempted=root.copy();attempted[:,0]=lateral_path(np.arange(481,dtype=float)/RATE)
    plain=interval_report(d,root,g0,w0,W);lat=interval_report(d,attempted,g0,w0,W)
    geom["same_root_no_lateral_candidate_width_interval"]=plain
    geom["prior_50mm_lateral_geometry_interval_diagnostic_not_posed"]=lat
    lay=validate_target_layout(new["rig"]);rom=new["rig"]["rom"]
    if set(lay.missing_rom)!={"left_toe_base","right_toe_base"}:raise RetargetError("unexpected toe ROM")
    decode_semantic_angles("hips",np.eye(3),rom)
    other=[k for k in rom if k not in {"hips",*(s+"_"+j for s in SIDES for j in ("leg","knee","foot"))}
           and (k not in SIGN or not all(a<=0.<=b for a,b in _limits(rom,k)))]
    seq,info=fit_all(d,root,goals)
    valid=np.array([seq["left"][i] is not None and seq["right"][i] is not None for i in range(len(root))])
    out={"accepted":False,"authored_only_no_capture_motion":True,"only_symmetric_foot_anchor_pair_X_change":True,
        "all_481_original_root_X_Y_Z_and_clock_preserved":True,"material_reference_ids_shape_orientation_support_unchanged":True,
        "width_geometry":geom,"actual_rated_ROM":info,"other_neutral_ROM_rejects":other,
        "both_rated_fixed_zero_ticks":int(valid.sum()),"rejected_runs":[[int(i[0]),int(i[-1])] for i in blocks(~valid)],
        "static_poses":[]}
    for i in (0,240,480):
        if not valid[i]:
            out["static_poses"].append({"tick":i,"rated_ROM":False});continue
        out["static_poses"].append({"tick":i,"rated_ROM":True,
            "candidate_knee_flex_deg":{s:float(seq[s][i].knee_flex_deg) for s in SIDES},
            "previous_knee_flex_deg":{s:float(exact_at(d,root,g0,i,s).knee_flex_deg) for s in SIDES}})
    # Respect any invalid intervals, never produce weighted pose there.
    fragments,proxy=weighted_blocks(d,new,raw,root,goals,sites,co,sup,seq,valid)
    out["weighted_fragments"]=fragments
    out["surface_centroid_proxy_over_both_rated_single_support_ticks"]=proxy
    out["actual_skin_clearance"]=skin_clearance(d,new,root,g0,seq,valid)
    out["complete_481_rated_and_weighted_eligible"]=bool(valid.all() and not other)
    out["natural_gait_or_true_contact_accepted"]=False
    return out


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
