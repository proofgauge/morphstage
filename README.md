> **Status: Work in Progress / Experimental (Not for Production Use)**
> This repository is an early, experimental prototype archived in progress. Garment generation and rendering quality are still under development and not intended for production use.

**Design & handoff notes (all requirements, known defects, next steps): [DESIGN_HANDOFF.md](DESIGN_HANDOFF.md)** · [Reference quality gates](docs/reference-quality-gates.md)

# morphstage

Experimental parametric 3D human / character control for code-driven video and game-asset production.

Brand: **proofgauge**. Project code license: **MIT**. The design excludes SMPL / SMPL-X and copied GPL MakeHuman/MPFB2 code; third-party assets and intended uses still require their own rights checks.

日本語版: [README.ja.md](README.ja.md)

## What it is

One JSON document, `morphstage.scene.v1`, drives both:

1. **Web 3D Studio** (`packages/studio`) — GNM Body morphs, posture and gait, wardrobe including unclad anatomical figures and classical drapery, church-art and art-history looks, camera, lighting, wind, rain, timeline, JSON I/O, static body GLB export
2. **Blender headless renderer** (`blender/morphstage_render.py`) — the same GNM character, Cycles CPU frames, MP4, GLB/FBX scene snapshots

The intended character mesh is Google GNM Body (Apache-2.0), exported without pickle. Clothing, hair, staff, and cane are generated on the morphed bind mesh and skinned to the anatomical rig. The binary runtime asset pack is not committed, so a fresh clone cannot render the character until the pack has been exported locally. The studio shows this as loading or an actionable asset error, rather than a placeholder character or a ready viewport.

## Quick start

```bash
# After installing the official Google GNM checkout's requirements,
# make that checkout available on PYTHONPATH and provide the verified official weights.
python3 tools/export_gnm.py --weights /path/to/gnm_body.npz --license-file /path/to/GNM/LICENSE

# Studio
npm --prefix packages/studio install
npm --prefix packages/studio run dev

# Production build
npm --prefix packages/studio run build

# Copy the neutral GNM GLB and license into a baked asset directory
python3 tools/bake_assets.py --out assets/baked

# Experimental studio/art-history render
blender -b -P blender/morphstage_render.py -- presets/studio_turntable.json --out out/turntable
blender -b -P blender/morphstage_render.py -- presets/church_fresco.json --out out/fresco --look fresco
```

The export script expects an official [google/GNM](https://github.com/google/GNM)
checkout on the Python import path. On Linux/macOS, for example, use
`PYTHONPATH=/path/to/GNM python3 tools/export_gnm.py --weights /path/to/gnm_body.npz --license-file /path/to/GNM/LICENSE`; on Windows PowerShell,
set `$env:PYTHONPATH="C:\path\to\GNM"` then run `python tools/export_gnm.py --weights C:\\path\\to\\gnm_body.npz --license-file C:\\path\\to\\GNM\\LICENSE`.
Follow the upstream setup and licensing instructions before obtaining weights. The exporter verifies the official Body v4 weight digest locally and never downloads it automatically. See [GNM recovery and pack checks](docs/gnm-recovery.md), including the explicit missing-asset baseline, and [studio import fidelity](docs/studio-import-fidelity.md).
The default export writes `assets/gnm/` and copies the runtime files to
`packages/studio/public/gnm/`. Confirm `body.bin` and `parts.bin` are present
with `body.json` and `rig.json`; restart or rebuild the Studio if needed and use
**Retry GNM load**. The scene parameters and JSON import/export work even when
the character viewport and Play/GLB buttons are unavailable.

The browser **Export body GLB** button currently requests a download of the
static morphed body mesh, not a dressed character, rig, animation, or entire
scene. A download request is not confirmation that the file was saved. Use
JSON for editing/hand-off. The runtime pack's `gnm_body.glb` is a neutral
body mesh with editable morph targets but no connected glTF skeleton; baking
copies it rather than creating a posed/rigged character. Blender GLB/FBX exports
build a scene at its initial pose, not a baked character animation. See the
[GLB export contract](docs/glb-export.md) for the three distinct routes and
remaining interoperability checks.

[Studio reference observations and acceptance limits](docs/studio-quality.md)
document the missing assets, the known prototype issues, and the classical
drapery/material/light comparisons that still require rendered-frame review.

## Morphs, posture, gait

`weight`, `muscle`, `height`, `age`, `gender`, `shoulder`, `hip`, `belly`, `chest_volume`, `bust_size`, `pectoral_definition`, `ribcage_width`, `waist_hip_ratio`, `limb_length`, `posture_slouch`, `face_depth`, `brow_depth`, `nose_projection`, `cheek_prominence`, `jaw_sharpness`

Chest and torso sliders are bipolar around `0.5` and work on both male and female sculptural figures.

Posture: `lumbar_bend`, `thoracic_stoop`, `pelvic_tilt`, `knee_flex_l`, `knee_flex_r`

Gait: `limp_side`, `limp_bias`, `hip_drop`, `stride_compensation`, `cane_hand`

Clips include everyday motion, sleep and wake-up, prayer variations, `walk_cane`, and `limp`. Stage presentation can hide the figure and keep only its cast shadow, or render a backlit silhouette. See [docs/parameters.md](docs/parameters.md).

## Looks

Photoreal, écorché, marble, bronze, Byzantine icon and mosaic, church fresco, Gothic stained glass, sanguine, sfumato, Baroque tenebrism, ukiyo-e, impressionism, pointillism, watercolor, graphite and charcoal dessin, modern illustration.

See [docs/looks.md](docs/looks.md).

## Layout

```
schema/scene.schema.json     shared contract
schema/looks.json            art-history look principles
assets/gnm/                  exported GNM Body runtime pack
packages/studio/             Vite + React + Three.js studio
blender/morphstage_render.py headless bpy renderer
tools/                       GNM export + bake
presets/                     ready scene documents
docs/                        parameters, looks, Blender, licenses
```

## Tests

```bash
pip install -r requirements-dev.txt
python3 -m pytest tests -q
npm --prefix packages/studio test
npm --prefix packages/studio run build
```

## License

MIT. GNM Body is Apache-2.0. Third-party notices are in [NOTICE](NOTICE), [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), and [docs/licenses.md](docs/licenses.md).
