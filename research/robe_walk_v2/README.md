# Walking tunic · study 01
[Grayscale plate, 1280 × 624](01.png) · right heel contact, single support, right toe clear, forward swing (0, 7, 18, 25 at 24 fps).
Based on main b33712c. The tunic is an interpretation of an everyday belted wool garment, not a dated reconstruction.
Build Google GNM Body 4.0 with the root README and tools/export_gnm.py, including the official license. No weights are bundled.
Run at the repo root with Blender 4.5.9 LTS and fresh output paths. Dimensions are in metres.
`blender -b --factory-startup --disable-autoexec -t 8 -P research/robe_walk_v2/drape.py -- wool.npz`
`blender -b --factory-startup --disable-autoexec -t 8 -P research/robe_walk_v2/plate.py -- wool.npz study.png`
The lower panels use Blender Cloth, body contact and self-collision. The joined upper panels and sash follow the rig. Inspect the sleeve caps before further work.
Code under [MIT](../../LICENSE). Body from [Google GNM](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781) under [Apache-2.0](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/LICENSE).
