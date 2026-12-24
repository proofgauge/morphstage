# Licensing

morphstage is MIT licensed. See `LICENSE`, `NOTICE`, and `THIRD_PARTY_NOTICES.md`.

## Commercial-safe rules

- No SMPL, SMPL-X, SMPL+H, STAR, or other MPI body models
- No copied MPFB2 / MakeHuman GPL program code
- Character mesh and identity basis come from Google GNM Body (Apache-2.0)
- Optional MakeHuman mesh *data* may be used only when the user supplies a CC0 pack
- Optional Anny mesh data may be used only when the user supplies Apache-2.0 assets

## GNM

Google's [Body guide](https://github.com/google/GNM/blob/main/gnm/shape/README_BODY.md)
and [official v4 model card](https://huggingface.co/google/gnm-v4) identify the Body
4.0 weights as Apache-2.0. The exporter pins the Body 4.0 SHA-256 published by
Google. It uses the existing default local GNM cache, or a separately supplied
`--weights /path/to/gnm_body.npz`, verifies the hash before opening the archive,
reads the template with pickle disabled, and uses the official local-file API.
It does **not** download weights automatically. Use only a trusted compatible
official GNM installation; the hash identifies weights, not the installed Python
code. No released body binaries are manufactured when weights are absent.

Supply the exact [upstream LICENSE](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/LICENSE)
from the pinned official source checkout using `--license-file /path/to/GNM/LICENSE`.
The exporter verifies its 12,823-byte Git blob identity
(`4a7b3523e1405d867e2fc65e3d58c3346b565236`) and copies the unmodified bytes
to both runtime packs, including the third-party MIT notice for Salvador
Medina's tongue component. Preserve the original LF bytes, not a line-ending
converted checkout. No extra license download is performed. The bake command
copies the companion file and this project's NOTICE beside the exported GLBs.
If the argument is omitted, the generated file is only an attribution
reminder; the manifest and bake diagnostic identify it as such, and it
must not be treated as a distribution-ready license. Preserve all applicable
notices and separately review the intended use before redistribution.
The checked-in metadata alone is not a complete runtime pack. The Blender and studio loaders reject missing or inconsistent
runtime files; re-export verified official weights instead of substituting
synthetic character assets.

## Optional downloads

`tools/fetch_assets.py` downloads Poly Haven HDRIs (CC0).

`tools/bake_assets.py` copies the exported GNM GLB by default. If you pass `--makehuman` or `--anny`, you are responsible for keeping the upstream notices listed in `NOTICE`.

## Brand

The project brand is **proofgauge**. Do not add personal names to redistributed builds.
