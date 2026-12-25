# Front-right raglan seam and flat-development prerequisites (HOLD)

2026-12-25 JST. One actual true-neutral front/right sleeve measurement patch from six-panel study 13a39a47. Retain all six sewn-panel topology evidence, four physical openings and their dimensions; do not generate a new garment or modify skin, pose, mesh, fitted style, thresholds or main. The prior cyclic chart failure is now explained at the material boundary and local curvature level. No arm raise, bone tracking, collision adjustment or new texture. No material coefficient assumed.

## Primary geometry and pattern evidence

Directly viewed December 25, 2026 JST:

* Tomoe Masuda and Haruki Imaoka (1998), [3D Torso Surface Curvatures as it Relates to Clothing Design](https://www.jstage.jst.go.jp/article/fiber1944/54/6/54_6_299/_pdf/-char/en#page=8), Figs. 11–12 pp.306–307 directly viewed. Their angle-at-vertex analysis of measured triangulated female torso surfaces distinguishes concentrated Gaussian curvature at interior vertices from signed boundary geodesic curvature. Positive/negative curvature in shoulder and bust makes direct flattening difficult; neckline and armhole have distinct concave boundary behavior. Their sample sizes, curvature magnitudes, and body shape are not our material parameters.
* Tomoe Masuda, Yukio Yamamoto, Tomoyuki Itou (2026), [Features of the developable curved surface shapes in 2D patterns of adult females based on automatic generation of 2D patterns using flattening with the finite element method](https://www.jstage.jst.go.jp/article/jte/72/1/72_250811a/_pdf/-char/en#page=2), Fig. 1 p.2 and Fig. 4 p.10 directly inspected. The original paper distinguishes developable flat pattern curvature (zero interior angle defect), body non-developability and a distinct convex-dummy intermediate. Fig. 4 shows actual different shaped 2D triangulated pattern pieces and curvature changes, particularly underarm/front/back differences. It does **not** infer a physically fitting pattern from boundary lengths alone.
* Prior 1981 Higuchi/Yamada/Isoda [Geometrical Development of the Pattern for the Sleeve Top](https://www.jstage.jst.go.jp/article/jhej1951/32/3/32_3_216/_pdf/-char/en#page=3), Fig. 2 and Table 5: sleeve cap shape and easing depend on arm geometry, attachment angle and geometric development; an exact circular boundary is not the pattern. It tests approximations to the sleeve surface and compares toactual worn construction. No numerical dimensions or fabric shrink imported.
* Prior 1980 Hiraoka and 1982 Ohashi et al. actual sewing/sleeve swing figures were documented in 13a39a47.

Every actual numerical length/angle here is ours, from the same existing neutral material measuring jig, not copied from any person or paper. The source body-derived neutral reference is not itself a validated textile or necessarily developable surface.

## Verified actual neutral input

Directly load the already prepared local C-pack only after body.bin SHA256 `c8082e759d18659407215d3abd6ee993c0ae3e256f26d371957c89d6c1d8da3f` matches. No source rebuild or substituted body. Same actual Athletic morph, empty pose corrective map, sport_set with sleeve_length 1.0, **no FK/LBS**. All four existing neutral opening perimeters exactly match the preceding study to < 1e-6 mm: neck 983.357459, hem 1781.407849, right cuff 314.325597, left cuff 319.536677 mm. Material plane cut 672 nodes; prior exact six-panel layout reproduced. Selected front/right sleeve panel has 2,372 measurement faces and 336 boundary vertices; previous failure was flat edge-length ratio 0.080631–2.336469. Use only this one region.

Before any new calculation, the five boundary segment families were defined by prior actual measurement identities (not skin points): shoulder rail, underarm/side rail, raglan seam, neck segment, cuff segment. Two-family junction vertices kept in their own category. Shared seam dimensions retained: front right raglan 245.205177 mm, shoulder 648.850047 mm, cuff→underarm subset 462.040451 mm, neck segment 132.353629 mm, cuff front arc 186.742724 mm. Actual neutral torso section measurements previously recorded in 13a39a47 (e.g. 1279.181 mm station body width/depth 343.373/301.476 mm, garment 382.092/343.538 mm) remain unchanged; no new allowance is proposed.

## A. Cyclic flat boundary contradiction from real native material paths

Reproduce the same previous cyclic polygon with all boundary lengths exact. For **every** distinct boundary pair i,j (336 choose 2 = 56,280), find a shortest path *in the measured neutral material triangle edge graph*; sum the actual edge lengths L_ij. This is the length of an actual available native material polyline, an upper bound on intrinsic shortest distance, not a claim of exact geodesic. Any exact isometric planar development has straight chord c_ij ≤ L_ij. If a particular proposed boundary placement has c_ij > L_ij by the unchanged 0.01 mm numeric comparison band, no deformation of intermediate points can make that boundary satisfy the original intrinsic metric. A shorter path strengthens this contradiction.

**28,808/56,280 pairs (51.19%) fail.** Failure grouped by boundary families:

| Boundary pair | Failing / total | Largest shortage mm |
|---|---:|---:|
| Shoulder / underarm | **17,733 / 18,526 (95.72%)** | **399.506622** |
| Raglan / shoulder | 2,831 / 3,140 (90.16%) | 328.598210 |
| Neck / raglan | 280 / 280 (100%) | 73.322121 |
| Cuff / shoulder | 2,485 / 3,454 (71.95%) | 101.765175 |
| Cuff / underarm | 1,871 / 2,596 (72.07%) | 73.166392 |
| Each single pure boundary segment paired with itself | 0 above band, all five families | 0 above band |

Shoulder/underarm contributes 61.56% of all known failures. Worst actual pair at boundary indices 84 and 247: cyclic chord **525.937422 mm**, actual native path only **126.430801 mm**. Explicit material edge-path IDs and independently re-summed length in JSON. Since the material path is far shorter than the circle chord, stretching/reshaping only interior panels cannot fix this boundary placement. **The principal error is setting the two long opposing sides of a narrow sleeve as opposite arcs of a large circle**, not a small mismatch in their sewn lengths. The region's actual front projection and the same proposed flat chart expose this geometric reason directly.

These counts do not assert that the actual curved sleeve can be flattened at some other boundary. They isolate and mathematically disprove the previous particular cyclic placement under the strict measured metric.

## B. Native geometry requires both convex and concave boundary turning

For each real material triangle, compute its exact 3D corner angles using atan2(norm(cross),dot). Intrinsic angle sum S at each interior vertex gives concentrated Gaussian angle defect K = 2π−S. At each boundary vertex of a consistently traversed disk, the exact planar interior fan would require signed turn κ = π−S. Numeric angle sign band 1e-6 rad, separate from unchanged length comparison band; not a fabric model. Gauss–Bonnet discrete consistency: Euler V−E+F = 1, interior K sum **−2.305687230 rad**, boundary κ sum **8.588872537 rad**, combined 2π error −3.011e−13 rad.

- 1,019 interior material vertices: 429 positive defects, 590 negative defects beyond numeric band; maximum absolute defect 41.971853°, abs p95 1.638315°. These are the source material metric, not a person's physical cloth. Any nonzero interior angle defect excludes an exact single uncut planar sheet preserving all triangles around that vertex. One global total defect does not replace localized diagnosis.
- Of 336 boundary points, **166 require negative local turns** (concave), 170 positive. Cyclic boundary has only positive turns. Within raglan pure segment 11/20 concave; neck 10/14; shoulder 77/157; underarm 58/118; cuff 10/22. Junction curvature recorded separately because it cannot be attributed to one seam. Native whole boundary total turning differs from 2π due to distributed interior defects, another reason no exact uncut planar layout exists for the measured source metric.

### One local 2D raglan seam curve (same original material segment lengths)

Starting with the same first edge, accumulate the exact required boundary interior fan turns along the 22-node raglan seam, each measured segment length unchanged. This is a **necessary developed boundary curve** under the proposed exact native fan angles, not a full feasible pattern shape or a new sewn contour.

| | Cyclic chart | Local boundary angle development |
|---|---:|---:|
| Seam material length | 245.205177 mm | 245.205177 mm |
| Sum of internal signed turns | +50.263743° | **−19.991783°** |
| End-to-end chord | 236.675684 mm | 233.710817 mm |

After rigid alignment of the identical first edge, max corresponding point displacement **115.087372 mm**. The local developed curve retains all original edges to max error 1.041e−14 mm. The old convex radial arc points in the wrong direction and cannot express measured concave geometry. No free-form stretch or smoothing to hide this mismatch.

### One exact local surface fan development adjacent to that seam

Predeclared region: all true interior material vertices adjacent to any raglan seam material edge endpoint; 22 vertices. Choose the largest absolute native angle defect there, source material vertex 7403. Its complete six-triangle fan has a 30.197655° positive defect. Start on the deterministic smallest neighbor ID (radial edge 5.878626 mm) and unfold each triangle successively in a plane, preserving **every triangle edge exactly** (max numeric edge discrepancy 3.469e−15 mm). Flat accumulated angle only 329.802345°, not 360°. Duplicated start/end radial vertex closes with an unavoidable gap **3.062585 mm**, far above length numeric band. Independent formula 2r|sin(K/2)| agrees to 1.301e−15 mm.

This proves that this actual local closed fan cannot be an exact uncut flat material sheet, even with a different global boundary shape. An appropriate seam/dart/cut, a genuinely different rest material shape, or calibrated physical stretch/ease is required; **we do not specify a new dart size or remove material to satisfy a number**. The fan diagram is cut-open geometry only; no accepted physical plane layout, fit, collision-free 3D representation or nonoverlap claim.

## Decision: HOLD; no new garment or motion

The previous six-panel exact seam topology is retained as a technical result, but the arbitrary cyclic panel shapes fail both the fixed-boundary reach conditions and the measured intrinsic curvature at the raglan/shoulder. Future legitimate pattern research must derive a developed, non-circular shoulder/armhole shape with real fabric/dart distribution and static body/layer contact, rather than glue a sheet to an anatomically curved body. No general claim that all real garments are impossible. The proof is specifically about the given neutral source metric and chosen panel boundaries. No skin correspondence, new seam allowance, production code, shape, fabricated material constant, finite collision threshold, or pose changed. Existing static contact failures in 13a39a47 remain unaltered; no motion attempted.

Worst remaining faults:
1. The narrow sleeve geometry cannot meet the cyclic chart's opposing rails (explicit 399.507 mm native path contradiction).
2. Exact local raglan curve shape and neighboring surface fan cannot be represented by the old convex chart. Nonzero intrinsic curvature requires a real material design decision before a flat exact metric can be claimed.
3. Static neutral contact of the previous candidate remains unaccepted; no proposed new developable shape or improved physical clothing result here.

Reproduce using already verified local C-pack and existing pinned research branch:
```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/diagnose_raglan_development_prerequisites.py --c-pack /path/to/verified/c-pack --draw
```
Synthetic flat fan zero-defect and raised fan closure-gap controls PASS. Actual process exit 0, evaluation CPU 4.335 s excluding pack opening and diagnostic draw. Derived diagram from actual neutral garment panel geometry, exact boundary chord, local seam curve and fan (not a photograph, pattern export or animated render), 1080×650, SHA256 de4d85ea9f89ecd47b0ea350756535384259dcd0efc82229a055422ea5678a1b. No raw source geometry/weights released.
