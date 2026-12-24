"""Bounds and source-geometry regression for calibrated GNM face controls."""
from __future__ import annotations

import itertools
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "blender"))
sys.path.insert(0, str(ROOT / "tests"))

from export_gnm import morph_identity  # noqa: E402
from gnm_face_controls import FACE_CONTROL_NAMES, FACE_CONTROL_COEFFICIENTS  # noqa: E402
from lib.gnm_io import apply_morphs, load_gnm_asset  # noqa: E402
from lib.scene import load_scene  # noqa: E402
from lib.motion import evaluate_animation, solve_pose  # noqa: E402
from lib.lbs import linear_blend_skin  # noqa: E402
from test_face_relief import _depth_region, _perspective, projected_aperture  # noqa: E402


def test_calibrated_source_coefficients_preserve_combined_identity_budget():
    # Test the actual export mapping, not only the stored coefficient table.
    names = [f"face_{i:03d}" for i in range(100)] + ["body_001", "body_015"]
    model = SimpleNamespace(identity_names=names, identity_dim=len(names), expression_dim=383)
    table = np.asarray(FACE_CONTROL_COEFFICIENTS, dtype=np.float32)
    assert table.shape == (5, 100) and np.isfinite(table).all()
    for k, name in enumerate(FACE_CONTROL_NAMES):
        ident, expr = morph_identity(model, name, 1.0)
        np.testing.assert_array_equal(ident[:100], table[k])
        assert not np.any(ident[100:]) and not np.any(expr)
        assert not np.any(morph_identity(model, name, 0.0)[0])
    age, gender = (morph_identity(model, name, 1.0)[0][:100] for name in ("age", "gender"))
    # The absolute-sum limit proves the bound for every continuous signed
    # face control combination and any age/gender weight in [0,1].
    envelope = np.abs(table.astype(np.float64)).sum(axis=0) + np.abs(age) + np.abs(gender)
    assert envelope.max() <= 3.0


def _actors():
    orig = load_scene(ROOT / "presets" / "athletic_walk.json")["character"]["morphs"]
    return (
        {}, orig, {**orig, "muscle": 1.0}, {**orig, "weight": 0.8, "belly": 0.65},
        {**orig, "age": 0.7}, {**orig, "gender": 0.82, "height": 1.0, "limb_length": 1.0},
    )


def test_real_face_control_changes_are_distinct_and_source_head_only():
    a = load_gnm_asset()
    d = np.array([a["morphs"][name] for name in FACE_CONTROL_NAMES], dtype=np.float32)
    assert not np.any(d[:, ~a["masks"]["head"], :])
    flat = d.reshape(5, -1)
    norms = np.linalg.norm(flat, axis=1)
    assert np.all(norms > 0.05)
    cosine = (flat @ flat.T) / (norms[:, None] * norms[None, :])
    assert np.max(np.abs(cosine - np.eye(5))) < 0.95
    np.testing.assert_array_equal(apply_morphs(a, dict.fromkeys(FACE_CONTROL_NAMES, .5)), a["positions"])


def test_real_face_controls_full_grid_preserves_triangle_integrity():
    a = load_gnm_asset()
    d = np.array([a["morphs"][name] for name in FACE_CONTROL_NAMES], dtype=np.float32)
    skin_head = a["masks"]["skin"] & a["masks"]["head"]
    faces = a["parts"]["skin"].reshape(-1, 3)
    faces = faces[skin_head[faces].all(axis=1)]
    edges = np.unique(np.sort(np.concatenate([
        faces[:, (0, 1)], faces[:, (1, 2)], faces[:, (2, 0)],
    ]), axis=1), axis=0)
    de = d[:, edges[:, 1]] - d[:, edges[:, 0]]
    du = d[:, faces[:, 1]] - d[:, faces[:, 0]]
    dv = d[:, faces[:, 2]] - d[:, faces[:, 0]]
    refs = []
    for actor in _actors():
        ref = apply_morphs(a, {**actor, **dict.fromkeys(FACE_CONTROL_NAMES, .5)})
        e0 = ref[edges[:, 1]] - ref[edges[:, 0]]
        u0 = ref[faces[:, 1]] - ref[faces[:, 0]]
        v0 = ref[faces[:, 2]] - ref[faces[:, 0]]
        n0 = np.cross(u0, v0)
        refs.append((e0, u0, v0, n0, np.linalg.norm(e0, axis=1), np.linalg.norm(n0, axis=1)))
    for signed in itertools.product((-1., 0., 1.), repeat=5):
        c = np.asarray(signed, dtype=np.float32)
        ed = (c @ de.reshape(5, -1)).reshape(-1, 3)
        ud = (c @ du.reshape(5, -1)).reshape(-1, 3)
        vd = (c @ dv.reshape(5, -1)).reshape(-1, 3)
        for j, (e0, u0, v0, n0, l0, a0) in enumerate(refs):
            edge_ratio = np.linalg.norm(e0 + ed, axis=1) / l0
            n = np.cross(u0 + ud, v0 + vd)
            area_ratio = np.linalg.norm(n, axis=1) / a0
            assert np.isfinite(edge_ratio).all() and np.isfinite(area_ratio).all()
            assert edge_ratio.min() >= .25 and edge_ratio.max() <= 2., (j, signed)
            assert area_ratio.min() >= .15 and area_ratio.max() <= 3., (j, signed)
            assert np.all(np.sum(n0 * n, axis=1) >= 0.), (j, signed)


def _oral_pixels(a, geometry, reference, angle):
    xy, z = _perspective(geometry, a["masks"]["head"], angle, reference)
    outline = xy[a["masks"]["teeth"] | a["masks"]["tongue"]]
    low = np.floor(outline.min(axis=0) - 4).astype(int)
    high = np.ceil(outline.max(axis=0) + 4).astype(int)
    w, h = high - low + 1
    depth = np.asarray([
        _depth_region(xy, z, a["parts"][part].reshape(-1, 3), low, int(w), int(h))
        for part in ("skin", "teeth", "tongue")
    ])
    visible = np.isfinite(depth.min(axis=0))
    label = depth.argmin(axis=0)
    return [int(np.count_nonzero(visible & (label == i))) for i in (1, 2)]


def test_real_face_control_extremes_keep_neutral_eyes_and_mouth_intact():
    a = load_gnm_asset()
    scene = load_scene(ROOT / "presets" / "athletic_walk.json")
    actor = scene["character"]
    animation = {**scene["animation"], "clip": "idle", "posture": actor.get("posture"),
                 "gait": actor.get("gait"), "pose": actor.get("pose")}
    pose = evaluate_animation(animation, 0.)
    j, r, _, corrective = solve_pose(a, pose)
    assert corrective["blink"] == 0.

    def body(morph):
        return linear_blend_skin(apply_morphs(a, morph, corrective), a["joint_bind"],
                                 a["skin_index"], a["skin_weight"], j, r)

    origin = body(actor["morphs"])
    cases = [{name: value} for name in FACE_CONTROL_NAMES for value in (0., 1.)]
    cases.append(dict(zip(FACE_CONTROL_NAMES, (1., 0., 1., 1., 0.))))
    for setting in cases:
        g = body({**actor["morphs"], **setting})
        eye = projected_aperture(a, g, 15., reference=origin)
        assert min(eye["left_fraction"], eye["right_fraction"]) > .65, setting
        assert eye["sclera"] > 100, setting
        assert _oral_pixels(a, g, origin, 15.) == [0, 0], setting
