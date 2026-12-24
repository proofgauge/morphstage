"""Measured-lobe proxy, neutral GNM binding, and wetness contracts."""
from __future__ import annotations

import math
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib.gnm_io import load_gnm_asset  # noqa: E402
from lib.skin_reflectance import (  # noqa: E402
    CHEEK, DRY_CHEEK, DRY_FOREHEAD, DRY_NOSE, FOREHEAD, MICRO_BUMP_DISTANCE_M,
    NOSE, REFLECTANCE_ATTR, REST_ATTR, beckmann_to_ggx_roughness, bind_skin_attributes,
    dry_skin_attributes, surface_parameters,
)


def test_beckmann_ggx_halfwidth_proxy():
    for (m, rho), (roughness, level) in (
        (CHEEK, DRY_CHEEK), (FOREHEAD, DRY_FOREHEAD), (NOSE, DRY_NOSE),
    ):
        alpha2 = roughness ** 4
        sin2 = alpha2 * (math.sqrt(2.0) - 1.0) / (1.0 - alpha2)
        angle = math.asin(math.sqrt(sin2))
        beckmann = math.exp(-(math.tan(angle) / m) ** 2) / math.cos(angle) ** 4
        ggx = alpha2 ** 2 / (math.cos(angle) ** 2 * (alpha2 - 1.0) + 1.0) ** 2
        assert beckmann == pytest.approx(0.5, abs=1e-8)
        assert ggx == pytest.approx(0.5, abs=1e-8)
        assert level == pytest.approx(2.0 * rho)
    assert DRY_NOSE[0] < DRY_FOREHEAD[0] < DRY_CHEEK[0]
    assert DRY_NOSE[1] > DRY_FOREHEAD[1] > DRY_CHEEK[1]


def test_dry_skin_has_no_water_film_and_wetness_is_bounded():
    dry, mid, wet = (surface_parameters(w) for w in (0.0, 0.5, 1.0))
    assert dry["coat_weight"] == 0.0
    assert mid["coat_weight"] == 0.4 and wet["coat_weight"] == 0.8
    assert dry["roughness"] > mid["roughness"] > wet["roughness"] > 0
    assert dry["bump_strength"] > mid["bump_strength"] > wet["bump_strength"] > 0
    assert dry["ior"] == wet["ior"] == 1.38
    assert wet["coat_ior"] == 1.333
    assert 0.0 < MICRO_BUMP_DISTANCE_M <= 20e-6
    assert surface_parameters(-10) == dry and surface_parameters(10) == wet
    with pytest.raises(ValueError):
        surface_parameters(float("nan"))


def test_official_skin_optics_source_regions():
    asset = load_gnm_asset()
    p = asset["positions"]
    original = p.copy()
    head = asset["masks"]["skin"] & asset["masks"]["head"]
    attr = dry_skin_attributes(p, head)
    assert attr.shape == p.shape and attr.dtype == np.float32
    np.testing.assert_array_equal(p, original)
    np.testing.assert_array_equal(attr[~head], np.tile(
        np.array([*DRY_CHEEK, 0.0], dtype=np.float32), (int((~head).sum()), 1),
    ))
    assert np.isfinite(attr).all()
    assert np.min(attr[:, 0]) >= DRY_NOSE[0] - 1e-6
    assert np.max(attr[:, 0]) <= DRY_CHEEK[0] + 1e-6
    assert np.min(attr[:, 1]) >= DRY_CHEEK[1] - 1e-6
    assert np.max(attr[:, 1]) <= DRY_NOSE[1] + 1e-6
    ids = np.flatnonzero(head)

    def nearest(point):
        idx = ids[np.argmin(np.sum((p[ids] - point) ** 2, axis=1))]
        return attr[idx, :2]

    nose = nearest([0, 1.57, 0.156])
    forehead = nearest([0, 1.642, 0.130])
    cheek = nearest([0.05, 1.574, 0.13])
    back = nearest([0, 1.62, -0.05])
    assert nose[0] < forehead[0] < cheek[0] <= back[0]
    assert nose[1] > forehead[1] > cheek[1] >= back[1]
    np.testing.assert_array_equal(attr, dry_skin_attributes(p.copy(), head.copy()))


def test_mesh_binding_has_original_meter_coordinates_and_no_geometry_edits():
    p = np.array([[0, 1.57, 0.156], [0.05, 1.574, 0.13], [0, 0.5, 0]], dtype=np.float32)
    head = np.array([True, True, False])
    recorded = {}

    class Attributes:
        def new(self, name, type, domain):
            assert type == "FLOAT_VECTOR" and domain == "POINT"

            def write(field, values):
                assert field == "vector"
                recorded[name] = values.copy().reshape(-1, 3)

            return SimpleNamespace(data=SimpleNamespace(foreach_set=write))

    asset = {"positions": p, "masks": {"skin": np.ones(len(p), dtype=bool), "head": head}}
    bind_skin_attributes(SimpleNamespace(attributes=Attributes()), asset)
    np.testing.assert_array_equal(recorded[REST_ATTR], p)
    np.testing.assert_array_equal(recorded[REFLECTANCE_ATTR], dry_skin_attributes(p, head))
    with pytest.raises(ValueError):
        dry_skin_attributes(p, head[:-1])
