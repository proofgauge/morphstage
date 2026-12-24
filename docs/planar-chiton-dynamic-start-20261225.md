# Planar rectangular chiton dynamic start — NO-GO (2026-12-25)

The [separate planar pattern initialization](planar-chiton-initialization-20261225.md) passed all ten actual *static* gates. That valid, independent flat material is retained. This one limited gravity and wind-start comparison **fails** dynamic material integrity. The production renderer, existing solver, tests and main are unchanged.

## Fixed experiment

- Fixture `bd97aae1537e3a8d0f2148bd6bfaa051378fae8f`, official GNM digest `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`, exact independent initialization `e2777ef5e85adf0b88b69831d3458893a10e9e10`. Static ten-gate result reproduced exactly, including 8,324/8,388 actual normal rays. Fixed 800v/1,440 triangles and true 2D periodic rectangle material metric, original 40 exact cut supports; all other 760 free vertices (including inserted pleat midpoints). 1.140646868 m² and .205316436 kg unchanged. **3D placed fold curvature is not rest curvature.**
- Same area-mass solver experiment (not measured linen calibration): 2,240 membrane constraints, same 500 N/m; 1,440 metric bend triples with unwrapped flat curvature zero, smoothing 1e−6, same rigidity .00011968549358315485 J; new initial actual bend-gradient max finite-difference error 4.63e−6. Same normal drag factor 1, density 1.225 kg/m³, velocity damping .6/s, 0.25 friction proxy, gravity 9.81 m/s², fixed 120 Hz, eight iterations, original contact samples and actual body and garment BVHs. Same 2 m/s pulse direction 40° starts at .25 s. Two arms advance to .50 s only. No setting search, re-fitting, target removal or threshold relaxation.
- All internal states checked with same true edge limits [0.92, 1.08], and the additional strict initialization true-area checks (each face [.92,1.08], 0.1% total-area error, reported independently). All authored 24 fps frames checked with original V/E/F body samples and actual body/self/other triangle overlaps. All 21,611 old proxy and 8,388 initial confirmed normal-ray populations and five actual views fully evaluated at .25 shared prefix and .50 zero/pulse. Old proxy retained as independent gate. Continuous collision and equilibrium are **not** established/assumed.

## Actual measured result

| Check | Zero wind .25 s (also pulse exact shared prefix) | Zero wind .50 s | Pulse ramp .50 s |
|---|---:|---:|---:|
| Old proxy pokes (must zero) | 0 | 0 | 0 |
| Old proxy source retention | 99.338% | 99.038% | 99.209% |
| Prior actual normal ray retention (>=95%) | 8,384/8,388 (99.952%) | 8,378/8,388 (99.881%) | 8,194/8,388 (97.687%) |
| Every 5 view prior body pixel exposed | 0 | 0 | 0 |
| Body nearest sample min signed gap | 61.883 mm | 61.883 mm | 43.592 mm |
| Actual body/self/other triangles overlap; old body V/E/F failure | 0 | 0 | 0 |
| Body 8mm/other 6mm sample failures; cut support error | 0 | 0 | 0 |
| True edge ratio | **.611028–1.262880** | **.677901–1.026393** | **.687320–1.135793** |
| Compressed/extended true edges | 40/4 | 30/0 | 38/7 |
| True face area ratio | **.613679–1.264601** | **.679354–1.030810** | **.689456–1.138154** |
| True face areas outside 8% | 58 | 35 | 71 |
| Total true geometry/reference area | 1.000344 | .999715 | 1.003933 |

Both 61-state, 13-authored-frame arms failed true edge and extra area limits **at the first 1/120 s step**, long before wind; internal zero edge extrema .587042–1.331357, pulse .578906–1.331357. Internal face-area extrema .589272–1.332848 and .581285–1.332848 respectively. Body/other projected contacts zero in both arms; no actual overlap or old body sample failure in any authored frame. Original support error zero. At the three full checkpoints all 5,714 old-covered view pixels remain covered. Wind/no-wind actual state and velocities byte-identical through step 30; at .50 s pulse-minus-zero hem mean in wind direction **+23.064 mm**, RMS 25.690 mm (all free vertices RMS 20.493 mm). Causal wind response, not sufficient acceptance. There is no test of .50–1.0 s pulse hold/decay, walking, whole garment/Studio, or natural rendering. Depth-order private raster hash `50d5fd31f8cec060f9a2339026b3125fbb5c5bdc1e0663c569f0ea464942c144`. Root viewed the separate static private actual projection, not these dynamics.

## Why it fails before wind: exact stage trace

A separate **observer only** replay of the first five gravity steps used the identical material, bend and contact algorithms and verified all five observed final position/velocity arrays and contact counts exactly equal to unobserved step(). No separate coefficient or rest candidate. Initial actual material ring turning angles 16.638°–49.399°, median 41.392°, longitudinal turning 0°, true flat reference 0°. **The first failure is step 1, iteration 1, specifically the bend stage, not the preceding gravity prediction or edge projection and not body/cloth contact.**

That one bend projection created 131 failing edges (120 compression, 11 stretch), min .646671× and max 1.407574×. They are two neighboring true 5.753705 mm ring edges at new material row9/columns 62–64; neither endpoint is attached to the fixed cut supports. Their local initial maximum turn is 49.399°. The largest single bend correction was 3.769 mm (near top ring), while the complete bend stage moved a vertex as much as 5.460 mm. These are too large relative to the short true material spacing. Final first step still 179 compressed edges (min .783741×), and final step five 35 (min .608160× in float64 observer; dynamic float32 measurement .608162).

| Stage over 5 exact steps / 40 solver iterations | Newly failed edge events | Newly repaired edge events |
|---|---:|---:|
| Gravity prediction (includes prior velocity) | 138 | 186 |
| Edge projection | 332 | 572 |
| Bend projection | **358** | **35** |
| Actual contact and support | **0** | **0** |

This directly locates initial material failure in sequential bend relaxation of sharp gathered folds with short ring edges. It does not prove all later error is due solely to bending, nor establish calibrated physical linen stiffness. The material width/height and exact static setup are not the failed part and are retained; a future solver trial must not redefine flat curvature as the folded initial shape, add cloth, change old gates or tune many coefficients.

A plausible next root correction is a coupled material-constrained bending update: area-mass weighted proposal from the existing flat-reference bend energy, then constrain it to the tangent space of current true structural edge constraints, with nonlinear verification/line search against the original material limits. Another independent design option is a nearly uniform material-space remesh with the same two panels and barycentric exact support, spreading initial curvature without altering true rectangle dimensions. Either is a new candidate, **not** measured or adopted here. No more direct local skin-ray pull or arbitrary stiffness search.

## Reproduction and files

`tools/diagnose_planar_chiton_dynamic_start.py` imports the exact prior diagnostic path after checking its Git blob hash; original fixture source hashes and actual official manifest still verified. Run from the verified fixture checkout with both scripts in the same directory:

```sh
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  blender -b --factory-startup --offline-mode --threads 1 \
  --python tools/diagnose_planar_chiton_dynamic_start.py
```

The exact dynamic body was executed using the same checked initialization code in memory (read-only environment); the persisted loader checks its blob. For the instrumented first-five-step diagnosis run similarly `--python tools/diagnose_planar_chiton_bend_phase.py`. That script prints the scalar phase summary and all scalar trace records, performs no alternative run and exports no raw arrays. The saved [scalar evidence](planar-chiton-dynamic-start-results-20261225.json) contains both complete 26 authored-frame and three full-checkpoint records plus observer summary; its log output was bounded, no raw geometry stored. Optional dynamic coverage raster writes only to preauthorized existing private 0700 directory, exclusive file 0600, no export. Current source is a local diagnostic on real source, no main, CI, dependency or asset changes.
