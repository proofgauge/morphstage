# Robe walk 03
[Two steps, twice](03.mp4) · [Four poses](03.png) · [Front three-quarter](03-front.png) · [Back](03-back.png) · [Per-frame measurements](03.csv)

The shot is a tracking view at 1280 × 720 and 24 fps. Faint floor joints are fixed in the walking world. Frames 0–27 repeat once, with the cut between frames 27 and 28. The four poses in every plate are 0, 7, 18 and 25.

The calf caught in the back fold during the first fitting. The second study restored hem tension and brought the upper panels under the same cloth solver. In motion, the biggest remaining discontinuity was the change of folds at the loop. Study 03 uses matching phases of three consecutive simulated cycles, relaxes the fabric around the armholes and preserves the turned lengths. It also eases the knee near extension, locates the real support patch during the foot roll, compensates for sole rounding during subdivision and brings the forearms inward at the ends of the swing. The sash and its short return still follow the waist.

Use the local GNM export described below and FFmpeg with libx264 on PATH. Run in this directory with fresh output names. The caches and the PNG frame directory stay local.

```sh
blender -b --factory-startup --disable-autoexec -t 12 --python-exit-code 1 -P motion.py -- walk-raw.npz
blender -b --factory-startup --disable-autoexec -t 8 --python-exit-code 1 -P motion.py -- finish walk-raw.npz walk-cycle.npz
blender -b --factory-startup --disable-autoexec -t 6 --python-exit-code 1 -P audit.py -- walk-cycle.npz phases.csv
blender -b --factory-startup --disable-autoexec -t 10 --python-exit-code 1 -P motion.py -- plate walk-cycle.npz side.png 21
blender -b --factory-startup --disable-autoexec -t 10 --python-exit-code 1 -P motion.py -- plate walk-cycle.npz front.png 58
blender -b --factory-startup --disable-autoexec -t 10 --python-exit-code 1 -P motion.py -- plate walk-cycle.npz rear.png -90
blender -b --factory-startup --disable-autoexec -t 14 --python-exit-code 1 -P motion.py -- movie walk-cycle.npz steps.mp4
```

The CSV uses millimetres. R and L refer to the wearer. Stance occupies local phases 0–16. Slip follows each lowest point to the next frame in world coordinates during support only. Render columns repeat this on the subdivided foot. Knee and hem track the forward joint position and the foremost point on the corresponding half of the hem in a tracking frame. Seam and opening measure the cloth paths before subdivision. The seam runs from the end of the neck slit to the shoulder end of the cuff.

Step is the largest vertex displacement to the next frame. Offset measures the largest departure from the midpoint of the neighbouring poses. Return is half the excess length of the two-frame path through this pose over the direct path. These include the wrap. Inspect the motion as well, since a genuine change of direction can also peak. Skin hits use surface intersections. Panel self-pairs are checked on the draped sheet before thickness. Finished skin hits include the subdivided garment, edges, sash, knot and return.

## Robe walk 02
[Matching clay study](02.png) · frames 0, 7, 18, 25 · 1280 × 624 · metres, Y up.
Follow the [first study](README.md) to export the licensed Google GNM Body 4.0 files locally.
Run from the repository root with Blender 4.5.9 LTS, CPU, fresh output paths.
`blender -b --factory-startup --disable-autoexec -t 8 -P research/robe_walk_v2/loom.py -- robe02.npz`
`blender -b --factory-startup --disable-autoexec -t 8 -P research/robe_walk_v2/study.py -- robe02.npz view02.png`
Two continuous quad panels share shoulder and side vertices. The open edges form the neck and armholes.
Gravity and contact settle the garment, then waist rows cinch before walking. The separate sash covers these rows.
This is a drape study. The last pose is not matched to the first for playback.
Code under [MIT](../../LICENSE). Google GNM under [Apache-2.0](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/LICENSE). No model files included.
