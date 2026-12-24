# Cloth resolution and collision-convergence comparison — NO-GO

This experiment extends the [actual Blender hem reference](blender-cloth-reference-20261225.md) recorded at fixed diagnostic commit `282ac20c65ccac93cebee82770b50de0599d8da0`. It does not replace or weaken any existing garment/body/material gate, change the main branch or add a production caller. The previous q8/c4 actual pulse over-stretched; this follow-up tests whether changing time-stepping and collision iterations alone can produce a safe, repeatable response.

![Measured time checkpoints and all-frame extrema](cloth-resolution-checkpoints-20261225.svg)

The plot uses **five actual measured checkpoints and separately identified true all-frame worst cases**. Dashed guides are not interpolated physical evidence. The underlying run checks every authored frame; the reproduction additionally emits per-frame scalar curves. The SVG contains scalars only, not derived model coordinates or imagery. XML syntax was verified; a read-only sandbox prevented converting the SVG to a raster for visual inspection. 

## Matched protocol

Blender 4.3.2; official fixed GNM pack and exact bd97 sources; single CPU-thread invocation with offline mode, no disk cloth cache, no additional dependency. Keep the previous identical authentic crop (400 vertices, 720 original triangles, source IDs 120–519, fixed material rest, actual skin 31,750 vertices/63,496 triangles, same real garment colliders). No changes to material coordinates, rest shape key, supported cut ring, mass, stiffness, damping, self-collision distances, body geometry, gravity, frame rate, force direction, or pulse strength/keys. Same real idle pose .36 s, same youtube_safe linen garment. The pre-posed strip remains safe at t=0, but the full pre-posed lower/belt pair previously failed; this **same bounded crop is not a full garment acceptance test**.

The [Blender 4.3 manual](https://docs.blender.org/manual/en/4.3/physics/cloth/settings/index.html) and its [4.3 API](https://docs.blender.org/api/4.3/bpy.types.ClothSettings.html) define Quality Steps as simulation steps per frame. The [collision API](https://docs.blender.org/api/4.4/bpy.types.ClothCollisionSettings.html) separately describes collision_quality as collision iterations. Both RNA properties were available and set on the actual installed 4.3.2 runtime. Changing quality from 8 to 16 at 24 fps doubles the nominal step rate (192→384/s, nominal 5.208→2.604 ms). This is a **nominal temporal-resolution parameter**, not proof of the exact adaptive internal time step or structural solver convergence. Raising collision_quality4→8 increases a separate **contact** iteration bound, not an independent structural linear-solver convergence control.

Run a bounded 2×2 setting comparison, with previous actual q8/c4 pulse as the baseline. Change only the declared parameters; the same authentic initial geometry is byte-checked at frame 1. 25 authored frames, 24 fps, 1 second. Pulse curve: 0 through .25 s, linear rise to 5 at .5 s, hold through .75 s, linear return to 0 at 1.0 s; actual field strengths verified each frame. The force unit is Blender's, not m/s or a claimed Morphstage normalized-force equivalent.

Predeclared three new pulse cells:

1. q16/c4: increase time-step density only.
2. q8/c8: increase collision iterations only.
3. q16/c8: both, to check interaction.

Select the lowest nominal steps×iterations passing pulse cell and test an independent zero-wind control and a full pulse replay at that identical setting. Both controls instantiate the same wind object, orientation and key times; flow remains 0. We cannot waive a no-wind failure merely to select a passing wind movie. Continue to check every authored frame regardless of five selected render snapshots. No production asset or raw output is transmitted.

## Actual every-frame results — 125 new authored frames tested

| Setting / arm | Nominal internal step | min edge ratio | max edge ratio | >1.08 edge-frame count | <.92 count | bounded material gate |
|---|---:|---:|---:|---:|---:|---|
| q8/c4 pulse (previous reference) | 5.208 ms | .993039 | **1.153365** | **5** | 0 | FAIL |
| q8/c8 pulse | 5.208 ms | .993039 | **1.153365** | **5** | 0 | FAIL |
| q16/c4 pulse | 2.604 ms | .993279 | 1.079710 | 0 | 0 | PASS (pulse only) |
| q16/c8 pulse | 2.604 ms | .993279 | 1.079710 | 0 | 0 | PASS (pulse only) |
| q16/c4 zero control | 2.604 ms | .993279 | **1.189571** | **1** | 0 | FAIL |
| q16/c4 pulse repeat | 2.604 ms | .993279 | 1.079710 | 0 | 0 | PASS (pulse only) |

All five newly run 25-frame sequences have body vertex / edge midpoint / triangle centre maximum penetration counts 0/0/0 and top cut ring max pin displacement 0. Minimum hem height remains ≥.130879 m. **These do not rescue the material failures.** Exact independent true edge lengths retained; no frame-dependent rest or source changes. The q16/c4 pulse's maximum is just .000290 below the upper limit; not a comfortable margin or proof at intermediate internal substeps.

| Worst actual edge | Author frame / seconds | original source IDs | edge type / material length | actual ratio | absolute stretch |
|---|---|---|---|---:|---:|
| q8/c8 pulse | 21 / .83333 | 503–504 | ring, row 12, 23.453 mm | 1.153365 | +3.597 mm |
| q16/c4 and q16/c8 pulse (and repeat) | 13 / .5 | 421–422 | ring, row 10, 24.538 mm | 1.079710 | +1.956 mm |
| q16/c4 zero | 17 / .66667 | 267–268 | ring, row 6, 13.994 mm | 1.189571 | +2.653 mm |

A zero control that appears fine at all five preview times nonetheless exceeds the material limit at frame 17. Never replace time-series checks with selected stills. The collision-iteration-only change reproduced the previous max and selected geometry/raster observations; at nominal q16, c4 and c8 reproduced the same measured extrema, selected checkpoints and rendered PNG hashes. This indicates increasing contact iteration count had no observed benefit in these particular body-clear strip trials; it does not prove broader solver equivalence, nor full vertex byte equality between different collision-quality settings.

The five runs took roughly 88.7, 44.7, 39.8, 25.5 and 34.9 seconds including body checks under varying concurrent machine load; times are not a controlled performance benchmark.

## Causality, motion shape and judgment

The matched q16/c4 independently repeated pulse has **0 mm maximum difference across all enabled vertices and all 25 frames**. Its first seven-frame prefix matches the new zero control (0 mm maximum difference with wind still off). Therefore observed differences after the pulse starts are not a frame-order false wind response.

| Time | q16 pulse vs zero hem RMS delta | Signed mean along wind | Earlier q8 pulse signed mean |
|---|---:|---:|---:|
| 0, .25 s | 0 mm | 0 mm | 0 mm |
| .5 s | 6.7613 mm | **−.1914 mm** | +.3874 mm |
| .75 s | 10.0603 mm | **−1.6611 mm** | +3.5577 mm |
| 1.0 s (field returns to zero) | 14.7532 mm | +5.3005 mm | +1.2341 mm |

The directional mean of this **bounded** hem is opposite to wind during the stronger part of the refined-step pulse, then positive as the pulse ends. It is causal, but fails the predeclared direction-consistent reference check and the matched zero material gate. Constrained cloth can move locally opposite to flow; the sign alone is not proof of physically invalid simulation. It is nonetheless insufficient to certify desirable wind response without visual equilibrium and calibrated textile dynamics. A longer decay/lag curve has not been measured. Smaller nominal step alone does not provide monotone material compliance or natural drape.

Mean hem displacement from initial (not pulse minus zero) at t=.25/.5/.75/1.0:
- q8 pulse: 10.14 / 10.41 / 10.72 / 10.93 mm.
- q16 pulse: 24.42 / 28.86 / 29.11 / 29.80 mm.
- q16 zero: 24.42 / 29.05 / 27.54 / 29.87 mm.

The substantial difference begins **before wind**, so it is not increased wind sensitivity; the changed temporal setting changes the gravity-only evolution. The response is reproducible, not demonstrably converged.

30 actual evaluated cloth-only CPU projection views (5 arms × 3 time snapshots × front/side) were rasterized privately in process. Montage shape 1000×1056×3, PNG SHA-256 `80c4eb122f0dc6a359bd6290d212780c2d2c7f4977322732b96ff9361598ab1b`. q8/c8 matches earlier q8/c4 pulse views; q16/c4, q16/c8 and pulse replay all match each other at those same views. q16 zero/pulse agree at t=0 and differ after onset. These are actual simulated-cloth projections, not a production render or visual quality pass. No raster was written, uploaded or viewed directly during the read-only run. Optional private local output is available for authorized independent visual review.

## Additional true material mesh audit

Independently measured on the identical original rest geometry, no additional cloth simulation:
- Ring edge min/median/max 10.765 / 38.139 / 159.401 mm; longitudinal 67.065 / 67.290 / 69.008 mm; diagonal 67.692 / 77.657 / 172.302 mm.
- Triangle-area/3 tributary area per vertex min/median/max 725.64 / 2393.60 / 6996.32 mm², a roughly 9.64× area span. The reference uses one uniform mass per vertex (existing provisional .18 kg/m² divided uniformly), yielding uniform mass / local area-proportional mass .408–3.930×.
- At q8 pulse's worst hem edge, endpoint uniform/local area-mass ratios 3.436 / 3.643. At q16 pulse's worst edge, 1.693 / 1.713. At q16 zero's worst short ring edge, .712 / 1.405 (strong imbalance between adjacent endpoints).
- These scalar observations explain why an actual area-aware material discretization is worth investigating; they do **not** establish causality for any specific failure or prove the garment can be sewn according to a different rest metric. Relative strain is retained as the gate, not replaced by small absolute displacement.

## Decision / next method

**NO-GO for material adoption.** The real pulse-only improvement is valuable; the full matched experiment demonstrates why more contact iterations or collecting attractive stills is insufficient. Do not loosen the ratio limit, reroute the force, change material rest every pose, or select only the favorable wind arm. User wants natural cloth under walking/route-relative air, not a static zero-motion pass.

A next well-founded experiment can retain genuinely identified material and use per-vertex tributary-area masses and area-consistent stretch/shear/bend compliance in the independent fixed-tick XPBD prototype. If comparing with Blender's uniform vertex mass, consider an audited near-equal-area discretization with true rest correspondence and fixed material area, not arbitrary remeshing/flattering the fit. Calibrate a physical textile model separately rather than merely iterating arbitrary settings. Continue exact fixed clock, matching zero/force, whole actual body and all underlying-layer/contact/coverage constraints on the **complete garment**, not this crop. Only after static every-frame constraints and natural direction/lag pass should body/route motion be introduced. Higher authored fps and/or internal contact substep observations remain required before claiming continuous safety between authored frames. Neither this isolated reference nor previous Blender probe is a real pose/route/Studio parity pass.

## Reproduction

Exact fixed lab checkout and official assets as in the previous reference. Existing installed Blender, no new package, no network, process-only cloth cache. The new source verifies fixed source blobs and material, and includes extra scalar per-frame and local-area diagnostics; numerical execution above used the same simulation/check logic with a subset of those reporting lines. The standalone area diagnostic was independently executed. The optional local PNG option was not executed in read-only environment. No GitHub CI, main, production code or assets changed.

```sh
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  blender -b --factory-startup --offline-mode --threads 1 \
    --python tools/diagnose_blender_cloth_resolution.py
```

Optional authorized local-only output: append `-- --local-render-dir /private/local/cloth-reference`, with existing private 0700 directory outside checkout. Exclusive 0600 PNG creation, no coordinate array export.
