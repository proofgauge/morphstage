# Toga material-pattern feasibility — NO-GO (2026-12-25)

This is a local-only diagnostic and a set of dimensions for future cloth work, not a production drape, a historical pattern reconstruction, or a gate pass. No asset bytes, derived coordinates, masks, images or cache are stored here. Existing body/layer, coverage and material-strain acceptance conditions are unchanged. The previous local patch and true-material pre-equilibrium failures remain recorded at [cd8d03b](https://github.com/proofgauge/morphstage/commit/cd8d03bae072c45c737fb6660c36bb86a6725e18).

## Visible reference, not a traced asset

* [Getty, Statue of a Man Wearing a Toga, 76.AA.7 (A.D. 50–100)](https://www.getty.edu/art/collection/object/103T3R) describes the complex garment arrangement over the left shoulder with a flexed left arm. 
* [Met, Marble statue of a togatus, 247105](https://www.metmuseum.org/art/collection/search/247105): the official collection photograph shows asymmetric layered folds across the front, a deep hanging curve and cloth falling at one side. These are visual reference observations, not measured wool dimensions. No museum image is copied into this repository. The existing small, almost flat front rectangle does not encode this fold material.

## Exact input and method

Read-only lab checkout `bd97aae1537e3a8d0f2148bd6bfaa051378fae8f`; PR9 deterministic wind reference `aa1218325eb1c05238a179a6815c26964f8a5255`; official weights SHA-256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`. Original real preset `roman_toga/kneel`, t=.36 s, wind strength .8, direction 40°, gust .35, turbulence .25. Replay the cached exact wind. The script also evaluates the same morph/outfit at idle, t=.36, zero wind, but **pre-collision only**. Neither pose runs the garment post-solver; the cached kneel inner/outer pair is genuine prior solver output.

The local independently generated cache must have the exact original schema, shapes, dtypes and SHA-256 checksums: `inner, inner_indices, outer, outer_indices, skin_points, skin_normals, spine, wind_force` and `meta_json`. The cache is local-only and must never be committed, transmitted or substituted with fabricated geometry. Replay verifies the recorded six source blobs and all numeric cache descriptors, then verifies reproduced skin points, skin normals, spine, topology and wind byte-for-byte, then verifies exact equality of the two poses' genuine material rest points.

* Original toga is an open 17×15 sheet of 255 vertices and 448 triangles. Its computed width expression is not used by its coordinates. Rest row arc lengths 0.449–0.485 m; column lengths approximately 1.323 m. These are lengths along actual generated mesh, not a flattened image.
* For each genuine pre-posed row's median height, query the authentic skin subset dominated (≥0.5 summed weight) by hips, torso, shoulders and legs/feet rather than arbitrary outstretched hands/head. Query the tunica separately. Slice half-height uses the larger of 30 mm or 65% adjacent row spacing. Horizontal support lines are the greater of the body support +8 mm or tunica support +6 mm. The 33-direction scan (angles 0–180°) estimates the front convex-envelope arc; it is a geometric reference for a front-wrap target, **not** a historical measurement or rigorous minimal cloth geodesic. The X span is a separate direct width requirement for this envelope. Kneel max front arc 1.049 m; 15 of 16 supported rows exceed the corresponding original material span ×1.08; X span up to .542 m and 11 rows exceed it. Idle-pre max arc .851 m; all 17 rows exceed; X span up to .504 m, 7 rows exceed. One kneel hem row has no supporting sample and receives no score in that initial scan.
* The executable diagnostic then constructs one front-envelope target per pose with 65 support directions, an additional fixed 6 mm mesh-chord allowance, and equal-arclength target sampling (15 columns) on each supported row. At the very low unsupported/narrow rows, carry the previous row's XZ envelope rather than shrinking onto one foot. This is **only a necessary geometric feasibility diagnostic**, not a recipe that reshapes material at every frame. A fixed centreline x=0 plus actual left-arm support point is used for the longitudinal length proxy; do not jump between unrelated farthest vertices.
* Define one flat pattern once for both postures: W(row)=1.05×max(kneel arc, idle arc), and L=1.05×max(centreline-with-support lengths, all posed longitudinal column lengths). Sample its actual planar edge lengths. This diagnostic width schedule is irregular, not a historically validated rounded toga pattern. Its purpose is to estimate an envelope before designing a smooth rounded open pattern with genuine fold slack. The additional allowance and 5% are fixed experimental design values, **not tolerance weakening**. No per-frame rest changes.
* Compare the kneel diagnostic target against the **entire original cached pair**, all original inner vertices plus centers; use the unchanged `_covering_contacts` and `penetration_stats` functions. Also compare raster silhouette masks using the same ortho 176×200 scale/centre/sample-grid as the existing CPU diagnostic. Masks remain only in process; no images emitted. Source coverage and silhouette overlap are reported separately. Neither is replaced by the other.

## Recorded result

Fixed pattern width by row (mm, rounded): 877.8, 892.6, 961.7, 925.2, 912.4, 970.5, 823.4, 919.3, 1005.9, 922.6, 805.9, 918.5, 1257.6, 1124.3, 1117.9, 1117.9, 1117.9. L=1.88960 m; estimated planar area 1.85105 m². Kneel/idle centreline with support 1.79962/1.67009 m; maximum target-column lengths 1.70047/1.42372 m. This sizing is an initial numerical probe, not a manufactured toga size.

| Full-pair diagnostic | Cached original kneel | Geometric target |
|---|---:|---:|
| Covered inner samples | 14,469 | 14,437 |
| Layer pokes (original >0.5 mm) | 11 | 7 |
| Old covered sample retention | — | 99.7788% |
| Body vertex / edge midpoint / triangle centre penetrations | vertex and centre passed prior body gate | 0 / 0 / 0 |
| Hem min Y | 13.219 mm | 18.145 mm |

Kneel old silhouette retained: 81.835% front, 69.209% side, 79.507% at −35°. All <95%; silhouette is assessed separately from covered-source retention. The candidate does not pass old contact gate (requires 0 pokes) even though the body sampling gate passed.

True flat-pattern edge ratios of geometric targets: kneel min .4574, p95 1.1741, max 1.9048; 46 edges above 1.08, 435 below .92. Idle min .3352, p95 .9524, max 1.3282; 10 above 1.08 and 607 below .92. Both fail. The shorter target edges would require actual folds/curvature, not compressing the fabric metric or relabelling posed geometry as rest. Do not adopt the planar sample pattern, the convex target geometry or any old threshold change.

## Direction justified by the data

A plausible historical-looking silhouette requires an asymmetric open, rounded cloth with more material width/length, broad shoulder/forearm support and actual folded reserve through upper torso, waist and knee, not a stretched 17×15 front plate. Effective fixed sizing must be chosen from genuine support envelopes across poses, then discretized into a smooth material coordinate system, with geometric folds rather than pose-dependent metric changes. The nominal 0.8–1.26 m diagnostic front arc width and ~1.89 m length quantify the disparity; extra cloth for the hanging sinuous folds and return side is a separate design choice requiring its own constraints and authentic reference. Existing collision thresholds, true edge metric, old source coverage ≥95% and required visual checks are not optional. No full scene, motion history, route-following or wind simulation has passed this experiment.

For future cloth simulation, route and body motion must share one authored clock and a stable fixed material rest, with relative airflow from the route velocity, material mass/bend/damping, continuous shoulder support, contact with the moving body/inner fabric and deterministic seek/replay. First establish a genuinely safe static drape on the same actual garment pair; do not start a full dynamic solver merely because a target surface has plausible projection.

## Reproduction (requires authorized local cache and official assets)

From the exact lab checkout root, using only the already prepared local environment, run:

```sh
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  .venv/bin/python tools/diagnose_toga_material_pattern.py /local/private/cache.npz
```

The tool prints scalar summaries only. It performs no cache creation, write, fetch, upload, rendering export, CI or source update. The exact fixed data and prior evidence are required; do not replace missing data with dummy samples and call the result a pass.
