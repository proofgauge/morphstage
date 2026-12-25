# Two material support loops and independent bodice/hem freedom (HOLD)

2026-12-25 JST. Narrow real-GNM Athletic source research following 3c9203bc, not a new garment, load simulation, fitting approval or production change. The established right material .20 ring remains unchanged. Old C/D/B official-source body and actual lower / 135° right overhead poses, top/bottom clothing arrays, source IDs, existing 8/6/14 mm validators, and all prior held candidates are unchanged. Existing neutral source mesh is the declared *ours* inextensible material metric, not calibrated actual textile. No new dependency, network access inside the diagnostic, arbitrary ease or paid resource.

## Primary apparel experiments directly viewed (2026-12-25)

* Haruko Makabe (1981), [Basic Consideration for the Ease of Clothing I](https://www.jstage.jst.go.jp/article/jhej1951/32/4/32_4_303/_pdf#page=4), Figs. 3–7 on p.306 and 8–11 on p.307. Actual cotton, zero-ease test garments on four women. Directly inspected the photographs and drawings: restrictive waist/armhole attachment, then cross-cut release at the armhole and waist, allow progressively greater arm elevation. The measured shifts vary across anterior, side and posterior regions. This motivates treating bodice material as free relative to skin and recognizing that hem/waist constraints affect arm movement. It does not imply those numerical displacements transfer to this synthetic source.
* Noriko Okamoto and Fumiko Ishige (1983), [Body Motion and Clothing Construction II](https://www.jstage.jst.go.jp/article/jhej1951/34/12/34_12_798/_pdf/-char/ja#page=3), Table 4 and Fig. 1, p.800, directly inspected. Five subjects, three sleeve-cap heights, measured right/center-front/center-back/left garment rise under different arm elevation. Higher cap increased hem rise in their test, and moving-arm side rose most. The vertical mechanism is distinct from stretching the sleeve material itself. No measurements transferred as dimensions/coefficients to Morphstage.
* Miki Yamamura, Michiko Ishigaki, Mieko Inomata (2020), [Clothes that seem Tight but can Perform Daily Behavior](https://www.jstage.jst.go.jp/article/jsgs/54/1/54_3/_pdf/-char/ja#page=7), Fig. 8 p.9 directly inspected. Experimental shirt photographs at 90° and 180° elevation document changed folds and silhouette without treating garments as skin. Material volume allocation and sleeve/body relative motion matter. The experiment is not a cloth mechanics parameter set.
* Prior 1975 Okamoto/Ishige photographs and Makabe 1988 semi-raglan/gusset-related tests remain in the preceding study.

Fixed supports below are **research constraints selected because the two material loops were measured locally valid**, not a claim that real shirts are sewn onto skin at those locations, that gravity loads are measured, or that cuffs cannot slide in reality. Real hanging clothing is supported by contact/friction and shoulder geometry, not permanent per-vertex skin correspondences. No photos, patterns, measurements specific to a test subject, or external model reused.

## Contract and method

Use the exact proximal material graph after the earlier .20 cut, including the 109 intermediate source cap contour nodes. In both poses fix only the known local .20 loop (83) and opposite cuff (39). Retain old exact material identities. Allow every other proximal material point (shoulder, axilla, neckline, chest, torso, entire torso hem) freely in 3D; not skin-pinned, not rigidly grouped. All valid material graph edges are exact neutral piecewise paths. Dijkstra paths from each of 122 supports supply concrete native path lengths L(i,j); they need not be exact continuous geodesics. A shorter valid path only strengthens the constraints. Inextensibility requires ||A_i − Q_j|| ≤ L(i,j) wherever a material point Q_j is placed.

* Mandatory relocation from legacy target P_j: max(0, max_i(||A_i−P_j||−L(i,j))). For any feasible Q_j this is a lower bound on ||Q_j−P_j||, not a proposed displacement or material elongation.
* **Independent directional proof**: every possible Q_j must obey Y(Q_j) ≥ max_i(Y(A_i)−L(i,j)) and Y(Q_j) ≤ min_i(Y(A_i)+L(i,j)). If old Y(P_j) lies below the lower bound, upward movement by at least that gap is unavoidable **even if horizontal movement and every intermediate vertex are completely free**. Analogous bounds are applied to X and Z. No implication that nonempty component intervals ensure intersecting 3-D balls, contact or cloth feasibility. Same numeric comparison band 0.01 mm, not a fabric tolerance.
* The source graph nodes with relocation bound > numerical band are a mathematically forced subset. Graph connected components refer to native path edges including the interpolated sewn contour; not an artist-painted influence mask or a solver's flexible zone. Report distance bands along the material graph (ours, 0–100, … mm) without inferring pressure, actual elastic strain or mechanical load.
* Two anchor loops must first be mutually compatible with all native path budgets and each retain finite segment contact and original material metric. Active proximal nodes 5,876; fixed 122; free 5,754. 122² = 14,884 directed support pairs and 122×5,754 = 701,988 anchor-to-mobile path bounds per pose. Worst witnesses re-summed over actual neutral graph edges to < 1e-10 m.

## Actual results

Both poses: 0/14,884 support-pair violations above numeric band; actual support ring segment max error 0.000069 and 0.000048 mm (lower/raised), opposite cuff 0.000104 mm in both. Both loops' finite segment vs skin and lower layer have zero strict pairs and below-clearance pairs at 8/6 mm (diagnostic static(unsigned) segments only). This is not a full surface or solid containment gate.

| Whole material free region | Lower | Raised 135° |
|---|---:|---:|
| Mobile points required to move | 322/5,754 (5.596%) | **2,121/5,754 (36.861%)** |
| Violating fixed-support paths | 2,187 | 80,715 |
| Maximum required relocation | 11.629 mm | **149.213 mm** |
| Connected forced components | 210, 110, 2 | **single 2,121-point component** |
| Points necessarily move upward (world +Y) | 0 | **914** |
| Maximum required upward movement vs old target | 0 | **143.233 mm** |
| Points necessarily move downward | 0 | 0 |
| Empty axis interval points | 0 | 0 |

Raised actual worst material path 249.478 mm legacy chord vs native path 100.265 mm. Forced points extend outside the local shoulder: native path distance from right ring 0–100 mm: 198; 100–200: 345; 200–300: 450; 300–400: 451; 400–600: 622; 600–1000: 55. No >1000 mm forced. This is why a chosen shoulder-only solver region is inadequate in this inextensible boundary model.

**Raised hem directional lower bound**: 60/80 require some movement (max 133.319 mm); of these, 39/80 have mandatory upward movement even with free lateral displacement (max 129.583 mm). Neutral right outermost landmark requires at least 129.124 mm upward and 133.319 mm total relocation; left outermost zero lower bound; front midpoint proxy 53.635 mm total, back 68.240 mm total, both without a strictly positive upward component lower bound from these relaxed inequalities. Cap 51/109 necessarily upward (140.472 mm maximum); neck opening no necessary +Y even though 12/110 points require total relocation. These are **lower bounds relative to the old raised targets**, not measured human garment-lift amplitudes, prescribed keyframes, fabric stretch or guarantees of a solution. The qualitative asymmetry is supported by the apparel experiments; the specific numerical values are solely the actual source metric.

## One narrow candidate: a free, exact-length common vertical torso-hem mode

Since all support pairs and mobile axis-band prerequisites are compatible (necessary only), test one deliberately restrictive but reproducible hem-only motion family. Keep the original 80-point neutral hem shape and ideal rigid thorax rotation (polar correction 4.1322e-8 numeric only); permit independent common vertical translation t. This is a **single** mode, not the asymmetrically flexible real garment, not a completed panel. No arbitrary length or rotation chosen. For every fixed support and hem vertex, at fixed horizontal separation r, solve the necessary vertical interval exactly:

```
r = hypot(Ax − Bx, Az − Bz)
(Ay − By) − sqrt(L² − r²) ≤ t ≤ (Ay − By) + sqrt(L² − r²)
```

The intersection of all 9,760 intervals is required. If r exceeds L, reject; tiny negative numeric discriminants remain unresolved, not a pass. If the interval is nonempty, the unique minimum-|t| selection is t = clamp(0, lower, upper). Selection was made **before** contact checks. Not a fitted gravity equilibrium or extra ease.

| | Lower | Raised |
|---|---:|---:|
| Simultaneous allowable vertical interval | [-29.176, 747.033] mm | [134.869, 807.450] mm |
| Selected translation | 0 mm | +134.869 mm |
| Native path positive gap | 0 | 1.11e-13 mm |
| Hem circumference | 1,781.407850 mm | 1,781.407850 mm |
| Max per-segment neutral error | 1.42e-13 mm | 1.42e-13 mm |
| Body finite strict pairs / 8mm deficits | **0 / 14** | **2 / 81** |
| Lower layer finite strict / 6mm deficits | **2 / 111** | 0 / 0 |

Legacy old hem in both poses had 0 strict pairs and 0 deficit pairs with body and bottom, but its material perimeter was overstretched 1,781.408→1,873.994 mm. Exact neutral circumference alone fails contact. Therefore the one candidate is **HOLD**, not attached to any material faces; no solver, no cloth surface or renderer modification. The interval proves only graph reach for a vertical ring family, not feasible positions with 8/6 mm clearances. This selected witness fails; this does not prove every other translation/shape or all garment designs impossible. Do not scan arbitrary heights, relax finite tests, inflate the hem or conceal bad geometry.

Next valid design requires an asymmetrically mobile bodice/hem with independent material constraints, physical support/contact coupling over at least the forced connected region, a legitimate material pattern and textile constitutive parameters, then full finite skin/layer/self, sleeve length/cuff/width, and time continuity tests. The pre-existing shoulder body mesh itself has unaccepted self-intersections, another reason not to integrate.

Worst remaining faults:
1. Legacy whole-body skin attachment is inconsistent with native material reach in a large connected region. No contact-safe free bodice solution yet.
2. Even the one extremely restricted exact-length vertical hem candidate fails finite body/layer segment checks in both poses; nonempty reach does not solve fitting.
3. Actual material tensor, physical boundary/contact/friction, and real sewn pattern remain unidentified. Neither forces, gravity drape nor temporal lag are verified here.

Run from this branch on the same pinned official source/legacy pack:
```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/diagnose_material_load_reach.py --weights /path/to/gnm_body.npz --asset-dir /path/to/legacy-pack --draw
```
Synthetic controls for exact metric translation, empty interval and horizontal infeasibility passed. Actual CPU evaluation 37.929 s excluding source preparation and diagnostic picture. The flat actual GNM illustration is a diagnostic overlay, not a beauty render, not an observed physical garment and not a full-surface candidate; orange = legacy material points whose relocation from old positions is mathematically mandatory, cyan = fixed material supports, green = selected hem boundary mode that failed finite tests. No raw source geometry or weights distributed.

Actual process exit 0. Image 960×758, SHA256 c66b6ce96cd9565bcfdf1a9c4859de33fe575f47f7f2f74bdca22d7332c61394.
