"""Source-stable groom pattern and actual official body root/geometry gates."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib.gnm_io import apply_morphs, load_gnm_asset  # noqa: E402
from lib.hair_groom import SPEC, apply_groom_wind, build_hair_groom, groom_surface, srgb_to_linear  # noqa: E402

FIXTURE = json.loads((ROOT / "tests" / "fixtures" / "hair_groom_pattern.json").read_text(encoding="utf-8"))


def _fixture_asset():
    f = FIXTURE
    return {
        "manifest": {"jointNames": f["jointNames"]},
        "positions": np.asarray(f["positions"], dtype=np.float32),
        "normals": np.asarray(f["normals"], dtype=np.float32),
        "joint_bind": np.asarray(f["jointBind"], dtype=np.float32),
        "indices": np.asarray(f["faces"], dtype=np.uint32).reshape(-1),
        "skin_index": np.asarray(f["skinIndex"], dtype=np.uint16),
        "skin_weight": np.asarray(f["skinWeight"], dtype=np.float32),
        "masks": {"skin": np.asarray(f["skin"], dtype=bool), "head": np.asarray(f["head"], dtype=bool)},
    }


def _assert_mesh(v, ix, source, tip, vertex_count):
    assert v.shape == (len(source), 3) and tip.shape == (len(v),)
    assert np.isfinite(v).all() and np.isfinite(tip).all()
    assert len(ix) > 0 and len(ix) % 3 == 0 and int(ix.min()) >= 0 and ix.max() < len(v)
    assert int(source.min()) >= 0 and source.max() < vertex_count
    assert np.all((tip >= 0) & (tip <= 1))
    tri = v[ix.reshape(-1, 3)]
    assert np.min(np.linalg.norm(np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]), axis=1)) > 1e-10


def test_shared_groom_pattern_and_morphed_root_identity():
    a = _fixture_asset()
    rest = a["positions"].copy()
    v, ix, src, tip = build_hair_groom(a, rest, "short_textured")
    ref = FIXTURE["expected"]
    cap = len(ref["cap_sourced"])
    stride = SPEC["rings"] * SPEC["sides"]
    assert len(v) == ref["vertex_count"] and len(ix) == ref["index_count"]
    assert src[:cap].tolist() == ref["cap_sourced"]
    assert src[cap::stride].tolist() == ref["guide_roots"]
    assert ix[:len(ref["indices_start"])].tolist() == ref["indices_start"]
    assert not set(src.tolist()) & {6, 7, 8, 9}
    # This is a numeric scalp-pattern fixture, not a replacement human body.
    rest[:, 0] *= 1.12
    rest[:, 1] += .1
    mv, mi, ms, mt = build_hair_groom(a, rest, "short_textured")
    np.testing.assert_array_equal(ix, mi)
    np.testing.assert_array_equal(src, ms)
    np.testing.assert_array_equal(tip, mt)
    for sample in ref["samples"]:
        i = sample["i"]
        np.testing.assert_allclose(v[i], sample["p"], atol=2e-6, rtol=0)
        np.testing.assert_allclose(mv[i], sample["morphed"], atol=2e-6, rtol=0)
        assert tip[i] == pytest.approx(sample["weight"], abs=1e-7)
        assert src[i] == sample["source"]
    _assert_mesh(v, ix, src, tip, len(rest))
    moved = apply_groom_wind(v, np.array([.1, .05, -.2]), .36, .25, tip)
    assert moved[tip == 0].tobytes() == v[tip == 0].tobytes()
    assert np.any(moved[tip > 0] != v[tip > 0])
    with pytest.raises(ValueError, match="Invalid hair wind"):
        apply_groom_wind(v, np.array([.1, .05, -.2]), .36, .25, np.full(len(v), np.nan))
    with pytest.raises(ValueError, match="Invalid groom"):
        build_hair_groom(a, rest, "short_textured", float("nan"))


def test_actual_gnm_groom_stays_head_supported_and_stable_through_morphs(capsys):
    a = load_gnm_asset()
    manifest = a["manifest"]
    assert manifest["vertexCount"] == 37105
    assert manifest["sourceWeightsSha256"] == "262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353"
    names = manifest["jointNames"]
    head_id = names.index("head")
    head = a["joint_bind"][head_id]
    eye = (a["joint_bind"][names.index("left_eye")] + a["joint_bind"][names.index("right_eye")]) / 2
    skin = a["masks"]["skin"].copy()
    head_mask = a["masks"]["head"].copy()
    head_weight = (a["skin_weight"] * (a["skin_index"] == head_id)).sum(axis=1)
    profiles = []
    for style in SPEC["styles"]:
        base = build_hair_groom(a, a["positions"], style)
        v, ix, src, tip = base
        assert len(v) < 18000 and len(ix)//3 < 30000
        assert np.all(skin[src] & head_mask[src]) and np.all(head_weight[src] >= .75)
        bind = a["positions"][src]
        assert float(bind[:, 1].min()) > head[1] + .01
        frontal = bind[:, 2] > eye[2] - .015
        assert int(frontal.sum()) > 20
        assert float(bind[frontal, 1].min()) > eye[1] + .02
        _assert_mesh(v, ix, src, tip, manifest["vertexCount"])
        # Pose-corrected/morphed surface changes geometry, not rooted topology.
        for morph in ({"height": 1., "gender": 1., "age": 1.}, {"weight": .8, "muscle": .7, "height": .6}):
            rest = apply_morphs(a, morph, {"smile": .75, "blink": .5})
            mv, mi, ms, mt = build_hair_groom(a, rest, style)
            _assert_mesh(mv, mi, ms, mt, manifest["vertexCount"])
            np.testing.assert_array_equal(mi, ix)
            np.testing.assert_array_equal(ms, src)
            np.testing.assert_array_equal(mt, tip)
            assert not np.array_equal(mv, v)
        profiles.append((style, len(v), len(ix)//3, int(np.unique(src).size)))
    counts = [len(build_hair_groom(a, a["positions"], "short_textured", d)[0]) for d in (0, .5, 1)]
    assert counts[0] < counts[1] < counts[2]
    np.testing.assert_array_equal(a["masks"]["skin"], skin)
    np.testing.assert_array_equal(a["masks"]["head"], head_mask)
    with capsys.disabled():
        print("MORPHSTAGE_HAIR_GROOM_ROOTS " + json.dumps({"profiles": profiles, "density_vertex_counts": counts}, separators=(",", ":")))


def test_groom_material_is_dielectric_and_bounded_without_changing_beard_weather():
    from lib.weather import wet_surface
    assert groom_surface(0.) == {"roughness": .72, "specular": .24, "coat": 0., "coat_roughness": .32}
    assert groom_surface(1.) == {"roughness": .48, "specular": .38, "coat": .28, "coat_roughness": .32}
    assert groom_surface(-1.) == groom_surface(0.)
    assert groom_surface(2.) == groom_surface(1.)
    assert groom_surface(.5)["roughness"] == pytest.approx(.6)
    assert srgb_to_linear((0., .5, 1.)) == pytest.approx((0., .21404114048223255, 1.))
    with pytest.raises(ValueError, match="Invalid groom wetness"):
        groom_surface(float("inf"))
    # Beard still uses the old hair wetness provider; compatibility retained.
    assert wet_surface("hair", 0.)["roughness"] == .48
