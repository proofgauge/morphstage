"""Real GNM gates for a diagnostic shoulder corrective, not acceptance."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib import character as character_module, motion  # noqa: E402
from lib.gnm_io import apply_morphs  # noqa: E402
from lib.lbs import linear_blend_skin  # noqa: E402
from lib.orient import reset_locomotion  # noqa: E402
from lib.walk_arm_preview import correct_walk_arms, evaluate_arm_only_preview  # noqa: E402
from lib.walk_shoulder_corrective import MAX_REST_DELTA_M, shoulder_corrective, shoulder_zone  # noqa:E402
from test_cloth_collision import _assert_layers, _assert_outside_body  # noqa: E402


MUSCULAR = {
    "weight": .32, "muscle": .78, "height": .62, "age": .22,
    "gender": .18, "shoulder": .72, "hip": .38, "belly": .18,
    "chest_volume": .6, "bust_size": .42, "pectoral_definition": .64,
    "ribcage_width": .58, "waist_hip_ratio": .44, "limb_length": .58,
    "posture_slouch": .04, "face_depth": .5, "brow_depth": .5,
    "nose_projection": .5, "cheek_prominence": .5, "jaw_sharpness": .5,
}
HIGH_WEIGHT = {**MUSCULAR, "weight": .8, "belly": .65, "muscle": .65}


def _poses(asset, morphs, time):
    pose = motion.evaluate_clip("walk", time)
    old_j, old_r, local, correctives = motion.solve_pose(asset,pose)
    old_rest = apply_morphs(asset,morphs,correctives)
    old_body = linear_blend_skin(old_rest,asset["joint_bind"],asset["skin_index"],asset["skin_weight"],old_j,old_r)
    j,r,info = correct_walk_arms(asset,time,old_j,old_r,local)
    for side,suffix in (("left","l"),("right","r")):
        correctives[f"raise_arm_{suffix}"] = 0.
        correctives[f"flex_elbow_{suffix}"] = info[side]["elbow_flex_deg"]/140.
    rest = apply_morphs(asset,morphs,correctives)
    raw = linear_blend_skin(rest,asset["joint_bind"],asset["skin_index"],asset["skin_weight"],j,r)
    return rest,j,r,old_body,raw


@pytest.mark.parametrize("morphs", [MUSCULAR, {}, HIGH_WEIGHT], ids=["muscular","neutral","high_weight"])
def test_shoulder_real_strain_all_phases(morphs):
    # Preserve the high-weight and angular failures as an actual acceptance
    # gate. This is an experimental branch; a known failing case must not
    # be deleted, silently skipped or relaxed for integration.
    asset = character_module.get_asset()
    zone = shoulder_zone(asset)
    reports = []
    for phase in np.arange(26)/26:
        t = float(phase)*motion.WALK_PERIOD
        rest,j,r,_,raw = _poses(asset,morphs,t)
        d,b,info = shoulder_corrective(asset,rest,j,r,zone)
        reports.append(info)
        assert np.array_equal(b[~zone["source_mask"]],raw[~zone["source_mask"]])
        assert np.max(np.linalg.norm(d,axis=1)) <= MAX_REST_DELTA_M+2e-7
        assert info["reskin_error_m"] <= 1e-6
        assert info["affine_min_singular"] >= .35
    failures = [(i,r["edge_area_gate"],r["angle_nonregression"]) for i,r in enumerate(reports)
                if not r["edge_area_gate"] or not r["angle_nonregression"]]
    assert not failures, failures


def test_exact_same_time_source_corrective():
    asset = character_module.get_asset()
    zone = shoulder_zone(asset)
    rest,j,r,_,_ = _poses(asset,MUSCULAR,.31)
    a,ap,ar = shoulder_corrective(asset,rest,j,r,zone)
    rest2,j2,r2,_,_ = _poses(asset,MUSCULAR,.8)
    shoulder_corrective(asset,rest2,j2,r2,zone)
    b,bp,br = shoulder_corrective(asset,rest,j,r,zone)
    np.testing.assert_array_equal(a,b)
    np.testing.assert_array_equal(ap,bp)
    assert ar==br


def test_real_full_body_wardrobe_shared_source():
    scene = {"character":{"morphs":MUSCULAR,"outfit":"sport_set","outfit_color":"#1f7a4d","skin":"deep"},
             "animation":{"clip":"walk_cycle","fps":24,"duration":1.08}}
    for phase in (0.,.25):
        pair = []
        for corrected in (False,True):
            reset_locomotion("hero")
            character_module._WIND_STATE.clear()
            evaluated = evaluate_arm_only_preview(scene,phase*motion.WALK_PERIOD,shoulder_corrective=corrected)
            _assert_outside_body(evaluated)
            _assert_layers(evaluated)
            pair.append(evaluated)
        before,after=pair
        for key in ("joints","rotations"):
            np.testing.assert_array_equal(before[key],after[key])
        np.testing.assert_array_equal(before["pose"].root,after["pose"].root)
        for a,b in zip(before["layers"],after["layers"],strict=True):
            np.testing.assert_array_equal(a["indices"],b["indices"])
            np.testing.assert_array_equal(a["sources"],b["sources"])
        report=after["shoulder_comparison"]
        assert report["full_body_match_m"]<=1e-6
        assert report["wardrobe"]["top"]["source_shifted"]>0
        assert report["wardrobe"]["top"]["reskin_delta_error_m"]<=1e-6
        assert report["wardrobe"]["bottom"]["source_shifted"]==0


def _strict_segment_cross(p,q,tri):
    # Moller-Trumbore strict interior crossing; coplanar/tangent contacts
    # intentionally not treated as proven collisions by this narrow test.
    d=q-p; e1=tri[...,1,:]-tri[...,0,:];e2=tri[...,2,:]-tri[...,0,:]
    h=np.cross(d,e2);det=np.einsum("...i,...i->...",e1,h)
    valid=np.abs(det)>1e-13
    inv=np.divide(1,det,out=np.zeros_like(det),where=valid)
    s=p-tri[...,0,:]
    u=np.einsum("...i,...i->...",s,h)*inv
    qv=np.cross(s,e1)
    v=np.einsum("...i,...i->...",d,qv)*inv
    t=np.einsum("...i,...i->...",e2,qv)*inv
    eps=1e-6
    return valid&(u>eps)&(v>eps)&(u+v<1-eps)&(t>eps)&(t<1-eps)


def _local_crossings(asset,body,zone):
    tri=np.asarray(asset["indices"],dtype=np.int32).reshape(-1,3)
    skin=np.asarray(asset["masks"]["skin"],dtype=bool)
    surface=skin[tri].all(axis=1)
    touched=surface&zone["source_mask"][tri].any(axis=1)
    # Topologically duplicated UV-seam bind positions are welded only for
    # excluding adjacent incident pairs from this diagnostic.
    _,weld=np.unique(np.round(asset["positions"].astype(np.float64)*1e6).astype(np.int64),
                     axis=0,return_inverse=True)
    welded=weld[tri]
    faces=body[tri].astype(np.float64)
    lo,hi=faces.min(axis=1),faces.max(axis=1)
    roi=np.flatnonzero(surface&np.all(hi>=lo[touched].min(axis=0),axis=1)
                      &np.all(lo<=hi[touched].max(axis=0),axis=1))
    rlo,rhi=lo[roi],hi[roi]
    rweld,rf=welded[roi],faces[roi]
    result=set()
    for i in np.flatnonzero(touched):
        sel=np.all(rhi>lo[i]+1e-9,axis=1)&np.all(rlo<hi[i]-1e-9,axis=1)&((roi>i)|~touched[roi])
        sel &= ~np.any(rweld[:,:,None]==welded[i][None,None,:],axis=(1,2))
        hit=np.flatnonzero(sel)
        if not len(hit):
            continue
        t,f=rf[hit],faces[i]
        crossing=np.zeros(len(hit),dtype=bool)
        for j in range(3):
            crossing|=_strict_segment_cross(f[j],f[(j+1)%3],t)
            crossing|=_strict_segment_cross(t[:,j],t[:,(j+1)%3],f)
        result.update(tuple(sorted((int(i),int(j)))) for j in roi[hit[crossing]])
    return result


def test_muscular_shoulder_strict_local_skin_crossings():
    asset=character_module.get_asset()
    zone=shoulder_zone(asset)
    for phase in (0.,.25,.5,.75):
        rest,j,r,old,raw=_poses(asset,MUSCULAR,phase*motion.WALK_PERIOD)
        _,corrected,_=shoulder_corrective(asset,rest,j,r,zone)
        # A narrow exact crossing check, not an all-body/cloth collision
        # proof. Do not hide old crossings or allow additional ones.
        old_pairs=_local_crossings(asset,old,zone)
        raw_pairs=_local_crossings(asset,raw,zone)
        corrected_pairs=_local_crossings(asset,corrected,zone)
        assert not old_pairs and not raw_pairs and not corrected_pairs, (old_pairs,raw_pairs,corrected_pairs)
