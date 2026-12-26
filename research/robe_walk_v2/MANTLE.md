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
