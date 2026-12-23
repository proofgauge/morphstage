from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bake_assets import bake_gnm  # noqa: E402


def test_bake_writes_gnm_glb(tmp_path: Path):
    bake_gnm(tmp_path)
    path = tmp_path / "gnm_body.glb"
    data = path.read_bytes()
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    assert magic == b"glTF"
    assert version == 2
    assert length == len(data)
    manifest = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["source"] == "google/GNM Body v4"
    assert manifest["license"] == "Apache-2.0"
