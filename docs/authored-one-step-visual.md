# Private authored two-second one-step visual comparison (HOLD)

This is not a real human video, a source-motion reconstruction, approved
natural animation or production actor. Compare the old authored knee proxy
with the source-localized candidate in [knee-corrective-locality.md](knee-corrective-locality.md).
No additional pose or route correction was introduced. The existing
one-step diagnostic accepts an optional bounded in-process display callback
only; without a callback it retains the same earlier numeric behavior.

Both meshes at every time use the **same previous one-step IK/FK solution**,
identity upper skeleton and exact same weights, morph state, root, route,
world anchors, animation clock, pose-corrective scalar weights and fixed
camera. Only the two source-authored corrective arrays differ. No planting,
IK fitting, mesh editing or post-skin shift occurs in the display callback.

Dry-run from 2026-12-25 JST on verified official GNM:

- Exactly 25 authored sample instants, ticks 0, 10, …, 240 at 120 Hz source
  test clock. These correspond to actual 12 Hz still samples from 0 s to
  2.0 s inclusive. 50 evaluated full 37,105-vertex meshes (25 × old/new).
- Vertex position bytes outside changed corrective rows exact at all
  50 meshes. Maximum full paired mesh position change 1.56255 mm.
- Fixed orthographic width 1.30 m, 840×960, camera eye X/Y/Z
  (2.8,1.25,2.5), aim (0,.48,.125), common FLOOR=0.012 m.
  Diagnostic lower body point projection extent X=0.53196 m,
  Y=0.51838 m, fits fixed view. All lighting and real geometry shadows
  identical. No camera tracking, distortion, retiming or pose modification.
- Dry-run time 39.99 s, CPU only, no actual rendering in this check.
  No visual judgment is made from the numerical result. Dynamic balance,
  upper body animation, toes, full gait and current cloth regression
  adoption remain HOLD.

## Private execution

With official local source on PYTHONPATH, same old verified runtime asset,
official GNM Body 4.0 weights, and Python environment with the already
available Blender bpy:

```
python -B tests/render_authored_one_step.py OLD_RUNTIME GNM_BODY_NPZ
python -B tests/render_authored_one_step.py OLD_RUNTIME GNM_BODY_NPZ --out-dir EMPTY_PRIVATE_PATH --threads 2
```

Without --out-dir the script evaluates meshes in memory and prints only
aggregate evidence; no files are written. With explicit --out-dir, it
writes PNG stills only into that empty folder outside repository.
Optional --ticks restricts to a subset of fixed 12 Hz clock points. Cycles
CPU, 16 samples, denoising disabled for portable CPU diagnostic. Common
camera, common light, no audio. Render and evaluate actual output locally;
never publish licensed source-derived assets or raw pose/mesh data here.

If making a 2.0 s preview video, use the 24 stills named with prefix
000…023 at exactly 12 fps (ticks 0–230 cover [0,2)); prefix 024 is the
separate exact t=2 endpoint still. Do not change timeline, interpolate,
or append the endpoint as a 25th video frame then claim 2.0 s.

The display entry itself does not accept a natural step; the root still
lies outside the support region in the simple geometric diagnostic,
and no physical COM/pressure data exists.
