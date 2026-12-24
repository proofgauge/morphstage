"""Offline license-only regression tests; no replacement body mesh is generated."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import bake_assets  # noqa: E402
import export_gnm  # noqa: E402
import gnm_license  # noqa: E402


def _pin_fixture(monkeypatch, data: bytes) -> None:
    # The synthetic bytes test the identity check only. Never write a substitute
    # license into a real runtime pack or change the production constants.
    digest = hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data, usedforsecurity=False).hexdigest()
    monkeypatch.setattr(gnm_license, "GNM_LICENSE_BYTES", len(data))
    monkeypatch.setattr(gnm_license, "GNM_LICENSE_BLOB_SHA1", digest)


def test_omitted_license_is_only_a_reminder() -> None:
    data = gnm_license.select_export_license()
    assert data == gnm_license.REMINDER
    assert gnm_license.license_metadata(data) == {
        "licenseFile": gnm_license.LICENSE_NAME, "licenseStatus": "attribution-reminder-only",
    }


def test_exact_local_license_bytes_are_verified_and_preserved(tmp_path, monkeypatch) -> None:
    data = b"Pinned license verification fixture.\nThird-party notice fixture.\n"
    _pin_fixture(monkeypatch, data)
    path = tmp_path / "LICENSE"
    path.write_bytes(data)
    assert gnm_license.select_export_license(path) == data
    assert gnm_license.read_bundled_license(path) == data
    metadata = gnm_license.license_metadata(data)
    assert metadata["licenseStatus"] == "upstream-license-verified"
    assert metadata["licenseSourceRevision"] == gnm_license.GNM_SOURCE_REVISION
    assert metadata["licenseSourceBlobSha1"] == gnm_license.GNM_LICENSE_BLOB_SHA1


@pytest.mark.parametrize("data", [b"", b"altered", b"pinned\r\n", b"pinned!"])
def test_wrong_or_line_ending_converted_license_is_rejected(tmp_path, monkeypatch, data) -> None:
    _pin_fixture(monkeypatch, b"pinned\n")
    path = tmp_path / "LICENSE"
    path.write_bytes(data)
    with pytest.raises(SystemExit, match="GNM license|GNM LICENSE"):
        gnm_license.select_export_license(path)


def test_missing_license_stops_export_before_loading_weights_or_writing(tmp_path, monkeypatch) -> None:
    def forbidden(*_args, **_kwargs):
        pytest.fail("Invalid explicitly supplied license permitted model loading")
    monkeypatch.setattr(export_gnm, "_load_gnm", forbidden)
    target = tmp_path / "out"
    with pytest.raises(SystemExit, match="missing"):
        export_gnm.export(target, license_file=tmp_path / "missing-LICENSE")
    assert not target.exists()


def test_legacy_reminder_line_endings_are_preserved_but_not_certified(tmp_path) -> None:
    data = gnm_license._LEGACY_REMINDER.replace(b"\n", b"\r\n")
    path = tmp_path / "LICENSE"
    path.write_bytes(data)
    assert gnm_license.read_bundled_license(path) == data
    assert gnm_license.license_metadata(data)["licenseStatus"] == "attribution-reminder-only"


def test_license_symlink_is_rejected(tmp_path) -> None:
    source = tmp_path / "fixture"
    source.write_bytes(gnm_license.REMINDER)
    alias = tmp_path / "LICENSE"
    try:
        alias.symlink_to(source)
    except OSError:
        pytest.skip("symlinks unavailable in this test environment")
    with pytest.raises(SystemExit, match="not a regular file"):
        gnm_license.read_bundled_license(alias)


@pytest.mark.parametrize("full", [False, True])
def test_bake_includes_license_bytes_and_notice_without_certifying_reminder(tmp_path, monkeypatch, capsys, full) -> None:
    # This test mocks all mesh and notice copies; it exercises only the
    # companion LICENSE handling, metadata and warning. No GLB is generated.
    glb = tmp_path / "no-mesh-fixture"
    glb.touch()
    monkeypatch.setattr(bake_assets, "GNM_GLB", glb)
    data = b"Mocked complete license fixture.\n" if full else gnm_license.REMINDER
    if full:
        _pin_fixture(monkeypatch, data)
    (tmp_path / gnm_license.LICENSE_NAME).write_bytes(data)
    copies = []
    monkeypatch.setattr(bake_assets.shutil, "copy2", lambda source, target: copies.append((source, target)))
    out = tmp_path / "baked"
    bake_assets.bake_gnm(out)
    assert (out / gnm_license.LICENSE_NAME).read_bytes() == data
    assert copies == [
        (glb, out / "gnm_body.glb"),
        (glb, out / "human_base.glb"),
        (ROOT / "NOTICE", out / "NOTICE"),
    ]
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["licenseFile"] == gnm_license.LICENSE_NAME
    assert manifest["noticeFile"] == "NOTICE"
    assert (manifest["licenseStatus"] == "upstream-license-verified") == full
    assert ("before redistribution" in capsys.readouterr().out) == (not full)


@pytest.mark.parametrize("missing", [True, False])
def test_bake_rejects_missing_unknown_license_before_mesh_copies(tmp_path, monkeypatch, missing) -> None:
    glb = tmp_path / "no-mesh-fixture"
    glb.touch()
    monkeypatch.setattr(bake_assets, "GNM_GLB", glb)
    if not missing:
        (tmp_path / gnm_license.LICENSE_NAME).write_bytes(b"unrecognized text")
    monkeypatch.setattr(bake_assets.shutil, "copy2", lambda *_args: pytest.fail("Invalid license allowed a GLB copy"))
    out = tmp_path / "baked"
    with pytest.raises(SystemExit, match="GNM license"):
        bake_assets.bake_gnm(out)
    assert not out.exists()
