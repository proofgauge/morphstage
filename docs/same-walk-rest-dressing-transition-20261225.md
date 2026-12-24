# Same-walk-rest dressing setup: static PASS, continuous path HOLD

2026-12-25 JST. Research successor to [0eda4f57](https://github.com/proofgauge/morphstage/commit/0eda4f574d34d9c714976df53c266cf6c4526936) and [6f23cdc6](https://github.com/proofgauge/morphstage/commit/6f23cdc618f56454963be80ccc22bb1dd08aeaec). These earlier same-material rigid and sequential-linear simultaneous placement attempts were rejected. This time a real prepared setup pose has a valid static initial material placement. **The transition to the actual authored walk is still HOLD**; a concrete obstacle topology change blocks even the first linear-surrogate segment. No dynamics, no wind and no production integration.

## Fixed real source and one geometric seed

Same authorized verified official GNM body (37,105 vertices, actual 63,496 skin faces queried), exact relevant bd97 source blob guards, Blender 4.3.2 and existing embedded SciPy 1.15.3, one CPU thread. Same authored `walk_cycle` t=0, `greek_chiton` youtube_safe linen, and **the exact same fixed walk material rest** over 400 lower-band vertices, 720 faces, 1,120 true edges. This rest has area 1.14054921595 m². No switch to the differently pose-corrected idle garment rest. Actual setup target is the pre-existing `idle` .36s pose, not a guessed or cropped human. The 40 cut supports used at the setup are the actual source lower garment's 40 posed cut positions at this idle pose; at each later knot they are redetermined from actual authored pose evaluation. The fit never replaces this target. The connected lower 520-vertex cloth self test retains its source upper rows as neighboring geometry (those rows are not covered by the fixed 400-band material certificate).

One deterministic numerical seed: proper Kabsch rigid fit of the fixed walk rest's 40 support vertices to the setup targets, then solve a graph Dirichlet harmonic extension of the residual displacements. Edge weights proportional to inverse squared original length minimize the sum of squared normalized displacement differences, not a physical stiffness, fabric law or relaxation of a material gate. All 360 free vertices use that unique harmonic displacement. Float32 stored pins are exact. No idle lower-band vertex positions used as the proposed material. No measurement of textile stiffness/mass, physics, camera or image generation.

## Actual static preflight

Reproduced independently across the initial probe, the first path attempt, and the final diagnostic rerun (same candidate, not a parameter search). Proper det 1 within numerical roundoff; rigid anchor discrepancy 3.44755 mm and maximum harmonic correction 3.44755 mm; harmonic equation residual 4.41e-16 in system units. The final setup band differs by up to 3.88415 mm from the old independently authored idle shape. Idle own rest is not exact to the walk rest and the proposed geometry is not simply the idle source. The unchanged old signed and finite body/other-layer diagnostics pass at the setup pose. No skin or other-layer expanded-AABB candidates within the existing finite clearance band. The following metrics compare against the fixed original walking material, not the appearance of the other pose:

| Fixed-rest / actual geometry metric | Prepared setup | Intermediate knot 1 (old static gates) |
|---|---:|---:|
| Exact 40 actual cut supports | yes | yes |
| True edge ratio min/max | 0.946422 / 1.064926 | 0.948270 / 1.062698 |
| True face area ratio min/max | 0.946332 / 1.064877 | 0.948182 / 1.062649 |
| Total area ratio | 1.000018734 | 1.000023060 |
| Edge/face bound failures | 0 / 0 | 0 / 0 |
| Old signed V/E/F failures | 0 / 0 / 0 | 0 / 0 / 0 |
| Skin finite 8mm candidate and deficit counts | 0 / 0 | 0 / 0 |
| Fixed other-layer 6mm candidate and deficit counts | 0 / 0 | 0 / 0 |

Additionally the setup gets an exact stored-binary rational material certificate covering each edge, face and total area, and a complete connected-lower-cloth static self test. All represented float32 positions converted to a common exact integer binary grid, no rounding of geometric signs. Expanded swept/static boxes use integer bounds. For shared edges: noncoplanarity proves only the actual shared edge is common; in the coplanar case the opposite-side condition is checked exactly. For shared vertices: compare the two plane intersection directions and triangular tangent cones exactly; for coplanar faces compare cones. These predicates distinguish actual common material topology from overlap outside the shared simplex. For unrelated pairs, exact rational finite triangle distance includes VF/EE and edge-face intersection, and retains the existing 0.01mm numerical HOLD band (not a fabric thickness). All 960 connected cloth faces additionally certified nondegenerate. Setup **5,769 near candidate pairs = 5,440 shared-topology certifications + 329 unrelated exact clear; unresolved 0**. This is a static geometric certificate on the stored connected cloth, not measured volume thickness or complete body closed-volume certification. Actual external body/layers passed the archived conservative finite diagnostic with zero candidates; no independent rational CCD of all external meshes was performed.

## Bounded motion transfer and first obstruction

Before starting, predeclared eight equally spaced blend parameters from actual setup to actual authored first walk pose. Existing `motion.blend_poses` computes each sampled body pose with original rig, correctives, wardrobe and placement behavior. Reset wind/plant state for these independent geometric samples, use the exact same fit and walk material at each; no movement-dependent material coefficients. Evaluate the actual body/layers at each knot and test the linear interpolation surrogate between matching stored vertex endpoints only. The physical GNM/plant nonlinear between-knot trajectory is explicitly not known linear; a complete chord test would still not certify it. The plant support phase can switch discretely and is not smoothed here.

Continuous material verification uses exact stored-binary coordinates, degree-2 Bernstein coefficients of squared edge length and degree-4 squared double-triangle-area from polynomial cross products. Conservative exact subdivision encloses each until the unchanged ratios 0.92–1.08 hold; total area gets separate exact lower/upper integer square-root sum bounds for the ±0.001 gate. Chords for external body/layers would require verified unchanged corresponding vertex/index space **first**, then swept integer AABB candidate generation and exact VF/EE/EF rational interval clearance. Strictly exceed the old 6/8mm plus unresolved numeric band; depth/CPU/pair exhaustion results in HOLD. Shared self contact between knots would use exact signed polynomial or fixed separating halfspace certificates plus the unrelated pair oracle. Existing continuous helper is the verified f4c1e47 archive; we use its exact distance, speed and area bounds without changing it. 160 narrow candidate cap per moving mesh, initial static unrelated cap 1024, depth 5, max 63 interval nodes, 180s research budget / 220s external total timeout. These are numerical bounds, not physical parameters.

First actual intermediate knot u=.125 (existing eased BodyPose blend, still support=stand) moves some body positions by up to 17.3661mm and pins by up to 2.64517mm; actual old static skin/layer/material checks all pass again. The **first same-material linear chord has an exact continuous material certificate**, all true edges, all face areas and total area throughout in the original limits.

But at this first body change, one real obstacle has no matching vertex/index topology:

| Obstacle | Setup | Knot 1 |
|---|---:|---:|
| `chiton_fold` vertices | 2,247 | 2,248 |
| `chiton_fold` triangles | 4,210 | 4,211 |

Index arrays are unequal; the five other queried obstacle names meet the topology identity precheck. No invented correspondence, dropped triangle, replacement mesh, selected subpanel or common-only subset. The whole external continuous chord must remain HOLD; we intentionally perform no external finite narrow or continuous self check on this already invalid correspondence interval. The first attempt stopped on an identity assertion; Blender's process exit 0 alone is not proof of success when Python reports a traceback. The final exact same-candidate rerun replaces that assertion with a named whole-obstacle fail-closed diagnostic and reports the actual topology change. Final accepted chords **0/8**. No visits to knots 2–8, no actual continuous physical path or walking gate proven.

### Concrete source root cause

The fixed original [character.py at bd97, lines 65–67 and 97–98](https://github.com/proofgauge/morphstage/blob/bd97aae1537e3a8d0f2148bd6bfaa051378fae8f/blender/lib/character.py#L65-L98) calls pose solve, applies pose correctives to the rest, then rebuilds wardrobe on that different rest. [wardrobe.py at bd97, lines 205–225](https://github.com/proofgauge/morphstage/blob/bd97aae1537e3a8d0f2148bd6bfaa051378fae8f/blender/lib/wardrobe.py#L205-L225) extracts each shell with a centroid predicate, selects source skin faces, compacts/remaps indices and returns sources. The [chiton_fold selection, lines 634–640](https://github.com/proofgauge/morphstage/blob/bd97aae1537e3a8d0f2148bd6bfaa051378fae8f/blender/lib/wardrobe.py#L634-L640) uses x/y centroid boundaries. Re-evaluating membership on corrected pose-dependent rest can therefore change topology as faces cross those boundaries. This is consistent with the measured one-vertex/one-face net increase, not proof that only one specific source face entered or that source identities were all otherwise unchanged. The next step is to establish a fixed source-material/topology selection with verified stable source-face correspondence, rather than make up a temporal correspondence for the changing obstacle. Freeze at an explicitly chosen state with no-new-gap/coverage/contact regressions before any further cloth path. Do not silently use an intersection or union of changing face sets without revalidating source coverage and exact material constraints.

## Test controls, elapsed and limitations

Independent from the GNM run, 21 synthetic mathematical positive/negative assertions reran from the exact definitions (static shared edge/vertex disjoint and overlap, coplanar and noncoplanar; moving shared topology controls; exact stationary/translation material, excessive stretch and hidden halfway degeneracy; swept integer cross/self vs complete naive pair lists; exact clear, band tie, under-offset and hidden midinterval crossing). 21/21 pass, 0.283s. Final actual repeated setup, exact self, material, first intermediate knot and topology diagnosis took 11.44s after the initial authored walk fixture was available; total process wall not independently timed. Not a throughput claim. Original attempt was aborted rather than pass; final diagnostic exit 0 with explicit HOLD. No rendered images or visual grade. No dynamics, no wind. User's goal remains knee-driven hem lag and natural sleeves/cloth.

Three worst remaining limitations:
1. First continuous movement cannot be certified because the existing upper fold mesh changes its identity. A believable garment should keep an actual material topology over time.
2. Only geometry of the initial setup and exact material along the first linear surrogate is proven. Neither the actual nonlinear motion, signed closed-body occupancy during it, nor full-path finite contact and walking endpoint are established.
3. Even an eventually collision-safe path would be kinematic (proper rigid + harmonic fit), not a validated cloth response. Same-specimen fabric properties and causal inertial dynamics remain unknown; no visual/fabric realism claim.

The first-party collision literature discussed in the parent research [Baraff et al. Pixar 2003](https://graphics.pixar.com/library/UntanglingCloth/paper.pdf) and [Bridson et al. Stanford 2002](https://physbam.stanford.edu/papers/stanford2002-01.pdf), read 2026-12-25 JST, motivates distinguishing collision-free initial condition, continuous prevention and global untangling. No source code or figures copied from studies. This study's numerical method and coefficients are ours, not measurement.

## Reproduce

From the exact compatible authorized local runtime, with the verified private/local model pack. The actual read-only process loaded research scripts in memory from the exact Git contents. Published code checks those source hashes and the fixed official model source hash. Do not substitute a different asset or regenerate a different rest:
```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 timeout 220 blender -b --factory-startup --offline-mode --threads 1 --python tools/probe_walk_same_rest_dressing_transition.py
python -B tools/probe_same_walk_rest_transition_controls.py
```
Aggregate measurements and actual records: `docs/qa/same-walk-rest-dressing-transition-20261225.json`. No raw body/cloth coordinates, protected assets, photographs, images or videos are uploaded. No production changes.
