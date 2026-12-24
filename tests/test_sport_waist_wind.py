"""Local material ease must not globally alter the wind envelope."""
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib import character, plant, wardrobe
from lib.gnm_io import load_gnm_asset
from lib.scene import load_scene
from lib.wind import apply_wind_to_garment


def test_reference_y_bounds_reconstruct_original_material_in_pose():
    bind = np.array([[0, 0, 0]], np.float32)
    joints = np.array([[.12, .31, -.2]], np.float32)
    rot = np.eye(3, dtype=np.float32)[None, :, :]
    old = np.array([[0, 0, .1], [.16, .8, -.1], [.21, 1, .11]], np.float32)
    changed = old.copy()
    changed[0, 1] -= .02
    changed[0, 2] += .014
    weights = np.zeros((3, 4), np.float32)
    weights[:, 0] = 1.
    layer = {"positions":changed, "skin_index":np.zeros((3,4),np.int32), "skin_weight":weights,
             "wind_reference":{"rows":np.array([0]),"positions":old[[0]]}}
    skinned = wardrobe.skin_layer(layer,bind,joints,rot)
    old_skinned = wardrobe.skin_layer({**layer,"positions":old},bind,joints,rot)
    reference = wardrobe.material_wind_y_bounds(layer,skinned,bind,joints,rot)
    assert reference == (float(old_skinned[:,1].min()),float(old_skinned[:,1].max()))
    direction = np.array([.5,0,.2],np.float32)
    kwargs = {"force":direction,"time":.36,"turbulence":.2,"layer_name":"top"}
    a = apply_wind_to_garment(old_skinned,**kwargs)
    b = apply_wind_to_garment(skinned,**kwargs,reference_y_bounds=reference)
    np.testing.assert_array_equal(a[1:],b[1:])
    assert np.isfinite(b).all() and not np.array_equal(a[0],b[0])
    assert wardrobe.material_wind_y_bounds({"positions":old},old_skinned,bind,joints,rot) is None
    elevated = skinned.copy();elevated[0,1] = reference[1] + .01
    assert np.isfinite(apply_wind_to_garment(elevated,**kwargs,reference_y_bounds=reference)).all()


def test_official_default_turbulence_preserves_unmodified_wind_and_coupling():
    from test_cloth_collision import _assert_outside_body, _assert_layers
    asset = load_gnm_asset()
    if not asset["joint_morphs"]:
        pytest.skip("Use the verified morph-aware pack.")
    scene = load_scene(ROOT / "presets" / "athletic_walk.json")
    original_couple = character.couple_shell_wind
    def old_fit(_a, _r, top, _bottom):
        return top["positions"], {}
    def run(use_ease):
        recorded = {}
        def capture(layers):
            recorded.update({l["name"]:{k:l[k].copy() for k in ("positions","skinned","posed","sources")} for l in layers if l.get("sources") is not None})
            out=original_couple(layers)
            recorded["after"]={l["name"]:l["posed"].copy() for l in out}
            return out
        fit=wardrobe.fit_sport_waist_ease
        with (patch.object(character,"get_asset",lambda:asset),patch.object(character,"_WIND_STATE",{}),
              patch.object(plant,"_STATE",{}),patch.object(character,"couple_shell_wind",capture),
              patch.object(wardrobe,"fit_sport_waist_ease",fit if use_ease else old_fit)):
            e=character.evaluate_character(scene,.36)
        _assert_outside_body(e);_assert_layers(e)
        return e,recorded
    a,pa=run(False);b,pb=run(True)
    assert a["wind"]["strength"] == 0 and a["wind"]["turbulence"] == .2
    mask = np.any(pa["top"]["positions"] != pb["top"]["positions"],axis=1)
    assert int(mask.sum()) == 426
    np.testing.assert_array_equal(pa["top"]["posed"][~mask],pb["top"]["posed"][~mask])
    for key in ("positions","skinned","posed"):
        np.testing.assert_array_equal(pa["bottom"][key],pb["bottom"][key])
    pairs={int(s):i for i,s in enumerate(pa["top"]["sources"])}
    indices=np.array([i for i,s in enumerate(pa["bottom"]["sources"]) if int(s) in pairs])
    top_indices=np.array([pairs[int(pa["bottom"]["sources"][i])] for i in indices])
    assert len(indices)==236
    unrelated=np.ones(len(pa["bottom"]["sources"]),bool);unrelated[indices]=False
    for trace in (pa,pb):
        delta=trace["top"]["posed"]-trace["top"]["skinned"]
        np.testing.assert_array_equal(trace["after"]["bottom"][indices],trace["bottom"]["skinned"][indices]+delta[top_indices])
    assert not np.array_equal(pa["after"]["bottom"][indices],pb["after"]["bottom"][indices])
    np.testing.assert_array_equal(a["body"],b["body"])
    old={l["name"]:l for l in a["layers"]};new={l["name"]:l for l in b["layers"]}
    np.testing.assert_array_equal(old["bottom"]["posed"][unrelated],new["bottom"]["posed"][unrelated])
    for name in ("top","bottom"):
        for key in ("indices","sources","skin_index","skin_weight"):
            np.testing.assert_array_equal(old[name][key],new[name][key])
