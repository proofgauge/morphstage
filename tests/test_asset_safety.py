"""Offline integrity and loader errors, without manufacturing any runtime body asset."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "blender"))

import export_gnm  # noqa: E402
from lib.gnm_io import _read_chunk, load_gnm_asset  # noqa: E402


def test_missing_weights_stops_before_export_or_network(tmp_path: Path) -> None:
    output = tmp_path / "out"
    with pytest.raises(SystemExit, match="does not download"):
        export_gnm.export(output, tmp_path / "missing.npz")
    assert not output.exists()


def test_wrong_weights_checksum_stops_before_numpy_load(tmp_path: Path, monkeypatch) -> None:
    weights = tmp_path / "unverified.npz"
    weights.write_bytes(b"not verified")
    def forbidden(*_args, **_kwargs):
        pytest.fail("Unverified archive was opened by NumPy")
    monkeypatch.setattr(export_gnm.np, "load", forbidden)
    with pytest.raises(SystemExit, match="SHA-256 mismatch"):
        export_gnm._load_gnm(weights)


def test_pickle_disabled_even_for_checksum_matched_parser_fixture(tmp_path: Path, monkeypatch) -> None:
    # A synthetic object array exercises the parser boundary, not a body model.
    # Patching the checksum is confined to this test, never an exporter option.
    archive = tmp_path / "parser_fixture.npz"
    np.savez(archive, template_vertex_positions=np.array(["fixture"], dtype=object))
    monkeypatch.setattr(export_gnm, "BODY_V4_SHA256", hashlib.sha256(archive.read_bytes()).hexdigest())
    with pytest.raises(SystemExit, match="without pickle"):
        export_gnm._assert_pickle_free_weights(archive)


def test_gnm_loader_uses_local_api_only(tmp_path: Path, monkeypatch) -> None:
    # Mock just the upstream API call, never create a replacement mesh or export.
    verified = tmp_path / "verified-file.npz"
    monkeypatch.setattr(export_gnm, "_assert_pickle_free_weights", lambda path: verified)
    calls = []
    model = SimpleNamespace(variant="body", num_vertices=37105)

    def from_custom_file(path):
        calls.append(path)
        return model

    def forbidden(*_args, **_kwargs):
        pytest.fail("Unexpected remote GNM load")

    shape = ModuleType("gnm.shape")
    shape.gnm_numpy = SimpleNamespace(
        GNM=SimpleNamespace(from_custom_file=from_custom_file, from_remote=forbidden),
        GNMVariant=SimpleNamespace(BODY="body"),
    )
    package = ModuleType("gnm")
    package.__path__ = []
    package.shape = shape
    monkeypatch.setitem(sys.modules, "gnm", package)
    monkeypatch.setitem(sys.modules, "gnm.shape", shape)
    assert export_gnm._load_gnm(verified) is model
    assert calls == [str(verified)]


def test_missing_runtime_files_show_export_instruction(tmp_path: Path) -> None:
    (tmp_path / "body.json").write_text("{}", encoding="utf-8")
    with pytest.raises(FileNotFoundError, match=r"body.bin.*parts.bin.*tools/export_gnm.py"):
        load_gnm_asset(tmp_path)


def test_numeric_chunk_parser_matches_exact_bytes() -> None:
    values = np.array([1.25, 2.5, -0.5], dtype="<f4")
    blob = b"pad!" + values.tobytes()
    out = _read_chunk(blob, {"offset": 4, "bytes": 12, "dtype": "float32", "shape": [1, 3]})
    np.testing.assert_array_equal(out, values.reshape(1, 3))


@pytest.mark.parametrize("change", [
    {"dtype": "object"}, {"offset": -4}, {"offset": 1},
    {"offset": 16}, {"bytes": 8}, {"shape": [2, 3]}, {"shape": [-1]},
    {"shape": [True]}, {"offset": 0.5},
])
def test_chunk_parser_rejects_unsafe_or_inconsistent_metadata(change: dict) -> None:
    spec = {"offset": 0, "bytes": 12, "dtype": "float32", "shape": [1, 3]}
    with pytest.raises(ValueError):
        _read_chunk(bytes(12), {**spec, **change})
