"""Mock-only Poly Haven download integrity, origin and destination tests."""

from __future__ import annotations

import hashlib
import io
import json
import sys
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import fetch_assets as fetch  # noqa: E402

URL = "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/test_plate_1k.hdr"
META_URL = "https://api.polyhaven.com/files/test_plate"
PAYLOAD = b"synthetic download parser fixture"
MD5 = hashlib.md5(PAYLOAD, usedforsecurity=False).hexdigest()


class Response(io.BytesIO):
    def __init__(self, payload: bytes, url: str):
        super().__init__(payload)
        self.url = url
        self.read_sizes = []

    def read(self, size: int = -1):
        self.read_sizes.append(size)
        assert 0 < size <= fetch.MAX_METADATA + 1
        return super().read(size)

    def geturl(self):
        return self.url


def _assert_no_stage(root: Path) -> None:
    assert not list(root.glob(".*.part"))


def test_official_mock_fetch_verifies_bytes_headers_and_actual_resolution(tmp_path, monkeypatch):
    # API offers only 1k; asking for 4k must not label the result as 4k.
    metadata = {"hdri": {"1k": {"hdr": {"url": URL, "size": len(PAYLOAD), "md5": MD5}}}}
    requests = []
    responses = [
        Response(json.dumps(metadata).encode(), META_URL),
        Response(PAYLOAD, URL),
    ]
    handlers = []

    class Opener:
        def open(self, request, timeout):
            requests.append((request.full_url, dict(request.header_items()), timeout))
            return responses[len(requests) - 1]

    def fake_opener(handler):
        handlers.append(handler)
        return Opener()

    monkeypatch.setattr(fetch.urllib.request, "build_opener", fake_opener)
    dest = fetch.fetch_hdri("test_plate", tmp_path, "4k")
    assert dest.name == "test_plate_1k.hdr"
    assert dest.read_bytes() == PAYLOAD
    assert "Poly Haven" in (tmp_path / "LICENSE_CC0.txt").read_text()
    assert [url for url, _, _ in requests] == [META_URL, URL]
    for _, headers, _ in requests:
        assert dict((name.lower(), value) for name, value in headers.items())["user-agent"] == fetch.USER_AGENT
    assert [handler.host for handler in handlers] == [fetch.API_HOST, fetch.DOWNLOAD_HOST]
    assert responses[0].read_sizes == [fetch.MAX_METADATA + 1]
    assert responses[1].read_sizes and set(responses[1].read_sizes) == {fetch.CHUNK_BYTES}
    assert all(response.closed for response in responses)
    _assert_no_stage(tmp_path)


@pytest.mark.parametrize("payload", [PAYLOAD[:-1], PAYLOAD + b"x", b"x" * len(PAYLOAD)])
def test_wrong_download_size_or_checksum_preserves_old_file(tmp_path, monkeypatch, payload):
    dest = tmp_path / "old.hdr"
    dest.write_bytes(b"previous asset")
    response = Response(payload, URL)
    monkeypatch.setattr(fetch, "_open", lambda *_args: response)
    with pytest.raises(ValueError, match="size|checksum"):
        fetch.download(URL, dest, expected_size=len(PAYLOAD), expected_md5=MD5)
    assert dest.read_bytes() == b"previous asset"
    assert response.closed
    _assert_no_stage(tmp_path)


def test_interrupted_download_preserves_old_file(tmp_path, monkeypatch):
    class BrokenResponse(Response):
        def read(self, size):
            if self.read_sizes:
                raise OSError("mock connection interrupted")
            return super().read(size)

    dest = tmp_path / "old.hdr"
    dest.write_bytes(b"previous asset")
    response = BrokenResponse(PAYLOAD[:4], URL)
    monkeypatch.setattr(fetch, "_open", lambda *_args: response)
    with pytest.raises(OSError, match="interrupted"):
        fetch.download(URL, dest, expected_size=len(PAYLOAD), expected_md5=MD5)
    assert dest.read_bytes() == b"previous asset"
    assert response.closed
    _assert_no_stage(tmp_path)


def test_replace_failure_preserves_old_file(tmp_path, monkeypatch):
    dest = tmp_path / "old.hdr"
    dest.write_bytes(b"previous asset")
    response = Response(PAYLOAD, URL)
    monkeypatch.setattr(fetch, "_open", lambda *_args: response)

    def locked(stage, target):
        assert stage.read_bytes() == PAYLOAD and target == dest
        raise PermissionError("mock locked output")

    monkeypatch.setattr(Path, "replace", locked)
    with pytest.raises(PermissionError, match="locked output"):
        fetch.download(URL, dest, expected_size=len(PAYLOAD), expected_md5=MD5)
    assert dest.read_bytes() == b"previous asset"
    _assert_no_stage(tmp_path)


@pytest.mark.parametrize(("size", "digest"), [
    (None, MD5), (True, MD5), (-1, MD5), (fetch.MAX_HDRI_BYTES + 1, MD5),
    (len(PAYLOAD), None), (len(PAYLOAD), "invalid"),
])
def test_invalid_download_metadata_stops_before_network_or_output(tmp_path, monkeypatch, size, digest):
    def forbidden(*_args):
        pytest.fail("Invalid metadata reached a network call")

    monkeypatch.setattr(fetch, "_open", forbidden)
    dest = tmp_path / "new" / "plate.hdr"
    with pytest.raises(ValueError, match="size or checksum"):
        fetch.download(URL, dest, expected_size=size, expected_md5=digest)
    assert not dest.parent.exists()


@pytest.mark.parametrize("url", [
    "http://dl.polyhaven.org/file/ph-assets/HDRIs/test.hdr",
    "https://example.invalid/file/ph-assets/HDRIs/test.hdr",
    "https://dl.polyhaven.org:8443/file/ph-assets/HDRIs/test.hdr",
    "https://user@dl.polyhaven.org/file/ph-assets/HDRIs/test.hdr",
    "https://dl.polyhaven.org/unrelated/test.hdr",
    "https://dl.polyhaven.org/file/ph-assets/HDRIs/../test.hdr",
])
def test_noncanonical_download_urls_fail_before_network(tmp_path, monkeypatch, url):
    def forbidden(*_args):
        pytest.fail("Invalid URL reached a network call")

    monkeypatch.setattr(fetch, "_open", forbidden)
    dest = tmp_path / "new" / "plate.hdr"
    with pytest.raises(ValueError, match="Poly Haven"):
        fetch.download(url, dest, expected_size=len(PAYLOAD), expected_md5=MD5)
    assert not dest.parent.exists()


@pytest.mark.parametrize("slug", ["../plate", "a/b", "a\\b", "x?y", ""])
def test_unsafe_slug_rejected_before_metadata_call(tmp_path, monkeypatch, slug):
    def forbidden(*_args):
        pytest.fail("Unsafe slug reached metadata call")

    monkeypatch.setattr(fetch, "fetch_json", forbidden)
    with pytest.raises(ValueError, match="slug"):
        fetch.fetch_hdri(slug, tmp_path, "1k")
    assert not list(tmp_path.iterdir())


def test_redirect_guard_rejects_other_origin_before_following():
    handler = fetch._OriginRedirect(fetch.DOWNLOAD_HOST, fetch.DOWNLOAD_PREFIX)
    req = urllib.request.Request(URL)
    with pytest.raises(ValueError, match="Poly Haven"):
        handler.redirect_request(req, None, 302, "Found", {}, "https://example.invalid/asset.hdr")
    redirected = handler.redirect_request(req, None, 302, "Found", {}, URL)
    assert redirected.full_url == URL


def test_symlink_destination_is_not_written(tmp_path, monkeypatch):
    other = tmp_path / "other.hdr"
    other.write_bytes(b"other asset")
    dest = tmp_path / "plate.hdr"
    try:
        dest.symlink_to(other)
    except OSError:
        pytest.skip("Symlinks not available")

    def forbidden(*_args):
        pytest.fail("Invalid destination reached a network call")

    monkeypatch.setattr(fetch, "_open", forbidden)
    with pytest.raises(ValueError, match="symlink"):
        fetch.download(URL, dest, expected_size=len(PAYLOAD), expected_md5=MD5)
    assert dest.is_symlink() and other.read_bytes() == b"other asset"
    _assert_no_stage(tmp_path)


def test_metadata_size_is_bounded(monkeypatch):
    response = Response(b"x" * (fetch.MAX_METADATA + 1), META_URL)
    monkeypatch.setattr(fetch, "_open", lambda *_args: response)
    with pytest.raises(ValueError, match="metadata is too large"):
        fetch.fetch_json(META_URL)
    assert response.closed
