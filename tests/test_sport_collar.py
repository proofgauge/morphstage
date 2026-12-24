"""Anatomically identified sport collar, fitted without changing source topology."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "blender"), str(ROOT / "tests")]

from lib import character, plant, wardrobe, collide
from lib.gnm_io import load_gnm_asset
from lib.lbs import recompute_normals
from lib.scene import load_scene
from lib.sport_pattern import sport_pattern_faces
from lib.sport_collar import collar_sources, collar_blend, fit_sport_collar, COLLAR_TARGET_M
from skin_triangle_witness import SkinFaceGrid
from test_cloth_collision import _assert_outside_body, _assert_layers, _collision_normals, _front_poke_pixels
from test_morph_joint_bind import profiles
from test_sport_pattern import TOP_HASH, BOTTOM_HASH, _hash, _assert_pattern_topology

FIXTURE = json.loads((ROOT / "tests/fixtures/sport_collar.json").read_text())
OFFSET = .018 + .15 * .016


def synthetic():
    f = FIXTURE
    p = np.asarray(f["positions"], dtype=np.float32)
    normals = np.zeros_like(p)
    normals[:, 2] = 1
    selected = np.asarray(f["selected"], dtype=bool)
    asset = {
        "manifest": {"jointNames": f["jointNames"]},
        "positions": p, "normals": normals,
        "indices": np.asarray(f["faces"], np.uint32).reshape(-1),
        "skin_index": np.asarray(f["skinIndex"], np.uint16),
        "skin_weight": np.asarray(f["skinWeight"], np.float32),
        "masks": {"skin": np.ones(len(p), bool), "head": np.asarray(f["headMask"], bool)},
    }
    layer = {
        "positions": p[:-1] + np.array([0, 0, OFFSET], np.float32),
        "indices": asset["indices"].reshape(-1, 3)[selected].reshape(-1),
        "sources": np.arange(12, dtype=np.int32),
    }
    return asset, layer, selected


def test_closed_neck_cut_fit_uses_only_the_material_band():
    asset, layer, selected = synthetic()
    np.testing.assert_array_equal(collar_sources(asset, selected), FIXTURE["collar"])
    blend = collar_blend(asset, layer, selected, 2 * OFFSET)
    np.testing.assert_array_equal(blend[:4], np.ones(4))
    assert np.all((blend[4:8] > 0) & (blend[4:8] < 1))
    np.testing.assert_array_equal(blend[8:], np.zeros(4))
    before = layer["positions"].copy()
    fitted = fit_sport_collar(asset, asset["positions"], layer, selected, OFFSET)
    np.testing.assert_allclose(fitted[:4, 2], COLLAR_TARGET_M, atol=1e-6)
    np.testing.assert_array_equal(fitted[8:], before[8:])
    assert np.all(fitted[4:8, 2] > COLLAR_TARGET_M)
    np.testing.assert_array_equal(layer["positions"], before)
    np.testing.assert_array_equal(layer["sources"], np.arange(12))
    # An open/incomplete collar cannot authorize a guessed new fitting region.
    incomplete = selected.copy()
    incomplete[1] = False
    assert not len(collar_sources(asset, incomplete))
    np.testing.assert_array_equal(fit_sport_collar(asset, asset["positions"], layer, incomplete, OFFSET), before)


def patch_samples(layer, blend):
    tri = layer["indices"].reshape(-1, 3)
    local = tri[np.isin(tri, np.flatnonzero(blend > 0)).any(1)]
    vertices = np.unique(local)
    edges = np.unique(np.sort(np.concatenate([local[:, [0, 1]], local[:, [1, 2]], local[:, [2, 0]]]), axis=1), axis=0)
    p = layer["posed"]
    return np.concatenate([p[vertices], p[edges].mean(1), p[local].mean(1)]), edges, local


def exact_samples(evaluated, points):
    asset = evaluated["asset"]
    body = evaluated["body"]
    collision_normals = _collision_normals(evaluated)
    surface = collide.body_surface(body, collision_normals, asset["masks"]["skin"])
    global_skin = np.flatnonzero(asset["masks"]["skin"])
    grid = SkinFaceGrid(body, asset["parts"]["skin"], recompute_normals(body, asset["indices"]))
    result = []
    for p in points:
        hit = surface.nearest(p, collide.SEARCH_RADIUS)
        witness = None if hit is None else grid.nearest(p, int(global_skin[hit[0]]), hit[1])
        result.append((np.nan, np.nan) if witness is None else
                      (witness.distance, np.nan if witness.signed is None else witness.signed))
    return np.asarray(result)


def collar_gap_strip(evaluated, layer, collar):
    # Anatomical opening boundary has a single closed ring. The projected strip
    # between material and corresponding skin measures exposed gap in a fixed
    # camera direction (not a rendered black-pixel classifier).
    tri = layer["indices"].reshape(-1, 3)
    edges, count = np.unique(np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1), axis=0, return_counts=True)
    edges = edges[(count == 1) & np.isin(edges, collar).all(axis=1)]
    assert len(edges) == len(collar)
    p, q = layer["posed"][edges[:, 0]], layer["posed"][edges[:, 1]]
    skin = evaluated["body"][layer["sources"]]
    a, b = skin[edges[:, 0]], skin[edges[:, 1]]
    view = np.array([np.sin(np.deg2rad(15)), 0, np.cos(np.deg2rad(15))])
    return float((np.abs(np.cross(q-p, a-p) @ view) + np.abs(np.cross(b-q, a-q) @ view)).sum() / 2)


@pytest.mark.parametrize("case,clip,timestamp", [
    ("athletic", "idle", 0.),
    ("tall_feminine", "pray_orans", .36),
    ("short_heavy", "walk", .36),
])
def test_real_fitted_collar_on_morphed_bind_preserves_strict_clearance(case, clip, timestamp):
    scene = load_scene(ROOT / "presets" / "athletic_walk.json")
    scene["character"]["outfit"] = "sport_set"
    scene["animation"]["clip"] = clip
    scene["wind"] = {"strength": 0, "gust": 0, "turbulence": 0}
    scene["weather"] = {"rain_intensity": 0, "wetness": 0}
    asset = load_gnm_asset()
    assert asset.get("joint_morphs"), "Fresh official joint-aware pack required for the combined collar gate"
    if case != "athletic":
        scene["character"]["morphs"] = profiles(asset)[case]
    saved_fit = wardrobe.fit_sport_collar
    results = []
    for fit in (False, True):
        with patch.object(character, "get_asset", lambda: asset), patch.object(character, "_WIND_STATE", {}), patch.object(plant, "_STATE", {}):
            with patch.object(wardrobe, "fit_sport_collar", saved_fit if fit else lambda _a, _r, layer, _m, _o: layer["positions"]):
                e = character.evaluate_character(scene, timestamp)
        top = next(l for l in e["layers"] if l["name"] == "top")
        bottom = next(l for l in e["layers"] if l["name"] == "bottom")
        assert _hash(top) == TOP_HASH and _hash(bottom) == BOTTOM_HASH
        _assert_pattern_topology(top, 4)
        _assert_pattern_topology(bottom, 3)
        _assert_outside_body(e)
        _assert_layers(e)
        face_mask, _ = sport_pattern_faces(asset, e["wardrobe"]["sleeve_length"])
        source = collar_sources(asset, face_mask)
        assert len(source) == 110
        local = np.flatnonzero(np.isin(top["sources"], source))
        offset = .018 + .016 * e["wardrobe"]["drape"]
        blend = collar_blend(asset, top, face_mask, 2*offset)
        points, edges, triangles = patch_samples(top, blend)
        samples = exact_samples(e, np.concatenate([top["posed"][local], points]))
        assert not np.isnan(samples[:,0]).any()
        assert float(samples[:,0].min()) >= collide.BODY_CLEARANCE - 1e-5
        assert not np.any(samples[:,1] < -1e-5)
        poke = _front_poke_pixels(top["posed"], top["indices"], e["body"], asset["parts"]["skin"], e["body"], _collision_normals(e))
        results.append((e, top, bottom, blend, collar_gap_strip(e, top, local), poke, triangles))
    before, after = results
    np.testing.assert_array_equal(before[0]["body"], after[0]["body"])
    np.testing.assert_array_equal(before[1]["positions"][before[3] == 0], after[1]["positions"][after[3] == 0])
    np.testing.assert_array_equal(before[2]["posed"], after[2]["posed"])
    # The belt/sleeve/body-pattern changes are independent: no hidden fix to
    # the unresolved short-heavy underarm. The collar alone may alter its band.
    assert after[4] < before[4] * .8
    assert after[5] <= before[5]
    # A rest-pattern fit may change its local seam lengths, but never flips
    # or collapses an existing fabric triangle.
    tri = before[6]
    a, b = before[1]["positions"], after[1]["positions"]
    na = np.cross(a[tri[:,1]]-a[tri[:,0]], a[tri[:,2]]-a[tri[:,0]])
    nb = np.cross(b[tri[:,1]]-b[tri[:,0]], b[tri[:,2]]-b[tri[:,0]])
    assert np.all(np.einsum("ij,ij->i", na, nb) > 0)
    assert np.all(np.linalg.norm(nb,axis=1) >= .01*np.linalg.norm(na,axis=1))


def test_legacy_pack_keeps_open_shell_without_enabling_dependent_fit():
    asset = load_gnm_asset()
    legacy = {**asset, "joint_morphs": {}}
    scene = load_scene(ROOT / "presets" / "athletic_walk.json")
    state = wardrobe.resolve_wardrobe(scene["character"])
    with patch.object(wardrobe, "fit_sport_collar", side_effect=AssertionError("legacy fit must not run")):
        layers = wardrobe.build_wardrobe(legacy, legacy["positions"], state)
    assert _hash(next(l for l in layers if l["name"] == "top")) == TOP_HASH
