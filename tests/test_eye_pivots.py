"""Numbers only: these synthetic pivot fixtures are not a body or visual evidence."""
import numpy as np
import pytest
from blender.lib.gnm_io import actor_eye_asset, groom_source_asset, neutral_joint_bind


def test_legacy_identity_and_nonaccumulating_actor_eye_bind():
    base = np.arange(12, dtype=np.float32).reshape(4, 3)
    cache = {"joint_bind": base, "manifest": {"morphs": ["height", "face_depth"]}}
    assert actor_eye_asset(cache, {"height": 1}) is cache
    delta = np.arange(1, 13, dtype=np.float32).reshape(2, 2, 3)
    cache["eye_bind"] = ([3, 1], delta, base)
    actor = actor_eye_asset(cache, {"height": .5, "face_depth": .25})
    assert np.array_equal(actor["joint_bind"], [[0, 1, 2], [0, 1, 2], [6, 7, 8], [6, 7, 8]])
    assert np.array_equal(actor_eye_asset(actor, {})["joint_bind"], base)
    assert np.array_equal(actor_eye_asset(actor, {"height": .5, "face_depth": .25})["joint_bind"], actor["joint_bind"])
    assert np.array_equal(cache["joint_bind"], np.arange(12).reshape(4, 3))



def test_finite_eye_endpoints_that_overflow_when_combined_are_rejected():
    base = np.zeros((3, 3), dtype=np.float32)
    delta = np.full((2, 2, 3), np.finfo(np.float32).max, dtype=np.float32)
    asset = {"joint_bind": base, "manifest": {"morphs": ["height", "face_depth"]},
             "eye_bind": ([1, 2], delta, base)}
    assert np.isfinite(actor_eye_asset(asset, {"height": 1})["joint_bind"]).all()
    with pytest.raises(ValueError, match="Non-finite GNM actor eye bind"):
        actor_eye_asset(asset, {"height": 1, "face_depth": 1})
    for value in (float("nan"), float("inf"), 1e40):
        with pytest.raises(ValueError, match="Non-finite GNM eye bind weight"):
            actor_eye_asset(asset, {"height": value})
    assert np.array_equal(asset["joint_bind"], np.zeros((3, 3), np.float32))


def test_real_pack_optional_eye_contract_rejects_invalid_data(tmp_path):
    """Exercise the actual installed official mesh; only numeric validator data is synthetic."""
    import json
    import shutil
    import struct

    from blender.lib.gnm_io import GNM_DIR, load_gnm_asset

    manifest = json.loads((GNM_DIR / "body.json").read_text())
    raw = bytearray((GNM_DIR / "body.bin").read_bytes())
    # CI exports the ordinary legacy runtime. This extension is format-only,
    # not replacement geometry or a claim about correct ocular fit.
    if "eyeBindDeltas" not in manifest["chunks"]:
        raw.extend(bytes((-len(raw)) % 4))
        size = len(manifest["morphs"]) * 24
        manifest["chunks"]["eyeBindDeltas"] = {
            "offset": len(raw), "bytes": size, "dtype": "float32",
            "shape": [len(manifest["morphs"]), 2, 3],
        }
        raw.extend(bytes(size))
    for name in ("parts.bin", "rig.json"):
        shutil.copy2(GNM_DIR / name, tmp_path / name)

    def write(data, meta):
        (tmp_path / "body.bin").write_bytes(data)
        (tmp_path / "body.json").write_text(json.dumps(meta))

    write(raw, manifest)
    loaded = load_gnm_asset(tmp_path)
    assert loaded["eye_bind"] is not None
    extension = manifest["chunks"]["eyeBindDeltas"]
    malformed = raw.copy()
    struct.pack_into("<f", malformed, extension["offset"], float("nan"))
    write(malformed, manifest)
    with pytest.raises(ValueError, match="Invalid or incomplete") as caught:
        load_gnm_asset(tmp_path)
    assert "Non-finite GNM array: eyeBindDeltas" in str(caught.value.__cause__)

    # Use an actual nonocular source vertex, not an invented skin fixture.
    nonocular = np.flatnonzero(~(loaded["masks"]["eye"] | loaded["masks"]["cornea"]))
    i = int(nonocular[0])
    malformed = raw.copy()
    struct.pack_into("<H", malformed, manifest["chunks"]["skinIndex"]["offset"] + i * 8,
                     loaded["eye_bind"][0][0])
    struct.pack_into("<f", malformed, manifest["chunks"]["skinWeight"]["offset"] + i * 16, 1.0)
    write(malformed, manifest)
    with pytest.raises(ValueError, match="Invalid or incomplete") as caught:
        load_gnm_asset(tmp_path)
    assert "Eye pivot weights must only affect ocular geometry" in str(caught.value.__cause__)

    write(raw, {**manifest, "jointMorphs": []})
    with pytest.raises(ValueError, match="Invalid or incomplete") as caught:
        load_gnm_asset(tmp_path)
    assert "Ambiguous full-rig and ocular bind extensions" in str(caught.value.__cause__)

def test_groom_source_requires_shared_neutral_geometry_and_bind():
    neutral = np.zeros((3, 3), np.float32)
    source = {"positions": np.ones((2, 3), np.float32),
              "joint_bind": neutral, "manifest": {"morphs": ["height"]},
              "eye_bind": ([1, 2], np.ones((1, 2, 3), np.float32), neutral)}
    actor = actor_eye_asset(source, {"height": 1})
    assert actor is not source
    assert neutral_joint_bind(actor) is source["joint_bind"]
    assert np.array_equal(actor["joint_bind"][1:], np.ones((2,3),np.float32))
    assert groom_source_asset({"source_asset": source, "asset": source}) is source
    assert groom_source_asset({"source_asset": source, "asset": actor}) is source
    with pytest.raises(ValueError, match="do not correspond"):
        groom_source_asset({"source_asset": source, "asset": {**actor, "positions": actor["positions"].copy()}})
