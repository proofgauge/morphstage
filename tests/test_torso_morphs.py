from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib.gnm_io import apply_morphs, load_gnm_asset  # noqa: E402


def _region_masks(asset: dict) -> dict[str, np.ndarray]:
    skin = asset["masks"]["skin"]
    rest = asset["positions"]
    y, x, z = rest[:, 1], rest[:, 0], rest[:, 2]
    return {
        "chest": skin & (y > 1.20) & (y < 1.36) & (np.abs(x) < 0.14) & (z > 0.0),
        "rib": skin & (y > 1.16) & (y < 1.32) & (np.abs(x) < 0.18),
        "waist": skin & (y > 1.02) & (y < 1.12) & (np.abs(x) < 0.16),
        "bust": skin & (y > 1.22) & (y < 1.32) & (np.abs(x) > 0.03) & (np.abs(x) < 0.09) & (z > 0.03),
        "pec": skin & (y > 1.23) & (y < 1.32) & (np.abs(x) > 0.035) & (np.abs(x) < 0.10) & (z > 0.04),
        "sternum": skin & (y > 1.23) & (y < 1.32) & (np.abs(x) < 0.018) & (z > 0.04),
    }


def _measure(points: np.ndarray, masks: dict[str, np.ndarray]) -> dict[str, float]:
    return {
        "chest_depth": float(points[masks["chest"], 2].max() - points[masks["chest"], 2].min()),
        "rib_width": float(points[masks["rib"], 0].max() - points[masks["rib"], 0].min()),
        "waist_width": float(points[masks["waist"], 0].max() - points[masks["waist"], 0].min()),
        "bust_front": float(points[masks["bust"], 2].mean()),
        "pec_relief": float(points[masks["pec"], 2].mean() - points[masks["sternum"], 2].mean()),
    }


def test_torso_sliders_move_male_and_female_figures():
    asset = load_gnm_asset()
    masks = _region_masks(asset)
    assert "chest_volume" in asset["morphs"]
    for gender in (0.18, 0.82):
        low_chest = _measure(apply_morphs(asset, {"gender": gender, "chest_volume": 0.0}), masks)
        high_chest = _measure(apply_morphs(asset, {"gender": gender, "chest_volume": 1.0}), masks)
        assert high_chest["chest_depth"] > low_chest["chest_depth"] + 0.012

        low_bust = _measure(apply_morphs(asset, {"gender": gender, "bust_size": 0.0}), masks)
        high_bust = _measure(apply_morphs(asset, {"gender": gender, "bust_size": 1.0}), masks)
        assert high_bust["bust_front"] > low_bust["bust_front"] + 0.02

        low_pec = _measure(apply_morphs(asset, {"gender": gender, "pectoral_definition": 0.0}), masks)
        high_pec = _measure(apply_morphs(asset, {"gender": gender, "pectoral_definition": 1.0}), masks)
        assert high_pec["pec_relief"] > low_pec["pec_relief"] + 0.02

        low_rib = _measure(apply_morphs(asset, {"gender": gender, "ribcage_width": 0.0}), masks)
        high_rib = _measure(apply_morphs(asset, {"gender": gender, "ribcage_width": 1.0}), masks)
        assert high_rib["rib_width"] > low_rib["rib_width"] + 0.02

        low_waist = _measure(apply_morphs(asset, {"gender": gender, "waist_hip_ratio": 0.0}), masks)
        high_waist = _measure(apply_morphs(asset, {"gender": gender, "waist_hip_ratio": 1.0}), masks)
        assert high_waist["waist_width"] > low_waist["waist_width"] + 0.015

        mid = _measure(apply_morphs(asset, {"gender": gender, "chest_volume": 0.5, "bust_size": 0.5}), masks)
        gendered = _measure(apply_morphs(asset, {"gender": gender}), masks)
        assert abs(mid["chest_depth"] - gendered["chest_depth"]) < 1e-5
