#!/usr/bin/env python3
"""Fetch CC0 Poly Haven HDRIs for morphstage studio lighting."""

from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_HDRIS = [
    "studio_small_09",
    "brown_photostudio_02",
    "photo_studio_loft_hall",
    "empty_warehouse_01",
]
API = "https://api.polyhaven.com/files/{slug}"


def fetch_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=120) as response:
        dest.write_bytes(response.read())


def fetch_hdri(slug: str, out_dir: Path, resolution: str) -> Path:
    meta = fetch_json(API.format(slug=slug))
    hdri = meta.get("hdri") or {}
    chosen = hdri.get(resolution) or hdri.get("1k") or hdri.get("2k")
    if not chosen:
        raise RuntimeError(f"No HDRI resolutions for {slug}")
    file_info = chosen.get("hdr") or chosen.get("exr")
    if not file_info or "url" not in file_info:
        raise RuntimeError(f"No downloadable HDRI file for {slug}")
    suffix = ".hdr" if "hdr" in chosen else ".exr"
    dest = out_dir / f"{slug}_{resolution}{suffix}"
    print(f"Downloading {slug} -> {dest}")
    download(file_info["url"], dest)
    license_note = out_dir / "LICENSE_CC0.txt"
    license_note.write_text(
        "Poly Haven HDRIs are published under CC0 1.0 Universal.\n"
        "https://polyhaven.com/license\n",
        encoding="utf-8",
    )
    return dest


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch CC0 Poly Haven HDRIs")
    parser.add_argument("--out", default=str(ROOT / "assets" / "hdri"))
    parser.add_argument("--resolution", default="1k", choices=["1k", "2k", "4k"])
    parser.add_argument("--slug", action="append", dest="slugs")
    args = parser.parse_args()
    out_dir = Path(args.out)
    slugs = args.slugs or DEFAULT_HDRIS
    for slug in slugs:
        fetch_hdri(slug, out_dir, args.resolution)


if __name__ == "__main__":
    main()
