# One material seam continuation to established raglan boundary: exact topology, residual metric contradiction

2026-12-25 JST. Follow cef4aa60e10c1453c939d716e442f7ee55177a4f, retaining its 11 measured source triangles and 4c8aab87504f3fe3e28af025a05d1d593ad0d39e's eight-face dart. One exact native graph continuation only, no full-panel automatic flattening, replacement pattern, new material, body or solver alteration, fitting or pose change. **HOLD**: the topology can reach the previously measured raglan seam boundary, but the fixed local pattern metric is not compatible with all the corresponding cut full-panel graph paths.

## Primary evidence / practical limitation

Read 2026-12-25:
- Itoh and Imaoka (2007), [A Method of Predicting Sewn Shapes and a Possibility of Sewing by the Theory of Developable Surfaces](https://www.jstage.jst.go.jp/article/senshoshi1960/48/1/48_1_42/_pdf/-char/ja#page=5). Directly inspected pp.46–47, Figs.4–7 and 10–13. Their geometric CAD experiment shows a planar piece/sewn curve can have a limited feasible region, and that extending the geometric surface can produce self-intersection despite a specified sewn curve; the clipped constructions illustrate why a seam line by itself is insufficient. Their specific garment is not this raglan; no dimensions or design copied.
- Higuchi, Yamada and Isoda (1981), [Geometrical Development of the Pattern for the Sleeve Top](https://www.jstage.jst.go.jp/article/jhej1951/32/3/32_3_216/_pdf/-char/ja#page=6), abstract and conclusion p.221 directly read. Their geometric sleeve cap and armhole matching was checked through an actual muslin garment fitting; our material-edge topology does not pass that fitting standard.
- Niwa et al. (1984), [Fabric Mechanical Properties and Clothing Construction, Part 1](https://www.jstage.jst.go.jp/article/jhej1951/35/12/35_12_854/_article/-char/en), abstract directly read (PDF unavailable through search). Actual tailored-jacket construction measures material-dependent overfeed and its direction; no empirical value transferred to this uncalibrated sport shirt.
- Prior primary raglan pattern/wearer figures in Ohashi et al. (1982), dart versus seam in Sekiyama et al. (1985), and distinct seam allowance/strength in Saijoh et al. (1976), documented in 4c8aab87 and cef4aa60. Do not infer manufacturing ease, thread, grain, seam reserve or strength from graph edge lengths.

## Exact input and local invariants

Same verified neutral official-derived C-pack body.bin SHA256 `c8082e759d18659407215d3abd6ee993c0ae3e256f26d371957c89d6c1d8da3f`, Athletic state, empty pose correction, sport_set sleeve_length 1. Existing source top 7,468 vertices / 14,674 triangles; same 672 split nodes, material front-right raglan panel 2,372 faces / 1,355 active material points / 336 boundary nodes / 1,019 interior vertices. Source garment openings unchanged (hem 1781.407848525, neck 983.357459461, cuff right 314.325596525, cuff left 319.536677385 mm).

Recomputed the previous exact local 11-face chart: two pieces (10 and 1 triangle), all 15 flat cut-corner identities, same triangle edge and area metrics, no positive-area overlap above 1e−6 mm² numerical band; previous 8-face pairwise chord distance differences all exactly zero, existing positive dart mouth 7.608921814776662 mm. The original negative saddle 5942 angle −6.205514993° required the two local cuts through 5941→5942→7455, length 27.1355876903 mm; these local ends did not previously lie on the full-panel boundary.

## One graph continuation criterion

Actual measured undirected material triangle edges only, cost = original native edge length. From each artificial local end, permit no other vertex in the fixed 11-face patch, no other full-panel boundary, no raglan/rail junction, no crossing or joining the prior dart 7161–7403. A valid continuation steps only along edges with two incident source faces and terminates upon reaching a distinct already-defined raglan boundary vertex (16 eligible vertices after excluding the old patch and junctions).

Search each individual shortest path by Dijkstra with all other native boundaries absorbing; use the gradient-free exact measured graph cost, no synthetic surface path, no style or visual optimization. The two independently shortest paths are vertex-disjoint, hence achieve the sum of independent lower bounds and **jointly minimum combined length under these particular graph constraints**. This is not a proof of optimum continuous surface geodesic, arbitrary cuts across triangle interiors, sewing ease, manufacturability, or a more broadly constrained garment design.

| Continuation | Native source path | Length mm |
|---|---|---:|
| First local end 5941 | 5941 → 5898 → 5897 → 5938 | 49.84064917808315 |
| Second local end 7455 | 7455 → 7456 → 7399 → 7400 → 7158 | 40.85193037754846 |
| Existing local saddle seam | 5941 → 5942 → 7455 | 27.13558769030350 |
| Entire completed seam | 5938 → 5897 → 5898 → 5941 → 5942 → 7455 → 7456 → 7399 → 7400 → 7158 | **117.8281672459351** |

Both 5938 and 7158 are on the previously defined true front sleeve/bodice raglan measurement seam, not just projected onto the skin; all intervening points are full-panel interior vertices. The original raglan seam arc length 245.205176706577 mm remains unchanged, including the original subarc between new T-junctions (7158→7161→7164→7404→5939→5938, 64.10877594664547 mm). No boundary cut removes material or moves the original sleeve/bodice stitch contour. Corresponding actual garment joining with the neighboring bodice and the extra seam junction are still not physically constructed.

## Whole measured panel cut topology only

Split the exact source face corner fans across the stated 9 completed continuation edges plus the unchanged positive dart. Every source face and its original ordered three material corners survives exactly. The continued cut yields two topological disks, each a simple boundary loop with Euler characteristic 1. **No planar chart for either full component has been generated, and there is no new garment mesh.**

| | Before / after |
|---|---:|
| Material faces | 2,372 / 2,372 |
| Source used vertices / cut identities | 1,355 / 1,366 |
| Resulting topological disks | 2 components, 2,352 + 20 faces |
| Vertices in components | 1,347 + 19 |
| Material area | 87,075.74054882335 mm² exactly unchanged |
| Every original 336 native boundary edge | retained, edge-length mismatch 0 mm |
| Each paired source seam edge length and corner orientation after rejoin | exact; mismatch 0 mm |
| Continued seam paired lengths | 117.8281672459351 / 117.8281672459351 mm |
| Prior local 15 flat corner identities mapped into full continued cut graph | one-to-one, original coordinates/correspondence exact |
| Prior eight-face chart | all 45 pairwise chord differences 0 mm |

The previously isolated one-triangle local chart and ten-triangle local chart map to different whole cut components (2,352- and 20-face disks), preserving their exact original faces. This is meaningful topology, not a manufacture-ready triangular clothing piece. Both complete components retain intrinsic nonzero curvature: 1,007 and 3 remaining interior defects, largest absolute defect 41.971852510° and 5.915261130° respectively (1,010 unresolved total, from 1,019). It is therefore still not possible to declare a full exact isometric planar chart without addressing remaining intrinsic nondevelopability.

## New necessary-condition failure in the full continued-cut graph

Audit all 69 previously developed within-piece flat chord pairs against shortest **full cut material graph** paths, including paths outside the local fragment. Native Euclidean edge lengths are the lengths of valid on-material polylines; any straight planar chord of those points cannot exceed an available unchanged material polyline length. No claim of an exact continuous geodesic. Same 0.01 mm numerical comparison band as before.

Before whole continuation 8 pairs violated their original full uncut graph path upper bounds; after cutting the completed seam, 7 of those are eliminated but **one still fails** despite topological disks, exact rejoining and the intact local pattern. The one surviving valid path is:
- Fixed local flat pair [0,3] (source 5939 and one flat occurrence of 5941), straight developed chord = **35.61993103804724 mm**.
- Actual same-component cut full-graph path 5939 → 5898 → 5941 (cut graph IDs [922,909,924]), edge lengths 20.00791518984382 + 15.533791912165396 = **35.54170710200922 mm**.
- Exact shortage **0.07822393603802 mm**, greater than the unchanged 0.01 mm bound. The path exits the old 11-face measurement and returns along the continued cut edge on its relevant remaining material side. It was not removed by reaching the actual raglan boundary.
- At least this much total path length would have to change, or the fixed local chord shortened by this much, or the actual short path broken by a different cut topology. If *uniform* length expansion of these two path edges were assumed at fixed chord it would need at least 0.220090543%; that is a necessary arithmetic ratio, **not an allowable fabric strain or suggested fix**. No length/metric changed and no second route tested.

This is a strict geometric contradiction for **this one chosen seam topology, the fixed local chart, and unchanged original material lengths taken together**, independent of a numerical sewing/flattening solver. It does not establish that every possible continuing seam or real elastic fabric model is impossible. Do not use a smaller tolerance, arbitrary seam stretching or force-fit the local chart to evade this failure.

Additionally, the source boundary angle sectors are measured rather than assuming smooth sewing lines. At the true raglan endpoint 5938 the two remaining material sectors have angles 155.15969° and **9.42614°**; at 5942 the old 344.40867° / 21.79685° split remains. This gives a potentially difficult narrow junction; no calibrated manufacturing-angle or allowance limit, so no arbitrary angle acceptance threshold.

## Decision / worst remaining faults

1. Exact full cut graph still contradicts one retained local chord by 0.078224 mm; extending this **one** seam to the actual raglan boundary is topologically successful but insufficient for a globally metric-consistent pattern. This candidate cannot be accepted under the unchanged assumptions.
2. Remaining 1,010 interior curvature concentrations, narrow seam junction and unproven surrounding panel development, fabric grain, reserve allowance (null), sewing forces and practical stitch structure. Full garment pattern not designed.
3. Source neutral body / lower cloth finite contact and actual pose tests have not been solved by this local-topology work. No full-body clearance or artistic fit claim; the separate agent's finite closed-opening prototype does not establish this shape's fit.

Synthetic graph controls: shortest valid path, off-target absorbing boundary, blocked disconnection rejected. Actual exact source run exit 0, evaluation CPU 2.886 s excluding pack load / schematic. Reproduce with prior verified C-pack and branch ancestors:

```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/diagnose_raglan_seam_continuation.py --c-pack /path/to/verified/c-pack --draw
```

Derived 1250×650 schematic JPEG, SHA256 `6334d678ed8966a29722c7883d11330585e265538f538b9816b2334ccb6b1ffa`: source projected full measurement panel and component topology, same known local piece charts, raglan seam endpoints, and red surviving graph/chord conflict. Not a flat development of the whole panel, 3D garment render, or cutting template. No protected or raw source assets uploaded. No dependency, production, clearance or main changes.
