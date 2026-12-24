#!/usr/bin/env python3
"""Bake morphstage character assets from the exported Google GNM Body pack.

The default path copies the Apache-2.0 GNM Body GLB and writes a manifest.
Optional --makehuman / --anny inputs may supply CC0 or Apache-2.0 meshes.
This tool never imports GPL MPFB2 code and never touches SMPL / SMPL-X.
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

if __package__:
    from .gnm_license import LICENSE_NAME, is_official_license, license_metadata, read_bundled_license
else:
    from gnm_license import LICENSE_NAME, is_official_license, license_metadata, read_bundled_license

ROOT = Path(__file__).resolve().parents[1]
GNM_GLB = ROOT / "assets" / "gnm" / "gnm_body.glb"


def _reject_smpl(path: Path) -> None:
    lowered = str(path).lower()
    if "smpl" in lowered:
        raise SystemExit("Refusing SMPL / SMPL-X assets: those licenses are not commercial-safe.")


def bake_gnm(out_dir: Path) -> None:
    if not GNM_GLB.exists():
        raise SystemExit(f"Missing GNM export: {GNM_GLB}. Run tools/export_gnm.py first.")
    # Validate/read the companion file before touching any baked outputs.
    license_bytes = read_bundled_license(GNM_GLB.parent / LICENSE_NAME)
    out_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(GNM_GLB, out_dir / "gnm_body.glb")
    shutil.copy2(GNM_GLB, out_dir / "human_base.glb")
    (out_dir / LICENSE_NAME).write_bytes(license_bytes)
    shutil.copy2(ROOT / "NOTICE", out_dir / "NOTICE")
    if not is_official_license(license_bytes):
        print("Warning: baked GNM pack has only an attribution reminder; include the full official LICENSE before redistribution.")
    manifest = {
        "generator": "morphstage bake_assets",
        "license": "Apache-2.0",
        "source": "google/GNM Body v4",
        **license_metadata(license_bytes),
        "noticeFile": "NOTICE",
        "derivedBy": "morphstage: baked exported GNM geometry",
        "morphs": json.loads((ROOT / "schema" / "morphs.json").read_text(encoding="utf-8"))["morphs"],
        "outfits": json.loads((ROOT / "schema" / "morphs.json").read_text(encoding="utf-8"))["outfits"],
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Baked GNM assets to {out_dir}")


def bake_optional_pack(kind: str, source: Path, out_dir: Path) -> None:
    _reject_smpl(source)
    if not source.exists():
        raise SystemExit(f"{kind} source not found: {source}")
    copied = 0
    out_dir.mkdir(parents=True, exist_ok=True)
    for pattern in ("*.glb", "*.gltf", "*.obj"):
        for item in source.rglob(pattern):
            _reject_smpl(item)
            target = out_dir / item.name
            target.write_bytes(item.read_bytes())
            copied += 1
    if copied == 0:
        print(f"No mesh files found in {source}; writing GNM fallback.")
        bake_gnm(out_dir)
        return
    print(f"Copied {copied} {kind} mesh files into {out_dir}. Verify upstream CC0/Apache-2.0 notices.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Bake morphstage assets")
    parser.add_argument("--out", default=str(ROOT / "assets" / "baked"))
    parser.add_argument("--scene", default=None)
    parser.add_argument("--makehuman", default=None, help="Optional directory of CC0 MakeHuman mesh exports")
    parser.add_argument("--anny", default=None, help="Optional directory of Apache-2.0 Anny mesh exports")
    args = parser.parse_args()
    out_dir = Path(args.out)
    if args.makehuman:
        bake_optional_pack("MakeHuman CC0", Path(args.makehuman), out_dir)
        return
    if args.anny:
        bake_optional_pack("Anny Apache-2.0", Path(args.anny), out_dir)
        return
    bake_gnm(out_dir)


if __name__ == "__main__":
    main()
