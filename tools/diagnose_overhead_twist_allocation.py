"""Independent right-arm axial rotation allocation reference, HOLD.

The official 88-row GNM deformation rig has helper twist rows omitted from
the current 64-control top-four runtime pack. Evaluate only the right arm
helper transform difference, not a new full-rig implementation or upload.
"""
from __future__ import annotations
import argparse
from collections import Counter
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"blender"),str(ROOT/"tools")]
from export_gnm import _load_gnm
from lib.gnm_io import load_gnm_asset
from diagnose_arm_source_protection import prepare_poisson_candidate,arm_weight
from diagnose_arm_raise_corrective import prepare_raise_arm_candidate
from diagnose_actor_arm_binding import source_endpoints,profile_states,arm_ids,influence
from diagnose_actual_overhead_reach import study_inputs,right_ids
from arm_source_contact import strict_skin_pairs,face_categories


def official_right_helper_delta(model,source,rest,bind,joints,rotations):
    """Exactly the source helper rotation contribution minus collapsed one.

    Existing posed control transforms are identical. This diagnostic uses
    the official function for each deformation-row world rotation and the
    actual official dense weights. Only the difference for right arm/elbow
    twist rows is added to the existing top-four skin result, preventing
    a full-weight or left-body regression from conflating the comparison.
    This is NOT a complete new 88-row runtime pack/deformer.
    """
    from gnm.shape import gnm_common,gnm_deformation_rig
    rig=model.deformation_rig
    if rig is None or len(rig.joint_names)!=88:
        raise ValueError("Pinned 88-row Body 4.0 deformation rig required")
    if model.pose_correctives_regressor is not None:
        raise ValueError("Unexpected learned pose-corrective contract")
    _,a,e,h,_=right_ids(source)
    ci=np.asarray(rig.control_joint_indices)
    di=np.asarray(rig.twist_driver_indices)
    weights=np.asarray(rig.skinning_weights,np.float32)
    rows=np.flatnonzero(np.isin(ci,[a,e])&(di>=0))
    support=weights[rows].sum(0)>0
    if len(rows)!=7 or np.any(weights[rows]<0):
        raise ValueError("Unexpected official right twist mapping")
    local=rotations.copy()
    for i,parent in enumerate(source["joint_parent"]):
        if parent>=0:
            local[i]=rotations[parent].T@rotations[i]
    aa=np.asarray(gnm_common.rotation_matrix_to_axis_angles(local),np.float32)
    transforms=np.tile(np.eye(4,dtype=np.float32),(len(bind),1,1))
    transforms[:,:3,:3]=rotations;transforms[:,:3,3]=joints
    dt=np.asarray(gnm_deformation_rig.deformation_joint_transforms_world(
        transforms,aa,source["bone_orient"],rig))
    delta=np.zeros_like(rest,dtype=np.float64)
    for i in rows:
        c=ci[i]
        delta+=weights[i,:,None]*((rest-bind[c])@(dt[i,:3,:3]-rotations[c]).T)
    if np.any(delta[~support]!=0.) or not np.isfinite(delta).all():
        raise ValueError("Official helper delta leaked or became nonfinite")
    drivers=np.rad2deg(np.asarray(gnm_deformation_rig.twist_angles(aa[[a,h]],source["bone_orient"][[a,e],:,2])))
    return delta.astype(np.float32),support,drivers


def helper_view(model,source,posed,rest,bind,joints,rotations):
    delta,support,drivers=official_right_helper_delta(model,source,rest,bind,joints,rotations)
    result=posed.copy();result[support]+=delta[support]
    assert np.array_equal(result[~support],posed[~support])
    return result,support,drivers


def run(model,source,D,endpoints):
    scene,profiles=profile_states();tri=source["parts"]["skin"].reshape(-1,3)
    labels=face_categories(source,tri);w=influence(source,arm_ids(source["manifest"]["jointNames"],"right"))
    active_faces=(w[tri]>0).any(1)
    # 30/90 is a bounded approximate hand-angle control; the other pairs
    # approximately match the nominal thumb-up projector. Angles are
    # source transport rotations, not clinical measured GH ROM.
    rigid_params=[(30,90),(45,87),(60,66),(75,45),(90,21),(105,0)]
    hand_params=rigid_params[1:]
    for label in ("athletic","heavy"):
        state=profiles[label];cases={}
        lower=None;helper_lower=None
        for upper,fore in rigid_params:
            old,new,j,r,p,rr,rest,view=study_inputs(model,source,D,endpoints,state,scene,twist=upper,fore_twist=fore)
            lower=old;cases["rigid",upper,fore]=new
        drivers={}
        for upper,hand in hand_params:
            old,new,j,r,p,rr,rest,view=study_inputs(model,source,D,endpoints,state,scene,twist=upper,hand_twist=hand)
            helper_lower,support,_=helper_view(model,source,old,rest,view["joint_bind"],j,r)
            helper_raised,support,drv=helper_view(model,source,new,rest,view["joint_bind"],p,rr)
            cases["hand",upper,hand]=new
            cases["helper",upper,hand]=helper_raised
            drivers[upper,hand]=drv
        alpha,_=arm_weight(model,source)
        print(label,"official right helper support",int(support.sum()),"outside prior C arm shape mask",int((support&(alpha==0)).sum()),flush=True)
        # Exact AABB selection across all changed arm geometries; includes
        # every potentially intersecting skin face. Any pair wholly outside
        # right-arm-weighted faces is unchanged and intentionally not counted
        # by this diagnostic (whole-skin gate in base overhead study).
        allpos=[lower,helper_lower,*cases.values()]
        xyz=np.concatenate([p[tri[active_faces]].reshape(-1,3) for p in allpos])
        lo=xyz.min(0)-.01;hi=xyz.max(0)+.01
        sel=np.logical_or.reduce([((p[tri].max(1)>=lo)&(p[tri].min(1)<=hi)).all(1) for p in allpos])
        tt=tri[sel];regions=[labels[i] for i in np.flatnonzero(sel)];affected=active_faces[sel]
        def related(pairs):return {(i,j) for i,j in pairs if affected[i] or affected[j]}
        lower_pairs=related(strict_skin_pairs(lower,tt))
        helper_lower_pairs=related(strict_skin_pairs(helper_lower,tt))
        print(label,"lower collapsed/helper",len(lower_pairs),len(helper_lower_pairs),flush=True)
        for key,positions in cases.items():
            pairs=related(strict_skin_pairs(positions,tt))
            print(label,key,"pairs",len(pairs),"new vs corresponding lower",
                  len(pairs-(helper_lower_pairs if key[0]=="helper" else lower_pairs)),
                  "official driver deg",drivers.get(key[1:]),
                  "family",dict(Counter(tuple(sorted((regions[i],regions[j]))) for i,j in pairs)),flush=True)
    print("HOLD: official right twist distribution does not remove overhead shoulder swing contact; no garment success claim.")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--weights",type=Path,required=True)
    p.add_argument("--asset-dir",type=Path,required=True)
    args=p.parse_args()
    old=load_gnm_asset(args.asset_dir);model=_load_gnm(args.weights)
    source,_,_=prepare_poisson_candidate(model,old)
    D,_,_=prepare_raise_arm_candidate(model,source)
    run(model,source,D,source_endpoints(model,source))


if __name__=="__main__":
    main()
