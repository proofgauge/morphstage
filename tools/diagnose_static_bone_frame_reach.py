"""Isolated static official-bone-frame reach fixture; no runtime schema changes.

Read-only/local diagnostics. Import fixture_scene and solve_static_target for
an authorized independent render at t=1.45. Never treat the measured sleeve
length as an all-body, general-identity, or animation acceptance.
"""
from __future__ import annotations

import argparse
from collections import Counter
from itertools import product
from pathlib import Path
import copy
import sys
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "blender"), str(ROOT / "tools"), str(ROOT / "tests")]
from lib import motion, character
from lib.gnm_io import load_gnm_asset, apply_morphs, BIPOLAR
from lib.lbs import forward_kinematics, linear_blend_skin
from lib.scene import load_scene

T = 1.45
AUTHOR = {"right_arm": {"flex": 90., "yaw": 0., "roll": 0.},
          "right_elbow": {"flex": 0.}}


def fixture_scene(*, authored=True):
    scene = load_scene(ROOT / "presets/business_portrait.json")
    athlete = load_scene(ROOT / "presets/athletic_walk.json")
    ch = scene["character"]
    ch["morphs"] = copy.deepcopy(athlete["character"]["morphs"])
    ch["outfit"] = "sport_set"
    ch["wardrobe"] = {"sleeve_length": 1.}
    scene["animation"]["clip"] = "reach"
    if authored:
        ch["pose"] = copy.deepcopy(AUTHOR)
    return scene


def unit(v):
    length = np.linalg.norm(v)
    if not np.isfinite(length) or length < 1e-9:
        raise ValueError("Degenerate static target frame")
    return v / length


def basis(u, v):
    u = unit(u)
    v = unit(v - u * (u @ v))
    return np.column_stack((u, v, np.cross(u, v)))


def euler(matrix):
    ry = np.arcsin(np.clip(-matrix[2, 0], -1., 1.))
    if abs(np.cos(ry)) > 1e-6:
        return [np.arctan2(matrix[2, 1], matrix[2, 2]), ry, np.arctan2(matrix[1, 0], matrix[0, 0])]
    return [np.arctan2(-matrix[1, 2], matrix[1, 1]), ry, 0.]


def axis_angle(matrix):
    theta = np.arccos(np.clip((np.trace(matrix) - 1.) / 2., -1., 1.))
    if abs(theta) < 1e-9:
        return np.zeros(3)
    if abs(np.sin(theta)) < 1e-8:
        raise ValueError("This limited target avoids the pi-axis singularity")
    return np.array([matrix[2, 1] - matrix[1, 2], matrix[0, 2] - matrix[2, 0],
                     matrix[1, 0] - matrix[0, 1]]) * (theta / (2 * np.sin(theta)))


def solve_legacy(asset, pose):
    # Deliberately reconstruct original conversion for ALL ordinary joints.
    return motion.solve_pose({**asset, "bone_orient": None}, pose)


def solve_static_target(asset, pose, goal=(-.05, .18, .46), *, report=True):
    """Right upper-arm explicit bone-frame rotation; all else uses legacy FK.

    Author a point on the two-bone chain's achievable neutral-bend sphere
    and a bend plane, not global SIGN edits. No wrist/finger twist,
    dynamic collision solver, or production pose contract is implied.
    """
    j, r, local, corr = solve_legacy(asset, pose)
    bind = asset["joint_bind"]
    names = asset["manifest"]["jointNames"]
    a, e, h, clav, spine = [names.index(k) for k in ("right_arm", "right_elbow", "right_hand", "right_shoulder", "spine_3")]
    u, v = bind[e] - bind[a], bind[h] - bind[e]
    lu, lf = np.linalg.norm(u), np.linalg.norm(v)
    radius = np.linalg.norm(u + v)
    along = (lu * lu - lf * lf + radius * radius) / (2 * radius)
    height = np.sqrt(max(0., lu * lu - along * along))
    d = unit(np.asarray(goal, dtype=np.float64))
    outward_down = np.asarray([-.25, -1., 0.])
    perp = unit(outward_down - d * (outward_down @ d))
    elbow = along * d + height * perp
    fore = radius * d - elbow
    desired = basis(elbow, fore) @ basis(u, v).T
    local_matrix = r[clav].T @ r[spine] @ desired
    bone = asset["bone_orient"][a]
    Rbone = bone.T @ local_matrix @ bone
    local[a] = euler(local_matrix)
    local[e] = 0.
    j, r = forward_kinematics(bind, asset["joint_parent"], local, pose.root)
    if report:
        print("official right_arm axis-angle degrees", np.rad2deg(axis_angle(Rbone)).round(3).tolist(),
              "wrist thorax-relative mm", (((j[h] - j[a]) @ r[spine]) * 1000).round(3).tolist(),
              "upper/fore bone mm", np.round([np.linalg.norm(j[e] - j[a]) * 1000,
                                            np.linalg.norm(j[h] - j[e]) * 1000], 3).tolist(), flush=True)
    return j, r, local, corr


def strict_skin_pairs(positions, triangles):
    """Strict noncoplanar interior crossings of nonadjacent skin faces only.

    Uniform-grid AABB then exact overlapping boxes and segment/triangle
    tests. Shared topology, coplanar/tangent/continuous contact, eyes,
    corneas, teeth, tongue and garments are excluded from this metric.
    """
    triangles = np.asarray(triangles, dtype=np.int64).reshape(-1, 3)
    xyz = np.asarray(positions, dtype=np.float64)[triangles]
    low, high = xyz.min(1), xyz.max(1)
    cell = .014
    grid, cells = {}, []
    for i, (lo, hi) in enumerate(zip(np.floor(low / cell).astype(int), np.floor(high / cell).astype(int), strict=True)):
        keys = list(product(*(range(int(x), int(y) + 1) for x, y in zip(lo, hi, strict=True))))
        cells.append(keys)
        for key in keys:
            grid.setdefault(key, []).append(i)

    def segment(start, end, target):
        e1, e2 = target[:, 1] - target[:, 0], target[:, 2] - target[:, 0]
        d = end - start
        cross = np.cross(d, e2)
        det = np.einsum("ij,ij->i", e1, cross)
        good = np.abs(det) > 1e-12
        inv = np.divide(1., det, out=np.zeros_like(det), where=good)
        off = start - target[:, 0]
        u = np.einsum("ij,ij->i", off, cross) * inv
        q = np.cross(off, e1)
        v = np.einsum("ij,ij->i", q, d) * inv
        phase = np.einsum("ij,ij->i", e2, q) * inv
        eps = 1e-6
        return good & (u > eps) & (v > eps) & (u + v < 1 - eps) & (phase > eps) & (phase < 1 - eps)

    hits, aa, bb = set(), [], []

    def flush():
        if not aa:
            return
        fi, fj = np.asarray(aa), np.asarray(bb)
        p, q = xyz[fi], xyz[fj]
        found = np.zeros(len(fi), bool)
        for i, j in ((0, 1), (1, 2), (2, 0)):
            found |= segment(p[:, i], p[:, j], q) | segment(q[:, i], q[:, j], p)
        hits.update(zip(fi[found].tolist(), fj[found].tolist()))
        aa.clear()
        bb.clear()

    for i, keys in enumerate(cells):
        ids = {j for key in keys for j in grid[key] if j > i}
        if not ids:
            continue
        ids = np.asarray(sorted(ids))
        ids = ids[((low[i] <= high[ids]) & (high[i] >= low[ids])).all(1)]
        ids = ids[~(triangles[ids, :, None] == triangles[i][None, None, :]).any((1, 2))]
        aa.extend([i] * len(ids))
        bb.extend(ids.tolist())
        if len(aa) > 50000:
            flush()
    flush()
    return hits


def family(name):
    for side in ("left", "right"):
        if name.startswith(side + "_hand") or name in (side + "_shoulder", side + "_arm", side + "_elbow"):
            return side + "_arm"
        if name in (side + "_leg", side + "_knee", side + "_foot", side + "_toe_base"):
            return side + "_leg"
    if name in ("neck", "head", "left_eye", "right_eye"):
        return "head_neck"
    return "torso"


def face_categories(asset, triangles):
    families = np.array([family(name) for name in asset["manifest"]["jointNames"]])
    dom = asset["skin_index"][np.arange(len(asset["positions"])), np.argmax(asset["skin_weight"], axis=1)]
    labels = families[dom]
    categories = []
    for face in triangles:
        label, count = Counter(labels[face]).most_common(1)[0]
        categories.append(label if count >= 2 else "mixed")
    return categories


def axillary_distance(asset, body):
    names = asset["manifest"]["jointNames"]
    bind = asset["joint_bind"]
    i, j = (names.index("right_" + k) for k in ("arm", "elbow"))
    span = bind[j] - bind[i]
    q = (asset["positions"] - bind[i]) @ span / np.sum(span * span)

    def dominant(group):
        ids = [names.index(k) for k in group]
        return np.sum(np.where(np.isin(asset["skin_index"], ids), asset["skin_weight"], 0.), axis=1) > .8

    arm = dominant(["right_arm"]) & (q > .12) & (q < .38) & asset["masks"]["skin"]
    torso = dominant(["hips", "spine_1", "spine_2", "spine_3", "neck", "head"]) & asset["masks"]["skin"]
    Q, S = body[arm], body[torso]
    if not len(Q) or not len(S):
        raise ValueError("Missing sampled axillary source vertices")
    return 1000 * float(min(np.min(np.linalg.norm(Q[k:k + 32, None] - S[None], axis=-1))
                            for k in range(0, len(Q), 32)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asset-dir", type=Path)
    parser.add_argument("--full-skin", action="store_true")
    parser.add_argument("--weights", type=Path, help="Optional verified official weights for raw/matched comparison")
    args = parser.parse_args()
    asset = load_gnm_asset(args.asset_dir)
    from test_cloth_collision import _assert_outside_body, _assert_layers
    import diagnose_business_sleeve as sleeve

    def check_gate(label, case):
        for name, verify in (("body", _assert_outside_body), ("layers", _assert_layers)):
            try:
                verify(case["evaluated"])
                print(label, name, "PASS")
            except AssertionError as exc:
                print(label, name, "FAIL", str(exc))

    with patch.object(character, "_ASSET", asset), patch.object(sleeve, "CLIPS", ("idle", "reach")):
        with patch.object(sleeve, "load_scene", lambda _: fixture_scene(authored=False)), patch.object(character, "solve_pose", solve_legacy):
            idle = sleeve.evaluate_case("idle", T)
            old = sleeve.evaluate_case("reach", T)
        with patch.object(sleeve, "load_scene", lambda _: fixture_scene(authored=True)), patch.object(character, "solve_pose", solve_static_target):
            target = sleeve.evaluate_case("reach", T)
        for label, case in (("legacy", old), ("static-target", target)):
            check_gate(label, case)
            report = sleeve.summarize({"idle": idle, "reach": case}, T)
            if not report["source_ids_equal_across_all_poses"] or not report["source_edges_equal_across_all_poses"]:
                raise ValueError("Source/topology correspondence changed")
            for side in ("left", "right"):
                stages = report["sides"][side]["poses"]["reach"]["stages"]
                rest, final = stages["rest"], stages["final"]
                rt, ft = rest["track_arc_length_mm"], final["track_arc_length_mm"]
                print(label, side, "sleeve arc ratio", ft/rt, "change mm", ft-rt,
                      "root gap mm", final["root_contact_mm"]["signed_source_gap"]["min"],
                      "cuff gap mm", final["cuff_contact_mm"]["signed_source_gap"]["min"],
                      "widths rest/final mm", rest["section_widths_mm"], final["section_widths_mm"])
    if args.full_skin:
        tri = asset["parts"]["skin"].reshape(-1, 3)
        labels = face_categories(asset, tri)
        def classify(pairs):
            return dict(Counter(tuple(sorted((labels[i], labels[j]))) for i, j in pairs))
        shapes = {"legacy reach": old["evaluated"]["body"], "static target": target["evaluated"]["body"]}
        if args.weights:
            from export_gnm import _load_gnm, _eval, morph_identity, MORPH_NAMES
            from diagnose_gnm_arm_frame_mismatch import slouch
            model = _load_gnm(args.weights)
            if not np.array_equal(model.template_joint_positions, asset["joint_bind"]):
                raise ValueError("Official neutral bind mismatch")
            shapes["raw template"] = _eval(model, identity=np.zeros(model.identity_dim, np.float32))
            state = fixture_scene()["character"]["morphs"]
            shapes["athletic bind"] = apply_morphs(asset, state)
            base = asset["joint_bind"]
            endpoint = base.copy()
            for name in MORPH_NAMES:
                x = state.get(name, .5 if name in BIPOLAR else 0.)
                w = np.float32((x - .5) * 2 if name in BIPOLAR else x)
                identity, _ = morph_identity(model, name, 1.)
                j = model.joint_positions_bind_pose(identity)
                if name == "posture_slouch":
                    j = slouch(j)
                endpoint += (j - base) * w
            ids = [i for i, name in enumerate(asset["manifest"]["jointNames"]) if family(name) in ("left_arm", "right_arm")]
            matched = base.copy()
            matched[ids] = endpoint[ids]
            # BODY ONLY. The full garment pattern uses the original neutral
            # bind; changing it would conflate source pattern and pose.
            view = {**asset, "joint_bind": matched}
            pose = motion.evaluate_animation({"clip": "reach", "pose": AUTHOR}, T)
            joints, rotations, _, corr = solve_static_target(view, pose)
            shapes["official-endpoint arm body only"] = linear_blend_skin(
                apply_morphs(view, state, corr), matched, asset["skin_index"], asset["skin_weight"], joints, rotations)
        pairs_by = {}
        for label, body in shapes.items():
            pairs = strict_skin_pairs(body, tri)
            pairs_by[label] = pairs
            print(label, "whole skin strict crossing pair count", len(pairs),
                  "sampled axillary vertex distance mm", axillary_distance(asset, body),
                  "source-region pair labels", classify(pairs), flush=True)
        old_pairs = pairs_by["legacy reach"]
        for label in ("static target", "official-endpoint arm body only"):
            if label in pairs_by:
                pair = pairs_by[label]
                print(label, "new", len(pair-old_pairs), classify(pair-old_pairs),
                      "removed", len(old_pairs-pair), classify(old_pairs-pair), flush=True)
    print("HOLD: sampled isolated pose only; no global skin/contact/visual approval.")


if __name__ == "__main__":
    main()
