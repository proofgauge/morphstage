"""Shared business-sleeve source pattern and authentic GNM correspondence gates."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib.business_sleeve import business_top_faces  # noqa: E402
from lib.gnm_io import apply_morphs, load_gnm_asset  # noqa: E402
from lib.motion import evaluate_animation, solve_pose  # noqa: E402
from lib.scene import load_scene  # noqa: E402
from lib.wardrobe import build_wardrobe, resolve_wardrobe  # noqa: E402

FIXTURE = json.loads((ROOT / "tests" / "fixtures" / "business_sleeve_pattern.json").read_text())


def _fixture_asset():
    positions = np.asarray(FIXTURE["positions"], dtype=np.float32)
    normals = np.zeros_like(positions)
    normals[:, 2] = 1
    skin_index = np.zeros((len(positions), 4), dtype=np.uint16)
    skin_index[:, 0] = FIXTURE["perVertexJoint"]
    weights = np.zeros((len(positions), 4), dtype=np.float32)
    weights[:, 0] = 1
    return {
        "manifest": {"jointNames": FIXTURE["jointNames"]},
        "positions": positions, "normals": normals,
        "indices": np.asarray(FIXTURE["faces"], dtype=np.uint32).reshape(-1),
        "joint_bind": np.asarray(FIXTURE["jointBind"], dtype=np.float32),
        "skin_index": skin_index, "skin_weight": weights,
        "masks": {"skin": np.ones(len(positions), dtype=bool)},
    }


def _top(asset, rest, wardrobe):
    return next(layer for layer in build_wardrobe(asset, rest, wardrobe) if layer["name"] == "top")


@pytest.mark.parametrize("sleeve,expected_key", [(0.0, "0"), (0.5, "0.5"), (1.0, "1")])
def test_business_sleeve_bind_pattern_matches_shared_fixture(sleeve, expected_key):
    asset = _fixture_asset()
    expected = FIXTURE["expectedFaceIds"][expected_key]
    assert np.flatnonzero(business_top_faces(asset, sleeve)).tolist() == expected
    expected_sources = sorted({index for face in expected for index in FIXTURE["faces"][face]})
    wardrobe = resolve_wardrobe({"outfit": "business_suit", "wardrobe": {"accessories": [], "sleeve_length": sleeve}})
    neutral = _top(asset, asset["positions"], wardrobe)
    assert neutral["sources"].tolist() == expected_sources
    assert len(neutral["indices"]) == len(expected) * 3
    moved = asset["positions"].copy()
    moved[:, 1] += 0.25
    corrected = _top(asset, moved, wardrobe)
    np.testing.assert_array_equal(corrected["sources"], neutral["sources"])
    np.testing.assert_array_equal(corrected["indices"], neutral["indices"])
    assert not np.array_equal(corrected["positions"], neutral["positions"])


def _hand_weight(asset, side):
    names = asset["manifest"]["jointNames"]
    family = [index for index, name in enumerate(names) if name == f"{side}_hand" or name.startswith(f"{side}_hand_")]
    return np.sum(np.where(np.isin(asset["skin_index"], family), asset["skin_weight"], 0), axis=1)


def test_real_business_sleeve_sources_are_stable_across_pose_correctives():
    # Genuine official runtime pack; no mock loader. Build the actual corrected
    # bind shapes used before LBS for the three diagnostic clips (no duplicate
    # collision solver evaluations). The full dress/pose gate is separate.
    asset = load_gnm_asset()
    scene = load_scene(ROOT / "presets" / "business_portrait.json")
    actor = scene["character"]
    wardrobe = resolve_wardrobe(actor)
    assert wardrobe["sleeve_length"] == 1.0
    reference = None
    idle_rest = None
    for clip in ("idle", "reach", "pray_orans"):
        animation = {
            **scene["animation"], "clip": clip,
            "posture": actor.get("posture"), "gait": actor.get("gait"), "pose": actor.get("pose"),
        }
        pose = evaluate_animation(animation, 0.36, motion_root=ROOT)
        _joints, _rots, _local, correctives = solve_pose(asset, pose)
        rest = apply_morphs(asset, actor["morphs"], correctives)
        top = _top(asset, rest, wardrobe)
        assert len(top["sources"]) > 0
        for side in ("left", "right"):
            assert not np.any(_hand_weight(asset, side)[top["sources"]] >= 0.5), (clip, side)
        if reference is None:
            reference = top
            idle_rest = rest
        else:
            np.testing.assert_array_equal(top["sources"], reference["sources"])
            np.testing.assert_array_equal(top["indices"], reference["indices"])

    sets = []
    for sleeve in (0.0, 0.5, 1.0):
        top = _top(asset, idle_rest, {**wardrobe, "sleeve_length": sleeve})
        sets.append(set(top["sources"].tolist()))
    assert sets[0] < sets[1] < sets[2], "Business sleeve source coverage must grow with authored length"
