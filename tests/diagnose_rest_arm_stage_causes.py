"""One actual rest-arm HOLD t=0: stage-separated official/runtime geometry.

This is not a solver/asset edit, candidate search, updated posture or
garment investigation. Read only the previous fixed source/official GNM.
Triangular material IDs use the exact same topology in every stage.
Only aggregate scalar evidence is emitted.
"""
from __future__ import annotations

from collections import Counter
import argparse
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"tests"),str(ROOT/"tools"),str(ROOT/"blender")]
from diagnose_knee_corrective_scope import prepare_candidate,exporter
from lib.authored_rest_arm_probe import derive_rest_arm_pose,apply_rest_arm_pose
from lib.authored_one_step_diagnostic import diagnose_authored_one_step
from lib.hold_bvh_intake import parse_hold_reference
from lib.gnm_io import load_gnm_asset,apply_morphs
from lib.lbs import linear_blend_skin
from arm_source_contact import strict_skin_pairs,face_categories


def max_abs(x):
    return float(np.max(np.abs(x)))


def axis_local_pose(source,asset,wp,wr):
    """Exact one source control pose; use official matrix/axis-angle conversion."""
    from gnm.shape import gnm_common
    parents=asset["joint_parent"]
    ref=source.joint_positions_bind_pose(np.zeros(source.identity_dim,np.float32))
    if (not np.array_equal(ref,asset["joint_bind"]) or
            list(source.joint_names)!=asset["rig"]["jointNames"] or
            list(source.joint_parent_indices[1:])!=list(parents[1:])):
        raise ValueError("official/runtime same named bind hierarchy required")
    if str(source.rotation_frame.value)!="bone_aligned":
        raise ValueError("expected official bone-aligned Body 4.0")
    local=np.array([wr[i] if p<0 else wr[p].T@wr[i] for i,p in enumerate(parents)])
    if max_abs(np.swapaxes(local,-1,-2)@local-np.eye(3))>2e-6:
        raise ValueError("invalid original proper local matrices")
    world=gnm_common.rotation_matrix_to_axis_angles(local).astype(np.float32)
    bone=source.world_aligned_to_bone_aligned_rotations(world)
    back=source.bone_aligned_to_world_aligned_rotations(bone)
    recovered=gnm_common.axis_angle_to_rotation_matrix(back)
    t=(wp[0]-ref[0]).astype(np.float32)
    tr=source.joint_transforms_world(ref,bone,t)
    err={"local_rotation_matrix_roundtrip_max_abs":max_abs(recovered-local),
         "official_control_rotation_max_abs_difference":max_abs(tr[:,:3,:3]-wr),
         "official_control_position_max_abs_difference_m":max_abs(tr[:,:3,3]-wp),
         "official_control_root_translation_recovered_m":max_abs(tr[0,:3,3]-wp[0])}
    if max(err.values())>2e-6:
        raise ValueError("official control pose does not reproduce actual original transforms")
    return bone,t,tr,ref,err


def pair_labels(asset,skin):
    names=asset["rig"]["jointNames"]
    dom=asset["skin_index"][np.arange(len(asset["positions"])),np.argmax(asset["skin_weight"],axis=1)]
    def family(name):
        for s in ("left","right"):
            if name in (s+"_shoulder",s+"_arm",s+"_elbow"):return name
            if name.startswith(s+"_hand"):return s+"_hand"
            if name in (s+"_leg",s+"_knee",s+"_foot",s+"_toe_base"):return s+"_leg"
        return "head_neck" if name in ("head","neck","left_eye","right_eye") else "torso"
    labels=np.array([family(n) for n in names])[dom]
    out=[]
    for triangle in skin:
        name,count=Counter(labels[triangle]).most_common(1)[0]
        out.append(name if count>=2 else "mixed")
    return out


def count_pairs(pairs,coarse,detail):
    arm=set(x for x in pairs if any(coarse[i].endswith("_arm") for i in x))
    def labels(rows,cats):
        return dict(sorted(Counter(" / ".join(sorted((cats[i],cats[j]))) for i,j in rows).items()))
    return {"all":len(pairs),"arm":len(arm),"arm_pair_coarse_categories":labels(arm,coarse),
            "arm_pair_detailed_categories":labels(arm,detail)},arm


def original_pose(asset):
    captured={}
    def take(i,t,p,r,c):
        if i!=0 or t!=0.:raise ValueError("only original fixed tick0")
        captured["p"]=p;captured["r"]=r;captured["c"]=c
    report=diagnose_authored_one_step(asset,reachable_height=True,zero_twist_branch=True,
                                     visual_ticks=(0,),visual_observer=take)
    if not report["partial_kinematic_gate"] or set(captured)!={"p","r","c"}:
        raise ValueError("expected original all-241 lower numeric gate")
    return captured


def audit(asset,source,clip):
    from gnm.shape import gnm_common
    pose,prior=derive_rest_arm_pose(clip,asset)
    A=original_pose(asset)
    p0,r0,c0=A["p"],A["r"],A["c"]
    p1,r1,c1=apply_rest_arm_pose(asset,pose,p0,r0,c0)
    rest0=apply_morphs(asset,{},c0);rest1=apply_morphs(asset,{},c1);bare=apply_morphs(asset,{})
    upper_changed={k:[float(c0[k]),float(c1[k])] for k in c0 if c0[k]!=c1[k]}
    if set(upper_changed)!={"raise_arm_r"}:
        raise ValueError("expected exact prior only right authored raise-arm delta")
    weights=source.skinning_weights
    if (not source.deformation_rig.has_helper_joints or source.pose_correctives_regressor is not None or
            not np.array_equal(weights,source.deformation_rig.collapsed_skinning_weights())):
        raise ValueError("expected original official Body 4.0 helper/weight contract")
    idx,w=exporter.top4_skin(weights)
    if not np.array_equal(idx,asset["skin_index"]) or not np.array_equal(w,asset["skin_weight"]):
        raise ValueError("expected exact existing top4 derived official control weights")
    ids=asset["indices"].reshape(-1,3)
    if not np.array_equal(ids,np.asarray(source.triangles).reshape(-1,3)):
        raise ValueError("official/runtime material triangle IDs differ")
    sk=asset["masks"]["skin"]
    if not np.array_equal(sk,source.vertex_group_mask("skin")):
        raise ValueError("official/runtime skin region differs")
    skin=ids[sk[ids].all(1)]
    coarse=face_categories(asset,skin);detail=pair_labels(asset,skin)
    bind=asset["joint_bind"]
    raw=source.vertex_positions_bind_pose(np.zeros(source.identity_dim,np.float32),
                                          np.zeros(source.expression_dim,np.float32))
    bone,t,tr,ref,control_err=axis_local_pose(source,asset,p1,r1)
    bone0,t0,tr0,ref0,_=axis_local_pose(source,asset,p0,r0)
    zero_corrective=source.compute_pose_correctives(bone)
    if max_abs(zero_corrective)!=0.:raise ValueError("unexpected official pose-corrective activity")
    # Same runtime transforms for the top4-to-full64 stage; the separate
    # official control conversion is independently round-trip checked.
    tr_runtime=np.repeat(np.eye(4,dtype=np.float32)[None],len(bind),axis=0)
    tr_runtime[:,:3,:3]=r1.astype(np.float32)
    tr_runtime[:,:3,3]=p1.astype(np.float32)
    def top4(v,p,r):
        return linear_blend_skin(v,bind,idx,w,p.astype(np.float32),r.astype(np.float32))
    stages={
        "runtime_original_A":top4(rest0,p0,r0),
        "runtime_rest_arm_transforms_only":top4(rest0,p1,r1),
        "runtime_rest_arm_exact":top4(rest1,p1,r1),
        "runtime_rest_arm_uncorrected_bind":top4(bare,p1,r1),
        "official_raw_existing_top4":top4(raw,p1,r1),
        "official_raw_full64_same_runtime_control_transforms":
            gnm_common.apply_linear_blend_skinning_with_transforms(raw,ref,tr_runtime,weights),
        "official_raw_native88":
            source(rotations=bone,translation=t),
        "official_raw_native88_original_A":
            source(rotations=bone0,translation=t0)}
    full64_native_control=gnm_common.apply_linear_blend_skinning_with_transforms(raw,ref,tr,weights)
    for name,v in stages.items():
        if v.shape!=raw.shape or not np.isfinite(v).all():
            raise ValueError("nonfinite actual same-topology stage "+name)
    if not np.isfinite(full64_native_control).all():
        raise ValueError("nonfinite official control verification")
    arm_vertices=(np.isin(idx,[i for i,n in enumerate(asset["rig"]["jointNames"]) if any(n.startswith(s+"_hand") or n in (s+"_shoulder",s+"_arm",s+"_elbow") for s in ("left","right"))])&(w>0)).any(1)
    out={"tick":0,"time_s":0.,"original_241_lower_gate_recomputed":True,
         "same_source_004_sha256":clip.sha256,"official_body_weights_sha256":exporter.BODY_V4_SHA256,
         "control_pose_equivalence":control_err,"original_source_control_count":int(weights.shape[0]),
         "native_deformation_joint_count":int(source.deformation_rig.skinning_weights.shape[0]),
         "official_pose_corrective_max_m":max_abs(zero_corrective),
         "official_skin_vertex_mask_equal":True,"official_triangles_equal":True,
         "runtime_top4_weights_exact":True,"authored_upper_corrective_delta_coefficients":upper_changed,
         "source_bind_arm_region_max_abs_diff_runtime_m":max_abs((bare-raw)[arm_vertices]),
         "source_bind_arm_region_max_vector_diff_runtime_m":float(np.linalg.norm((bare-raw)[arm_vertices],axis=1).max()),
         "same_runtime_control_full64_vs_official_control_full64_max_abs_delta_m":max_abs(stages["official_raw_full64_same_runtime_control_transforms"]-full64_native_control),
         "same_control_rotation_frame_translation_only_verified":True,
         "diagnostic_not_changed_assets_or_candidate_acceptance":True,"stages":{},"comparisons":{}}
    print("CONTRACT "+json.dumps(out,allow_nan=False),flush=True)
    pair_sets={};arm_sets={}
    for name,v in stages.items():
        pairs=strict_skin_pairs(v,skin)
        o,arm=count_pairs(pairs,coarse,detail)
        pair_sets[name]=pairs;arm_sets[name]=arm;out["stages"][name]=o
        print("STAGE "+name+" "+json.dumps(o,allow_nan=False),flush=True)
    # Verify exact known earlier stage, no hidden branch divergence.
    a=out["stages"]["runtime_original_A"];b=out["stages"]["runtime_rest_arm_exact"]
    if (a["all"],a["arm"],b["all"],b["arm"])!=(250,0,704,451):
        raise ValueError("does not reproduce exact previous t0 HOLD")
    for small,large,label in (
            ("runtime_original_A","runtime_rest_arm_transforms_only","only_arm_rig_rotations"),
            ("runtime_rest_arm_transforms_only","runtime_rest_arm_exact","only_existing_raise_arm_corrective"),
            ("runtime_rest_arm_uncorrected_bind","runtime_rest_arm_transforms_only","unchanged_other_correctives"),
            ("runtime_rest_arm_uncorrected_bind","official_raw_existing_top4","runtime_bind_shape_vs_official_raw"),
            ("official_raw_existing_top4","official_raw_full64_same_runtime_control_transforms","top4_vs_full64_weights"),
            ("official_raw_full64_same_runtime_control_transforms","official_raw_native88","collapsed64_vs_official_native88"),
            ("official_raw_native88_original_A","official_raw_native88","official_native_same_new_arm_controls")):
        a,b=arm_sets[small],arm_sets[large]
        d=stages[large]-stages[small]
        out["comparisons"][label]={"stage_order":[small,large],
            "old_new_arm_pairs":[len(a),len(b)],"same_arm_pair_count":len(a&b),
            "added_arm_pairs":len(b-a),"removed_arm_pairs":len(a-b),
            "max_abs_skin_position_change_m":max_abs(d[sk]),
            "max_abs_arm_weight_region_change_m":max_abs(d[arm_vertices]),
            "max_vector_arm_weight_region_change_m":float(np.linalg.norm(d[arm_vertices],axis=1).max())}
    out["full_gait_or_arm_pose_accepted"]=False
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("verified_old_runtime",type=Path)
    p.add_argument("official_weights",type=Path)
    p.add_argument("verified_004",type=Path)
    a=p.parse_args()
    source=exporter._load_gnm(a.official_weights)
    asset=prepare_candidate(load_gnm_asset(a.verified_old_runtime),source)
    clip=parse_hold_reference(a.verified_004.read_bytes(),"004")
    print("FINAL "+json.dumps(audit(asset,source,clip),allow_nan=False),flush=True)


if __name__=="__main__":main()
