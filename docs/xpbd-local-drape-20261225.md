# Local finite-segment garment drape feasibility — NOT ADOPTED (2026-12-25)

**NO-GO.** This is one diagnostic-only CPU geometry experiment on an authentic partial Greek chiton at 0.75 s, not a new motion implementation, not a successful garment, and not a new coverage policy. The actual old proxy still fails. True material bounds also fail after correction.

## Fixed source and limits

- Exact reference: [coverage ordering diagnosis](xpbd-coverage-order-20261225.md), commit `1a5cbbdc20eba59e7ef86970fa02b8eb8703a237`; [metric bend](xpbd-metric-bend-20261225.md), `4c64ac46d9b162800daa285270da47d500eb922c`. Fixture `bd97aae1537e3a8d0f2148bd6bfaa051378fae8f`, official GNM weights SHA-256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`, 37,105 vertices/74,000 triangles/64 joints. Blender 4.3.2, CPU, offline. Actual lower chiton 400-vertex/720-triangle submesh, original topology and rest, same support, mass, force, posed skin BVH and other five real garments. The exact area-mass metric-bend pulse replay at step 90 matched all previous checkpoint scalar values and all 1,607 body contact projections.
- Take only the 282 lost, baseline-confirmed, dominant right-knee/shin normal rays as *active candidate constraints*. **All 21,611 old proxy sources and all 8,388 baseline-confirmed source-normal rays remain in acceptance**, together with actual view pixels. No target source is deleted. Their original material hits provide 43 unique faces, expanded to 105 faces sharing a vertex (81 movable vertices, rows 8–12).
- At each sweep find the true closest finite-segment/triangle point over the original hit face and its one-ring neighbors. Segments start forward of actual source and end before the closer genuine skin or other garment blocker, never beyond the old 0.42 m reach. Solve triangle-plane crossing, projected endpoint inside face, and segment/edge closest pairs; choose minimum over all candidates. The barycentric coordinate, closest face and free axial ray parameter slide; no skin vertex pin, prescribed end-of-ray target or permanent ray force. Actual whole-target BVH cover disables a satisfied constraint.
- Inverse tributary area mass distributes the residual across face vertices, averaging overlapping Jacobi updates. The fixed per-sweep travel bound is one-quarter of the shortest incident true rest edge (capped 5 mm); total travel is one real incident edge (capped 20 mm). Actual min travel cap is 15.855 mm. Original support and vertices outside the patch remain unchanged **only for this static local feasibility experiment**. Retain existing rest edge/bend projections and actual body/layer contact projectors; project existing hard edge limits [0.92, 1.08] and non-regression of the snapshot's worst **rest triangle area ratios**; global total absolute area error must not increase. Sixteen sweeps (twice existing 8), no retuning. Bounds are not relaxed after measurement.
- Independent segment/triangle numerical oracle: 5 exact interior/edge/endpoint/parallel/finite-limit cases, translation invariance, 8 deterministic dense sampling upper-bound checks. These validate geometric closest-point arithmetic only, not physical realism or overall feasibility.

## Measured simultaneous acceptance

| Gate or observation | Exact starting metric state | Local sliding candidate |
|---|---:|---:|
| Old proxy pokes (must 0) | 3,053 | **2,974 FAIL** |
| Old proxy source retention (>=95%) | 100% | 100% |
| True edge ratio, original rest | .951805–1.073609 | **.841194–1.188357 FAIL** |
| True edges outside [0.92, 1.08] | 0 | **20 (10 compressed, 10 stretched)** |
| True face area ratio extrema (no regression) | .938167–1.118231 | **.790946–1.197643 FAIL** |
| Total actual/reference area ratio (absolute error no regression) | 1.009468 | 1.006933 |
| Body sample failures V/E/F | 0/0/0 | 0/0/0 |
| True body, self, all other-layer triangle overlaps | 0 | 0 |
| Original support displacement | 0 mm | 0 mm |
| Actual baseline-confirmed normal-ray coverage (>=95%) | 7,728/8,388 = 92.132% | **7,813/8,388 = 93.145% FAIL** |
| Selected right-knee/shin lost rays recovered | 0/282 | 68/282 |
| Source-radial baseline-confirmed retention | 99.552% | 99.570% |
| Newly uncovered old-covered view pixels (sum, 5 views) | 32 | 24 |
| Five actual view retention (each >=95%) | 99.153–100% | 99.314–100% |

The candidate gained 96 true prior-confirmed rays and lost 11 previously retained ones, net +85. It did not reach the full source-ray coverage gate. The old proxy's *right-knee/shin* flags worsened 800 → 807 despite the 68 true recovered selected rays; this is another example of the different relationship measured by the proxy. The old proxy remains binding for this experiment. The 81 changed vertices had final float32 maximum travel 20.000015 mm (rounding of the exact float64 20 mm bound), full strip RMS 7.075 mm. Actual exact depth-order coverage raster in memory SHA-256 `77c93d467edf17b29a29740527dcd6fdaae4e1dd9159b2368332b6fe7b2711b4`, 400×880 RGB. This is not a subjective image quality pass.

### Why another local adjustment is not promising

The initial exact segment-to-assigned-material-neighborhood residual was 0.424–96.447 mm, median **46.004 mm**, 95th percentile 83.318 mm. Hence at least half of these 282 rays have minimum residual at least 46.004 mm. Any corresponding triangle point is a convex combination of vertices. If each vertex moves at most 20 mm, that point can move at most 20 mm, even after choosing any barycentric point of the deformed face. Equivalently the entire original material patch's correspondence to its deformed patch has Hausdorff upper bound 20 mm. At least 141 selected rays therefore cannot be covered by these assigned faces within this travel bound. Full normal coverage of 95% requires at least 7,969 rays, 241 more than the starting 7,728; fixing this subset alone cannot close that deficit at the bounded patch scale. This is a conditional geometric bound, not a proof no other cloth panel, larger physical drape or full-body rest initialization can cover those rays.

The selected-ray recovery plateaued around 69, while true short-edge compression/stretches increased substantially. This is not a parameter search; no more local coverage pull will be adopted. Material-continuous **rest/pattern and broader drape before time advancement**, with free folds, simultaneous genuine-pose contact and material limits, needs to be checked as a separate physically coherent method. The production inner/outer garment gate is not replaced by the extra body-ray evaluator.

## Reproduce locally

Run on the fixed source checkout, with licensed official pack already verified and installed. Script checks exact fixture source blobs, official manifest and Blender version. It writes only scalar logs, **does not export raw derived geometry or fetch assets**, and no normal CI test is weakened. Results are kept in [scalar evidence](xpbd-local-drape-results-20261225.json).

```sh
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  blender -b --factory-startup --offline-mode --threads 1 \
  --python tools/diagnose_xpbd_local_drape.py
```

Optional coverage-only private raster uses `-- --local-render-dir /already-authorized/private-directory` (existing mode 0700, outside source checkout; exclusive mode 0600 file). No raster or source geometry was persisted/uploaded in this run; actual in-memory raster hash only. An exit code of 0 means the diagnostic completed, not that its gates passed. No production code, dependencies, workflow, full-body assets or main branch are changed. No natural full-time cloth motion, route, or commercial quality claim.
