from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib.character import evaluate_character  # noqa: E402
from lib.gnm_io import apply_morphs, load_gnm_asset  # noqa: E402
from lib.scene import load_scene  # noqa: E402
from lib.wardrobe import CLASSICAL_DRAPES, UNCLAD_PRESETS, build_wardrobe, resolve_wardrobe  # noqa: E402

WARDROBE = json.loads((ROOT / "schema" / "wardrobe.json").read_text(encoding="utf-8"))
MORPHS = json.loads((ROOT / "schema" / "morphs.json").read_text(encoding="utf-8"))


def _rest(gender: float):
    asset = load_gnm_asset()
    rest = apply_morphs(asset, {"gender": gender, "muscle": 0.55})
    return asset, rest


def test_schema_lists_unclad_and_classical_drapes():
    for name in ("none", "anatomical_figure", "venus_drape", "greek_chiton", "deity_drape", "renaissance_drape"):
        assert name in MORPHS["outfits"]
        assert name in WARDROBE["presets"]
    assert "marble" in WARDROBE["fabrics"]
    assert WARDROBE["modesty_modes"] == ["classical", "youtube_safe"]
    assert WARDROBE["hem_trim_excluded_presets"] == ["greek_chiton"]


def test_unclad_presets_build_no_garments():
    asset, rest = _rest(0.2)
    for preset in UNCLAD_PRESETS:
        wardrobe = resolve_wardrobe({"outfit": preset, "outfit_color": "#e6e1d6", "wardrobe": {"accessories": ["sandals", "belt"]}})
        assert wardrobe["accessories"] == []
        assert build_wardrobe(asset, rest, wardrobe) == []


def test_classical_drapes_fit_male_and_female_and_honor_modesty():
    for gender in (0.15, 0.85):
        asset, rest = _rest(gender)
        for preset in CLASSICAL_DRAPES:
            classical = resolve_wardrobe({"outfit": preset, "outfit_color": "#efe6d4"})
            layers = build_wardrobe(asset, rest, classical)
            names = {layer["name"] for layer in layers}
            assert layers, preset
            assert "chest_wrap" not in names
            assert ("hem_trim" in names) == (preset != "greek_chiton"), preset
            if preset == "greek_chiton":
                assert {"chiton", "belt"}.issubset(names)
                assert {"belt", "sandals"}.issubset(classical["accessories"])
            safe = resolve_wardrobe(
                {
                    "outfit": preset,
                    "outfit_color": "#efe6d4",
                    "wardrobe": {"modesty_mode": "youtube_safe", "fabric": "silk", "fold_depth": 0.9},
                }
            )
            assert safe["modesty_mode"] == "youtube_safe"
            assert safe["safe_mode"] == "youtube_safe"
            assert safe["drape"] == 0.9
            safe_names = {layer["name"] for layer in build_wardrobe(asset, rest, safe)}
            assert ("hem_trim" in safe_names) == (preset != "greek_chiton"), preset
            if preset == "greek_chiton":
                assert {"chiton", "chiton_fold", "belt"}.issubset(safe_names)
                assert {"belt", "sandals"}.issubset(safe["accessories"])
            if preset in {"venus_drape", "egyptian_shendyt", "deity_drape", "greek_himation", "classical_cloak", "renaissance_drape"}:
                assert "chest_wrap" in safe_names
                assert "safe_sash" in safe_names
            if preset in {"greek_chiton", "roman_tunica", "roman_toga", "deity_drape"}:
                assert "chiton_fold" in safe_names


def test_venus_drape_clears_the_legs_and_keeps_preset_linen():
    wardrobe = resolve_wardrobe({"outfit": "venus_drape", "outfit_color": "#3d5a80"})
    assert wardrobe["primary"] == "#efe6d4"
    asset, rest = _rest(0.82)
    layers = {layer["name"]: layer for layer in build_wardrobe(asset, rest, wardrobe)}
    cloth = layers["venus_drape"]["positions"]
    legs = rest[(rest[:, 1] > 0.25) & (rest[:, 1] < 0.7) & (np.abs(rest[:, 0]) < 0.16)]
    hips = rest[(rest[:, 1] > 0.88) & (rest[:, 1] < 1.00) & (np.abs(rest[:, 0]) < 0.24)]
    assert float(np.abs(cloth[:, 0]).max()) > float(np.abs(hips[:, 0]).max()) + 0.01
    assert float(cloth[:, 2].max()) > float(hips[:, 2].max()) + 0.005
    assert float(np.abs(cloth[:, 0]).max()) > float(np.abs(legs[:, 0]).max()) + 0.01
    assert float(cloth[:, 1].min()) < 0.45


def test_renaissance_cloak_wraps_the_sides_and_stays_above_the_floor():
    asset, rest = _rest(0.4)
    wardrobe = resolve_wardrobe({"outfit": "renaissance_drape", "outfit_color": "#6b3a4a", "wardrobe": {"hem_length": 1.0, "fold_depth": 1.0}})
    layers = {layer["name"]: layer for layer in build_wardrobe(asset, rest, wardrobe)}
    cloak = layers["renaissance_cloak"]["positions"]
    assert float(cloak[:, 2].max()) > 0.04
    assert float(cloak[:, 2].min()) < -0.08
    assert float(np.abs(cloak[:, 0]).max()) > 0.18
    assert float(cloak[:, 1].min()) >= 0.02
    trim = layers["hem_trim"]["positions"]
    assert float(trim[:, 1].max() - trim[:, 1].min()) < 0.08


def test_collar_circlet_sandals_and_armbands_keep_their_shape():
    scene = load_scene(ROOT / "presets" / "studio_turntable.json")
    scene["character"]["outfit"] = "egyptian_shendyt"
    egyptian = {layer["name"]: layer["posed"] for layer in evaluate_character(scene, 0.0)["layers"]}
    usekh = egyptian["usekh"]
    assert float(usekh[:, 1].min()) > 1.28
    assert float(usekh[:, 1].max()) > 1.48
    front_neck = usekh[(usekh[:, 1] > 1.45) & (usekh[:, 2] > 0.05)]
    assert front_neck.shape[0] > 8
    assert float(usekh[:, 1].max()) < 1.56
    assert float(np.abs(usekh[:, 0]).max()) < 0.22
    assert float(usekh[:, 2].max()) > 0.10
    assert float(usekh[:, 2].min()) < -0.06
    assert float(np.abs(usekh[:, 0]).max()) > 0.12
    for side, lateral in (("l", 0.22), ("r", -0.22)):
        band = egyptian[f"armband_{side}"]
        assert float(band[:, 1].max() - band[:, 1].min()) < 0.18
        if side == "l":
            assert float(band[:, 0].min()) > 0.08
            assert float(band[:, 0].max()) > lateral
        else:
            assert float(band[:, 0].max()) < -0.08
            assert float(band[:, 0].min()) < lateral
    sandal = egyptian["sandals_l"]
    assert float(sandal[:, 2].max() - sandal[:, 2].min()) > 0.18
    assert float(sandal[:, 0].max() - sandal[:, 0].min()) < 0.20
    assert float(sandal[:, 1].min()) >= 0.003
    assert float(sandal[:, 1].max()) < 0.09
    scene["character"]["outfit"] = "classical_cloak"
    circlet = {layer["name"]: layer["posed"] for layer in evaluate_character(scene, 0.0)["layers"]}["circlet"]
    assert float(circlet[:, 1].min()) > 1.62
    assert float(circlet[:, 0].max() - circlet[:, 0].min()) < 0.24
    assert float(circlet[:, 2].max()) > 0.12


def test_venus_classical_leaves_the_torso_bare_and_safe_mode_alias_works():
    scene = load_scene(ROOT / "presets" / "venus_drape.json")
    evaluated = evaluate_character(scene, 0.0)
    names = {layer["name"] for layer in evaluated["layers"]}
    assert "venus_drape" in names
    assert "chest_wrap" not in names
    scene["character"]["wardrobe"]["safe_mode"] = "youtube_safe"
    covered = evaluate_character(scene, 0.0)
    covered_names = {layer["name"] for layer in covered["layers"]}
    assert "chest_wrap" in covered_names
    figure = load_scene(ROOT / "presets" / "anatomical_figure.json")
    bare = evaluate_character(figure, 0.0)
    assert bare["layers"] == []
