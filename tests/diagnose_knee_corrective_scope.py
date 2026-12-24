"""Audit authored knee scope with authorized local official GNM and runtime pack.

No file writes, external fetches, generated meshes or captured motion data.
Optional --step repeats the exact independent 241-tick authored test.
Optional --legacy-cloth runs the existing unchanged full suite on both packs.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"tools"),str(ROOT/"blender")]
import export_gnm as exporter
from knee_corrective_scope import authored_knee_support, localize_authored_knees
from lib.gnm_io import load_gnm_asset
from lib.lbs import linear_blend_skin
from lib.plant import foot_masks
from lib.authored_one_step_diagnostic import diagnose_authored_one_step


def prepare_candidate(asset,source):
    """Exact baseline check and source-only change, no new runtime file."""
    raw=source()
    old=exporter.build_pose_correctives(
        asset["positions"],asset["normals"],asset["anatomy"],source,raw_neutral=raw)
    if any(old[k].tobytes()!=asset["correctives"][k].tobytes() for k in old):
        raise ValueError("expected exact old authored runtime pack")
    i,w=exporter.top4_skin(source.skinning_weights)
    if (i.tobytes()!=asset["skin_index"].tobytes() or w.tobytes()!=asset["skin_weight"].tobytes()
            or source.template_joint_positions.astype(np.float32).tobytes()!=asset["joint_bind"].tobytes()):
        raise ValueError("official control skin layout mismatch")
    new=localize_authored_knees(asset["positions"],asset["joint_bind"],source.skinning_weights,
           source.joint_names,old,trained_pose_correctives=source.pose_correctives_regressor is not None)
    if any(old[k].tobytes()!=new[k].tobytes() for k in old if k not in ("flex_knee_l","flex_knee_r")):
        raise ValueError("unrelated corrective changed")
    return dict(asset,correctives=new)


def audit(asset,candidate,source):
    raw=source(); names={str(n):i for i,n in enumerate(source.joint_names)}
    joints=source.joint_positions_bind_pose(np.zeros(source.identity_dim,np.float32))
    args=(asset["positions"],asset["joint_bind"],source.skinning_weights,source.joint_names)
    out={"source_weights_sha256":exporter.BODY_V4_SHA256,
         "official_regressor_present":source.pose_correctives_regressor is not None,
         "official_skin_weight_shape":list(source.skinning_weights.shape),
         "official_deformation_weight_shape":list(source.deformation_rig.skinning_weights.shape),
         "official_helper_joints":bool(source.deformation_rig.has_helper_joints),
         "old_correctives_exact_rebuilt":True,"unrelated_correctives_byte_exact":True,"sides":{}}
    for s,mask in zip(("left","right"),foot_masks(asset["positions"]),strict=True):
        if not np.array_equal(raw[mask],asset["positions"][mask]):
            raise ValueError("neutral source/runtime foot geometry differs")
        f=tuple(s+"_"+k for k in ("leg","knee","foot","toe_base"))
        w=source.skinning_weights[[names[k] for k in f]][:,mask]
        a=asset["correctives"]["flex_knee_"+s[0]]
        b=candidate["correctives"]["flex_knee_"+s[0]]
        an=np.linalg.norm(a,axis=1); bn=np.linalg.norm(b,axis=1)
        support=authored_knee_support(*args,s)
        o={"foot_mask_count":int(mask.sum()),"source_four_weight_sum_range":
               [float(w.sum(0).min()),float(w.sum(0).max())],
           "source_weights_in_foot_mask":{k:dict(min=float(z.min()),max=float(z.max()),
               mean=float(z.mean()),positive=int((z>0).sum())) for k,z in zip(f,w,strict=True)},
           "old_new_active_rows":[int((an>0).sum()),int((bn>0).sum())],
           "old_new_foot_active_rows":[int((an[mask]>0).sum()),int((bn[mask]>0).sum())],
           "old_new_foot_max_m":[float(an[mask].max()),float(bn[mask].max())],
           "old_new_peak_m":[float(an.max()),float(bn.max())],
           "old_new_sum_norm_m":[float(an.sum()),float(bn.sum())],
           "changed_rows":int(np.any(a!=b,axis=1).sum()),
           "support_foot_max":float(support[mask].max()),
           "support_one_side_full":int((support==1.).sum()),"direct_source_30deg":{}}
        gid=np.flatnonzero(mask)[np.argmin(raw[mask,1])]
        for k in f:
            # Isolated audit rotations are ours, not clinical ROM values.
            world=np.zeros((source.num_joints,3),np.float32)
            world[names[k],0]=np.deg2rad(30.)
            rotation=source.world_aligned_to_bone_aligned_rotations(world)
            direct=source(rotations=rotation)
            pc=source.compute_pose_correctives(rotation)
            tr=source.joint_transforms_world(joints,rotation,np.zeros(3,np.float32))
            runtime=linear_blend_skin(raw,asset["joint_bind"],asset["skin_index"],asset["skin_weight"],
                                     tr[:,:3,3],tr[:,:3,:3])
            ankle=tr[names[f[2]]]
            rigid=ankle[:3,:3]@(raw[gid]-asset["joint_bind"][names[f[2]]])+ankle[:3,3]
            o["direct_source_30deg"][k]={
                "official_corrective_max_abs_m":float(np.abs(pc).max()),
                "source_vs_runtime_foot_max_coordinate_m":float(np.abs(direct[mask]-runtime[mask]).max()),
                "source_lowest_vs_rigid_ankle_m":float(np.linalg.norm(direct[gid]-rigid))}
        out["sides"][s]=o
    return out


def legacy_cloth(asset,candidate):
    from lib import character,plant
    import test_cloth_collision as existing
    results={}
    for tag,pack in (("old",asset),("candidate",candidate)):
        character._ASSET=pack;character._WIND_STATE.clear();plant._STATE.clear()
        results[tag]={}
        for name in vars(existing):
            if not name.startswith("test_"):continue
            start=time.monotonic()
            try:
                getattr(existing,name)()
                pass_=True;error=None
            except Exception as exc:
                pass_=False;error=repr(exc)
            results[tag][name]={"pass":pass_,"error":error,"elapsed_s":time.monotonic()-start}
    return results


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("verified_old_runtime",type=Path)
    p.add_argument("official_weights",type=Path)
    p.add_argument("--step",action="store_true")
    p.add_argument("--legacy-cloth",action="store_true")
    v=p.parse_args()
    source=exporter._load_gnm(v.official_weights)
    asset=load_gnm_asset(v.verified_old_runtime)
    new=prepare_candidate(asset,source)
    print(json.dumps(audit(asset,new,source),indent=2,allow_nan=False),flush=True)
    if v.step:
        print(json.dumps(diagnose_authored_one_step(new),indent=2,allow_nan=False),flush=True)
    if v.legacy_cloth:
        print(json.dumps(legacy_cloth(asset,new),indent=2,allow_nan=False),flush=True)

if __name__=="__main__":
    main()
