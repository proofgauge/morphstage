# Blender headless renderer

morphstage ships a plain CLI script. It is not a Blender add-on and does not import GPL MPFB2 code.

## Requirements

- Blender 3.6+ or 4.x on `PATH`
- FFmpeg, only when `render.format` is `mp4`
- Exported GNM pack in `assets/gnm/` (`python3 tools/export_gnm.py`)

## Command

```bash
blender -b -P blender/morphstage_render.py -- presets/studio_turntable.json --out out/turntable
blender -b -P blender/morphstage_render.py -- presets/elderly_cane_walk.json --out out/cane --look photoreal
blender -b -P blender/morphstage_render.py -- presets/church_fresco.json --out out/fresco --look fresco
blender -b -P blender/morphstage_render.py -- presets/moonlit_night.json --out out/moonlit --export-passes
blender -b -P blender/morphstage_render.py -- presets/shadow_only.json --out out/shadow
blender -b -P blender/morphstage_render.py -- presets/backlit_silhouette.json --out out/silhouette
```

Useful flags:

- `--look` override the scene look, including church-art presets
- `--skip-render` build the scene and export GLB without writing frames
- `--glb` legacy argument, currently accepted but not used; the renderer always builds from the exported GNM runtime pack
- `--export-passes` write `depth_####.png`, `normal_####.png`, `mask_####.png`, `rgba_####.png`, and `shadow_####.png` for framekit
- `--fps 4|8|12` render an animatic; `--final-fps 24|30|60` conforms that sequence to full frame rate
- `--background plate.png` composite onto a photo or the first frame of a video, matching plate colour and exposure

## Pipeline

1. Validate `morphstage.scene.v1`
2. Load the GNM Body runtime pack
3. Apply morphs, posture, gait, and the selected clip
4. Build wardrobe, hair, staff or cane, wind, and wetness. `none` and `anatomical_figure` leave the body unclad. Classical drapes honor `hem_length`, `fold_depth`, fabric, and `modesty_mode`
5. Assign look materials or render then stylize
6. Build lighting from the preset, sun azimuth/elevation/Kelvin, exposure, shadow lift, key-to-fill, look key, and optional HDRI
7. Create a camera with focal length and DOF
8. Render a PNG sequence with Cycles CPU (or Eevee), encode MP4, or export a GLB/FBX snapshot of the initial scene

## Axis convention

The studio and GNM pack use Y-up, face +Z. The Blender builder converts vertices to Z-up: `(x, y, z) -> (x, -z, y)`.

## Scene snapshot for interchange

```bash
blender -b -P blender/morphstage_render.py -- presets/hoodie_game_export.json --out out/game --skip-render
```

`--skip-render` exports the scene just after construction at time zero. The
renderer evaluates the body's and wardrobe's vertices itself; it does not build
Blender armature/shape-key or character-animation tracks for these exports.
The GLB/FBX output is not a ready-to-animate game character. See the
[GLB export contract](glb-export.md) for the separate browser and runtime-pack paths.
