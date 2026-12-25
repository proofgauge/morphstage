# Adjacent raglan saddle: exact local material seam, not a full pattern

2026-12-25 JST. Research only. Preserve the exact local positive-dart proof in 4c8aab87504f3fe3e28af025a05d1d593ad0d39e. Generalize just one adjacent concentration of the actual neutral front-right sleeve material metric. No new garment shape, pattern allowance, production file, skin correspondence, body contact threshold, pose, cloth simulation, or main change. **Local geometric result positive; whole pattern, garment physics and visual fit HOLD.**

## Source

Same exact official-derived neutral C-pack (body.bin SHA256 `c8082e759d18659407215d3abd6ee993c0ae3e256f26d371957c89d6c1d8da3f`), existing Athletic neutral state (empty pose corrective map), sport_set, sleeve_length 1. The prior 7,468-vertex/14,674-triangle source top, the same split (672 subdivision nodes), and the same six measured panel layout are retained. Right-front material panel: 2,372 triangles, 336 boundary nodes. Four garment openings unchanged: hem 1,781.407848525, neck 983.357459461, cuff R 314.325596525, cuff L 319.536677385 mm. These are measurements of this source, not archaeological/body standards. No raw pack, coordinates, photographs or external patterns distributed.

Previously inspected apparel primary sources, 2026-12-25 JST (see 4c8aab87 for detail):
* Ohashi et al. 1982, [actual raglan front/back patterns and wearer views](https://www.jstage.jst.go.jp/article/jhej1951/33/2/33_2_90/_pdf/-char/ja#page=2), Figs. 1–8: not a cyclic boundary.
* Sekiyama et al. 1985, [curved fabric construction by darts and seams](https://www.jstage.jst.go.jp/article/senshoshi1960/26/9/26_9_391/_pdf/-char/ja#page=2), Figs. 2 and 8: distinguish a cut-line, a joined curve, and actual fabric formability.
* Saijoh et al. 1976, [armhole seam allowance and strength](https://www.jstage.jst.go.jp/article/jhej1951/27/4/27_4_279/_article/-char/en), abstract only: strength depends on actual fabric, yarn direction and allowance. Real material, seam strength, and manufacturing allowance unknown, no coefficients inferred.
* Masuda et al. 2026's [intrinsic curved-surface developments](https://www.jstage.jst.go.jp/article/jte/72/1/72_250811a/_pdf/-char/en#page=2), previously read as part of 33267037.

No pattern, image or quantitative dart/allowance recipe copied. The angle-sign argument below is a direct piecewise-Euclidean proof for our measured mesh, not a claim that apparel papers prescribe these tiny seams.

## Adjacent measured curvature and negative control

Use the union of the established eight faces (complete source apex 7403 fan and concave raglan 7404 fan) and **one complete additional interior vertex fan**. Among the four other full-panel interior vertices whose complete fan shares at least one old material triangle, take the strongest absolute intrinsic angular defect before any pattern placement: 5942 at −6.205514993° (shares 3 of its 6 triangles with the old chart). Other eligible defects: 7401 −5.915261130°, 5940 +1.255479984°, 7402 +0.227272326°. This gives 11 triangles, 11 distinct source IDs, simple local disk, with exactly two interior vertices 7403 and 5942. Positive vertex 7403 remains +30.197654728° and its original dart 7403→7161 unchanged. The additional 5942 vertex has a measured sector sum 366.205514993°. A single terminal cut at the 5942 apex, leaving its local fan one contiguous sector, cannot yield a non-overlapping exact oriented planar development: angles at that still-common vertex sum to more than a full circle.

Analytic obstruction, independent of the actual single-cut ray: let `rho` be half the minimum altitude from the saddle to the supporting line of the opposite edge among all six incident triangles. Every triangular sector then contains the radius-rho wedge. Since `theta > 2pi` and all sectors must remain in their order with positive orientation, multiplicity-overlap area in this circle is at least `rho^2 (theta - 2pi) / 2`. We measured rho = **1.221843364 mm**, lower bound **0.080845578 mm²**. This is geometry, not a textile-strain limit. The single terminal cut 5942→5941, retaining the positive dart, develops all 11 triangle metrics to rounding precision but actually has one finite positive-area overlapping pair, **2.687461485 mm²** (local source faces 4 and 6 within the 11-face measurement). This defeats an extension consisting solely of a second independent terminal dart. It does not rule out fabric stretch/puckering or a continuing seam. Independent synthetic negative-angle fan control (46.147836° surplus) likewise overlaps under one terminal cut and has no positive-area overlap when separated into two sectors. Prior positive conic dart control still passes.

## One continuing seam geometry, preserving the old dart

To keep all eight old faces and their previous flat chart literally intact, restrict the additional cut-edge choice to the two edges incident to 5942 with both incident triangles in the new material region and whose ends reach the local fragment boundary. They are 5941→5942 and 5942→7455; these are **not** physical panel-boundary endpoints. Cut both, split corner fans by non-cut edge connectivity, preserve all original oriented triangles. There are now two local charts (10 faces + 1 face, 12+3 flat vertices), no interior vertices in either chart; each has an oriented dual tree. Their saddle sectors have angles 344.408667774° and 21.796847219°, total unchanged 366.205514993°. The one-triangle piece is a mathematical local fragment, not a useful standalone garment panel or dart. Continuing construction beyond the two artificial local endpoints is explicitly unresolved.

| Invariant | Actual result |
|---|---:|
| Original material faces → flat faces | 11 → 11 |
| Original material vertices → total flat identities | 11 → 15 |
| Paired seam lengths, 5941–5942 | 7.635546441772092 / 7.635546441772085 mm |
| Paired seam lengths, 5942–7455 | 19.500041248531407 / 19.500041248531407 mm |
| Maximum paired stitch-line mismatch | 6.072e−15 mm |
| Source material area | 453.8614750542471 mm² |
| Sum developed area | 453.8614750542472 mm² |
| Maximum edge-length error | 4.337e−15 mm |
| Maximum individual triangle area error | 2.711e−14 mm² |
| All within-piece finite triangle overlap pairs | 45 checked; 0 above 1e−6 mm² numeric band (max 3.388e−15 mm²) |
| Existing 8-face chart: all 45 pairwise planar chord differences | **0 mm** |
| Existing positive dart mouth gap | **7.608921814776662 mm** unchanged |
| Existing raglan concavity 7404 | −29.49115424537031° / −29.49115424537028° |
| Existing raglan arc 7161→7164→7404→5939 | 38.11373978778943 / 38.11373978778942 mm |

Each seam side identifies the same existing material edge with reverse oriented source corner order; the correspondence in JSON encodes both original face corner rows, both flat edge occurrences and their lengths. Rejoin by source identity exactly restores all eleven original face corners, orientation and material positions. No face removed, no smoothing, no strain-relaxation or artificial material. Separate piece translations in the diagram are display only. This is an explicit stitch-line construction, **no seam allowance supplied** (null); no proof of manufacturing, sewability or mechanics.

## Material graph before/after cutting

Same earlier 0.01 mm path numeric band; Dijkstra lengths supply explicit intrinsic material graph path budgets, not exact geodesics. After cutting, all 69 within-piece unordered pair comparisons respect their respective same-piece path upper bounds; 58 have unchanged local pre-cut budget, all pass. Seven pairs violate their pre-cut local graph path limit, all interrupted by the cuts (no intact local limit violation). Eight pairs violate the original full-panel uncut path budget (maximum 7.608921815 mm: distinct flat occurrences of original ID 7161). One additional full-panel shortcut not captured by the local uncut graph demonstrates why the whole panel must be checked after real seam continuation. Inter-piece planar chord distances are not constrained (pieces not yet sewn). This does not establish that a full-panel cut path that preserves every other material edge exists. In particular 5941 and 7455 are both original interior vertices, so the local cut ends are not accepted full sewing-line terminations.

## Gate / remaining faults, worst first

1. Full sleeve cut network/compatibility not proven: 1,017 other interior angle defects, extra uncut full-panel shortcut, and artificial local seam ends. Isolating one triangle is not a manufacturable shape.
2. Material properties, grain, reserve seam allowances, thickness and force unknown. Geometric edge matching alone neither supplies real clothing dynamics nor guarantees cut/sew practicality.
3. The existing neutral full garment previously failed actual finite skin/layer clearance; this local chart changes no body, clothing surface, contact solver or forward motion, and says nothing about raised-arm fit, hem motion or visual quality. The other agent's independently passing closed-opening fixture is a separate result.

No full-panel automatic development, production integration, fit claim or changed dimensions. **HOLD** for the garment. This work identifies an intrinsic sign-dependent distinction: a positive terminal dart can resolve a deficit, while the adjacent measured saddle requires continued cutting/sector separation or a quantified non-isometric textile model. No weakening of geometry/physics checking.

Reproduce (same verified source and branch ancestors):
```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/diagnose_adjacent_raglan_curvature.py --c-pack /path/to/verified/c-pack --draw
```
Previous synthetic positive dart and new synthetic saddle controls passed; actual limited computation exit 0, evaluation CPU 3.135 s excluding pack load/draw. Derived schematic JPEG 1240×600 SHA256 `4d37f3c3575dcd8dc9ed1281aa4f1c82bb7a5e12c0763115f5c26caeea96d8bb`: actual projected measurement panel and local geometry, exact unfolded local charts (not a fabric cutting template or render); no raw assets uploaded.
