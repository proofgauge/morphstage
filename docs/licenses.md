# Licensing

morphstage is MIT licensed. See `LICENSE`, `NOTICE`, and `THIRD_PARTY_NOTICES.md`.

## Commercial-safe rules

- No SMPL, SMPL-X, SMPL+H, STAR, or other MPI body models
- No copied MPFB2 / MakeHuman GPL program code
- Character mesh and identity basis come from Google GNM Body (Apache-2.0)
- Optional MakeHuman mesh *data* may be used only when the user supplies a CC0 pack
- Optional Anny mesh data may be used only when the user supplies Apache-2.0 assets

## GNM

`tools/export_gnm.py` reads official GNM weights with pickle disabled and writes the runtime pack under `assets/gnm/`. Redistributions must keep the Apache-2.0 notice in `assets/gnm/LICENSE.GNM.txt`.

## Optional downloads

`tools/fetch_assets.py` downloads Poly Haven HDRIs (CC0).

`tools/bake_assets.py` copies the exported GNM GLB by default. If you pass `--makehuman` or `--anny`, you are responsible for keeping the upstream notices listed in `NOTICE`.

## Brand

The project brand is **proofgauge**. Do not add personal names to redistributed builds.
