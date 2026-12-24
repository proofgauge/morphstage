"""Rest sport waist layer ease: synthetic and official source regression."""
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib import wardrobe
from lib.collide import SHELL_LAYER_CLEARANCE
from lib.gnm_io import apply_joint_morphs, apply_morphs, load_gnm_asset
from lib.scene import load_scene
from lib.sport_waist_ease import FADE_M, fit_sport_waist_ease


def fixture():
    positions = np.array([[x,y,0.] for y in (0.,.02,.06,.1,-.02) for x in (-.01,.01)],np.float32)
    normals = np.zeros_like(positions); normals[:,2] = 1.
    tri = np.array([[2*i,2*i+1,2*i+2,2*i+1,2*i+3,2*i+2] for i in range(3)],np.uint32).reshape(-1)
    asset = {"manifest":{"schema":"fixture"}, "positions":positions, "normals":normals}
    top = {"sources":np.arange(8,dtype=np.int32), "indices":tri, "positions":positions[:8].copy()}
    bottom = {"sources":np.array([8,9,0,1],np.int32), "indices":np.array([0,1,2,1,3,2],np.uint32),
              "positions":positions[[8,9,0,1]].copy()}
    top["positions"][:,2] += .02
    bottom["positions"][:,2] += .02
    return asset, top, bottom


def test_material_fade_and_original_arrays_preserved():
    asset, top, bottom = fixture()
    before = top["positions"].copy()
    below = bottom["positions"].copy()
    output, report = fit_sport_waist_ease(asset, asset["positions"], top, bottom)
    assert report["shared"] == 2 and report["shared_coincident_before"] == 2
    np.testing.assert_allclose(output[:2,2], .02 + SHELL_LAYER_CLEARANCE, atol=1e-7)
    u = float(asset["positions"][2,1])/FADE_M
    np.testing.assert_allclose(output[2:4,2], .02+SHELL_LAYER_CLEARANCE*(1-u*u*(3-2*u)),atol=1e-7)
    np.testing.assert_array_equal(output[4:], before[4:])
    np.testing.assert_array_equal(top["positions"], before)
    np.testing.assert_array_equal(bottom["positions"], below)


def test_neutral_profile_changes_with_shared_sources():
    asset, top, bottom = fixture()
    asset["manifest"]["schema"] = "morphstage.gnm.v1"
    first,_ = fit_sport_waist_ease(asset,asset["positions"],top,bottom)
    repeated,_ = fit_sport_waist_ease(asset,asset["positions"],top,bottom)
    np.testing.assert_array_equal(first,repeated)
    revised = {**bottom,"sources":np.array([8,9,2,3],np.int32),
               "positions":asset["positions"][[8,9,2,3]].copy()}
    revised["positions"][:,2]+=.02
    next_output,_ = fit_sport_waist_ease(asset,asset["positions"],top,revised)
    np.testing.assert_allclose(next_output[2:4,2],.02+SHELL_LAYER_CLEARANCE,atol=1e-7)
    assert next_output[0,2] < first[0,2]
    no_overlap = {**bottom,"sources":np.array([8,9],np.int32),"positions":bottom["positions"][:2]}
    neutral,_ = fit_sport_waist_ease(asset,asset["positions"],top,no_overlap)
    np.testing.assert_array_equal(neutral,top["positions"])


def test_official_sport_integration_and_legacy_exact_fallback():
    asset = load_gnm_asset()
    if not asset["joint_morphs"]:
        pytest.skip("Use verified morph-aware sport pack")
    scene = load_scene(ROOT/"presets/athletic_walk.json")
    morphs = scene["character"]["morphs"]
    rest = apply_morphs(asset, morphs)
    bind = apply_joint_morphs(asset, morphs)
    w = wardrobe.resolve_wardrobe(scene["character"])
    assert w["preset"] == "sport_set"

    def old_fit(_asset, _rest, top, _bottom):
        return top["positions"], {}
    with patch.object(wardrobe,"fit_sport_waist_ease",old_fit):
        baseline = {l["name"]:l for l in wardrobe.build_wardrobe(asset,rest,w,bind_joints=bind)}
    candidate = {l["name"]:l for l in wardrobe.build_wardrobe(asset,rest,w,bind_joints=bind)}
    expected, report = fit_sport_waist_ease(asset,rest,baseline["top"],baseline["bottom"])
    assert report["shared"] == 236 and report["moved"] == 426
    assert report["shared_rest_gap_min_mm"] >= 13.999
    np.testing.assert_array_equal(candidate["top"]["positions"],expected)
    np.testing.assert_array_equal(candidate["bottom"]["positions"],baseline["bottom"]["positions"])
    for name in ("top","bottom"):
        for key in ("sources","indices","skin_index","skin_weight"):
            np.testing.assert_array_equal(candidate[name][key],baseline[name][key])
    legacy = {**asset,"joint_morphs":{}}
    with patch.object(wardrobe,"fit_sport_waist_ease",side_effect=AssertionError("legacy waist fit called")):
        old = {l["name"]:l for l in wardrobe.build_wardrobe(legacy,rest,w)}
    new = {l["name"]:l for l in wardrobe.build_wardrobe(legacy,rest,w)}
    for name in ("top","bottom"):
        np.testing.assert_array_equal(old[name]["positions"],new[name]["positions"])
