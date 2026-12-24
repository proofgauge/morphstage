# One-vertex finite contact feasibility near the rejected chiton repair

**HOLD — empty local absolute-clearance region with this fixed boundary.** Diagnosis only. No new displacement proposal, full-cloth solve, collision threshold change, material change, runtime patch, or render. Previous rejected experiment `4bf3e9d7557a92f1d562874aca06dbc0d311d955`. Same verified GNM Body4.0, athletic walk, Greek chiton, ordered frame 2 at 24 fps, original fixed neutral source mesh and body. 2026-12-25 JST; existing CPU environment, no additional dependencies/cost/raw mesh publication.

## Actual local selection

The previous fixed-slot projection is replayed solely to identify its exact failed faces using the previously verified lower-garment-only body collision path. No new experiment is applied to the cloth. The target path is independent of other resolved layers for this geometry (same rank ignored; lower-ranked footwear excluded by existing stays-under-outer), as established by the prior exact full target replay.

Reproduces old→rejected 80→76 strict body triangle crossings, **73 new crossing pairs**, 186 new below-8mm pairs, 7 reversed faces. No newly crossed face is itself among reversed faces. Deterministic selection rule: maximize newly crossed pair count on a reversed face if such faces exist; otherwise maximize on all newly crossed faces; lowest face ID breaks ties. Select cloth vertex of greatest actual displacement on that face. Result: face **614** (48 newly crossed pairs), vertex **307** (144.055766 mm displacement). Its six incident faces `533, 534, 535, 612, 613, 614` contain all 73 newly introduced crossing pairs and one actually reversed face (535); 7 total reversed faces `535,537,611,616,617,690,696`. Thus both kinds of defect are genuinely in or adjacent to the chosen star, despite disjoint individual face sets.

The **old** fixed-reference positions of vertices `267,268,306,308,346,347` are held fixed as the one-ring boundary. Only vertex 307 is allowed to vary in the mathematical model. This asks whether a tiny local correction with no broader boundary change could simultaneously meet existing absolute finite clearance, orientation and material requirements. It does not allow body, topology, material rest geometry or other garments to move.

## Necessary material/orientation conditions

For each incident material edge of neutral length L, any accepted new point x must satisfy

```
L exp(-tau_max) <= |x - fixed_neighbor| <= L exp(tau_max)
```

where the existing global maximum absolute log strain + existing numerical allowance 1e-5 gives tau_max=1.4665141357. The existing global p95 + allowance is 0.00971023146. In this one-vertex star, the other edges satisfy enough of the total global p95 order statistics that the necessary count of incident edges within the p95 interval is **zero**. This is a limitation of the global p95 acceptance, not a valid physical strain allowance for each local edge. Same analysis for double-face areas: maximum log=2.39200620676; p95=0.00741231088; necessary p95 count among incident area values zero. The selected rejected star has max edge log1.717094187 and area log2.802256836, both above these already permissive maxima.

Every incident oriented face must stay positive relative to the old face normal: with one vertex free, this is an affine halfspace in its position. For a necessary interval relaxation strict positivity can be relaxed to nonnegative, never the actual acceptance rule. Material maximum edge/area intervals and their global p95 rank-count necessary conditions define a conservative initial box. Its width (0.433736, 0.395125, 0.548676 m) is very broad because the already-failed baseline limits are very permissive. The old center satisfies its edge and area maximum constraints and orientation and lies inside this box. **No new fabric strain distribution or physical parameter is assumed.**

## Exact finite boundary obstruction

For any free vertex x, both endpoints and every point of each opposite, fixed boundary edge belong to the closed incident cloth triangle. If a fixed boundary edge has distance below 8 mm to an actual finite skin triangle, that cloth triangle cannot satisfy the required finite-distance clearance for **any** x, regardless of orientation, edge upper/lower bounds, or layer constraints. This is stronger and independent of any chosen supporting plane. Exact disjoint segment-to-triangle gap is min(endpoint-to-face, 3 segment-to-edge distances); strict segment-to-face interior crossings are tested separately. AABB culling against **all 63,496 actual body skin triangles** is only an exact necessary-range filter. Existing 0.01 mm numerical pair comparison is retained.

| Fixed cloth edge | Candidate body triangles from 8mm AABB | Body pairs below 8mm | Strict crossings | Min distance within threshold |
|---|---:|---:|---:|---:|
| 267–268 | 0 | 0 | 0 | >=8mm |
| 267–306 | 47 | 0 | 0 | >=8mm* |
| 268–308 | 6 | **2** | 0 | **7.8426791mm** (body face 14764) |
| 306–346 | 0 | 0 | 0 | >=8mm |
| 308–347 | 318 | **21** | **2** | **0mm** |
| 346–347 | 0 | 0 | 0 | >=8mm |

*No below-threshold pair in the tested numerical margin; reported min is capped at 8 mm, not a precise farther distance.

The two exact interior crossings of fixed edge 308–347 are independently verified by the existing segment-triangle predicate and a separate plane-line intersection followed by least-squares barycentric reconstruction in float64:

| Actual body triangle ID | Fraction along cloth edge | Smallest triangular barycentric coefficient | Intersection residual |
|---|---:|---:|---:|
| 14693 | 0.4468334363 | 0.06945197594 | 0 mm |
| 14792 | 0.04244388325 | 0.06826973920 | 0 mm |

These are interior intersections by wide margins, not touching vertices, a nearest-normal sign guess, or an almost-equal threshold. The first independent-witness attempt detected mixed float32 plane arithmetic; reconstruction was repeated in float64, with exactly the same acceptance tolerance, and then verified. No threshold was relaxed.

Consequently, **no position of 307** can satisfy all the existing absolute body constraints with this boundary, even if allowed edge strain and all required positive orientations could be met. Adding the 6 mm other-layer gap and 14 mm source-shell gap where applicable cannot make an empty region nonempty. This independent lower layer does not itself have source-shell semantics, and the 6/14mm other-layer constraints were not recomputed: the body necessary condition alone already proves emptiness, and they remain mandatory in any actual whole-clothing acceptance. Do not treat the body-only proof as layer safety.

The two deficient fixed edges require an actual boundary release hitting both: at least one further free material vertex; unique minimum-cardinality release `{308}`; alternative inclusion-minimal release `{268,347}`. **Necessary, not sufficient.** No expansion, changed point, or solver proposed.

## Controls and optional conservative search

Four small numerical controls pass: an actually clear finite triangle at 25mm; a fixed edge strictly crossing a finite triangle (0mm); a mirrored free vertex with identical edge lengths rejected by the old orientation; a finite triangle within clearance rejected by the distance-bound prune. For cases without a fixed-edge obstruction, the diagnostic includes a bounded interval-relaxation search over the edge-ball box (upper/lower edge and area intervals, necessary p95 counts, orientation upper bounds, and actual finite triangle pairs). The distance between a closed cloth triangle and a fixed obstacle changes by at most the displacement of its free vertex: keep the two fixed vertices and map every barycentric point to its corresponding point in the other triangle, so Hausdorff distance is at most that displacement and the distance-to-fixed-set is 1-Lipschitz. Hence center distance + box radius < clearance minus existing margin excludes the entire box. Surviving cells would not be a physical solution. **The actual frame needed no search** because the fixed-edge obstruction alone is decisive.

Scope: one fixed-boundary, one-free-vertex, one actual discrete frame, absolute local contact feasibility. The old boundary already had these contact defects. This does not show that no relative no-new-defects edit exists or that the entire garment is infeasible. It does not authorize a larger trial or fabricated inertial cloth motion. The prior fixed-slot candidate remains rejected, and main unchanged.

Reproduce with the existing verified pack:
```sh
python tools/diagnose_chiton_local_finite_necessary.py --numeric-only
python tools/diagnose_chiton_local_finite_necessary.py --accelerated-nearest
```
Omit the optional previously verified exact-nearest acceleration for the original grid. Exact actual source and aggregate evidence `docs/qa/chiton-local-finite-necessary.json`; only procedural material/body face IDs, scalar measurement results and material hash are exported.
