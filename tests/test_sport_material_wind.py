"""Same-engine pre-fit material, exact lower carry and public-preset regression."""
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib import character, plant, wardrobe
from lib.gnm_io import load_gnm_asset
from lib.lbs import linear_blend_skin
from lib.scene import load_scene
from lib.sport_waist_ease import material_reference, wind_on_material
from lib.wind import apply_wind_to_garment


def test_subset_skin_reconstructs_pre_ease_material_and_does_not_mutate():
    rest = np.array([[.08,.41,-.07],[-.36,.89,.15],[.12,.97,.1]],np.float32)
    eased = rest.copy(); eased[0] += [.01,-.014,.003]
    index = np.tile(np.array([0,1,0,1],np.int32),(3,1))
    weight = np.tile(np.array([.37,.63,0,0],np.float32),(3,1))
    bind = np.array([[0,0,0],[.11,.12,.03]],np.float32)
    joints = bind + np.array([[.12,.01,0],[-.07,.15,0]],np.float32)
    rot = np.array([np.eye(3), [[0,-1,0],[1,0,0],[0,0,1]]],np.float32)
    skin = lambda p:linear_blend_skin(p,bind,index,weight,joints,rot)
    sample = lambda p:apply_wind_to_garment(p,np.array([.8,.02,.45],np.float32),.36,.3,"top")
    old, fitted = skin(rest), skin(eased)
    before = fitted.copy()
    ref = material_reference(rest,eased,index,weight)
    assert ref[0].tolist() == [0]
    def check(p):
        np.testing.assert_array_equal(old,p)
        return sample(p)
    moved, delta = wind_on_material(ref,fitted,bind,joints,rot,check)
    expected = sample(old)
    np.testing.assert_array_equal(delta,expected-old)
    np.testing.assert_array_equal(moved[1:],expected[1:])
    np.testing.assert_array_equal(moved[0],fitted[0]+delta[0])
    np.testing.assert_array_equal(fitted,before)
    assert material_reference(rest,rest.copy(),index,weight) is None


@pytest.mark.parametrize("clip,wind", [
    ("walk_cycle",None),
    ("walk_cycle",dict(strength=.8,gust=.35,turbulence=.25,direction_deg=40)),
    ("pray_orans",dict(strength=.85,gust=.35,turbulence=.3,direction_deg=40)),
])
def test_real_sport_unchanged_rows_and_coupled_bottom_exact(clip,wind):
    asset = load_gnm_asset()
    if not asset["joint_morphs"]:
        pytest.skip("Requires verified morph-aware GNM runtime pack")
    scene = load_scene(ROOT/"presets"/"athletic_walk.json")
    scene["animation"]["clip"] = clip
    if wind is not None: scene["wind"] = wind
    original_couple, fit = character.couple_shell_wind, wardrobe.fit_sport_waist_ease
    def evaluate(on):
        record = {}
        def capture(layers):
            record.update({l["name"]:{k:l[k].copy() for k in ("positions","skinned","posed")}
                           for l in layers if l.get("sources") is not None})
            result = original_couple(layers)
            record["coupled"] = next(l["posed"].copy() for l in result if l["name"]=="bottom")
            return result
        with (patch.object(character,"get_asset",lambda:asset), patch.object(plant,"_STATE",{}),
              patch.object(character,"_WIND_STATE",{}), patch.object(character,"couple_shell_wind",capture),
              patch.object(wardrobe,"fit_sport_waist_ease",fit if on else lambda _a,_r,t,_b:(t["positions"],{}))):
            result = character.evaluate_character(scene,.36)
        return result, record
    a, ra = evaluate(False); b, rb = evaluate(True)
    changed = np.any(ra["top"]["positions"]!=rb["top"]["positions"],axis=1)
    assert changed.sum()==426 and (~changed).sum()==3695
    for key in ("skinned","posed"):
        np.testing.assert_array_equal(ra["top"][key][~changed],rb["top"][key][~changed])
    for key in ("positions","skinned","posed"):
        np.testing.assert_array_equal(ra["bottom"][key],rb["bottom"][key])
    np.testing.assert_array_equal(ra["coupled"],rb["coupled"])
    np.testing.assert_array_equal(a["body"],b["body"])
    for old, new in zip(a["layers"],b["layers"],strict=True):
        assert old["name"]==new["name"]
        assert "_fit_wind_reference" not in new and "_fit_wind_delta" not in new
        if old["name"]!="top": np.testing.assert_array_equal(old["posed"],new["posed"])
