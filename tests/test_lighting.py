from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib.grade import apply_grade, filmic_toe  # noqa: E402
from lib.lighting import kelvin_rgb, resolve_lighting, studio_sun_vector  # noqa: E402
from lib.scene import load_scene  # noqa: E402


def test_moonlit_preset_seeds_cool_readable_night():
    scene = load_scene(ROOT / "presets" / "moonlit_night.json")
    lighting = resolve_lighting(scene["lighting"])
    assert lighting["preset"] == "moonlit_night"
    assert lighting["sun"]["temperature_k"] >= 8000
    assert lighting["shadow_lift"] >= 0.24
    assert lighting["contrast_ratio"] == 6.5
    assert lighting["exposure"] > 0


def test_sun_azimuth_zero_faces_character_front():
    x, y, z = studio_sun_vector(0.0, 0.0)
    assert abs(x) < 1e-6
    assert abs(y) < 1e-6
    assert z > 0.99
    _x, y_up, _z = studio_sun_vector(90.0, 90.0)
    assert y_up > 0.99


def test_kelvin_moonlight_is_cooler_than_candle():
    moon = kelvin_rgb(8200)
    candle = kelvin_rgb(2100)
    assert moon[2] > moon[0]
    assert candle[0] > candle[2]


def test_filmic_toe_lifts_near_black_without_clipping_white():
    dark = np.full((4, 4, 3), 0.01, dtype=np.float32)
    lifted = filmic_toe(dark, 0.34)
    assert float(lifted.mean()) > float(dark.mean())
    white = np.ones((2, 2, 3), dtype=np.float32)
    graded = apply_grade(white, {"preset": "moonlit_night", "hdri_strength": 0.2})
    assert float(graded.max()) <= 1.0
    night = apply_grade(dark, {"preset": "moonlit_night", "hdri_strength": 0.2, "shadow_lift": 0.34})
    crushed = apply_grade(dark, {"preset": "dramatic_rim", "hdri_strength": 0.2, "shadow_lift": 0.0, "exposure": -1.0})
    assert float(night.mean()) > float(crushed.mean())
    assert float(night.min()) > 0.0
