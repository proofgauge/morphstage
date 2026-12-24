# Two-vertex local finite-contact necessity at chiton frame 2

**HOLD — fixed boundary passes; necessary outer relaxation nonempty; actual feasible placement unproved.** The previous one-vertex local proof `cd1459011d51fc69da57e6b8304fcea12ac58c66` found that two old fixed edges obstructed an absolute 8 mm body clearance, regardless of free vertex 307. The unique minimum-cardinality extra release required by those edges is 308. This study changes only the mathematical free set to `{307,308}` and holds all other old fixed-reference points fixed. No new displacement, new solver, new pattern, material, production code, rendering, or candidate is made. No attempted correction to the rejected fixed-slot study. Date 2026-12-25 JST; same verified GNM Body4.0 fixed source, Greek chiton athletic ordered frame 2 at 24 fps, existing CPU tools, no additional expense.

## First check: all fixed boundary edges

Read only the already-established original fixed-reference lower-garment rank path (independent of other resolved layers for this garment) and reproduce prior 212 below-clearance body pairs, 80 actual strict body crossings, previous 7.8426791 mm and two strict crossing fixed-edge witnesses, and the identical neutral material hash. The selected free set's actual incident union contains 10 faces (533,534,535,536,537,612,613,614,615,616), 19 edges, and exactly two faces with two free vertices. The eight fixed boundary vertices are 267,268,269,306,309,346,347,348. The prior obstructing edges 268–308 and 308–347 are no longer fixed.

Exact finite segment-to-triangle body measurements for **all** fixed edges of the union, against 63,496 skin triangles using the existing 8 mm engineering clearance and 0.01 mm comparison margin:

| Fixed edge | Nearby AABB candidate skin triangles | Below threshold | Strict intersections |
|---|---:|---:|---:|
| 267–268 | 0 | 0 | 0 |
| 267–306 | 47 | 0 | 0 |
| 268–269 | 0 | 0 | 0 |
| 269–309 | 0 | 0 | 0 |
| 306–346 | 0 | 0 | 0 |
| 309–348 | 0 | 0 | 0 |
| 346–347 | 0 | 0 | 0 |
| 347–348 | 0 | 0 | 0 |

All eight pass this fixed-edge necessary condition. It therefore does **not** give a new fixed-boundary obstruction. This does not mean the actual triangles are outside the body or that releasing these points is enough.

## Simultaneous orientation/material outer bounds

Same original neutral rest lengths and double areas. Apply the unchanged engineering no-worsening maximum absolute log edge strain (+1e-5) 1.4665141357, area max 2.3920062068, and p95 limits 0.00971023146 and 0.00741231088. The necessary p95 rank counts among affected 11 edges and 10 faces are both zero because the unaffected observations alone already meet the needed order-statistic count. Do not confuse globally permissible outliers with physical fabric properties.

Intersect conservative coordinate boxes of the fixed-neighbor material-edge upper balls, and tighten them by eight affine one-free-vertex orientation halfspaces (strict old-normal-positive face requirement relaxed only for necessary bounds). For the two faces with both vertices free, bound the possible oriented area vector variation by
`||dx|| ||y-p|| + ||x-p|| ||dy|| + ||dx|| ||dy||`
about the box centers and fixed pivot p. Check each necessary orientation upper bound, one-free base-edge area-vector bound, and all material double-area intervals. All those permissive necessary conditions remain nonempty. This is not a joint 3D solution; the old pair itself satisfies the material and orientation gates, but it crosses the body.

| Free vertex | Width of conservative initial edge-ball box (mm) | Width after one-free orientation halfspace propagation (mm) |
|---|---|---|
| 307 | 536.368 × 395.125 × 548.676 | 429.321 × 257.045 × 548.676 |
| 308 | 433.114 × 330.704 × 434.584 | 375.376 × 330.704 × 428.681 |

The shared material edge 307–308 needs a length within [15.788299,296.574177] mm from the existing max log edge restriction; the orientation-tightened boxes' relaxed possible distance interval is [0,882.441676] mm. It overlaps but is extraordinarily broad. These bounds are outer approximations only. No direction or 3D placement is suggested.

## Stronger finite-contact necessary displacement bounds

The union contains all **80** strict crossing pairs of the original cloth. Reproduce every pair by independent actual finite segment-plane/barycentric reconstruction in float64 (both cloth edge/body face and body edge/cloth face), yielding **160 exact strict intersection point witnesses**.

For each fixed body-intersection point p and its old cloth triangle, let β_i be the old triangle's material barycentric coordinate at free vertex i. If the topology is unchanged, the corresponding new material point must be at least the existing clearance away from this fixed point of the body. With displacement vectors d_i and numerical witness reconstruction residual e, the triangle inequality gives a necessary condition:

```
|| sum_i beta_i d_i || >= 8 mm - 0.01 mm - e
sum_i beta_i ||d_i|| >= 8 mm - 0.01 mm - e
```

Subtract a further 1e-10 m algebraic numerical margin. Use **all** observed strict intersection witnesses. This does not reconstruct an omitted contact normal, assume a direction of cloth displacement, or invent material physics.

Most restrictive maximum-movement witness: actual material face 614, actual body face 14741, free weights β307=0.0698808781, β308=0.4664932131, sum=0.5363740912, reconstruction residual 6.2e-14 mm. Therefore at least one of the two vertices must move **14.89631962 mm** or more under the existing tolerance. A witness with only free vertex 308 contributing imposes **14.57811578 mm** minimum on 308 itself. No independent nonzero single-vertex bound on 307 is implied in this scalar relaxation, which is not evidence that 307 can be left fixed in a true repair.

Intersect these nonnegative weighted-magnitude halfspaces with conservative movement upper bounds from each orientation-tightened box and fixed-neighbor edge-length balls (take the smaller upper bound; no physical direction claimed): 418.828733 mm (307), 281.532482 mm (308). The shared edge gives the relaxed magnitude-difference upper bound 564.492196 mm. The resulting 2D magnitude-space outer polygon (14 vertices; no actual positions exported) is **nonempty**; conservative minimum max movement 14.89631962 mm, individual lower bounds [0,14.57811578] mm. This is a necessary relaxation of the contact, material and orientation feasibility problem; it is not sufficient, and no 3D position is solved, tried, or chosen.

## Controls and limitations

The previous finite distance, strict interior intersection, same-edge-length orientation reflection and finite-distance interval pruning controls pass. The two-free topology oracle excludes the free-free edge from the fixed boundary; positive clear boundary and negative two intersecting fixed edges recover a unique minimum release {shared vertex} or the two other endpoints. Magnitude oracle: β=.25 requires >=31.96 mm, 20 mm upper fails; β=[.2,.3] requires max >=15.98 mm. Synthetic values are explicit controls, not user asset geometry. Exact final source replay produced the above observations.

**Conclusion:** the two-free model can no longer be ruled out by the fixed-edge proof, and the relaxed scalar bounds are not contradictory. Actual finite triangle distance over the free faces, no inversion at new positions, all edge/area constraints together, body/cloth self/layer tests and time-varying geometry are **unresolved**. The 6 mm other-layer and 14 mm other source-shell checks remain required; they are not recomputed for this old body-only necessary diagnostic, and 14 mm source-shell semantics do not apply to the independent chiton lower itself. No full solver or user-visible cloth fix; all prior rejected candidates and main stay unchanged. An absolute local necessary result is neither global cloth feasibility nor a relative no-new-defects approval.

Reproduction using the existing verified pack:
```sh
python tools/diagnose_chiton_two_free_necessary.py --numeric-only
python tools/diagnose_chiton_two_free_necessary.py --accelerated-nearest
```
Omit optional previously verified exact-nearest backend for original grid. Only source, aggregate measurements, procedural material/body face indices and material reference hash. No raw geometry, new dependency, paid operation or render.
