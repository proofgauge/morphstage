> **Status: Work in Progress / Experimental (Not for Production Use)**
> This repository is an early, experimental prototype archived in progress. Garment generation and rendering quality are still under development and not intended for production use.

**Design & handoff notes (all requirements, known defects, next steps): [DESIGN_HANDOFF.md](DESIGN_HANDOFF.md)**

# morphstage

Parametric 3D human / character control and code-driven photoreal video and game-asset production.

Brand: **proofgauge**. License: **MIT**. Commercial-safe: no SMPL / SMPL-X, no copied GPL MakeHuman/MPFB2 code.

日本語版: [README.ja.md](README.ja.md)

## What it is

One JSON document, `morphstage.scene.v1`, drives both:

1. **Web 3D Studio** (`packages/studio`) — GNM Body morphs, posture and gait, wardrobe including unclad anatomical figures and classical drapery, church-art and art-history looks, camera, lighting, wind, rain, timeline, JSON I/O, GLB export
2. **Blender headless renderer** (`blender/morphstage_render.py`) — the same GNM character, Cycles CPU frames, MP4, GLB/FBX

The character mesh is Google GNM Body (Apache-2.0), exported without pickle. Clothing, hair, staff, and cane are generated on the morphed bind mesh and skinned to the anatomical rig.

## Quick start

```bash
# Export GNM assets once (official weights, pickle-free)
python3 tools/export_gnm.py

# Studio
npm --prefix packages/studio install
npm --prefix packages/studio run dev

# Production build
npm --prefix packages/studio run build

# Bake the GNM GLB
python3 tools/bake_assets.py --out assets/baked

# Photoreal or art-history render
blender -b -P blender/morphstage_render.py -- presets/studio_turntable.json --out out/turntable
blender -b -P blender/morphstage_render.py -- presets/church_fresco.json --out out/fresco --look fresco
```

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
