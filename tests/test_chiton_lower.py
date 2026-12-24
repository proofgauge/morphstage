"""Continuous lower chiton pattern and authentic body/overlap regressions."""
from __future__ import annotations

import base64
from collections import Counter
import copy
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib import character, collide, plant, wardrobe as wardrobe_module  # noqa: E402
from lib.chiton_lower import LOWER_JOINTS, SPEC, build_chiton_lower  # noqa: E402
from lib.gnm_io import apply_morphs, load_gnm_asset  # noqa: E402
from lib.scene import load_scene  # noqa: E402
from test_cloth_collision import _assert_outside_body  # noqa: E402
from test_gnm_visual_diagnostic import _meshes, _png, _project  # noqa: E402


def _sample_profile():
    # Independent numeric cross-section samples, not an asset or human mesh.
    points = []
    for y in (0.12, 0.20, 0.32, 0.45, 0.56, 0.68, 0.80, 0.90, 0.94, 1.0):
        xs = (-0.20, -0.06, 0.06, 0.20) if y < 0.7 else (-0.18, 0.18)
        depth = 0.08 if y < 0.7 else 0.10
        points.extend((x, y, z) for x in xs for z in (-depth, depth))
    bind = np.array(points, dtype=np.float32)
    n = len(bind)
    skin_i = np.zeros((n, 4), dtype=np.uint16)
    skin_w = np.zeros((n, 4), dtype=np.float32)
    skin_w[:, 0] = 1
    return {
        "positions": bind,
        "manifest": {"jointNames": ["hips", "spine_1", "left_knee", "right_knee", "left_arm"]},
        "joint_bind": np.array([[0, .9, 0], [0, .98, 0], [.13, .45, 0], [-.13, .45, 0], [.4, .94, 0]], dtype=np.float32),
        "masks": {"skin": np.ones(n, dtype=bool)}, "skin_index": skin_i, "skin_weight": skin_w,
    }


def _assert_annulus(positions, indices, skin_index, skin_weight, hips, spine):
    n, stacks = SPEC["segments"], SPEC["stacks"]
    assert positions.shape == ((stacks + 1) * n, 3)
    assert np.isfinite(positions).all()
    tris = np.asarray(indices).reshape(-1, 3)
    assert len(tris) == 2 * n * stacks
    assert int(tris.min()) == 0 and int(tris.max()) == len(positions) - 1
    a, b, c = (positions[tris[:, i]] for i in range(3))
    assert float(np.linalg.norm(np.cross(b - a, c - a), axis=1).min()) > 1e-8
    edges = Counter(tuple(sorted((int(tri[i]), int(tri[(i + 1) % 3])))) for tri in tris for i in range(3))
    assert set(edges.values()) == {1, 2}
    boundary = [edge for edge, count in edges.items() if count == 1]
    assert len(boundary) == 2 * n
    boundary_degree = Counter(idx for edge in boundary for idx in edge)
    assert set(boundary_degree) == set(range(n)) | set(range(stacks * n, (stacks + 1) * n))
    assert set(boundary_degree.values()) == {2}
    # Each ring has exactly its own periodic edge cycle; neither hem is
    # divided into leg openings, and adjacent rows connect to one component.
    for row in (0, stacks):
        assert {tuple(sorted((row * n + j, row * n + (j + 1) % n))) for j in range(n)}.issubset(boundary)
    visited, pending = {0}, [0]
    neighbors = {i: [] for i in range(len(positions))}
    for i, j in edges:
        neighbors[i].append(j)
        neighbors[j].append(i)
    while pending:
        for j in neighbors[pending.pop()]:
            if j not in visited:
                visited.add(j)
                pending.append(j)
    assert len(visited) == len(positions)
    np.testing.assert_allclose(skin_weight.sum(axis=1), 1.0, atol=1e-7)
    assert np.all(skin_weight >= 0)
    assert set(skin_index[skin_weight > 0].tolist()).issubset({hips, spine})
    np.testing.assert_array_equal(skin_weight[-n:, 0], np.ones(n))
    assert np.all(skin_index[-n:, 0] == hips)


def test_numeric_support_loft_preserves_one_perimeter_and_actual_profile(capsys):
    asset = _sample_profile()
    rest = asset["positions"].copy()
    old = build_chiton_lower(asset, rest, .12, 0.0, .02)
    posed, indices, si, sw = old
    _assert_annulus(posed, indices, si, sw, 0, 1)
    # Independent rectangle-support oracle at the first waist/hem vertex.
    assert posed[0, 0] == pytest.approx(.18 + .02 + SPEC["overlap_ease_m"], abs=2e-6)
    assert posed[-SPEC["segments"], 0] == pytest.approx(.20 + .02 + SPEC["overlap_ease_m"] + SPEC["hem_extra_ease_m"], abs=2e-6)
    np.testing.assert_array_equal(indices[:6], [0, 1, SPEC["segments"], 1, SPEC["segments"] + 1, SPEC["segments"]])
    a, b, c = (posed[indices.reshape(-1, 3)[:, i]] for i in range(3))
    face_normals = np.cross(b - a, c - a)
    centroids = (a + b + c) / 3.0
    assert float(np.einsum("ij,ij->i", face_normals[:, [0, 2]], centroids[:, [0, 2]]).min()) > 0
    wide = rest.copy()
    wide[:, 0] *= 1.2
    widened = build_chiton_lower(asset, wide, .12, 0.0, .02)[0]
    assert widened[0, 0] - posed[0, 0] == pytest.approx(.18 * .2, abs=2e-6)
    folded = build_chiton_lower(asset, rest, .12, .8, .02)[0]
    assert not np.array_equal(folded, posed)

    # An arm-weighted outlier must not be mistaken for cloth ease around legs.
    outlier = copy.deepcopy(asset)
    outlier["positions"] = np.vstack([rest, [8, .94, 1]]).astype(np.float32)
    outlier["masks"]["skin"] = np.r_[asset["masks"]["skin"], True]
    outlier["skin_index"] = np.vstack([asset["skin_index"], [4, 0, 0, 0]]).astype(np.uint16)
    outlier["skin_weight"] = np.vstack([asset["skin_weight"], [1, 0, 0, 0]]).astype(np.float32)
    for got, want in zip(build_chiton_lower(outlier, outlier["positions"], .12, 0.0, .02), old, strict=True):
        np.testing.assert_array_equal(got, want)
    selected = [{"index": i, "position": folded[i].tolist(), "weight": sw[i].tolist()} for i in [0, 1, 40, 260, 480, 519]]
    with capsys.disabled():
        print("MORPHSTAGE_CHITON_LOWER_PATTERN_PY " + json.dumps(selected, separators=(",", ":")))


def _layers(result):
    return {layer["name"]: layer for layer in result}


def _waist_overlap(asset, upper, lower, joints, *, posed=False):
    names = asset["manifest"]["jointNames"]
    hip = float(asset["joint_bind"][names.index("hips"), 1])
    src = upper["sources"]
    lower_joints = [names.index(name) for name in LOWER_JOINTS if name in names]
    lower_weight = (asset["skin_weight"][src] * np.isin(asset["skin_index"][src], lower_joints)).sum(axis=1)
    # Check the interior of the intended belt-width overlap, not the open
    # upper boundary or incidental arm vertices.
    choose = (upper["positions"][:, 1] >= hip - .015) & (upper["positions"][:, 1] <= hip + .015) & (lower_weight >= .5)
    assert int(choose.sum()) >= 12, "Incomplete waist overlap samples"
    field = "posed" if posed else "positions"
    spine = collide.spine_polyline(joints, names)
    found, signed, _distance = collide._covering_contacts(
        upper[field][choose], lower[field], lower["indices"], spine, reach=.12
    )
    assert np.all(found >= 0), "Lower cloth failed to cover the intended waist overlap"
    # Keep the existing inter-layer clearance, even at the overlapping waist.
    assert float(signed.max()) <= -collide.LAYER_CLEARANCE, float(signed.max())


@pytest.mark.parametrize("gender", [.18, .82])
def test_real_rest_upper_and_safe_layers_retained_with_continuous_lower(gender, monkeypatch):
    asset = load_gnm_asset()
    rest = apply_morphs(asset, {"gender": gender})
    names = asset["manifest"]["jointNames"]
    hip = float(asset["joint_bind"][names.index("hips"), 1])
    for hem in (.35, .88):
        wardrobe = wardrobe_module.resolve_wardrobe({"outfit": "greek_chiton", "wardrobe": {
            "hem_length": hem, "modesty_mode": "youtube_safe", "drape": .72,
        }})
        with monkeypatch.context() as patch:
            patch.setattr(wardrobe_module, "CHITON_LOWER_EXPERIMENT", False)
            old = _layers(wardrobe_module.build_wardrobe(asset, rest, wardrobe))
        new = _layers(wardrobe_module.build_wardrobe(asset, rest, wardrobe))
        assert set(new) == set(old) | {"chiton_lower"}
        assert {"chiton", "chiton_fold", "belt"}.issubset(new)
        assert "hem_trim" not in new
        for name in old.keys() - {"chiton"}:
            for field in ("positions", "indices", "skin_index", "skin_weight"):
                np.testing.assert_array_equal(new[name][field], old[name][field])
        # Exact retention of the original upper body-source triangles.
        old_tris = old["chiton"]["sources"][old["chiton"]["indices"]].reshape(-1, 3)
        keep = rest[old_tris].mean(axis=1)[:, 1] > hip - SPEC["upper_overlap_m"]
        new_tris = new["chiton"]["sources"][new["chiton"]["indices"]].reshape(-1, 3)
        np.testing.assert_array_equal(new_tris, old_tris[keep])
        lookup = {int(source): i for i, source in enumerate(old["chiton"]["sources"])}
        keep_indices = [lookup[int(source)] for source in new["chiton"]["sources"]]
        for field in ("positions", "skin_index", "skin_weight"):
            np.testing.assert_array_equal(new["chiton"][field], old["chiton"][field][keep_indices])
        lower = new["chiton_lower"]
        assert "sources" not in lower
        assert collide.garment_rank("chiton_lower") == collide.garment_rank("chiton") == 2
        _assert_annulus(lower["positions"], lower["indices"], lower["skin_index"], lower["skin_weight"], names.index("hips"), names.index("spine_1"))
        _waist_overlap(asset, new["chiton"], lower, asset["joint_bind"])


def _fixture(clip):
    scene = load_scene(ROOT / "presets" / "studio_turntable.json")
    scene["character"]["outfit"] = "greek_chiton"
    scene["character"]["wardrobe"] = {"modesty_mode": "youtube_safe", "hem_length": .88, "fabric": "linen"}
    scene["animation"]["clip"] = clip
    scene["wind"] = {"strength": 0, "gust": 0, "turbulence": 0}
    return scene


def _evaluate(scene, t, monkeypatch, independent):
    with monkeypatch.context() as patch:
        patch.setattr(character, "_WIND_STATE", {})
        patch.setattr(plant, "_STATE", {})
        patch.setattr(wardrobe_module, "CHITON_LOWER_EXPERIMENT", independent)
        return character.evaluate_character(copy.deepcopy(scene), t)


def _garment_mask(image):
    return np.any(image != np.array([31, 36, 45]), axis=2)


def _contiguous_profile(mask):
    rows = np.flatnonzero(mask.any(axis=1))
    assert len(rows) >= 10
    # Exclude the irregular silhouette tips and openings; an entirely
    # empty interior row also counts as a gap.
    padding = (int(rows[-1]) - int(rows[0]) + 1) // 5
    inner = range(int(rows[0]) + padding, int(rows[-1]) - padding + 1)
    good = 0
    for row in inner:
        xs = np.flatnonzero(mask[row])
        good += int(len(xs) > 0 and xs[-1] - xs[0] + 1 - len(xs) <= 1)
    return good / len(inner)


def test_real_chiton_stand_and_walk_gates_with_matched_clothed_images(monkeypatch, capsys):
    stand = _fixture("stand")
    old = _evaluate(stand, 0, monkeypatch, False)
    new = _evaluate(stand, 0, monkeypatch, True)
    moving = _evaluate(_fixture("walk"), .36, monkeypatch, True)
    for evaluated in (old, new, moving):
        assert evaluated["wardrobe"]["modesty_mode"] == "youtube_safe"
        assert {"chiton", "chiton_fold", "belt"}.issubset(_layers(evaluated["layers"]))
    # Same viewpoint/material debug rendering with actual safe clothed
    # geometry; no reference image reproduction or substitute body.
    panels = [_project(_meshes(e), yaw) for e in (old, new) for yaw in (0, 90)]
    png = base64.b64encode(_png(np.concatenate(panels, axis=1))).decode("ascii")
    assert len(png) <= 180_000
    lower = _layers(new["layers"])["chiton_lower"]
    old_shell = _layers(old["layers"])["chiton"]
    hip = float(old["asset"]["joint_bind"][old["asset"]["manifest"]["jointNames"].index("hips"), 1])
    old_tris = old_shell["indices"].reshape(-1, 3)
    old_lower_tris = old_tris[old_shell["positions"][old_tris].mean(axis=1)[:, 1] <= hip - SPEC["upper_overlap_m"]].reshape(-1)
    assert old_lower_tris.size
    new_masks, old_masks = [], []
    for yaw in (0, 90):
        new_masks.append(_garment_mask(_project([(2, lower["posed"], lower["indices"], (111, 143, 171))], yaw)))
        old_masks.append(_garment_mask(_project([(2, old_shell["posed"], old_lower_tris, (111, 143, 171))], yaw)))
    profiles = [_contiguous_profile(mask) for mask in new_masks]
    old_profiles = [_contiguous_profile(mask) for mask in old_masks]
    coverage = [float(np.count_nonzero(a & b)) / int(np.count_nonzero(b)) for a, b in zip(new_masks, old_masks, strict=True)]
    with capsys.disabled():
        print("MORPHSTAGE_CHITON_LOWER_PROFILE " + json.dumps({"old_contiguous": old_profiles, "new_contiguous": profiles, "old_lower_mask_retained": coverage}))
        print("MORPHSTAGE_CHITON_LOWER_COMPARISON_PNG " + png)
    assert min(profiles) >= .95, "Lower cloth has gaps across its intended silhouette"
    assert min(coverage) >= .95, "New lower cloth does not retain the previous lower garment projection"
    np.testing.assert_array_equal(old["body"], new["body"])
    for evaluated in (new, moving):
        layers = _layers(evaluated["layers"])
        _assert_outside_body(evaluated)
        _waist_overlap(evaluated["asset"], layers["chiton"], layers["chiton_lower"], evaluated["joints"], posed=True)
