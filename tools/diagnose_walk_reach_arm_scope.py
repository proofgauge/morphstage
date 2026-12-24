"""Read-only walk/raise arm calibration diagnosis on the real GNM pack.

Run on the independent official-elbow candidate checkout. This script never
changes a production clip, exports model geometry, or asserts visual
acceptance. Its 5 sampled times are not continuous collision proof.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from itertools import product
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib import motion
from lib.gnm_io import load_gnm_asset, apply_morphs
from lib.lbs import linear_blend_skin
from lib.scene import load_scene


def strict_crossings(A, B):
    """Noncoplanar interior segment/triangle crossings, exact AABB grid broad phase.

    Contact on a shared edge/vertex, tangent contact, coplanar intersections and
    triangles outside the semantic source groups are not measured here.
    """
    if not len(A) or not len(B):
        raise ValueError("Missing actual source face group")
    amin, amax = A.min(axis=1), A.max(axis=1)
    bmin, bmax = B.min(axis=1), B.max(axis=1)
    ak = ((amin <= bmax.max(axis=0)) & (amax >= bmin.min(axis=0))).all(axis=1)
    bk = ((bmin <= amax.max(axis=0)) & (bmax >= amin.min(axis=0))).all(axis=1)
    if not ak.any() or not bk.any():
        return 0
    A, B = A[ak], B[bk]
    amin, amax, bmin, bmax = amin[ak], amax[ak], bmin[bk], bmax[bk]
    cell = .02
    grid = {}

    def keys(low, high):
        return product(*(range(int(x), int(y) + 1) for x, y in zip(low, high, strict=True)))

    for i, (low, high) in enumerate(zip(np.floor(bmin / cell).astype(int), np.floor(bmax / cell).astype(int), strict=True)):
        for key in keys(low, high):
            grid.setdefault(key, []).append(i)
    aa, bb = [], []
    for i, (low, high) in enumerate(zip(np.floor(amin / cell).astype(int), np.floor(amax / cell).astype(int), strict=True)):
        ids = {j for key in keys(low, high) for j in grid.get(key, ())}
        if not ids:
            continue
        ids = np.asarray(sorted(ids))
        ok = ((amin[i] <= bmax[ids]) & (amax[i] >= bmin[ids])).all(axis=1)
        ids = ids[ok]
        aa.extend([i] * len(ids))
        bb.extend(ids.tolist())
    if not aa:
        return 0
    p, q = A[aa], B[bb]
    hit = np.zeros(len(p), bool)

    def segment(start, end, tri):
        e1, e2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
        d = end - start
        cross = np.cross(d, e2)
        det = np.einsum("ij,ij->i", e1, cross)
        ok = np.abs(det) > 1e-12
        inv = np.divide(1., det, out=np.zeros_like(det), where=ok)
        off = start - tri[:, 0]
        u = np.einsum("ij,ij->i", off, cross) * inv
        v0 = np.cross(off, e1)
        v = np.einsum("ij,ij->i", v0, d) * inv
        phase = np.einsum("ij,ij->i", e2, v0) * inv
        eps = 1e-6
        return ok & (u > eps) & (v > eps) & (u + v < 1 - eps) & (phase > eps) & (phase < 1 - eps)

    for i, j in ((0, 1), (1, 2), (2, 0)):
        hit |= segment(p[:, i], p[:, j], q)
        hit |= segment(q[:, i], q[:, j], p)
    return int(hit.sum())


@contextmanager
def arm_scale_scope(clip: str, experimental: bool):
    before = dict(motion.SIGN)
    try:
        if experimental:
            motion.SIGN["right_arm"] = (-1., 1., -1.)
            if clip == "walk":
                motion.SIGN["left_arm"] = (-1., -1., 1.)
        yield
    finally:
        motion.SIGN.clear()
        motion.SIGN.update(before)


def authored_walk(t, roll):
    s = np.sin(t / 1.08 * 2 * np.pi)
    return {"left_arm": {"flex": 5 - 15 * s, "roll": roll},
            "right_arm": {"flex": 5 + 15 * s, "roll": roll}}


def authored_reach(t, flex, roll, yaw):
    u = .5 + .5 * np.sin(t * 1.1)
    return {"right_arm": {"flex": flex + 38 * u, "roll": roll, "yaw": yaw}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asset-dir", type=Path, default=None)
    args = parser.parse_args()
    a = load_gnm_asset(args.asset_dir)
    if a["manifest"].get("sourceWeightsSha256") != "262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353":
        raise ValueError("Use verified official Body 4.0 runtime data")
    names = a["manifest"]["jointNames"]
    bind, si, sw = a["joint_bind"], a["skin_index"], a["skin_weight"]
    tris = a["parts"]["skin"].reshape(-1, 3)

    def dominant(group):
        ids = [names.index(k) for k in group]
        return np.sum(np.where(np.isin(si, ids), sw, 0.), axis=1) > .8

    masks = {"torso": dominant(["hips", "spine_1", "spine_2", "spine_3", "neck", "head"])}
    for side in ("left", "right"):
        masks[side] = dominant([k for k in names if k.startswith(side + "_hand") or k in (side + "_arm", side + "_elbow")])
    faces = {key: tris[mask[tris].all(axis=1)] for key, mask in masks.items()}
    scene = load_scene(ROOT / "presets/athletic_walk.json")
    morphs = scene["character"]["morphs"]
    profiles = {
        "athletic": morphs, "neutral": {},
        "tall": {**morphs, "height": 1., "limb_length": 1.},
        "heavy": {**morphs, "weight": .85, "belly": .65},
    }

    def assess(clip, state, fun, mode):
        # Missing orientation here is ONLY the diagnostic reconstruction of
        # the old solve; the normal runtime still loads the complete pack.
        selected = {**a, "bone_orient": None} if mode == "legacy" else a
        peak = np.zeros(3, dtype=int)
        values = []
        with arm_scale_scope(clip, mode == "scoped"):
            for t in np.linspace(0, 1.08 if clip == "walk" else 2.9, 5):
                pose = motion.evaluate_animation({**scene["animation"], "clip": clip, "pose": fun(float(t))}, float(t))
                j, r, _, corr = motion.solve_pose(selected, pose)
                b = linear_blend_skin(apply_morphs(a, state, corr), bind, si, sw, j, r).astype(np.float64)
                rs = [strict_crossings(b[faces[k]], b[faces[l]]) for k, l in (("left", "torso"), ("right", "torso"), ("left", "right"))]
                peak = np.maximum(peak, rs)
                torso = r[names.index("spine_3")]
                s, e, w = (j[names.index("right_" + k)] for k in ("arm", "elbow", "hand"))
                upper = (e - s) @ torso
                wrist = (w - s) @ torso
                values.append([*wrist, np.degrees(np.arctan2(upper[2], -upper[1]))])
        values = np.asarray(values)
        return (peak, round(float(np.ptp(values[:, 2]) * 1000), 1),
                round(float(values[:, 1].max() * 1000), 1),
                round(float(np.max(np.abs(values[:, 0])) * 1000), 1),
                round(float(np.ptp(values[:, 3])), 1))

    print("Strict sampled arm/torso, arm/arm crossings; wrist fore/aft, height, lateral distances mm; sagittal range deg")
    for clip in ("walk", "reach"):
        for label, state in profiles.items():
            old, *_ = assess(clip, state, lambda t: {}, "legacy")
            hinge, *_ = assess(clip, state, lambda t: {}, "hinge")
            if clip == "walk":
                choices = [(r,) for r in (-40, -35, -30, -25, -20, -15, -10, 0, 6)]
            else:
                choices = [(55, -5, 45), (55, 10, 45), (55, -15, 45), (55, 25, 45), (55, -5, 30),
                           (55, -5, 60), (65, -25, 30), (55, 25, 30), (55, -25, 30)]
            best = None
            for params in choices:
                fun = lambda t: (authored_walk(t, *params) if clip == "walk" else authored_reach(t, *params))
                result = assess(clip, state, fun, "scoped")
                if best is None or sum(result[0]) < sum(best[1][0]):
                    best = params, result
                if not result[0].any():
                    break
            params, result = best
            status = "SAMPLED-ZERO" if not result[0].any() else "HOLD"
            print(clip, label, "legacy", old.tolist(), "hinge", hinge.tolist(),
                  status, params, result[0].tolist(), *result[1:], flush=True)
    print("Diagnostic only: no continuous surface contact, motion, cloth or artistic acceptance.")


if __name__ == "__main__":
    main()
