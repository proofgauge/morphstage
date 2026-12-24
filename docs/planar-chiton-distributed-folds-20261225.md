# Distributed circular-arc folds on the identical rectangular material — static ten-gate PASS only (2026-12-25)

The prior [sharp pleat initialization](planar-chiton-initialization-20261225.md) passed all static gates but its [dynamic start](planar-chiton-dynamic-start-20261225.md) failed at the first curvature projection of 5.754 mm ring edges. Global tangent projection did preserve first-step material within bounds, but did not converge at the fixed linear budget and took 81 s per step. This new initial placement does **not** use that expensive solver, alter a material parameter, add cloth, or declare shaped folds as rest.

## A single different topology and placement of the same physical panels

Fixed fixture `bd97aae1537e3a8d0f2148bd6bfaa051378fae8f`, official GNM source weights digest `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`, same actual 0.36 s idle pose and modesty mode, Blender 4.3.2 CPU offline. Construction references are the same Met Greek Dress and the Costume Institute's side-sewn two rectangles, original Late Classical statues and Acropolis Museum description in the earlier initial diagnostic. No historical textile dimensions claimed. **Individual planar panel widths 1.041246358 and .836452024 m, height .607470763 m, area 1.140646868 m², mass .205316436 kg all identical.** All 40 original world cut-support coordinates exact, with new material assignments/sampling. Same genuine body and five other garment collision surfaces. This is not a complete ancient shoulder-fastened garment.

- Old shortest support distance dmin = 10.764811 mm. Allocate each panel's surplus material width only within its old support intervals d >= 2 dmin, proportional to those intervals' genuine support chord lengths. Three shorter intervals are one exact-length, unbent material edge; 37 longer intervals receive gathered material as new subdivided arcs. Each panel's width is unchanged separately, not merely the combined circumference. Use geometric mean of dmin and true longitudinal material step as target spacing (26.9553 mm). Never create a material subdivision shorter than dmin. New topology 960v/1,728 triangles/2,688 edges, true rest still periodic flat material with original two side seam positions and open hem/top.
- Each gathered interval is a polygonal circular arc with n equal true material edges, chord d and total material length l. Solve d/l = sin(theta/2)/(n sin(theta/(2n))) with a fixed monotone bisection and exact endpoints. This distributes curvature across long support intervals rather than placing a single sharp midpoint in every short interval. The initial 3D arcs do not define rest lengths: true edge lengths/areas come only from independent flat UV coordinates.
- Evaluate both arc directions (in/out) once, over each entire vertically extended strip, with true actual body/other-layer triangle overlap and sampled 8mm/6mm margins. All 40 intervals have an admissible state; the 37 curved intervals permit either sign; the three straight intervals have only one state. Select one sign cycle with dynamic programming minimizing existing flat-reference metric bend potential at the shared cut supports (same rigidity, true rest face-based area and metric h). Interior arc energy is sign-independent. Seam closure included, no coefficient sweep or skin-ray pin. Final chosen 16 inward, 21 outward, three straight. This optimizes initial static bending energy, not physical drape equilibrium.
- Chosen actual support transition energy .002052 J versus .014692 J if all eligible arcs bow outward, a reduction 86.03%. Initial support turn median 8.30°, max 36.62°. Full ring initial turn median 19.08°, max 42.49° (previous sharp gather median 41.39°, max 49.40°). New minimum ring edge 10.7648 mm rather than 5.7537 mm. Actual ring metric energy .0202791 J with flat rest. No new rest curvature.

## Actual static simultaneous gates

| Check | Previous sharp pattern initialization | Distributed pattern |
|---|---:|---:|
| Old entire proxy pokes = 0 | 0 | **0** |
| Old whole-source retention >=95% | 99.218% | **97.168%** |
| True own-flat material edge ratio [0.92,1.08] | .998344–1.002036 | **.998672–1.001387** |
| True face area ratio within .92–1.08 | .999987–1.000001 | **.999987–1.000001** |
| Total actual/reference area ratio within 0.1% | .999995258 | **.999995255** |
| Body V/E/F sample failure / actual body, self, all other-layer triangle overlaps | all 0 | **all 0** |
| Body 8mm and other-layer 6mm sampled margin violations | 0 | **0** |
| Minimum actual signed body sampled gap | 48.820 mm | **44.345 mm** |
| Original 40 support error | 0 mm | **0 mm** |
| Prior confirmed normal source rays >=95% | 8,324/8,388 (99.237%) | **8,295/8,388 (98.891%)** |
| Prior confirmed source radial coverage | 100% | **100%** |
| Five exact actual view prior body cover | 100% | **100% (5,714/5,714)** |

All ten gates pass without removing any of the entire 21,611 old proxy/8,388 old true ray scoring populations. The new pattern sacrifices a small fraction of the old ray coverage versus the earlier sharp fold candidate yet remains above the existing acceptance limit. This is not ignored in any subsequent run. Actual unchanged depth cover mask hash `5c996967fa4ec0eac669e5c7b09f68b85e16e9e78c01c4ba5a88f95063849310` (same 400×880 mask). Covers are the same; actual surface shape is different. The new initial silhouette must be visually assessed separately, not inferred from a depth-cover mask. No garment movement, equilibrium, production or aesthetic approval. Next fixed gravity/pulse same physical solver test on this exact static pattern only; do not claim walking before a dynamic material/contact pass.

## Reproduction

`tools/diagnose_planar_chiton_distributed_folds.py`, from exact verified fixture: CPU, existing Blender4.3.2, offline, 1 thread. [Actual scalar evidence](planar-chiton-distributed-folds-results-20261225.json) includes all local arc contacts, material/layout measurements and both full comparison gates. No protected raw mesh, assets or images uploaded; no new packages, CI, main or production edits.

Optional private actual shape witness on authorized writable environment using `tools/render_planar_chiton_distributed_folds_local.py` next to the diagnostic script and the same exact cwd fixture. Run:

```sh
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  blender -b --factory-startup --offline-mode --threads 1 \
  --python tools/render_planar_chiton_distributed_folds_local.py \
  -- --local-render-dir /existing/authorized/private/directory
```

Output local private `planar-distributed-fold-actual-projection.png` 1320×600 same five views, upper old crop/lower distributed rectangle, exactly same actual body and other garments, same cropped upper gap in both, unchanged debug colors. No hidden old lower geometry in new candidate. Directory 0700 outside checkout; exclusive output 0600, plus coverage-only raster. Helper prepared but not run in the read-only diagnostic environment. Do not transfer derived meshes or falsely call it full garment.
