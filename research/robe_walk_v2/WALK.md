# Robe walk 02
[Matching clay study](02.png) · frames 0, 7, 18, 25 · 1280 × 624 · metres, Y up.
Follow the [first study](README.md) to export the licensed Google GNM Body 4.0 files locally.
Run from the repository root with Blender 4.5.9 LTS, CPU, fresh output paths.
`blender -b --factory-startup --disable-autoexec -t 8 -P research/robe_walk_v2/loom.py -- robe02.npz`
`blender -b --factory-startup --disable-autoexec -t 8 -P research/robe_walk_v2/study.py -- robe02.npz view02.png`
Two continuous quad panels share shoulder and side vertices. The open edges form the neck and armholes.
Gravity and contact settle the garment, then waist rows cinch before walking. The separate sash covers these rows.
This is a drape study. The last pose is not matched to the first for playback.
Code under [MIT](../../LICENSE). Google GNM under [Apache-2.0](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/LICENSE). No model files included.
