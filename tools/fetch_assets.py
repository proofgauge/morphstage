#!/usr/bin/env python3
"""Fetch CC0 Poly Haven HDRIs for morphstage studio lighting when explicitly run."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import tempfile
import urllib.request
from pathlib import Path
from typing import BinaryIO, Callable
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_HDRIS = [
    "studio_small_09",
    "brown_photostudio_02",
    "photo_studio_loft_hall",
    "empty_warehouse_01",
]
API = "https://api.polyhaven.com/files/{slug}"
API_HOST = "api.polyhaven.com"
DOWNLOAD_HOST = "dl.polyhaven.org"
DOWNLOAD_PREFIX = "/file/ph-assets/HDRIs/"
USER_AGENT = "proofgauge-morphstage/1.0 (+https://github.com/proofgauge/morphstage)"
MAX_METADATA = 1024 * 1024
MAX_HDRI_BYTES = 512 * 1024 * 1024
CHUNK_BYTES = 1024 * 1024
RESOLUTIONS = ("1k", "2k", "4k")


def _check_url(url: str, host: str, prefix: str) -> None:
    if not isinstance(url, str) or any(character.isspace() or ord(character) < 32 for character in url):
        raise ValueError("Invalid Poly Haven URL")
    parsed = urlsplit(url)
    path = unquote(parsed.path)
    if (
        parsed.scheme != "https" or parsed.hostname != host
        or parsed.port not in (None, 443) or parsed.username is not None or parsed.password is not None
        or parsed.fragment or parsed.query or not path.startswith(prefix)
        or "\\" in path or "%" in path or any(part in (".", "..") for part in path.split("/"))
        or any(ord(character) < 32 for character in path)
    ):
        raise ValueError("Refusing URL outside the expected Poly Haven HTTPS origin and path")


class _OriginRedirect(urllib.request.HTTPRedirectHandler):
    def __init__(self, host: str, prefix: str):
        super().__init__()
        self.host = host
        self.prefix = prefix

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Validate each hop before urllib makes the next request.
        _check_url(newurl, self.host, self.prefix)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _open(url: str, host: str, prefix: str, timeout: int):
    _check_url(url, host, prefix)
    opener = urllib.request.build_opener(_OriginRedirect(host, prefix))
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    response = opener.open(request, timeout=timeout)
    try:
        _check_url(response.geturl(), host, prefix)
    except ValueError:
        response.close()
        raise
    return response


def fetch_json(url: str) -> dict:
    with _open(url, API_HOST, "/files/", 60) as response:
        raw = response.read(MAX_METADATA + 1)
    if len(raw) > MAX_METADATA:
        raise ValueError("Poly Haven metadata is too large")
    metadata = json.loads(raw.decode("utf-8"))
    if not isinstance(metadata, dict):
        raise ValueError("Invalid Poly Haven metadata")
    return metadata


def _check_destination(dest: Path) -> None:
    if dest.is_symlink() or (dest.exists() and not dest.is_file()):
        raise ValueError("Poly Haven output must be a regular file, not a symlink or directory")


def _staged_write(dest: Path, write: Callable[[BinaryIO], None]) -> None:
    _check_destination(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", dir=dest.parent, prefix=f".{dest.name}.", suffix=".part", delete=False
        ) as handle:
            temp_path = Path(handle.name)
            write(handle)
        _check_destination(dest)
        temp_path.replace(dest)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def download(
    url: str, dest: Path, *, expected_size: int | None = None, expected_md5: str | None = None
) -> None:
    # The official API supplies size and MD5. MD5 here checks transfer
    # consistency against that HTTPS metadata, not independent authenticity.
    _check_url(url, DOWNLOAD_HOST, DOWNLOAD_PREFIX)
    if (
        type(expected_size) is not int or not 0 < expected_size <= MAX_HDRI_BYTES
        or not isinstance(expected_md5, str) or not re.fullmatch(r"[0-9a-fA-F]{32}", expected_md5)
    ):
        raise ValueError("Missing or invalid Poly Haven file size or checksum")

    def write(handle: BinaryIO) -> None:
        checksum = hashlib.md5(usedforsecurity=False)
        received = 0
        with _open(url, DOWNLOAD_HOST, DOWNLOAD_PREFIX, 120) as response:
            while True:
                chunk = response.read(CHUNK_BYTES)
                if not chunk:
                    break
                received += len(chunk)
                if received > expected_size:
                    raise ValueError("Poly Haven download exceeds its declared size")
                checksum.update(chunk)
                handle.write(chunk)
        if received != expected_size or checksum.hexdigest() != expected_md5.lower():
            raise ValueError("Poly Haven download size or checksum mismatch; output was not replaced")

    _staged_write(Path(dest), write)


def fetch_hdri(slug: str, out_dir: Path, resolution: str) -> Path:
    if not isinstance(slug, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", slug):
        raise ValueError("Invalid Poly Haven asset slug")
    if resolution not in RESOLUTIONS:
        raise ValueError("Unsupported HDRI resolution")
    out_dir = Path(out_dir)
    license_note = out_dir / "LICENSE_CC0.txt"
    _check_destination(license_note)
    meta = fetch_json(API.format(slug=slug))
    hdri = meta.get("hdri")
    if not isinstance(hdri, dict):
        raise ValueError(f"No HDRI resolutions for {slug}")
    actual = next((name for name in (resolution, "1k", "2k") if hdri.get(name)), None)
    if actual is None or not isinstance(hdri[actual], dict):
        raise ValueError(f"No HDRI resolutions for {slug}")
    chosen = hdri[actual]
    kind = "hdr" if chosen.get("hdr") else "exr"
    file_info = chosen.get(kind)
    if not isinstance(file_info, dict) or not isinstance(file_info.get("url"), str):
        raise ValueError(f"No downloadable HDRI file for {slug}")
    url = file_info["url"]
    _check_url(url, DOWNLOAD_HOST, DOWNLOAD_PREFIX)
    if not unquote(urlsplit(url).path).lower().endswith(f".{kind}"):
        raise ValueError("Poly Haven download format does not match its metadata")
    dest = out_dir / f"{slug}_{actual}.{kind}"
    if actual != resolution:
        print(f"Requested {resolution} unavailable; using {actual}.")
    print(f"Downloading {slug} -> {dest}")
    download(url, dest, expected_size=file_info.get("size"), expected_md5=file_info.get("md5"))

    def write_note(handle: BinaryIO) -> None:
        handle.write(
            b"Poly Haven HDRIs are published under CC0 1.0 Universal.\n"
            b"https://polyhaven.com/license\n"
        )

    _staged_write(license_note, write_note)
    return dest


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch CC0 Poly Haven HDRIs")
    parser.add_argument("--out", default=str(ROOT / "assets" / "hdri"))
    parser.add_argument("--resolution", default="1k", choices=RESOLUTIONS)
    parser.add_argument("--slug", action="append", dest="slugs")
    args = parser.parse_args()
    out_dir = Path(args.out)
    slugs = args.slugs or DEFAULT_HDRIS
    try:
        for slug in slugs:
            fetch_hdri(slug, out_dir, args.resolution)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"HDRI fetch failed: {exc}") from exc


if __name__ == "__main__":
    main()
