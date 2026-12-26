# Mantle over the worker's tunic

[04 · the finished tunic](04.png) · [05 · front, three-quarter and back](05.png) · [05 · intersections](05.csv)

Use Blender 4.5.9 LTS on CPU from the repository root. Prepare Google GNM Body 4.0 locally as in [the root guide](../../README.md). No body arrays or weights are in these studies. Use fresh output names. Code [MIT](../../LICENSE), GNM Body [Apache-2.0](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/LICENSE).

```sh
blender -b --factory-startup --disable-autoexec -t 10 --python-exit-code 1 -P research/robe_walk_v2/mantle.py -- still.npz --pose stand
blender -b --factory-startup --disable-autoexec -t 10 --python-exit-code 1 -P research/robe_walk_v2/robe.py -- still.npz under.npz
blender -b --factory-startup --disable-autoexec -t 10 --python-exit-code 1 -P research/robe_walk_v2/mantle.py -- wrap.npz --body still.npz --garment under.npz
blender -b --factory-startup --disable-autoexec -t 10 --python-exit-code 1 -P research/robe_walk_v2/mantle_check.py -- still.npz under.npz wrap.npz still.csv
blender -b --factory-startup --disable-autoexec -t 10 --python-exit-code 1 -P research/robe_walk_v2/studio.py -- still.npz under.npz still.png --outer wrap.npz --views
```

One 96 by 54 quad sheet runs from the left shoulder across the back, under the right arm and back over the left arm. The turn along row 12 forms the overfold. Three points support it near the shoulder. The right forearm opens slightly to pass outside the cloth. Fit the tunic again for that pose.

The 2.6 × 1.6 m dimensions describe the nominal rectangular pattern. This is a guided drape with gravity, damping, contact friction and springs measured on the gathered surface. A soft pull towards the dressed folds helps preserve the wrap. Flattening the simulated surface will not recover exact cut dimensions. The folds and contact envelope are specific to this worker. The overlap under his left arm remains relatively open.

For each source pose, the checker tests the mantle against the body and each inner part and counts self-intersections before adding thickness. It then tests the subdivided, thickened surfaces including the modeled edge cords. The counts measure crossing pairs at sampled poses. They do not measure fibre compression or continuous contact between frames.

## Walking with the mantle

[06 · matching phases](06.png) · [06 · two steps twice](06.mp4) · [06 · each displayed frame](06.csv)

Use the same setup as for 05 and FFmpeg with libx264. The plate uses poses 0, 7, 18 and 25 and the same camera as 04. The film is a three-quarter view with 28 source poses repeated twice at 24 fps. There is no duplicate pose between the cycles.

```sh
blender -b --factory-startup --disable-autoexec -t 10 --python-exit-code 1 -P research/robe_walk_v2/mantle.py -- stride.npz --pose worker
blender -b --factory-startup --disable-autoexec -t 10 --python-exit-code 1 -P research/robe_walk_v2/robe.py -- stride.npz tunic.npz --loop
blender -b --factory-startup --disable-autoexec -t 10 --python-exit-code 1 -P research/robe_walk_v2/mantle.py -- mantle.npz --body stride.npz --garment tunic.npz
blender -b --factory-startup --disable-autoexec -t 10 --python-exit-code 1 -P research/robe_walk_v2/mantle_check.py -- stride.npz tunic.npz mantle.npz walk.csv --repeat 2
blender -b --factory-startup --disable-autoexec -t 10 --python-exit-code 1 -P research/robe_walk_v2/studio.py -- stride.npz tunic.npz walk.png --outer mantle.npz
blender -b --factory-startup --disable-autoexec -t 10 --python-exit-code 1 -P research/robe_walk_v2/studio.py -- stride.npz tunic.npz walk.mp4 --outer mantle.npz --angle 46 --repeat 2
```

The lower corners receive motion from the two sides of the inner skirt. To estimate lag, take the maximum forward position of the shin vertices (dominant bone 57 or 61) and compare it to the peak mean forward position on the bottom four rows, columns 57–67 and 72–82 respectively. In this take, the right side peaked at 26 then 0 and the left at 10 then 14, counting from zero and wrapping after 27.

The last two columns in the CSV are the largest per-point reversal and the distance to the midpoint of adjacent poses in millimetres. Both include the loop boundary. The repeated half reuses the same geometry and the same counts.
