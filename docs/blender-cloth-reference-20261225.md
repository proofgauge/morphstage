# Blender CPU cloth reference on actual Greek chiton hem — bounded observation, NO-GO

This is an independent offline reference experiment, not production integration or a quality pass. It demonstrates genuine Blender cloth motion on an authentic material strip and a controlled response to a wind pulse. It also **fails the unchanged every-frame material strain gate**. No asset, real coordinate array, cache, or image is committed; an optional diagnostic image can be created exclusively in an authorized private local directory.

## Reference basis

* Blender's [cloth shape settings](https://docs.blender.org/manual/en/latest/physics/cloth/settings/shape.html) distinguish pinned points and a separately specified material rest shape, and describe how a dynamic mesh can recompute rest. Keep the material rest fixed; animate only supported target positions in a future dynamic test.
* Blender's [cloth collision settings](https://docs.blender.org/manual/en/5.3/physics/cloth/settings/collisions.html) and [physical properties](https://docs.blender.org/manual/en/latest/physics/cloth/settings/physical_properties.html) identify explicit collision and self-collision margins/quality plus stretch, compression, shear and bending parameters. [Cloth cache](https://docs.blender.org/manual/en/latest/physics/cloth/settings/cache.html) explains why simulation state needs a controlled frame interval and cache invalidation after changes.
* Macklin, Müller and Chentanez, [XPBD: Position-Based Simulation of Compliant Constrained Dynamics](https://matthias-research.github.io/pages/publications/XPBD.pdf), 2016, derives compliant position constraints that avoid the stiffness/iteration/time-step coupling of ordinary PBD. In a separate XPBD implementation, compliance is scaled to the fixed time step (alpha/dt²), but that does not itself guarantee collision, deterministic support motion, or historical appearance. Do **not** identify Blender's cloth implementation as XPBD or equate their material/force parameters.

The installed runtime was **Blender 4.3.2**, NumPy 2.2.4. The 4.3.2 RNA properties (including fixed rest shape key, dynamic-mesh flag, pin group, collision and cache) were checked directly in that runtime. No new packages, external scripts, downloads or paid compute. A separate runtime probe confirmed the published reproduction's explicit --offline-mode (online_access=False). The actual numeric trial ran in the restricted read-only lab; the published startup adds this offline assertion. Command uses a single Blender instance at a time with `--threads 1`. All cloth evaluation and projection were on CPU. Read-only lab startup/exit emitted temporary/config-directory write warnings; in-memory cloth evaluation completed, disk cloth cache was disabled, and no write workaround was attempted. The field's Blender dependency graph also emitted a rigid-body relation warning; actual sampled strength and resulting geometry were still recorded.

## Authentic source and bounded probe

Exact shape-only lab source `bd97aae1537e3a8d0f2148bd6bfaa051378fae8f` and official GNM source weights SHA-256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353` with the expected real pack counts. Ten relevant source blobs are verified. The scene is the original turntable preset with `greek_chiton`, `youtube_safe`, linen, idle at .36 s, no authored wind. Intercept only the downstream garment solver, keeping the genuine body pose/skin collision normals, source geometry, and material from the existing production builder. The inherited 40×13 chiton lower is 520 vertices/960 triangles. Its initial body vertex/edge/centre counts are 0 and true edge ratio .999998–1.000002. **The untouched full pre-posed lower/belt ordered pair has 628 pokes**, so it is not safe to call the full garment a starting pass.

For this small reference only, take full-width original free lower rows 3–12 (original vertex IDs 120–519), keeping exactly the 720 original triangles whose vertices all lie in the subset. This gives 400 vertices, with true material area 1.1406468 m² (no retriangulation or altered edge metric). The top cut ring 40 vertices is a controlled probe boundary, not a claim about the real garment's full waist support. Its initial height .73976–.74240 m lies below upper tunic min .82669 m and belt min .88141 m. The true original material data is a Blender rest shape key; actual pre-posed band is the Basis. `use_dynamic_mesh=False`. Pin only the original top cut boundary. All three contact samples check against the actual posed skin and its original collision normals.

The full authentic official skin part is compacted by source indices without removing triangles: 31,750 vertices and 63,496 triangles, verifying the original triangle index correspondence. Actual upper chiton, chiton_fold, belt, and both sandals are also static Blender collision objects, not approximated body shapes. Coordinate conversion is the existing Y-up to Blender Z-up rotation. No body is reconstructed or replaced. For the band, a provisional areal mass assumption of .18 kg/m² gives uniform mass .000513291 kg/vertex; this is **not measured historical linen**. Fix stretch/compression/shear stiffness 15, bending .5, tension/compression/shear damping 5, air damping 1, quality 8; Blender field/collision parameters are independent experimental units, not measured textile constants. Actual body collision remains checked by the unchanged Morphstage sampler. Collider thickness outer/inner .002 m; cloth distance .006 m, self collision distance .004 m, collision quality 4. These are solver inputs, not changes to the independent acceptance gate.

## Fair causal trial

Frame 1 means t=0. Run sequentially through frame 25, 24 fps (1.0 s), fixed material rest, gravity 9.81 m/s², static true body/garment colliders, no disk cache or random route seek. Both zero-repeat arms and pulse arm have the identical horizontal wind-effector object, orientation (40°), flow=0 and identical keyframe times. The zero arms have strength 0 throughout; pulse is 0 through frame 7 (.25 s), linear rise to 5 at frame 13 (.5 s), hold until frame 19 (.75 s), then linear to 0 at frame 25 (1.0 s). The field strength is **not** a claimed SI wind speed or equivalent to Morphstage normalized wind. Record actual evaluated strength at every frame. Recreate independent Blender scenes. Verify identical initial evaluated geometry before comparison.

The first two-arm exploratory trial was **invalid for causal comparison** because the control lacked the wind object and flow=1 in the pulse. It showed 30.88 mm maximum before wind onset despite strength zero. Do not use it as wind evidence. The corrected three-arm trial holds object creation, keys and flow fixed.

Inspect every frame, not merely stills. Obtain actual evaluated Blender mesh, keep original vertex indexing, measure true triangle edge ratios relative to original source rest (target [.92,1.08]), body vertices (old 1 mm test) and all edge midpoints and triangle centers (old zero penetration tests), pin max displacement and hem height. Report failed counts, not just means. A full garment pair/upper-body and self-intersection verifier beyond Blender's active collision setting is not included; crop is deliberately a bounded reference. No full path, moving body, leg lift, playback seek, Blender/Studio equivalence, or historical/artistic acceptance is claimed.

## Exact observed result

Three independent 25-frame sequences, **every one of 75 frames evaluated**.

| Full-frame material/body metric | Zero A | Zero B | Pulse |
|---|---:|---:|---:|
| Max body vertex/edge midpoint/centre penetration counts | 0/0/0 | 0/0/0 | 0/0/0 |
| Pinned boundary max movement (mm) | 0 | 0 | 0 |
| Minimum true edge ratio | .9926963 | .9926963 | .9930389 |
| Maximum true edge ratio | **1.0908543** | **1.0908543** | **1.1533647** |
| Edge-frame count >1.08 | **1** | **1** | **5** |
| Edge-frame count <.92 | 0 | 0 | 0 |
| Minimum hem height (m) | .1308858 | .1308858 | .1309253 |

All body samples and pin observations passed for this strip, but each arm fails strain. At only five sampled checkpoints the maximum of the first exploratory zero arm looked safe; full time-series sampling found its transient violation. Preserve the existing stricter strain condition rather than accepting five images.

Zero-repeat and pulse-prefix maximum positional difference across the first seven frames: **0 mm**. Zero A/B sampled hem differences at t=0/.25/.5/.75/1.0 are all 0. The pulse vs mean zero control differs after ramp onset:

| Time | Actual pulse strength | Hem RMS difference (mm) | Signed mean along wind (mm) |
|---|---:|---:|---:|
| 0 | 0 | 0 | 0 |
| .25 | 0 | 0 | 0 |
| .5 | 5 | 1.97842 | +.38737 |
| .75 | 5 | 9.69625 | +3.55766 |
| 1.0 | 0 | 8.26160 | +1.23407 |

This is limited causal evidence of a direction-consistent response and remaining motion after the field returns to zero. It is not a complete decay/hysteresis measurement, does not verify relative wind from walking, and is not yet visually significant. Entire mesh maximum motion from initial is 43.84 mm in zero and 41.41 mm in pulse. Elapsed times including independent contact checks and concurrent lab load were approximately 53/50/107 s; these are not isolated performance benchmarks.

An actual CPU diagnostic raster of simulated cloth alone was generated in process using the existing projection helper: 3 arms × frames 1/13/25 × front/side, 18 actual views. Montage shape 600×1056×3, PNG SHA-256 `8466cb3faeaee05e4c1ef475ffd6d5da34ae67690f2d7b4c73dab82f6295793c`. Zero A/B all six view PNGs each identical. Initial pulse views identical to zero; later pulse views different. For example, front pixel counts at frames 1/13/25 zero 3260/3205/3200, pulse 3260/3221/3177. This proves raster generation of actual evaluated cloth, **not subjective rendered quality**. The read-only run did not write images or perform visual inspection; the optional local-only montage permits independent visual review in an authorized writable environment. No raw geometry/images are uploaded.

## Decision and next step

**NO-GO for adoption**, valuable independent physical reference. The crop is actual existing material and genuine body triangles, unlike a synthetic poke-free strip; the causal response only appears when the comparison is truly matched. Even a standard cloth solver is insufficient if it transiently over-stretches fabric. Do not weaken the full real pair or material gates based on a bare CPU projection.

For a future moving-body reference, maintain the fixed rest shape key and fixed authored clock, deform actual body/inner cloth colliders at each canonical tick, and move only the true support pin targets. Use the same route velocity and relative wind vector per tick in the production solver and the diagnostic field direction/calibrated forcing; do not equate Blender's arbitrary strength to normalized wind. Compare complete frame trajectories, all body/layer/source coverage/strain gates, pin error, impulse onset/lag, and eventual decay against independent control and repeated runs. Establish a safe static/short clip first; never jump to a full route or claim Blender/Studio parity. The XPBD reference motivates fixed material constraints and compliance; it does not waive actual contact.

## Reproduction

Run from the exact checkout with its previously verified official asset pack; no disk bake or output path by default.

```sh
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  blender -b --factory-startup --offline-mode --threads 1 \
    --python tools/diagnose_blender_cloth_reference.py
```

If explicitly authorized on a writable local machine, use a pre-created 0700 directory **outside** the checkout:

```sh
# Same command, add:
-- --local-render-dir /private/local/cloth-reference
```

An optional PNG is written only with exclusive 0600 creation. This output option was not executed in the read-only lab. Never share the private output without permission. The script additionally verifies source identities and offers scalar summaries; those checks do not substitute for an actual run.
