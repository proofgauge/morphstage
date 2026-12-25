# Lowest sampled independent neck and upper armhole connection (measurement; HOLD)

Base research: [149d6daf](https://github.com/proofgauge/morphstage/commit/149d6daf6202b6fbf2a0e63637b47ef7115917d2).
Prior body and same-material lower dressing seed: e112ca54 and the current two-panel branch. Nothing in runtime, the published default, the lower seed or its clearance criteria changes. No new upper garment, loft, images, simulation, wind, or raw source geometry in this branch.

## One geometric position rule before evaluation

Historical source: Harold Koda, Metropolitan Museum of Art, [The Chiton, Peplos, and Himation in Modern Dress](https://www.metmuseum.org/essays/the-chiton-peplos-and-himation-in-modern-dress), read 2026-12-25 JST in the previous documented study. A releasable shoulder-fastening interpretation lets the head-entry problem and the **fastened wearable neckline** be separate; this is a topology inference, not a documented ancient seam dimension or a guarantee of dressing. No external images or models are copied.

Use actual GNM joint-aware current morph, idle .36 s, same walk-cycle t=0 material rest. Existing official weights SHA256 262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353. The prior proximal neck-bone scan contains shoulder/torso, so use the same already-declared nine axial stations of actual neck-dominant skin (2,399 vertices, axial 98.546–231.878 mm). A section qualifies only when its source-edge graph has a unique simple, genuinely closed axis-containing component and **every crossed face of that component is neck dominant**. Select the first by increasing station index, not narrowest perimeter, and do not choose based on observed clearance. The criterion is rig-derived anatomy, not a clinical landmark. It determines the lowest sampled independent station (13.333 mm grid), not the continuous infimum or a universal collar position. The left/right arm contours remain the first of the previously declared qualifying upper-arm stations (t=.25); each is wholly dominated by its corresponding arm.

For each arm, select the maximum world-up-height point of its actual contour, then the lateral neck point toward it. Repeat this same rule once on the existing 16-sided circumscribed padded polygon. No nearest-superior-half endpoint optimization or extra radius, angle, offset, or station search. Measure the endpoint Euclidean distance as a necessary lower bound on *any rectifiable path with these endpoints*. The direct chord is a negative/feasibility diagnostic, not a sewn shoulder shape; one pre-existing superior-facing skin graph gives a candidate joining path with the same 8.02 mm normal offset. Its entire finite segment set must clear all actual skin triangles by 8 mm, including the prior 0.01 mm numerical hold band. Neither the chord nor the graph path is assumed safe.

## Actual measurements

|Same body, fixed anatomical selection|Prior narrow ring (0.7)|Lowest sampled wholly neck section (0.5)|
|---|---:|---:|
|Axial location above neck joint|191.878 mm|165.212 mm|
|Actual contour|429.199 mm|462.687 mm|
|Convex perimeter|427.591 mm|459.104 mm|
|Circumscribed padded loop|483.934 mm|516.250 mm|
|Whole finite skin pair candidates|2,248|1,828|
|Exact below 8 mm|205|458|
|Exact threshold band|12|3|
|Minimum exact distance|6.880056 mm|4.540571 mm|

At 0.4 the closed contour still intersects 197 neck-, 22 left-shoulder- and 12 right-shoulder-dominant faces (553.043 mm perimeter); 0.5 crosses 231 neck-dominant faces only. At 0.6 there are 230 neck-dominant faces; at 0.7 head faces enter. This is the reason for the lower neck station, **not** for its observed worsening. Head entry remains independent: convex projected head perimeter 663.206 mm, fixed padded projection 724.772 mm. Fastened loop/head-entry mismatch is not by itself a failure of the historical releasable-shoulder variant; no head-entry motion is simulated.

### Why the section remains geometrically unsafe

The fixed 8.02 mm in-plane construction is only a 2D clearance envelope. Among the 458 finite neck deficits, **336 body triangles are entirely below the cut plane, three entirely above it, and 119 straddle/touch it**. The worst finite pair is neck-dominant, with all body-face axial coordinates between −6.420 and −3.828 mm from the cut plane; distance 4.540571 mm. 457 deficit pairs are neck-dominant, only one left-shoulder-dominant. This establishes the 3D neighboring skin, not simply a misguided facial or arm label, makes the low planar ring unsafe. A face completely outside the cut can violate 8 mm. No increase of the offset is attempted.

The same arm openings reproduce their prior result: left/right raw circumference 400.776/399.683 mm, padded 456.972/455.981 mm, and actual contour center offset from the associated joint axis 54.580/54.459 mm. Below-threshold pairs 88/81, minimum 7.210900/7.151922 mm. Left 36 and right 34 of these failing pairs are entirely off-plane. Worst left/right triangles are entirely on the nearer-to-shoulder side of their respective arm sections. Both complete opening rings still HOLD.

|Selected superior-arm endpoint join|Left|Right|
|---|---:|---:|
|Raw skin contour endpoint distance|268.637 mm|272.588 mm|
|Fixed padded endpoint chord|262.943 mm|267.275 mm|
|Exact direct-chord finite candidates / deficits|488 / 63|533 / 72|
|Minimum direct chord|0 mm|0 mm|
|One offset shoulder graph path incl. connectors|299.191 mm|301.812 mm|
|Finite candidates / deficits / threshold band|543 / 131 / 48|556 / 130 / 38|
|Minimum graph path finite distance|7.554183 mm|7.369913 mm|

The prior 25 mm wrap join (ours) is impossible **for these chosen endpoints** even before body clearance: its length would be below the Euclidean separation by 237.943/242.275 mm. The new route is shorter than the earlier 322.672/336.097 mm candidate, but both direct connections intersect actual skin and both guided routes fail the unchanged finite gate. This does not prove no other style of chiton or fastening can be worn. The conditional one-shoulder-release boundary lengths = 1.571603/1.575854 m only; both released 2.631208 m. Half that is 1.315604 m, a conditional material-length account for that topology, not a usable pattern.

## Verification and next decision

The finite audit uses exact stored binary32→common integer coordinates, conservative expanded AABB against all 63,496 actual skin triangles, then exact rational segment-triangle closed-set distance (segment/face crossing, vertex/face, point/segment, edge/edge). All seven exact controls passed, including coplanar overlap, strict interior piercing, parallel crossing projection, exact 8 mm tie and 7.9 mm deficit. Every candidate pair above was examined, none was degenerate or unchecked. The anatomical plane/label classification is a floating section-construction diagnostic (boundary band fails closed), not exact clinical segmentation.

The lower retains previous same-rest material and all 40 cut pins: edge ratios .946421962–1.064926206, area ratios .946332000–1.064876827, total 1.000018734; finite skin 8 mm and old layer 6 mm candidates all zero, all previous lower external/material gates passed. No source material or lower coordinates were modified. Blender 4.3.2 offline, one thread, no additional packages; elapsed actual opening diagnostic 26.845 s after the fixture (fixture 2.190 s), exit 0. Pure segment controls also exit 0. Run from the exact archived source tree:
```sh
python -B tools/probe_chiton_lowest_neck_controls.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  blender -b --factory-startup --offline-mode --threads 1 \
  --python tools/probe_chiton_lowest_neck_top_connection.py
```
See the actual aggregate measurements in `docs/qa/chiton-lowest-neck-top-connection-20261225.json`. No raw GNM vertices or images are stored.

**HOLD.** The three largest remaining problems are (1) the 2D opening dilation ignores adjacent off-plane skin and fails by up to 3.459429 mm; (2) these particular shoulder connections need roughly 260–270 mm endpoint separation and finite safe routing, unlike the 25 mm assumed fastening; (3) neither the physical upper pattern nor its entry, finite self-contact or material strain has been proven. No new loft or dynamic experiment follows.

A mathematically different next step, not an offset search, would be to evaluate the section of the **actual 3D eight-millimetre forbidden volume**, including off-plane triangles, using the existing clearance threshold; derive a connected isolated component before any opening placement. A circumscribed 2D envelope of a plane intersection of the original skin is not equivalent. If a connected component cannot be isolated without overlarge openings, that should remain HOLD rather than inflate the garment or pretend it has a historical dimension. 
