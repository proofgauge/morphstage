"""Read-only actual eye geometry check of C1 slouch with matching joint endpoints.

The calibrated face pack is separately verified; do not use an old fixed-bind
fixture with corrected pose offsets. No body or eye coordinates are exported.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import numpy as np

from diagnose_smooth_slouch import (ROOT, BODY_SHA, actual_profiles, hard_endpoint,
                                    smooth_delta, load_gnm_asset, apply_joint_morphs,
                                    apply_morphs, linear_blend_skin, pose_for, solve_pose)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--joint-pack", type=Path, default=ROOT/"assets"/"gnm")
    parser.add_argument("--face-root", type=Path, required=True,
                        help="Verified calibrated face source checkout plus its exact re-exported pack")
    parser.add_argument("--weights", type=Path, required=True)
    args = parser.parse_args()
    jpack = load_gnm_asset(args.joint_pack)
    if jpack["manifest"].get("sourceWeightsSha256") != BODY_SHA:
        raise ValueError("Use verified Body 4.0 joint-aware fixture")
    ps = actual_profiles(jpack)
    face_root = args.face_root.resolve()
    sys.path.insert(0, str(face_root/"tools"))
    from export_gnm import _load_gnm, morph_identity
    if Path(sys.modules["export_gnm"].__file__).resolve() != face_root/"tools"/"export_gnm.py":
        raise ValueError("Wrong calibrated face exporter loaded")
    C = load_gnm_asset(face_root/"assets"/"gnm")
    if C["manifest"].get("sourceWeightsSha256") != BODY_SHA or C.get("joint_morphs"):
        raise ValueError("Use the verified calibrated fixed-bind face pack, no double endpoint")
    model = _load_gnm(args.weights)
    j0 = model.joint_positions_bind_pose(np.zeros(model.identity_dim, np.float32))
    if not np.array_equal(j0, C["joint_bind"]) or list(map(str, model.joint_names)) != C["manifest"]["jointNames"]:
        raise ValueError("Official source bind does not match face pack")
    cd = {}
    for k in C["morphs"]:
        ident, _ = morph_identity(model, k, 1.)
        cd[k] = (model.joint_positions_bind_pose(ident)-j0).astype(np.float32)
    assert np.count_nonzero(cd["posture_slouch"]) == 0
    co, cj = C["morphs"]["posture_slouch"], hard_endpoint(j0)-j0
    assert np.array_equal(co, hard_endpoint(C["positions"])-C["positions"])
    C1 = {**C, "joint_morphs": {**cd, "posture_slouch": cj}}
    C2 = {**C, "joint_morphs": {**cd, "posture_slouch": smooth_delta(j0, cj)},
          "morphs": {**C["morphs"], "posture_slouch": smooth_delta(C["positions"], co)}}
    eye_mask = C["masks"]["eye"] | C["masks"]["cornea"]
    eye_sockets = np.asarray(model.vertex_group_mask("eye_sockets"), bool)
    head = C["masks"]["head"]
    print("EYE_SCOPE", int(eye_mask.sum()), int(eye_sockets.sum()),
          np.min(C["positions"][eye_mask | eye_sockets, 1]),
          np.min(C["positions"][head, 1]), flush=True)
    eyes = np.flatnonzero(eye_mask | eye_sockets)
    hidx = C["manifest"]["jointNames"].index("head")

    def sphere(v):
        x = v.astype(np.float64)
        avg = x.mean(0)
        q = x-avg
        return avg + np.linalg.lstsq(2*q, (q*q).sum(1)-(q*q).sum(1).mean(), rcond=None)[0]

    maximum_local_diff = 0.
    count = 0
    for label in ("neutral", "athletic", "tall_feminine", "short_heavy", "broad_muscular", "default"):
        for v in (0., .04, .5, 1.):
            m = {**ps[label], "posture_slouch": v}
            jh, js = apply_joint_morphs(C1, m), apply_joint_morphs(C2, m)
            ph, pn = apply_morphs(C1, m), apply_morphs(C2, m)
            assert np.array_equal(ph[eye_mask | eye_sockets], pn[eye_mask | eye_sockets])
            res = {}
            for side in ("left", "right"):
                ix = C["manifest"]["jointNames"].index(side+"_eye")
                assert np.array_equal(jh[ix], js[ix])
                inf = np.sum(np.where(C["skin_index"] == ix, C["skin_weight"], 0.), axis=1) > .99
                ids = inf & C["masks"]["cornea"]
                ctr = sphere(pn[ids])
                res[side] = {"pivot_error_mm": float(np.linalg.norm(js[ix]-ctr)*1000),
                             "cornea_vertices": int(ids.sum())}
            for clip in ("idle", "walk", "pray_orans"):
                poses = []
                for a, bind in ((C1, jh), (C2, js)):
                    pose = pose_for(clip, .36)
                    for side in ("left", "right"):
                        pose.joint(side+"_eye").yaw = 5.
                        pose.joint(side+"_eye").flex = 3.
                    j, r, loc, corr = solve_pose(a, pose, bind)
                    rest = apply_morphs(a, m, corr)
                    body = linear_blend_skin(rest, bind, a["skin_index"], a["skin_weight"], j, r)
                    poses.append(((body[eyes]-j[hidx]) @ r[hidx], j, r))
                assert np.array_equal(poses[0][2], poses[1][2])
                local_diff = float(np.linalg.norm(poses[1][0]-poses[0][0], axis=1).max()*1000)
                res[clip] = {"local_eye_max_diff_mm": local_diff,
                             "head_translation_mm": float(np.linalg.norm(poses[1][1][hidx]-poses[0][1][hidx])*1000)}
                maximum_local_diff = max(maximum_local_diff, local_diff)
                count += 1
            print("EYE_BIND", label, v, json.dumps(res), flush=True)
    print("EYE_SUMMARY", count, maximum_local_diff, flush=True)


if __name__ == "__main__":
    main()
