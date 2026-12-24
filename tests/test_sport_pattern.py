"""Sport tee/short source correspondence and real GNM fit regression."""
from __future__ import annotations

import base64
from collections import defaultdict
import hashlib
import json
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib import character, plant  # noqa: E402
from lib.business_sleeve import _arm_progress  # noqa: E402
from lib.gnm_io import apply_morphs, load_gnm_asset  # noqa: E402
from lib.motion import evaluate_clip, solve_pose  # noqa: E402
from lib.scene import load_scene  # noqa: E402
from lib.sport_pattern import sport_pattern_faces  # noqa: E402
from lib.wardrobe import build_wardrobe, resolve_wardrobe  # noqa: E402

FIXTURE = json.loads((ROOT / "tests/fixtures/sport_pattern.json").read_text())


def _fixture_asset():
    f = FIXTURE
    positions = np.asarray(f["positions"], dtype=np.float32)
    normals = np.zeros_like(positions)
    normals[:, 2] = 1
    return {
        "manifest": {"jointNames": f["jointNames"]},
        "positions": positions, "normals": normals,
        "indices": np.asarray(f["faces"], dtype=np.uint32).reshape(-1),
        "skin_index": np.asarray(f["skinIndex"], dtype=np.uint16),
        "skin_weight": np.asarray(f["skinWeight"], dtype=np.float32),
        "joint_bind": np.asarray(f["jointBind"], dtype=np.float32),
        "masks": {
            "skin": np.ones(len(positions), dtype=bool),
            "head": np.asarray(f["headMask"], dtype=bool),
        },
    }


@pytest.mark.parametrize("length,key", [(0., "0"), (.22, "0.22"), (1., "1")])
def test_sport_source_mask_matches_shared_fixture(length, key):
    asset = _fixture_asset()
    original = {name: mask.copy() for name, mask in asset["masks"].items()}
    top, bottom = sport_pattern_faces(asset, length)
    assert np.flatnonzero(top).tolist() == FIXTURE["expectedTop"][key]
    assert np.flatnonzero(bottom).tolist() == FIXTURE["expectedBottom"]
    wardrobe = resolve_wardrobe({"outfit": "sport_set", "wardrobe": {"sleeve_length": length}})
    baseline = {layer["name"]: layer for layer in build_wardrobe(asset, asset["positions"], wardrobe)}
    modified = {layer["name"]: layer for layer in build_wardrobe(
        asset, asset["positions"] + np.array([0, .12, 0], dtype=np.float32), wardrobe,
    )}
    for name, mask in (("top", top), ("bottom", bottom)):
        expected = np.unique(asset["indices"].reshape(-1, 3)[mask])
        np.testing.assert_array_equal(baseline[name]["sources"], expected)
        np.testing.assert_array_equal(baseline[name]["sources"], modified[name]["sources"])
        np.testing.assert_array_equal(baseline[name]["indices"], modified[name]["indices"])
    for name, mask in original.items():
        np.testing.assert_array_equal(asset["masks"][name], mask)


def _weights(asset, group):
    names = asset["manifest"]["jointNames"]
    return np.sum(np.where(np.isin(asset["skin_index"], [names.index(n) for n in group]), asset["skin_weight"], 0), axis=1)


def _components(graph):
    unseen = set(graph)
    count = 0
    while unseen:
        todo = [unseen.pop()]
        count += 1
        while todo:
            i = todo.pop()
            adjacent = graph[i] & unseen
            unseen.difference_update(adjacent)
            todo.extend(adjacent)
    return count


def _assert_pattern_topology(layer, expected_loops):
    tri = layer["indices"].reshape(-1, 3)
    pairs = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1)
    edges, count = np.unique(pairs, axis=0, return_counts=True)
    assert np.all(count <= 2)
    graph, boundary = defaultdict(set), defaultdict(set)
    for a, b in edges:
        graph[int(a)].add(int(b))
        graph[int(b)].add(int(a))
    for a, b in edges[count == 1]:
        boundary[int(a)].add(int(b))
        boundary[int(b)].add(int(a))
    assert _components(graph) == 1
    assert all(len(neighbors) == 2 for neighbors in boundary.values())
    assert _components(boundary) == expected_loops


def _hash(layer):
    return hashlib.sha256(layer["sources"].tobytes() + layer["indices"].tobytes()).hexdigest()


TOP_HASH = "ed14340b002baf9ad8cba37c89749b2cf3f9f85a4a9994c5712ad4a7b929c08b"
BOTTOM_HASH = "902d3dc26981d5784c2cc36951eb5dfd92d5210457b5458483144aa6ea5e362a"


def test_real_sport_pattern_stable_neck_cuffs_and_waist_across_pose_morph():
    asset = load_gnm_asset()
    names = asset["manifest"]["jointNames"]
    scene = load_scene(ROOT / "presets/athletic_walk.json")
    actor = scene["character"]
    wardrobe = resolve_wardrobe(actor)
    assert wardrobe["sleeve_length"] == .22
    torso_neck = _weights(asset, {"neck", "head", "left_eye", "right_eye"})
    shoulder = _weights(asset, {"left_shoulder", "right_shoulder"})
    eligible_shoulders = set(np.flatnonzero(
        (shoulder >= .5) & (torso_neck < .5) & asset["masks"]["skin"] & ~asset["masks"]["head"]
    ).tolist())
    assert len(eligible_shoulders) == 788
    # Real authored sleeve-length changes are monotonic, not an exact-match
    # special case for the default sports outfit.
    masks = [sport_pattern_faces(asset, length) for length in (0., .22, .5, 1.)]
    for (shorter, shorts_a), (longer, shorts_b) in zip(masks, masks[1:]):
        assert np.all(~shorter | longer) and np.any(longer & ~shorter)
        np.testing.assert_array_equal(shorts_a, shorts_b)
    for clip, update in (
        ("idle", {}), ("walk", {}), ("run", {}),
        ("pray_orans", {"height": .95, "gender": .85, "shoulder": .9}),
        ("idle", {"height": .10, "gender": .2, "shoulder": .1}),
    ):
        pose = evaluate_clip(clip, .36)
        _, _, _, correctives = solve_pose(asset, pose)
        rest = apply_morphs(asset, {**actor["morphs"], **update}, correctives)
        layers = {layer["name"]: layer for layer in build_wardrobe(asset, rest, wardrobe)}
        top, bottom = layers["top"], layers["bottom"]
        assert _hash(top) == TOP_HASH and _hash(bottom) == BOTTOM_HASH
        assert len(top["sources"]) == 4121 and len(bottom["sources"]) == 1773
        top_ids, bottom_ids = top["sources"], bottom["sources"]
        assert eligible_shoulders <= set(top_ids.tolist())
        assert not np.any(asset["masks"]["head"][top_ids])
        assert not np.any(torso_neck[top_ids] >= .5)
        # Both layers must exclude hands, not merely the shirt. Otherwise the
        # old shorts could still draw white gloves at thigh height.
        hand_family = {name for name in names if name.startswith(("left_hand", "right_hand"))}
        assert not np.any(_weights(asset, hand_family)[np.concatenate([top_ids, bottom_ids])] >= .5)
        upper_family = hand_family | {f"{side}_{part}" for side in ("left", "right") for part in ("shoulder", "arm", "elbow")}
        assert not np.any(_weights(asset, upper_family)[bottom_ids] >= .5)
        for side in ("left", "right"):
            distal = {name for name in names if name == f"{side}_hand" or name.startswith(f"{side}_hand_")} | {f"{side}_arm", f"{side}_elbow"}
            chain = asset["joint_bind"][[names.index(f"{side}_{part}") for part in ("arm", "elbow", "hand")]]
            progress = _arm_progress(asset["positions"].astype(np.float64), chain.astype(np.float64))
            assert not np.any((_weights(asset, distal)[top_ids] >= .5) & (progress[top_ids] > .22 + 1e-8))
        # Shared neutral material waistband prevents the top from retreating
        # above the shorts on taller or shorter morphs.
        assert len(set(top_ids.tolist()) & set(bottom_ids.tolist())) == 236
        _assert_pattern_topology(top, 4)  # neck, two sleeve cuffs, hem
        _assert_pattern_topology(bottom, 3)  # waist, two leg openings


def test_real_athletic_sport_pattern_preserves_collision_gates(capsys):
    from test_cloth_collision import _assert_layers, _assert_outside_body, _collision_normals, _front_poke_pixels
    from test_gnm_visual_diagnostic import _meshes, _png, _project

    scene = load_scene(ROOT / "presets/athletic_walk.json")
    scene["wind"] = {"strength": 0, "gust": 0, "turbulence": 0, "direction_deg": 40}
    scene["weather"] = {"rain_intensity": 0, "wetness": 0}
    for clip in ("walk", "run", "pray_orans"):
        scene["animation"]["clip"] = clip
        with patch.object(character, "_WIND_STATE", {}), patch.object(plant, "_STATE", {}):
            evaluated = character.evaluate_character(scene, .36)
        layers = {layer["name"]: layer for layer in evaluated["layers"]}
        assert _hash(layers["top"]) == TOP_HASH and _hash(layers["bottom"]) == BOTTOM_HASH
        _assert_outside_body(evaluated)
        _assert_layers(evaluated)
        if clip == "walk":
            asset = evaluated["asset"]
            parts = asset["parts"]
            body_indices = parts["skin"] if "skin" in parts else parts["idx_skin"]
            body_normals = _collision_normals(evaluated)
            for layer in (layers["top"], layers["bottom"]):
                assert _front_poke_pixels(layer["posed"], layer["indices"], evaluated["body"], body_indices,
                                          evaluated["body"], body_normals) == 0
            panel = np.concatenate([_project(_meshes(evaluated), yaw) for yaw in (0, 45)], axis=1)
            encoded = base64.b64encode(_png(panel)).decode("ascii")
            assert len(encoded) <= 180_000
            with capsys.disabled():
                print("MORPHSTAGE_SPORT_SOURCE_DIAGNOSTIC_PNG " + encoded, flush=True)
