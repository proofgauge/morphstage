"""Official joint identity endpoints and deformed rig geometry.

The numeric fixture checks precision/format independently of a human asset.
The real cases require the official fresh export; they do not create a mesh
substitute or modify the production collision clearance.
"""
from __future__ import annotations

from pathlib import Path
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib.gnm_io import BIPOLAR, _read_joint_morphs, apply_joint_morphs, apply_morphs, load_gnm_asset
from lib.lbs import forward_kinematics, linear_blend_skin
from lib.motion import evaluate_animation, solve_pose
from lib.plant import foot_masks, plant_locomotion, reset_locomotion, shift_xyz
from lib.scene import load_scene


def test_joint_morph_coefficients_and_legacy_or_zero_identity():
    bind = np.array([[0, 1, 0], [0.25, 1, 0]], np.float32)
    height = np.array([[0, .5, 0], [.5, .5, 0]], np.float32)
    chest = np.array([[.125, 0, -.25], [-.25, 0, .125]], np.float32)
    asset = {"joint_bind": bind, "joint_morphs": {"height": height, "chest_volume": chest},
             "positions": bind.copy(), "morphs": {"height": height, "chest_volume": chest}, "correctives": {}}
    np.testing.assert_array_equal(apply_joint_morphs(asset, {}), bind)
    np.testing.assert_array_equal(apply_joint_morphs({"joint_bind": bind}, {"height": 1}), bind)
    morphs = {"height": .5, "chest_volume": .25}
    expected = np.array([[-.0625, 1.25, .125], [.625, 1.25, -.0625]], np.float32)
    np.testing.assert_array_equal(apply_joint_morphs(asset, morphs), expected)
    np.testing.assert_array_equal(apply_morphs(asset, morphs), expected)
    np.testing.assert_array_equal(asset["joint_bind"], bind)
    posed, rot = forward_kinematics(expected, np.array([-1, 0]), np.zeros((2, 3), np.float32), np.zeros(3, np.float32))
    np.testing.assert_array_equal(posed, expected)
    np.testing.assert_array_equal(linear_blend_skin(expected, expected, np.array([[0, 0, 0, 0], [1, 0, 0, 0]]),
                                                   np.array([[1, 0, 0, 0], [1, 0, 0, 0]], np.float32), posed, rot), expected)


def test_optional_joint_morph_table_is_all_or_none():
    manifest = {"morphs": ["height", "limb_length"]}
    chunks = {"joint_morph_height": np.zeros((2, 3), np.float32),
              "joint_morph_limb_length": np.ones((2, 3), np.float32)}
    def check(name, dtype, shape):
        value = chunks[name]
        if value.dtype != np.dtype(dtype) or value.shape != shape or not np.isfinite(value).all():
            raise ValueError("invalid endpoint")
        return value

    assert _read_joint_morphs(manifest, {}, 2, check) == {}
    with pytest.raises(ValueError, match="Undeclared"):
        _read_joint_morphs(manifest, chunks, 2, check)
    with pytest.raises(ValueError, match="Incomplete"):
        _read_joint_morphs({**manifest, "jointMorphs": ["height"]}, chunks, 2, check)
    declared = {**manifest, "jointMorphs": manifest["morphs"]}
    with pytest.raises(ValueError, match="Incomplete"):
        _read_joint_morphs(declared, {"joint_morph_height": chunks["joint_morph_height"]}, 2, check)
    assert list(_read_joint_morphs(declared, chunks, 2, check)) == manifest["morphs"]
    chunks["joint_morph_height"][0, 0] = np.nan
    with pytest.raises(ValueError, match="endpoint"):
        _read_joint_morphs(declared, chunks, 2, check)


@pytest.fixture(scope="module")
def asset():
    value = load_gnm_asset()
    assert value["manifest"]["sourceWeightsSha256"] == "262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
    assert value["manifest"]["vertexCount"] == 37105
    assert list(value["joint_morphs"]) == value["manifest"]["morphs"], "Re-export the official GNM pack to test joint endpoints"
    return value


# Boundaries are fixed source IDs of the .22 neutral athletic short sleeves
# (actual Body 4.0 topology; PR14 source pattern), not fitted world positions.
CUFF = {
    "left": [25,26,174,175,246,247,424,425,626,629,632,635,638,642,643,647,650,651,655,658,661,664,667,764,765,768,770,1466,1467,1468,1506,1507,1754,1858,1859,1871,1886,1975],
    "right": [9723,9724,9729,9872,9873,9944,9945,10122,10123,10324,10327,10330,10333,10336,10340,10341,10345,10348,10349,10353,10356,10359,10362,10365,10462,10463,10466,10468,11164,11165,11166,11204,11205,11556,11557,11569,11584,11673],
}


def profiles(asset):
    base = load_scene(ROOT / "presets" / "studio_turntable.json")["character"]["morphs"]
    return {
        "neutral": {name: .5 if name in BIPOLAR else 0 for name in asset["morphs"]},
        "default": base,
        "short_heavy": {**base, "height": .08, "weight": .95, "belly": .95, "hip": .9,
                        "waist_hip_ratio": .9, "chest_volume": .75, "shoulder": .7, "muscle": .35, "limb_length": .2},
        "tall_feminine": {**base, "height": .95, "weight": .18, "gender": .95, "shoulder": .12,
                          "hip": .95, "bust_size": .95, "chest_volume": .95, "limb_length": .95, "muscle": .2},
        "broad_muscular": {**base, "height": .9, "weight": .85, "muscle": .95, "gender": .05,
                           "shoulder": .95, "chest_volume": .9, "pectoral_definition": .95, "ribcage_width": .95,
                           "limb_length": .1, "waist_hip_ratio": .15},
    }


def pose_for(clip, time):
    scene = load_scene(ROOT / "presets" / "studio_turntable.json")
    animation = {**scene["animation"], "clip": clip}
    for key in ("pose", "gait", "posture"):
        animation[key] = scene["character"].get(key)
    return evaluate_animation(animation, time, motion_root=ROOT)


def weight(asset, joint):
    index = asset["manifest"]["jointNames"].index(joint)
    return np.sum(np.where(asset["skin_index"] == index, asset["skin_weight"], 0), axis=1)


def segment_hits(a, b, tri):
    """Strict non-coplanar segment-to-triangle interior intersection."""
    tri = np.asarray(tri, np.float64)
    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    e1, e2, d = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0], b - a
    p = np.cross(d, e2)
    det = np.einsum("ij,ij->i", e1, p)
    ok = np.abs(det) > 1e-12
    inv = np.divide(1., det, out=np.zeros_like(det), where=ok)
    q0 = a - tri[:, 0]
    u = np.einsum("ij,ij->i", q0, p) * inv
    q = np.cross(q0, e1)
    v = (q @ d) * inv
    t = np.einsum("ij,ij->i", e2, q) * inv
    eps = 1e-6
    return ok & (u > eps) & (v > eps) & (u+v < 1-eps) & (t > eps) & (t < 1-eps)


def strict_crossings(body, tris, first, second):
    """Exclude shared corners; count intersecting pairs in either direction."""
    points = np.asarray(body[tris], np.float64)
    low, high = points.min(1), points.max(1)
    other = np.flatnonzero(second)
    pairs = 0
    for i in np.flatnonzero(first):
        cand = other[(low[other] <= high[i]).all(1) & (high[other] >= low[i]).all(1)]
        cand = cand[~np.isin(tris[cand], tris[i]).any(1)]
        if not len(cand):
            continue
        a, b = points[i], points[cand]
        crossed = np.zeros(len(cand), bool)
        for m, n in ((0, 1), (1, 2), (2, 0)):
            crossed |= segment_hits(a[m], a[n], b)
        # Reverse edges are part of the oracle, not a normal-projection proxy.
        for j in np.flatnonzero(~crossed):
            for m, n in ((0, 1), (1, 2), (2, 0)):
                if segment_hits(b[j, m], b[j, n], a[None])[0]:
                    crossed[j] = True
                    break
        pairs += int(crossed.sum())
    return pairs


@pytest.mark.parametrize("profile", ["neutral", "default", "short_heavy", "tall_feminine", "broad_muscular"])
@pytest.mark.parametrize("clip", ["idle", "walk", "pray_orans"])
def test_official_bind_removes_strict_cuff_support_crossings(asset, profile, clip):
    morphs = profiles(asset)[profile]
    neutral = asset["joint_bind"]
    fit = apply_joint_morphs(asset, morphs)
    a_pose, b_pose = pose_for(clip, .36), pose_for(clip, .36)
    j0, r0, local0, corr0 = solve_pose(asset, a_pose)
    j1, r1, local1, corr1 = solve_pose(asset, b_pose, fit)
    np.testing.assert_array_equal(local0, local1)
    assert corr0 == corr1  # same authored pose and ROM/corrective contract
    rest = apply_morphs(asset, morphs, corr0)
    old = linear_blend_skin(rest, neutral, asset["skin_index"], asset["skin_weight"], j0, r0)
    new = linear_blend_skin(rest, fit, asset["skin_index"], asset["skin_weight"], j1, r1)
    assert np.isfinite(new).all()
    if profile == "neutral":
        np.testing.assert_array_equal(fit, neutral)
        np.testing.assert_array_equal(new, old)
    parent = asset["joint_parent"][1:]
    np.testing.assert_allclose(np.linalg.norm(j1[1:] - j1[parent], axis=1),
                               np.linalg.norm(fit[1:] - fit[parent], axis=1), atol=2e-6)
    tris = asset["parts"]["skin"].reshape(-1, 3)
    expected = (36, 29) if profile == "tall_feminine" and clip == "pray_orans" else (
        (25, 36) if profile == "broad_muscular" and clip == "pray_orans" else (0, 0))
    results = []
    for side, old_count in zip(("left", "right"), expected, strict=True):
        arm = weight(asset, side + "_arm")
        shoulder = weight(asset, side + "_shoulder")
        assert np.all(arm[CUFF[side]] >= .99)
        first = np.isin(tris, CUFF[side]).any(1)
        second = (arm[tris].mean(1) < .99) & (shoulder[tris].mean(1) > .25) & (arm[tris].mean(1) > .15)
        assert int(first.sum()) == 152 and int(second.sum()) == 454
        before = strict_crossings(old, tris, first, second)
        after = strict_crossings(new, tris, first, second)
        assert before == old_count, (profile, clip, side, before, old_count)
        assert after == 0, (profile, clip, side, after)
        results.append([before, after])
    print("JOINT_MORPH_CUFF_CONTACT", profile, clip, results)
    # This does not certify every skin face: only the exact cuff/support witness sets.


@pytest.mark.parametrize("profile", ["default", "short_heavy", "tall_feminine", "broad_muscular"])
def test_morphed_stance_anchor_uses_same_bind_member_vertices(asset, profile):
    morphs = profiles(asset)[profile]
    bind = apply_joint_morphs(asset, morphs)
    key = "joint-morph-stance-" + profile
    reset_locomotion(key)
    sole_center = None
    try:
        for t in (.15, .21, .29):  # single left stance interval
            pose = pose_for("walk", t)
            j, r, _local, corr = solve_pose(asset, pose, bind)
            rest = apply_morphs(asset, morphs, corr)
            body = linear_blend_skin(rest, bind, asset["skin_index"], asset["skin_weight"], j, r)
            shift = plant_locomotion(body, asset["positions"], pose.support, t, key)
            planted = shift_xyz(body, shift)
            mask, _right = foot_masks(asset["positions"])
            foot = planted[mask]
            np.testing.assert_allclose(foot[:, 1].min(), .012, atol=2e-6)
            sole = foot[foot[:, 1] <= foot[:, 1].min() + .016].mean(0)[[0, 2]]
            if sole_center is None:
                sole_center = sole
            else:
                np.testing.assert_allclose(sole, sole_center, atol=2e-5)
    finally:
        reset_locomotion(key)
