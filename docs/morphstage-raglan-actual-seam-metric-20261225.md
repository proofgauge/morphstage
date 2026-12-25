# Actual fixed-material front-right raglan seam: reachability HOLD (2026-12-25)

Research only, parent `56cc9153664d00619ccf879985015e19b2ee17e0`. No garment, skin body, rig, pattern, renderer, production code, margin or validator is changed. No physical or artistic pass. An existing neutral measurement path and *all admissible edges on the frozen front half* were audited. This is not a new sewn shirt, a flattening certificate, or evidence that real fabric is impossible.

## Actual tailoring reference and what was measured

- Makabe, Momota and Kawai, 1988, [The Relation Between the Change in the Upper Limb Motion and the Clothing Pattern](https://www.jstage.jst.go.jp/article/senshoshi1960/29/8/29_8_322/_pdf/-char/ja#page=3), accessed 2026-12-25. I inspected the actual back-view paired wearer images in Fig. 2, and the different cut patterns/vertical shoulder and armpit ease in [Fig. 5](https://www.jstage.jst.go.jp/article/senshoshi1960/29/8/29_8_322/_pdf/-char/ja#page=7). The raised-arm cloth has visible folds and changed waist/side drape. The experiment used eleven polyester garments and directional ease; a skin-derived sleeve line cannot be presumed to be a material line.
- Yamamura, Ishigaki and Inomata, 2020, [窮屈に見えるけれど日常動作の可能な服](https://www.jstage.jst.go.jp/article/jsgs/54/1/54_3/_pdf/-char/ja#page=5), accessed 2026-12-25. Inspected Fig. 5's actual sewn cloth closeups, Table 2 woven cloth properties, and the [wearing experiment interpretation](https://www.jstage.jst.go.jp/article/jsgs/54/1/54_3/_pdf/-char/ja#page=8): material reserve changes the shape as folds open in motion. This experiment uses woven cotton and ten wearers, not the GNM athletic avatar/unknown sport textile. It does not license a numeric stretch or newly inferred pattern length for our case.
- Actual GNM C material asset SHA-256 `c8082e759d18659407215d3abd6ee993c0ae3e256f26d371957c89d6c1d8da3f`; official weights `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`; D local corrective SHA-256 `3cf75840ac7c0e52a9cd3843dab18d85bf152b7c4d7f8b45f4eca5d371757f8a`. Same C/B/D research pose: 135° elevation, 40° scaption, 105° transport twist. One Athletic profile; no wind; long-sleeved sport set. Earlier actual-body failure remains. Raw source/photographs not in these files.
- The neutral shirt has 7,468 vertices and 14,674 faces; same source indices in the neutral, lower and elevated evaluations. Use inherited center-plane split (8,140 vertices after split) and existing front-right neck quarter-arclength notch to highest underarm-side rail point. This is our geometric measurement, not a maker's seam pattern. Transfer each split vertex by exact fixed original source-edge barycentric weight; never recut the posed surface or use nearest point rematching. The 22 unchanged vertices/21 edges span 245.2051767 mm at neutral. Lower and raised actor material positions themselves are byte identical, but differ from independently measured neutral material positions.
- Every length below is an actual numeric measurement from those source arrays (ours). There is no imported textile tolerance, material stiffness, color or guessed new ease. Existing numerical 0.01 mm equality band (not an allowable strain), contact body 8 mm and lower layer 6 mm. Existing 14 mm source check and 8/6 mm vertex checks are retained unchanged.

## Separate reference-shape change, LBS, final projection

| Stage | 3D path mm | Sum absolute discrepancy vs neutral mm | Edges > 0.01 mm / 21 | Worst edge absolute discrepancy mm |
|---|---:|---:|---:|---:|
| neutral | 245.205177 | 0.000000 | 0 | 0.000000 |
| actor_material | 248.966717 | 4.385895 | 20 | 0.571170 |
| lower_lbs | 254.240579 | 14.198272 | 21 | 3.292760 |
| lower_final | 254.240579 | 14.198272 | 21 | 3.292760 |
| raised_lbs | 305.234272 | 91.936602 | 21 | 26.787494 |
| raised_final | 361.984567 | 146.712587 | 21 | 43.357417 |

The neutral-to-actor-material change alone adds 3.761540 mm (20/21 edges). This happens before skinning. Lower skinning adds 5.273862 mm; lower projection adds exactly zero to this path. Raising adds 56.267555 mm at skinning relative to actor material; the subsequent old projection adds another 56.750296 mm. Final discrepancy is not just summed length: 14.966598 mm local shortening and 131.745989 mm local extension co-exist. The worst original edge 5937→5895 is 2.736973 mm → 2.424796 mm actor material → 6.029733 mm lower → 29.524467 mm raised LBS → 46.094390 mm raised final. A nominally short-looking seam in a frontal projection is not a short 3D material arc. Simply subtracting 116.779391 mm or arbitrarily choosing a shorter flat cut would disguise numerical deformation and destroy material identity; do not do it.

## Necessary path existence on frozen geometry

All 3,455 eligible front-half vertices and all 9,905 edges were included (interior vertices plus the two original endpoints). No edge was removed except the old rule disallowing other garment-boundary vertices; no moving seam endpoints. For an edge define its cost as its maximum absolute 3D length difference from neutral among the required stages. First test connectivity using only costs ≤ 0.01 mm. Then exact minimax Dijkstra computes the lower bound on the maximum edge discrepancy of *any* graph route; no path is proposed when equality fails. The direct reachable cut and minimax agree. A graph includes paths that might violate additional sewing constraints, so this is a necessary-condition test (a superset), not a sufficient one.

| Stage condition | Allowed edges within band | Neck-connected vertices | Axilla reachable | Minimum necessary max edge discrepancy mm |
|---|---:|---:|---|---:|
| source_material_only | 5866 | 5 | no | 0.176619 |
| lower_lbs_only | 4500 | 1 | no | 2.077839 |
| lower_final_only | 4254 | 1 | no | 2.077839 |
| raised_lbs_only | 4478 | 1 | no | 11.029908 |
| raised_final_only | 4230 | 1 | no | 13.397435 |
| all_stages | 4194 | 1 | no | 13.397435 |
| both_final | 4210 | 1 | no | 13.397435 |

Even the actor material alone disconnects the endpoints (neck component 5), and both final poses disconnect at the neck itself (1 vertex, two outgoing cut edges, smallest discrepancy 0.254818 mm). Hence no path on those **fixed native material edges and fixed end points** can satisfy the strict numeric identity condition. No shortening, retargeting the endpoints, relaxed threshold, fabric parameter or alternative seam was introduced. The failure is NOT a proof against a continuous path crossing faces, unrestricted independently cut 2D tailoring, nonzero real textile strain, support migration, or another body/pose. We do not know actual material stiffness or grain.

## Actual finite-surface collision

Use the established hardened finite triangle classifier (scalar reference + exact-parity batched accelerator). Probe all 42 non-removed triangles that share one of the 21 original seam edges. The full split garment surface remains the comparison mesh, not only the two immediate adjacent panels. Static expanded broadphase vs entire skin/lower layer/top. No threshold change; same mesh shared features remain explicitly classified. These are split-surface triangle pairs (counts not interchangeable with unsplit triangulation).

| Pose | Skin broadphase pairs | Skin strict crosses | Skin below 8 mm band | Minimum checked skin gap mm | Lower 6mm broadphase pairs | Top strict crosses (unrelated/shared-vertex extra) |
|---|---:|---:|---:|---:|---:|---:|
| neutral | 400 | 0 | 69 | 3.881225 | 0 | 13 (12/1) |
| lower_final | 246 | 0 | 0 | 8.942105 | 0 | 19 (16/3) |
| raised_final | 1598 | 15 | 320 | 0.000000 | 0 | 89 (84/5) |

The previous vertex-only gate says body/layer PASS in both posed states, while the actual raised surface includes 15 strict finite triangle crossings and 89 top-top crossings; 84 of those are unrelated topological face pairs. This excludes the explanation that they are all ordinary sewn shared-feature touches. Four body pairs are in threshold band raised. Lower layer has zero candidate expanded boxes for this limited scope; no claim of full-garment clearance. Shared vertex/edge unresolved contacts are retained, not counted as a general pass. This is not a signed inside/outside or continuous-time proof. The neutral source itself has clearance deficits and self-crossings, so a new flat name cannot fix it.

## Visual and reproducibility

![actual frozen geometry and the unchanged material path](evidence/raglan-actual-seam-metric-hold.jpg)

This is a CPU orthographic diagnostic from actual garment triangles, same camera scale, with deliberately exposed fixed path overlay and simple face shading; not a cosmetically altered test render, actual finished seam, or a photoreal review. Observed: the right shoulder/axilla appears compressed in projection as the sleeve rises while the 3D material arc expands dramatically. The visible faceting, chest imprint and cut hem remain. Compare the folds and cloth mobility in the cited actual worn garment, not a copied texture or body. No new candidate was created because the necessary metric and finite contact both fail.

```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B tools/diagnose_raglan_actual_seam_metric.py --c-pack /path/to/C-pack --weights /path/to/official/gnm_body.npz --legacy-pack /path/to/verified/legacy-pack --draw
```

Verified positive and negative graph reachability and fixed interpolation controls. Latest actual CPU 20.551 s for measurement/contact section (excludes source preparation and image). Two runs reproduced all geometric lengths, counts and graph decisions; timings are not deterministic. The second adds strict contact witness examples/topological counts and shaded diagram. No downloaded raw asset, paper photo, or geometry coordinates included. Exact structured numbers, path IDs and limited witness IDs in [JSON](evidence/raglan-actual-seam-metric-hold.json). Diagram SHA-256 `db6becb64312b95c25cd3be4d969ebb7a75f37112d700db238d08cd810c06884`.

**Worst remaining defects, in order:** (1) ~47.6% whole-seam expansion with 16.84× local edge ratio, plus frozen-source path disconnection: no metric-stable sewn path, (2) body penetrations and unrelated panel crossings worsen in raised state, (3) garment exterior still follows chest and faceted shoulder silhouette instead of natural directional reserve/folds. **HOLD** (not a seven-point artistic score). Existing torso/arm/skin and old production remain unchanged. Independent measured 2D pattern, fabric grain/rest metric, shifting cloth contact, and local continuous/signed contact must first be specified on their own evidence.
