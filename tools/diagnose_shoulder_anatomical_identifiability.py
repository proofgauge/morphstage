"""Read-only source identifiability diagnostic, not a new anatomical rig.

Official GNM Body 4.0 only. This does not infer scapular points, modify the
body/pose/weights, or render. The two-point frame experiment grants a
hypothetical rigid segment more anatomical authority than the source actually
has and tests whether that would suffice. The off-axis third point is strictly
synthetic, for a positive control of the identifiability test.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "blender")]

from export_gnm import _load_gnm, _eval, morph_identity, MORPH_NAMES
from lib.gnm_io import BIPOLAR
from gnm.shape import gnm_landmarks


def skew(v):
    x, y, z = v
    return np.array([[0., -z, y], [z, 0., -x], [-y, x, 0.]])


def observation_jacobian(points):
    # Rigid-transform tangent [translation / L, rotation], coordinates / L.
    return np.vstack([np.hstack((np.eye(3), -skew(p))) for p in points])


def rotation(axis, radians):
    k = skew(axis)
    return np.eye(3) + np.sin(radians) * k + (1. - np.cos(radians)) * (k @ k)


def profile_identity(model, state):
    """Use Morphstage endpoint coefficient convention, direct official model.

    No legacy warp, no C additive vertex approximation, no runtime slouch
    rotation, no pose corrective. GNM itself evaluates combined coefficients.
    """
    ident = np.zeros(model.identity_dim, dtype=np.float32)
    for name in MORPH_NAMES:
        v = state.get(name, .5 if name in BIPOLAR else 0.)
        q = np.float32((v - .5) * 2. if name in BIPOLAR else v)
        if q:
            endpoint, _ = morph_identity(model, name, 1.)
            ident += q * endpoint
    return ident


def rig_report(model):
    names = list(map(str, model.joint_names))
    rig = model.deformation_rig
    dnames = list(map(str, rig.joint_names))
    groups = list(map(str, model.vertex_group_names))
    assert len(names) == 64 and len(dnames) == 88 and dnames[:64] == names
    assert model.skinning_weights.shape == (64, 37105)
    assert rig.skinning_weights.shape == (88, 37105)
    assert len(groups) == 53
    parents = model.joint_parent_indices
    helpers = {}
    for i in range(64, 88):
        name = dnames[i]
        joint = names[int(rig.control_joint_indices[i])]
        drive = names[int(rig.twist_driver_indices[i])]
        fraction = float(rig.twist_fractions[i])
        helpers.setdefault((joint, drive), []).append(fraction)
        assert name.startswith(joint + "_twist_")
    assert len(helpers) == 8
    for (joint, drive), fractions in helpers.items():
        side, region = joint.split("_")
        expected = {"arm": "arm", "elbow": "hand",
                    "leg": "leg", "knee": "foot"}[region]
        assert drive == side + "_" + expected
        np.testing.assert_allclose(sorted(fractions), [.25, .5, .75], atol=1e-6)
    anatomy_labels = ("scapul", "clavicl", "acromio", "sternoclavi",
                      "glenoid", "axilla", "thorax", "coracoid")
    hits = sorted({n for n in dnames + groups if any(k in n.lower()
                                                      for k in anatomy_labels)})
    assert not hits
    landmarks = list(gnm_landmarks.GNMLandmarksType)
    assert [str(x) for x in landmarks] == ["head_sparse_68"]
    for side in ("left", "right"):
        s, h, e = (names.index(side + "_" + x) for x in ("shoulder", "arm", "elbow"))
        print(side, "parent chain", names[int(parents[s])], names[s], names[h], names[e])
        assert names[int(parents[s])] == "spine_3" and parents[h] == s and parents[e] == h
    print("control/deform/groups", len(names), len(dnames), len(groups),
          "anatomical bone/group labels", hits, "landmark types", [str(x) for x in landmarks])
    print("deform helper driver groups", sorted(helpers))
    return names


def marker_ids(model, names, joints, raw, side):
    # Fixed neutral source identifiers from the COLLAPSED official weights;
    # not anatomical landmarks or bone-attached markers. Include both sides
    # of the proximal transition. Posterior means negative model z relative
    # to projected neutral S-H line. No pose-dependent reclassification.
    s, h = (joints[names.index(side + "_" + x)] for x in ("shoulder", "arm"))
    segment = h - s
    t = (raw - s) @ segment / (segment @ segment)
    r = raw - (s + t[:, None] * segment)
    w = np.asarray(model.skinning_weights, dtype=np.float64)
    ws, wa = (w[names.index(side + "_" + x)] for x in ("shoulder", "arm"))
    ids = np.flatnonzero(
        np.asarray(model.vertex_group_mask("skin"), bool)
        & (ws >= .15) & (wa >= .15) & (ws + wa >= .5)
        & (t >= -.2) & (t <= 1.2) & (r[:, 2] < 0.)
    )
    if len(ids) < 16:
        raise ValueError("Not enough posterior mixed-weight neutral controls")
    return ids, (float(ws[ids].mean()), float(wa[ids].mean()))


def endpoint_experiment(s, h, points):
    d = h - s
    length = float(np.linalg.norm(d))
    if not np.isfinite(length) or length <= 0:
        raise ValueError("Degenerate actual source shoulder direction")
    axis = d / length
    zero = np.zeros(3)
    one = observation_jacobian([zero])
    two = observation_jacobian([zero, axis])
    # Invented mathematical off-axis point, explicitly NOT a landmark.
    basis = np.eye(3)[np.argmin(np.abs(axis))]
    other = basis - axis * (axis @ basis)
    other /= np.linalg.norm(other)
    three = observation_jacobian([zero, axis, other])
    _, sv, vt = np.linalg.svd(two)
    ranks = [int(np.linalg.matrix_rank(x, tol=1e-10)) for x in (one, two, three)]
    assert ranks == [3, 5, 6]
    null = vt[-1]
    assert np.linalg.norm(null[:3]) < 1e-10
    assert abs(null[3:] @ axis) > 1. - 1e-10
    assert sv[-1] < 1e-10
    # Hypothetically co-rotating skin with the segment would reveal the
    # missing orientation. This is NOT a prediction of actual skin motion.
    # The angle is an arbitrary mathematical counterexample, not an
    # anatomical limit, pose prescription, or clavicular axial measurement.
    endpoints = np.array([s, h])
    endpoint_resid = []
    for phi in (-30., 30.):
        r = rotation(axis, np.deg2rad(phi))
        endpoint_resid.append(np.linalg.norm((endpoints - s) @ r.T + s - endpoints,
                                             axis=1).max())
    assert max(endpoint_resid) < 1e-10
    lo = rotation(axis, np.deg2rad(-30.))
    hi = rotation(axis, np.deg2rad(30.))
    # Displacement between +30 and -30 alternatives (60 degrees). Matrices
    # are deliberately not used for any renderer, FK or skinning output.
    diff = np.linalg.norm((points - s) @ (hi - lo).T, axis=1)
    radial = np.linalg.norm((points - s) - ((points - s) @ axis)[:, None] * axis, axis=1)
    np.testing.assert_allclose(diff, radial, atol=1e-12)
    return {"pivot_distance_mm": round(1000 * length, 6),
            "rigid_ranks_one_two_three": ranks,
            "endpoint_residual_mm": float(1000 * max(endpoint_resid)),
            "hypothetical_roll_skin_median_max_mm": [round(float(x) * 1000, 6)
                                                      for x in (np.median(diff), diff.max())]}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--weights", required=True, type=Path)
    args = ap.parse_args()
    model = _load_gnm(args.weights)
    names = rig_report(model)
    preset = json.loads((ROOT / "presets" / "athletic_walk.json").read_text())
    athletic = preset["character"]["morphs"]
    states = {"neutral": {}, "athletic": athletic,
              "tall": {**athletic, "height": 1., "limb_length": 1.},
              "heavy": {**athletic, "weight": .85, "belly": .65}}
    ref = np.asarray(model.template_joint_positions, dtype=np.float64)
    raw0 = np.asarray(_eval(model, identity=np.zeros(model.identity_dim, np.float32)),
                      dtype=np.float64)
    selected = {}
    for side in ("left", "right"):
        ids, means = marker_ids(model, names, ref, raw0, side)
        selected[side] = ids
        print(side, "neutral fixed mixed weight posterior source vertices", len(ids),
              "mean shoulder/arm", means)
    outputs = {}
    for name, state in states.items():
        ident = profile_identity(model, state)
        joints = np.asarray(model.joint_positions_bind_pose(ident), dtype=np.float64)
        raw = np.asarray(_eval(model, identity=ident), dtype=np.float64)
        outputs[name] = (joints, raw)
        for side, ids in selected.items():
            s, h = (joints[names.index(side + "_" + x)] for x in ("shoulder", "arm"))
            print(name, side, json.dumps(endpoint_experiment(s, h, raw[ids]), sort_keys=True))
    ja, pa = outputs["athletic"]
    jh, ph = outputs["heavy"]
    non_eye = np.array([i for i, n in enumerate(names) if not n.endswith("_eye")])
    # Direct actual official decoded soft-tissue perturbation: no change to
    # a non-eye joint, but real shape data shifts fixed outer skin IDs.
    assert np.array_equal(ja[non_eye], jh[non_eye])
    print("athletic-heavy non-eye joint max shift mm", 1000 * np.abs(ja[non_eye]-jh[non_eye]).max())
    for side, ids in selected.items():
        delta_mm = 1000 * np.linalg.norm(pa[ids] - ph[ids], axis=1)
        assert delta_mm.max() > 1.
        print(side, "athletic-heavy fixed outer skin positional delta median/rms/max mm",
              *(round(float(x), 6) for x in (np.median(delta_mm),
                                             np.sqrt(np.mean(delta_mm**2)), delta_mm.max())))
    print("HOLD: endpoints identify an axis but not anatomical scapular/clavicular frames or slide.")


if __name__ == "__main__":
    main()
