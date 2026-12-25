# One measured concave raglan dart: exact local planar geometry; full garment HOLD

2026-12-25 JST. Single neutral source front-right sleeve region from 33267037 and 13a39a47, no new cloth shape, skin-attachment, body, pose, bone mapping, garment scale, physical constants, contact threshold or main changes. Unlike the previous cyclic chart, this is a noncircular **explicitly cut-open local pattern fragment** with unchanged original triangular metric and unchanged material correspondence. It is a positive local geometry witness only, NOT an accepted manufactured dart, whole sleeve, physically fitted garment or animated candidate.

## Evidence from actual apparel pattern/cutting research

Read and observed 2026-12-25 JST:

* Ohashi, Sumita and Tanaka (1982), [Study on the Fitness of the Swing of Ragran Sleeve](https://www.jstage.jst.go.jp/article/jhej1951/33/2/33_2_90/_pdf/-char/ja#page=2), Fig. 1–4 (real front/back pattern and measurement method) and Figs. 5–8 (actual wearer side views), previously directly inspected. An appropriately drawn raglan sleeve uses distinct front/back contour and arm geometry; it is not a circular flat pattern. No angles imported.
* Sekiyama, Matsunawa and Yamaguchi (1985), [Studies on the Formability of the Curved Surface of Fabrics, II](https://www.jstage.jst.go.jp/article/senshoshi1960/26/9/26_9_391/_pdf/-char/ja#page=2), Fig. 2 p.392 and Fig. 8 p.395 directly inspected. The first diagram distinguishes darted flat fabric geometry from the sewn curved form; the latter compares darts and cut/seam transitions using measured fabric curvature and pressure. Real fabric and dart construction affect the final shape. This motivates explicitly distinguishing the flat cut/stitch lines and their sewn identity, not arbitrarily adding length or pretending the geometry alone determines pressure/fit.
* Saijoh, Tsuji and Nishimura (1976), [Seam allowance length and strength around armhole I](https://www.jstage.jst.go.jp/article/jhej1951/27/4/27_4_279/_article/-char/en), original abstract directly read; published PDF unavailable via the available search tool, so no figure claim. Their tensile tests vary fabric, yarn direction and seam allowance; effects on seam strength differ. Hence a numeric manufacturing allowance is **not inferred** for our uncalibrated garment. Actual allowance geometry, thread, grain, stitch strength and taper/fold handling remain unset.
* Masuda/Imaoka 1998 and Masuda/Yamamoto/Itou 2026, previously direct curvature maps and discrete interior/boundary angle definitions. Prior 33267037 established actual neutral front-right source non-developability, opposing rail cyclic-chart contradiction and the measured positive local angular defect. These are geometric constraints, not fabric elasticity or allowance.

No real garment patterns, photos, subject dimensions, dart intake ratios, fabric values or clearance substitutions copied. All numeric geometry is ours from the exact neutral reference.

## Input and selection

Load the previously verified official C-pack (body.bin SHA256 c8082e759d18659407215d3abd6ee993c0ae3e256f26d371957c89d6c1d8da3f), exact existing Athletic neutral garment (empty pose correctives, no LBS, sport_set sleeve_length=1), same measured 6-panel cut topology. Source 7,468 garment nodes / 14,674 faces; front right sleeve 2,372 measured faces / 336 boundary nodes; all four opening perimeters match preceding study to < 1e-6 mm, including right cuff 314.325597 mm, left 319.536677 mm, neck 983.357459 mm, hem 1781.407849 mm.

The previous measured near-raglan vertex 7403 has positive concentrated angle defect 30.197654728°. The neutral concave raglan boundary vertex 7404 has the actual required signed boundary turn −29.491154245°. Inventory confirmed their real source adjacency and the near-straight neighboring raglan vertex 7161 (boundary turn +0.08638°) connected directly to 7403. Define one local patch as the union of the **complete actual 7403 interior vertex fan and complete actual 7404 boundary vertex fan**. This is exactly 8 original material triangles, 9 distinct original material vertices, with exactly 7403 as an interior vertex. No arbitrary shape, neighborhood material size, additional circumference or new allowance. The source 7404 is kept on the raglan boundary; its entire native sleeve-side fan is included so its actual concavity can be checked, not just a truncated corner approximation.

## One explicit cut-open 2D constraint

Cut only the existing material edge 7403→7161 (apex→boundary mouth). The incident two faces of that edge remain; split the mouth vertex's incident face fan into two topological components across this exact edge. Duplicate only source material identity 7161 into separate flat mouth A/B occurrences; apex 7403 remains one point. Original 8 measured 3D triangles and every corner retained identically; no material triangle eliminated or added. The cut-open chart now has 10 vertices, a single simple boundary and no interior vertices. Its oriented face dual is a tree, allowing sequential exact triangle unfolding via measured shared edge length and measured third-corner altitude. Every triangle orientation checked positive in flat space. No cyclic placement, skin correspondence, smoothing, or material stretch.

Measured physical stitch lines in this math fragment are the two cut copies of the **same original radial edge**. Mouth positions are allowed to separate before sewing because the edge identity is explicitly cut. Rejoining the pair and identifying both 7161 copies must recover every original source face without alteration of its order, IDs or material mapped 3D corner positions. This model is a conceptual cut-and-sew geometry; it does not prescribe an actual garment dart seam allowance. In real sewing allowances are distinct reserve material outside/around the stitch line, may require taper/folding near an apex, depend on fabric/grain/thread/strength and are not taken from the retained material area or hidden as additional ease. **Seam allowance is unset (null)**; the mouth gap is not an allowance and not a measured fit coefficient.

## Actual geometry and material metric

| | Measured result |
|---|---:|
| Original ↔ cut-open triangles | 8 ↔ 8 |
| Original ↔ cut-open points | 9 ↔ 10 (only 7161 duplicated) |
| Remaining interior vertices within cut local patch | 0 |
| Maximum absolute edge-length error | 3.46945e−15 mm |
| Maximum individual triangle area error | 2.71051e−14 mm² |
| Source / developed total triangular material area | 350.4070974178407 / 350.40709741784076 mm² |
| Positive-area overlapping flat triangle pairs (all 28) | **0, max 0 mm²** |
| Actual raglan negative turn 7404 in source / new flat chart | −29.49115424537031° / −29.49115424537028° |
| Retained raglan arc 7161→7164→7404→5939 | 38.11373978778943 / 38.11373978778942 mm |
| Retained arc maximum individual edge-length difference | 1.73472e−15 mm |
| Actual dart stitch leg (both copies) | 14.6053115344418 / 14.605311534441803 mm |
| Paired stitch length mismatch | 3.46945e−15 mm |
| Flat opened mouth gap | 7.608921814776662 mm |

The finite 2D overlap test is the numeric nominal triangle coplanar clipping predicate, all 8 choose 2 pairs including shared topology checked, actual max area 0; comparison band 1e-6 mm² numerical only. No claim of solid thickness clearance, seam strength, cloth simulation or body contact. The opened-mouth geometric gap follows **2L sin(K/2)** with original native radial length L and original concentrated angle deficit K, predicted 7.6089218147766555 mm; we added no material width. The concavity remains at an actual original raglan vertex with its complete native local fan. Unlike the convex cyclic boundary, this shape can preserve the chosen negative turn while exactly conserving the original local triangle metric and sewn correspondence.

## Original material graph path bounds and explicit cut semantics

All 45 unordered pairs in the 10-point cut-open planar chart tested. Each cut graph edge is one original material edge with identical rest length. Dijkstra graph path lengths are lengths of explicit valid material polylines (upper bounds on intrinsic continuous distances, not exact geodesic). Straight developed chord is no greater than the available cut-graph material path length for **45/45** pairs, unchanged 0.01 mm numeric comparison band. 38 pairs keep the same shortest path budget as before cutting; none violates that original bound.

Six pair comparisons would violate their pre-cut local and original full-panel graph chord upper bound if one pretended the cut had not occurred. Every one of those six has an explicitly interrupted shorter path: cut graph path budgets are longer, and no original available intact local path is violated. Example two flat copies of source identity 7161: pre-cut distance 0, opened flat gap 7.608922 mm, valid cut path through dart apex 29.210623 mm. No length magically appears in the original material; after stitching the two equal legs, identifying the copies exactly restores the original face/edge identities and original material graph. The six interrupted comparisons are reported, not silently dropped or relaxed. Full-panel material paths outside this local cut domain and other panel constraints are **not** asserted to be compatible. This positive local result does not establish an all-panel admissible choice of dart paths.

## Decision: local geometry demonstrated, whole sleeve/garment HOLD

The exact concave dart-open **eight-triangle** local fragment is constructively realizable in the plane under the stated cut/identity/metric constraints, unlike the previous cyclic layout. This gives a genuine small geometric foothold: explicit material cuts and paired stitch correspondence, rather than skin-derived deformation or arbitrary flat circles. Sewing forces, real thickness, material anisotropy, chosen grain, manufacturable allowance, practical dart length, full intrinsic pattern development, fit to skin and lower layer, full finite body/layer/self contact, and visual drape are not verified. The original right-front sleeve has 1,018 other unresolved interior angle defects; the previous complete neutral garment failed finite intersections. No full sleeve assembled, pose raised, animation, body or cloth contact candidate created; no source rest metric/shape changed. No extrapolation from a tiny local witness to a production-ready sewing pattern.

Worst remaining faults:
1. Complete neutral six-panel garment and full right-front sleeve still have many incompatible intrinsic curvature/boundary dimensions and prior finite body/layer contact failures. The local success does not correct them.
2. The exact cut-open fragment fits a mathematical stitch-line geometry only: seam allowance, actual fabric/thread/grain, force, and manufacturability remain unknown.
3. Whole-body garment topology/pattern quality, physical fit, self clearance and animation remain unverified.

Reproduce from this research branch using the prior verified local C-pack:
```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/diagnose_local_raglan_dart.py --c-pack /path/to/verified/c-pack --draw
```
Synthetic cone-like positive-curvature dart control PASS (metric/area, no positive-area overlap, rejoin exact). Real candidate exit 0, evaluation CPU 1.796 s excluding pack read/draw. Derived diagnostic diagram 1000×560, SHA256 08fbe199118bc0680fa818092852309e2cfa90c048f296074946f6e043adf9cc; actual neutral source patch location and source-front projection vs exact cut-open 2D chart, not a new garment render or transferable manufacturing template. No raw source geometry/weights distributed. Research only; main unchanged.
