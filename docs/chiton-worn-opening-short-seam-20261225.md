# Actual worn neckline, distinct head entry, upper-arm openings and candidate short shoulder joins

2026-12-25 JST. Research successor to [8f90fc88](https://github.com/proofgauge/morphstage/commit/8f90fc888c2a614b2610d1046a2ac0a31d30b0fa): previous two-rectangle mathematical sewing topology was valid, but an oversized geometric envelope and unsuccessful loft seed failed static material and skin contact. This is **a narrow necessary-condition measurement** on the same current morph and actual idle preparation. No garment mesh or loft generated, no new cutting pattern accepted, no animation, no material law, no images, no main change.

## Historical construction and anatomical distinction

[Harold Koda, Metropolitan Museum Costume Institute (2003)](https://www.metmuseum.org/essays/the-chiton-peplos-and-himation-in-modern-dress), directly consulted 2026-12-25 JST, describes a common construction with two rectangular fabric panels joined at sides and upper edges fastened with sewn, pinned or buttoned shoulder portions, reserving neck and arm openings. A pinned/removable-fastening variant permits a different opening geometry during entry versus wear. We choose that conceptual variant for length-budget research, **not** claim all chitons opened this way, unique seam dimensions or excavated cloth measurements. Prior whole-pattern reference [09606f35](https://github.com/proofgauge/morphstage/commit/09606f35) and [8f90fc88](https://github.com/proofgauge/morphstage/commit/8f90fc88). Every numerical value here is measured on the authorized GNM or our explicit geometric clearance screen, not an historical garment measurement.

The previous large neck envelope treated a clearance outline around the head as a permanently worn opening, centered on a bone location that may not be the surface opening's center. These are different anatomical tasks. On the same current GNM and matched posed joints/skin, approach them separately. Use actual original `idle` .36 preparation pose, old authored walk-rest band and its exact pins still preserved; original source/hash/official asset verified. The real original finite diagnostics for that separate lower setup re-run and pass (same true material edge/area and total, all actual skin/layers candidate failures zero). No changes to lower cloth, pose, release timing or body.

## 1. Actual complete neck contour, not neck-bone range guess

Actual full-skin finite triangle-plane intersections on predeclared transverse planes perpendicular to the neck→head axis. Join intersection nodes only by the exact shared original source-edge identity; no spatial nearest-neighbor closure or invented edges. A usable cut is one simple degree-two closed polygon containing the anatomical axis point, with appropriate dominant existing rig-joint affiliation. Vertex-plane ambiguity, open contour, self-intersecting or ambiguous axis contour is HOLD. Geometry of cut coordinates uses float64 stored mesh interpolation; exact binary line/triangle distance checks are separate. Dominant rig joints are an anatomical proxy, not dissection.

First fixed scan of neck→head joint segment parameters .1–.9 had **zero usable worn neck contours**: 9 actual closed cuts with perimeters 1.53655→.93048 m but dominated by torso/shoulder/upper-arm at lower positions, not a neck ring. Thus a bone-joint interval is a poor worn-neck sampling domain for this actual model. Rather than guess a higher ring, correct the **measurement domain** using the actual 2,399 neck-dominant skin vertices. Their axial projection from the neck joint spans +.098545620 to +.231877835m. Use the same nine fractions of this *skin-defined* interval and select the smallest complete contour dominated by neck (>half neck-dominant faces, no shoulder/arm-dominant faces at the selected section). This is an anatomical correction before constructing a candidate opening, not trial-and-error material geometry. All raw sections recorded including the unsuitable ones.

| Wear section | Actual value |
|---|---:|
| Selected neck skin-domain fraction | .7 |
| Axial distance from neck joint | 191.878mm |
| Actual closed neck contour | .429199m |
| Convex contour perimeter | .427591m |
| Measured contour centroid off bone axis | 1.444mm |
| 16-direction circumscribed opening loop with unchanged 8.02mm geometric padding | .483934m |
| Separate full-head projected convex perimeter (neck-axis plane) | .663206m |
| Separate derived head-entry clearance envelope | .724772m |

The head envelope is centered on the actual projected head data (bbox center in this plane, offset 5.259mm from axis). The worn opening is centered on the actual transverse contour centroid, not on a chosen symmetric bone envelope. Opening polygon comes from the intersection of sixteen support halfspaces of actual projected contour plus 8.02mm (old body clearance 8mm + twice numeric band, no textile thickness claim). No symmetry forced over the large head projection. The earlier .987845m oversized head-centered/top-route candidate was a different design and different projection; its large geometry is not a measured worn-neck requirement. New worn loop .483934m is only ~49% of that previous candidate; new head-entry .724772m is a different purpose. These numbers describe candidate lengths, not a body-fitting product.

## 2. Actual upper-arm contour centers and whole-skin opening tests

Fixed sampled stations t=.15,.25,.35,.45,.55,.65,.75,.85 from actual shoulder→elbow, whole actual skin intersections. Do not select a ring based solely on bone axial coordinates: at .15 (and .85) both sides returned two closed cut components but neither contains the axis; no valid independent arm contour there. For each side the first complete closed axis component consisting of the side's upper-arm/shoulder/elbow-dominant faces is at .25; all selected arm contour faces were dominant on that side's upper-arm joint. Anatomical section centroid is substantially off the model bone axis. Lower alternative stations measured but no second garment ring candidate tried.

| Worn arm-ring geometry | Left | Right |
|---|---:|---:|
| Actual closed contour | .400776m | .399683m |
| Convex perimeter | .400748m | .399653m |
| Actual contour center offset from bone axis | 54.580mm | 54.459mm |
| Pad-envelope polygon loop | .456972m | .455981m |

The previous use of a fixed bone-origin envelope across many upper-arm slices generated greatly excessive loop lengths (.63267/.63590m); this candidate uses the actual worn section center at the first valid station and just one padded local contour. The finite whole-body clearance test is still mandatory because the skin surface is three-dimensional and nearby axial sections/other anatomy can intrude.

## 3. Exact finite segment-to-triangle checks, no geometric assumption of clearance

For the stored-binary float32 boundary/route positions and actual full skin, exact integer lattice AABB expansion at the original 8mm+0.01mm numerical uncertainty band. Every retained segment × finite actual skin triangle candidate computes exact rational distance using endpoint-to-triangle, triangle vertex-to-segment, all segment-edge distances and explicit noncoplanar segment-face intersection. No nearest vertex proxy, no assumption that the 2D support polygon's clearance implies 3D clearance. Distances strictly below 8mm are violations; within the band at or above 8mm are HOLD. All actual selected candidates evaluated; no candidate cap exhausted. 7 independent synthetic exact segment controls pass (parallel, VF/EE and crossing/coplanar cases, exact threshold tie/under-offset), no new package.

| Candidate wearing opening | 16 segments, finite candidates | Below 8mm | Band HOLD | Minimum true gap |
|---|---:|---:|---:|---:|
| Neck | 2,248 | 205 | 12 | 6.88006mm |
| Left arm | 544 | 88 | 0 | 7.21090mm |
| Right arm | 534 | 81 | 0 | 7.15192mm |

All candidate rings fail. The paired local-plane envelopes remain legitimate geometry screens, **not** sufficient actual wearable openings. No widening/normal offsets tuned after discovering the finite neighborhood interference.

## 4. One shoulder route per side, actual superior surface, necessary lengths only

For the selected openings (already HOLD for real clothing), choose the actual neck-loop vertex toward the respective arm center and the nearest superior-half vertex on that actual arm loop. Existing skin graph restricted to neck/upper-torso/side shoulder/upper-arm dominant skin vertices whose actual source normals point upward. One path candidate via nearest offset-surface vertices, shortest graph edges by actual Euclidean length; connects through this anatomically constrained shoulder region, using exactly the existing 8.02mm offset geometry only as a candidate guide. The actual body-source mesh graph path is not a measured sewn fabric path or physical force/bone pin; all finite candidate segments including end connectors are tested against the whole skin as above. No alternative path, changed criterion, widening or iterative collision pushes.

| Actual candidate shoulder route | Left | Right |
|---|---:|---:|
| Opening endpoint direct chord | .285383m | .286941m |
| Actual skin graph path | .316350m | .327553m |
| Offset cloth line candidate incl. connectors | .322672m | .336097m |
| Eligible actual vertices | 3270 | 3273 |
| Path vertices | 40 | 43 |
| Finite segment/triangle candidate pairs | 984 | 1156 |
| Below 8mm | 270 | 254 |
| Numerical threshold-band HOLD | 13 | 25 |
| Minimum true finite gap | 5.74173mm | 7.03827mm |

These are meaningfully shorter than the previous overly conservative midpoint-route .509962/.505393m but **still infeasible as physical clearance paths**. The direct actual endpoint chord alone proves that a proposed 25mm sewn line could not connect *these particular selected opening endpoints* without changing them. This does not establish the required seam length of a real historical garment; the actual wearing position/shape of the openings and shoulder border remain design degrees of freedom. The route here is not cloth construction, contains no material rest or seam matching, and is rejected as actual valid sewing. A closest source-vertex-normal offset does not guarantee the finite segment gap, consistent with the upper-shell pathology.

The removable shoulder-fastening hypothesis gives a useful **conditional opening-length budget** without claiming dressing: on the previous two-panel topology, releasing one joined shoulder merges the adjacent neck and arm boundary loops and exposes the two corresponding seam edges. Conditional neck + side arm + twice route perimeter: 1.586250m left, 1.612110m right. Both released upper perimeter 2.714426m, conditional equal panel width 1.357213m. This exceeds the measured head clearance envelope .724772m as a length budget, but the paths/openings failed, a flexible opening need not be circular, and head trajectory/arm entry remain untested. No valid cut width, history or dressing success follows from this inequality. Previously oversized width 2.14356m was not a required anatomical length. Distinguish a released entry boundary from a closed worn neckline.

## Decision / three worst remaining limitations

1. The real current-neck/arm surface geometry was measured, but all candidate wearing loops fail entire-body finite clearance even though they enclose local actual transverse cuts. A physical garment needs openings defined through full surrounding three-dimensional anatomy, not a padded plane/normal proxy. No head/arm entry trajectory is proven.
2. Proposed narrower shoulder endpoint joins were substantially shorter than the previous arbitrary loft route yet remain too long for the earlier 25mm seed and fail real finite contact. Material line definition and opening placement have to be designed together (possibly a different wearable top opening with a releasable seam); do not increase the offset or retry an unlimited list of shoulder path weights.
3. Actual geometry has not been sewn/dressed in 3D at all here. The prior two-rectangle topology and static lower clear state remain preserved; no new material mesh, dynamic movement, actual cloth coverage, physical load, art or full garment claimed. Only conditional necessary measurements, **HOLD**.

Preliminary joint-domain run ended after finding no neck candidate, with the identical independent arm geometric tests (10.62s after fixture); final rerun adds skin-domain measurement correction before one actual neck candidate and the declared shoulder routes. Final result 31.45s after fixture, all loop/route finite candidate pairs examined completely; shared CPU elapsed, not a speed benchmark. Existing 8mm body and numerical uncertainty band unchanged. No dynamic solver, no forces, no expensive upper loft retry, images/wind/motion 0. No production changes.

## Reproduce

From the verified old compatible runtime and existing authorized source pack. Exact source blobs and official model hash checked. Candidate data loaded in memory for the read-only actual CPU run. No model assets or coordinates published.
```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 timeout 180 blender -b --factory-startup --offline-mode --threads 1 --python <candidate-checkout>/tools/probe_chiton_worn_opening_measurements.py
python -B <candidate-checkout>/tools/probe_chiton_opening_segment_controls.py
```
All anatomical scan records, loop/route numerical evidence and independent mathematical controls in `docs/qa/chiton-worn-opening-short-seam-20261225.json`. No runtime, workflow or main modifications; no paid dependency.
