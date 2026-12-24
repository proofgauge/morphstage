"""Real GNM clothed-mesh diagnostic: a small CPU projection, not a production renderer."""
from __future__ import annotations

import base64
from copy import deepcopy
import struct
import sys
import zlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib.character import evaluate_character  # noqa: E402
from lib.collide import BODY_CLEARANCE, source_gaps  # noqa: E402
from lib.lbs import skin_normals  # noqa: E402
from lib.orient import orient_points  # noqa: E402
from lib.scene import load_scene  # noqa: E402
from lib import wardrobe as wardrobe_module  # noqa: E402
from lib.wardrobe import resolve_wardrobe  # noqa: E402


def _png(rgb: np.ndarray) -> bytes:
    height, width, channels = rgb.shape
    assert channels == 3 and rgb.dtype == np.uint8

    def chunk(name: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data)) + name + data
            + struct.pack(">I", zlib.crc32(name + data) & 0xFFFFFFFF)
        )

    raster = b"".join(b"\x00" + row.tobytes() for row in rgb)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raster, 9))
        + chunk(b"IEND", b"")
    )


def _project(meshes, yaw_degrees: float, width: int = 176, height: int = 200):
    """Orthographic depth-tested flat shading for shape inspection only."""
    radians = np.deg2rad(yaw_degrees)
    cosine, sine = np.cos(radians), np.sin(radians)
    view = np.array([[cosine, 0, -sine], [0, 1, 0], [sine, 0, cosine]])
    background = np.array([31, 36, 45], dtype=np.uint8)
    image = np.broadcast_to(background, (height, width, 3)).copy()
    depth = np.full((height, width), -np.inf)
    layer_at = np.zeros((height, width), dtype=np.uint8)
    light = np.array([-0.38, 0.52, 0.76])
    light /= np.linalg.norm(light)
    # One fixed 2-metre vertical aperture and a centered camera for every panel.
    scale = (height - 16) / 2.0
    for label, positions, indices, color in meshes:
        assert np.isfinite(positions).all()
        vertices = np.asarray(positions, dtype=np.float64) @ view.T
        triangles = np.asarray(indices, dtype=np.int64).reshape(-1, 3)
        assert triangles.size == 0 or (
            int(triangles.min()) >= 0 and int(triangles.max()) < len(vertices)
        )
        points = vertices.copy()
        points[:, 0] = width / 2 + points[:, 0] * scale
        points[:, 1] = height - 8 - points[:, 1] * scale
        # Precompute face shades; double-sided so the image is diagnostic, not a
        # statement about a particular renderer's backface culling.
        tri3 = vertices[triangles]
        cross = np.cross(tri3[:, 1] - tri3[:, 0], tri3[:, 2] - tri3[:, 0])
        norm = np.linalg.norm(cross, axis=1)
        dot = np.divide(cross @ light, norm, out=np.zeros_like(norm), where=norm > 1e-12)
        shades = np.clip((0.32 + 0.68 * np.abs(dot))[:, None] * np.array(color), 0, 255).astype(np.uint8)
        for tri, shade in zip(triangles, shades, strict=True):
            a, b, c = points[tri]
            left, right = max(0, int(np.floor(min(a[0], b[0], c[0])))), min(width-1, int(np.ceil(max(a[0], b[0], c[0]))))
            top, bottom = max(0, int(np.floor(min(a[1], b[1], c[1])))), min(height-1, int(np.ceil(max(a[1], b[1], c[1]))))
            if left > right or top > bottom:
                continue
            denom = (b[1]-c[1])*(a[0]-c[0]) + (c[0]-b[0])*(a[1]-c[1])
            if abs(denom) < 1e-9:
                continue
            yy, xx = np.ogrid[top:bottom+1, left:right+1]
            u = ((b[1]-c[1])*(xx+0.5-c[0]) + (c[0]-b[0])*(yy+0.5-c[1]))/denom
            v = ((c[1]-a[1])*(xx+0.5-c[0]) + (a[0]-c[0])*(yy+0.5-c[1]))/denom
            w = 1-u-v
            z = u*a[2] + v*b[2] + w*c[2]
            window = depth[top:bottom+1, left:right+1]
            mask = (u >= -1e-6) & (v >= -1e-6) & (w >= -1e-6) & (z > window)
            window[mask] = z[mask]
            image[top:bottom+1, left:right+1][mask] = shade
            layer_at[top:bottom+1, left:right+1][mask] = label
    assert np.count_nonzero(layer_at) > width * height * .02
    assert np.count_nonzero(layer_at == 2) > width * height * .01
    return image


# Named-layer debug colors, deliberately not the authored fabric materials.
_LAYER_COLORS = {
    "top": (111, 143, 171), "bottom": (103, 174, 137),
    "lapel": (218, 181, 80), "belt": (188, 116, 80),
    "chiton": (111, 143, 171), "chiton_fold": (170, 122, 191),
    "hem_trim": (229, 210, 82), "sandals_l": (160, 97, 81),
    "sandals_r": (143, 80, 74),
}


def _meshes(evaluated):
    asset = evaluated["asset"]
    result = [(1, evaluated["body"], asset["indices"], (191, 180, 160))]
    for layer in evaluated["layers"]:
        color = _LAYER_COLORS.get(layer["name"], (111, 143, 171))
        result.append((2, layer["posed"], layer["indices"], color))
    for name in ("hair", "beard"):
        if len(evaluated[name]):
            result.append((3, evaluated[name], evaluated[f"{name}_indices"], (58, 50, 43)))
    return result


def test_business_trouser_default_contract():
    assert resolve_wardrobe({"outfit": "business_suit"})["hem_length"] == 0.85
    for value in (0, 0.52, 1):
        assert resolve_wardrobe({
            "outfit": "business_suit", "wardrobe": {"hem_length": value},
        })["hem_length"] == value
    expected_other = {
        "none": 0., "anatomical_figure": 0., "minimal_base": .18,
        "casual_tee_jeans": .42, "hoodie_joggers": .48, "sport_set": .28,
        "trench_coat": .82, "overcoat": .88, "skirt_blouse": .62, "trousers": .95,
        "egyptian_shendyt": .48, "roman_tunica": .7, "roman_toga": .92,
        "greek_chiton": .88, "greek_himation": .9, "deity_drape": .9,
        "venus_drape": .78, "classical_cloak": .86, "renaissance_drape": .94,
    }
    for outfit, expected in expected_other.items():
        assert resolve_wardrobe({"outfit": outfit})["hem_length"] == expected


def _assert_business_trouser_comparison(before, after):
    assert before["wardrobe"]["hem_length"] == 0.52
    assert after["wardrobe"]["hem_length"] == 0.85
    assert {**after["wardrobe"], "hem_length": 0.52} == before["wardrobe"]
    np.testing.assert_array_equal(after["body"], before["body"])
    old_layers = {layer["name"]: layer for layer in before["layers"]}
    new_layers = {layer["name"]: layer for layer in after["layers"]}
    assert old_layers.keys() == new_layers.keys()
    for name in old_layers.keys() - {"bottom"}:
        # Same bind-space garment; posed contact may legitimately react to longer fabric.
        for field in ("positions", "indices", "skin_index", "skin_weight"):
            np.testing.assert_array_equal(new_layers[name][field], old_layers[name][field])
    old = old_layers["bottom"]
    new = new_layers["bottom"]
    # Lowering a centroid cut must add coverage, not replace the shared thigh shell.
    shared = np.searchsorted(new["sources"], old["sources"])
    assert len(new["sources"]) > len(old["sources"])
    assert np.all(shared < len(new["sources"]))
    np.testing.assert_array_equal(new["sources"][shared], old["sources"])
    np.testing.assert_array_equal(new["positions"][shared], old["positions"])
    extents = []
    for side in (-1, 1):
        old_side = old["positions"][old["positions"][:, 0] * side > .04]
        new_side = new["positions"][new["positions"][:, 0] * side > .04]
        assert len(old_side) and len(new_side)
        old_min = float(old_side[:, 1].min())
        new_min = float(new_side[:, 1].min())
        assert new_min < old_min - .25
        extents.append((old_min, new_min))
        posed_side = new["posed"][new["positions"][:, 0] * side > .04]
        assert float(posed_side[:, 1].min()) < .2
    # Use the existing collision contract on the authentic final shell, including
    # the newly added calf sources. This is a source-normal gap check, not a
    # claim that all triangle interiors or all other poses are collision-free.
    asset = after["asset"]
    normals = skin_normals(asset["normals"], asset["skin_index"], asset["skin_weight"], after["rotations"])
    orient = np.asarray(getattr(after["pose"], "orient", np.zeros(3)), dtype=np.float32)
    normals = orient_points(normals, np.zeros(3, dtype=np.float32), orient)
    gaps = source_gaps(new["posed"], after["body"], normals, np.asarray(new["sources"]))
    assert float(gaps.min()) >= BODY_CLEARANCE - 1e-4
    assert int(np.count_nonzero(gaps < .001)) == 0
    return extents, (len(old["sources"]), len(new["sources"])), float(gaps.min())


def test_authentic_gnm_dressed_geometry_diagnostic(capsys, monkeypatch):
    # Missing genuine files fail via the real loader; do not generate a dummy.
    business = load_scene(ROOT / "presets" / "business_portrait.json")
    assert "hem_length" not in (business["character"].get("wardrobe") or {})
    prior_business = deepcopy(business)
    # An explicit authored old default reconstructs the previous bind-shell behavior.
    prior_business["character"]["wardrobe"] = {
        **(prior_business["character"].get("wardrobe") or {}), "hem_length": 0.52,
    }
    classic = load_scene(ROOT / "presets" / "studio_turntable.json")
    classic["character"]["outfit"] = "greek_chiton"
    classic["character"]["wardrobe"] = {"modesty_mode": "youtube_safe", "fabric": "linen"}
    before = evaluate_character(prior_business, 0.0)
    after = evaluate_character(business, 0.0)
    extents, counts, min_gap = _assert_business_trouser_comparison(before, after)
    # Use the same real model and solver with just the prior trim policy restored.
    # The context restores the production rule even if the diagnostic fails.
    with monkeypatch.context() as prior_policy:
        prior_policy.setattr(wardrobe_module, "HEM_TRIM_EXCLUDED_PRESETS", frozenset())
        old_classic = evaluate_character(deepcopy(classic), 0.0)
    new_classic = evaluate_character(classic, 0.0)
    old_layers = {layer["name"]: layer for layer in old_classic["layers"]}
    new_layers = {layer["name"]: layer for layer in new_classic["layers"]}
    assert {"chiton", "chiton_fold", "belt"}.issubset(new_layers)
    assert "hem_trim" in old_layers and "hem_trim" not in new_layers
    assert set(old_layers) - {"hem_trim"} == set(new_layers)
    np.testing.assert_array_equal(old_classic["body"], new_classic["body"])
    for name in new_layers:
        for field in ("positions", "indices", "skin_index", "skin_weight"):
            np.testing.assert_array_equal(old_layers[name][field], new_layers[name][field])
    trim = old_layers["hem_trim"]["posed"]
    assert len(trim) > 0
    # Separate bounded, equally lit old/new images, not a production renderer.
    business_panels = [_project(_meshes(e), yaw) for e in (before, after) for yaw in (0, 45)]
    classic_panels = [_project(_meshes(e), yaw) for e in (old_classic, new_classic) for yaw in (0, 45)]
    encoded = base64.b64encode(_png(np.concatenate(business_panels, axis=1))).decode("ascii")
    greek_encoded = base64.b64encode(_png(np.concatenate(classic_panels, axis=1))).decode("ascii")
    assert len(encoded) <= 180_000 and len(greek_encoded) <= 180_000
    with capsys.disabled():
        print(
            "MORPHSTAGE_BUSINESS_HEM "
            f"x_negative={extents[0][0]:.4f}->{extents[0][1]:.4f} "
            f"x_positive={extents[1][0]:.4f}->{extents[1][1]:.4f} "
            f"source_vertices={counts[0]}->{counts[1]} min_source_gap={min_gap:.6f}"
        )
        print(f"MORPHSTAGE_GREEK_HEM old_trim_vertices={len(trim)} new_trim_vertices=0")
        print("MORPHSTAGE_DRESSED_MESH_DIAGNOSTIC_PNG " + encoded)
        print("MORPHSTAGE_GREEK_HEM_DIAGNOSTIC_PNG " + greek_encoded)
