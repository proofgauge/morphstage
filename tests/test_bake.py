from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bake_assets import GNM_GLB, bake_gnm  # noqa: E402
from gnm_license import LICENSE_NAME, license_metadata  # noqa: E402


def test_bake_writes_gnm_glb(tmp_path: Path):
    bake_gnm(tmp_path)
    path = tmp_path / "gnm_body.glb"
    data = path.read_bytes()
    assert data == GNM_GLB.read_bytes()
    assert (tmp_path / "human_base.glb").read_bytes() == data
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    assert magic == b"glTF"
    assert version == 2
    assert length == len(data)
    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["source"] == "google/GNM Body v4"
    assert manifest["license"] == "Apache-2.0"
    license_bytes = (GNM_GLB.parent / LICENSE_NAME).read_bytes()
    assert (tmp_path / LICENSE_NAME).read_bytes() == license_bytes
    assert (tmp_path / "NOTICE").read_bytes() == (ROOT / "NOTICE").read_bytes()
    assert all(manifest[key] == value for key, value in license_metadata(license_bytes).items())


def test_neutral_glb_matches_runtime_pack():
    """Current neutral interchange contract; changing to a skin needs its own pose tests."""
    data = GNM_GLB.read_bytes()
    magic, version, length = struct.unpack_from("<4sII", data)
    assert (magic, version, length) == (b"glTF", 2, len(data))

    json_size, json_type = struct.unpack_from("<I4s", data, 12)
    assert json_type == b"JSON" and json_size % 4 == 0
    doc = json.loads(data[20 : 20 + json_size])
    bin_start = 20 + json_size
    bin_size, bin_type = struct.unpack_from("<I4s", data, bin_start)
    assert bin_type == b"BIN\x00" and bin_size % 4 == 0
    payload = memoryview(data)[bin_start + 8 :]
    assert len(payload) == bin_size
    assert doc["asset"]["version"] == "2.0"
    assert len(doc["buffers"]) == 1 and "uri" not in doc["buffers"][0]
    declared_size = doc["buffers"][0]["byteLength"]
    assert 0 <= bin_size - declared_size <= 3

    manifest = json.loads(GNM_GLB.with_name("body.json").read_text(encoding="utf-8"))
    body = memoryview(GNM_GLB.with_name("body.bin").read_bytes())
    assert len(doc["meshes"]) == 1
    mesh = doc["meshes"][0]
    assert mesh["name"] == "GNM_Body" and len(mesh["primitives"]) == 1
    primitive = mesh["primitives"][0]
    assert primitive.get("mode", 4) == 4
    assert len(doc["nodes"]) == 1 and doc["nodes"][0]["mesh"] == 0
    assert doc["scenes"][doc["scene"]]["nodes"] == [0]
    assert "skin" not in doc["nodes"][0] and not doc.get("skins")
    assert not doc.get("animations")

    used_accessors = set()
    used_views = set()
    ranges = []

    def check(accessor_index, chunk_name, value_type, component_type, target):
        assert accessor_index not in used_accessors
        used_accessors.add(accessor_index)
        accessor = doc["accessors"][accessor_index]
        view_index = accessor["bufferView"]
        assert view_index not in used_views
        used_views.add(view_index)
        view = doc["bufferViews"][view_index]
        chunk = manifest["chunks"][chunk_name]
        assert accessor["count"] == chunk["shape"][0]
        assert accessor["componentType"] == component_type
        assert accessor["type"] == value_type
        assert accessor.get("byteOffset", 0) == 0
        assert view["buffer"] == 0 and view.get("target") == target
        assert "byteStride" not in view
        offset = view["byteOffset"]
        size = view["byteLength"]
        assert offset % 4 == 0 and size == chunk["bytes"]
        assert 0 <= offset < offset + size <= declared_size
        ranges.append((offset, offset + size))
        source = chunk["offset"]
        assert 0 <= source < source + size <= len(body)
        assert payload[offset : offset + size] == body[source : source + size]

    attrs = primitive["attributes"]
    expected = {
        "POSITION": ("positions", "VEC3", 5126),
        "NORMAL": ("normals", "VEC3", 5126),
        "TEXCOORD_0": ("uvs", "VEC2", 5126),
        "JOINTS_0": ("skinIndex", "VEC4", 5123),
        "WEIGHTS_0": ("skinWeight", "VEC4", 5126),
    }
    assert set(attrs) == set(expected)
    for name, (chunk, kind, component) in expected.items():
        check(attrs[name], chunk, kind, component, 34962)
    check(primitive["indices"], "indices", "SCALAR", 5125, 34963)

    target_names = manifest["morphs"] + manifest["correctives"]
    target_chunks = [f"morph_{name}" for name in manifest["morphs"]] + [
        f"corr_{name}" for name in manifest["correctives"]
    ]
    assert mesh["extras"]["targetNames"] == target_names
    assert mesh["weights"] == [0.0] * len(target_names)
    assert len(primitive["targets"]) == len(target_names) == 30
    for morph, chunk in zip(primitive["targets"], target_chunks, strict=True):
        assert set(morph) == {"POSITION"}
        check(morph["POSITION"], chunk, "VEC3", 5126, 34962)

    assert used_accessors == set(range(len(doc["accessors"])))
    assert used_views == set(range(len(doc["bufferViews"])))
    end = 0
    for start, stop in sorted(ranges):
        assert start == ((end + 3) & ~3)
        end = stop
    assert end == declared_size
