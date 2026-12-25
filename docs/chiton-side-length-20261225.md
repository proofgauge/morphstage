# Fixed-height 687 mm side seams: safe guides and length allocation pass; self-contact HOLD

Base [26a481a](https://github.com/proofgauge/morphstage/commit/26a481a464018fe600135a5566fa1037ee1c1bd3). Execute exact archived upper preflight blob 874e203922c850803c5e7fa8ae1451525ab1fe29; catch only its expected side-boundary HOLD after confirming the previous fixed opening, shoulder, upper boundary-material and subdivided independent fullness results. Same true upper rest height **H=687 mm**, panel width 1,281.8761145 mm, fore/back material chains, fixed lower separate piece, skin, belt and all finite contact criteria. No repositioned underarm or waist anchor, no compression or new rest width/height, no upper faces.

Historical visual motivation retained from Met [Greek marble 03.12.17](https://www.metmuseum.org/art/collection/search/247004), Getty [Taranto plaque 78.AD.294.1](https://www.getty.edu/publications/terracottas/catalogue/26/), and Met [Greek Dress](https://www.metmuseum.org/essays/ancient-greek-dress) [Koda](https://www.metmuseum.org/essays/contemporary-deconstructions-of-classical-dress), read 2026-12-25 JST: fullness can hang down and return at a waist overhang rather than bulging laterally like the failed side V. The separate retained lower and chosen numerical side-fold curve are ours, not an historical pattern or fabric measurement. The actual woven textile studies described in the prior branch do not give this linen's complete bending, hysteresis, thickness, friction or damping. No parameters transferred.

## Single guide domain and finite exact predicate

Plane determined solely by the actual preserved underarm and waist anchors (chord) and outward anatomical lateral axis projected perpendicular. A single grid spacing = 8 mm, with both boundary points stored exactly, longitudinal nodes along chord and symmetric transverse domain bounded by the previous failed full-height bow amplitude rounded to 8 mm cells; actual ±288 mm for each side. 16-neighbour directions with nondecreasing longitudinal station; same-station transverse edges in both directions. No plane, spacing or offset sweep. Graph caps 7,000 nodes / 64,000 edges / 36,000 exact pairs / 256 lazy iterations, 60 s per side. This is a specific finite guide search, not a complete 3D shortest-path theorem.

Use exact binary32 world geometry with expanded common-integer AABB and exact squared distance lower bound, then exact finite segment/triangle (VF, EE, crossing) to test all candidates from **all actual skin faces** at 8.01 mm band and retained lower/belt/footwear at 6.01 mm band; equality in the band HOLD. Degenerate candidates HOLD. For guide edges require no unallowed intersection or numerical near-band with fixed arm, neck, opposite-arm and refined waist opening lines (one shared exact assigned endpoint allowed, never collinear overlap). The final complete curve uses the prior exact opening-intersection test; no additional minimum-distance claim between unrelated final opening lines is made. The previous lazy optimistic shortest-graph scheme is used: unknown edges remain optimistic for lower bound only; certified invalid edges/nodes removed; a verified optimal optimistic path closes the length bracket. Integer nanometre interval lengths, no claimed unrestricted shortest optimum.

|Measured side guide|Left|Right|
|---|---:|---:|
|Actual fixed chord (mm)|394.771154|391.718176|
|Nodes / edges|3,723 / 28,678|3,650 / 28,103|
|Certified shortest monotone graph arc bracket (mm)|394.771133–394.771183|391.718159–391.718208|
|Verified guide segments|50|49|
|Skin exact finite candidates / below+band|12 / 0|6 / 0|
|Skin min candidate distance (mm)|11.872559|12.165005|
|Retained lower candidate count / below+band|12 / 0|4 / 0|
|Retained lower min candidate distance (mm)|6.037288|6.860401|
|Nominal surplus required for H (mm)|292.228817–292.228867|295.281792–295.281841|

Both direct-side guide graphs have a feasible shortest first optimistic path at unchanged clearance; belt, sandals and opening/self line tests pass. But even the old minimum actual edge ratio .92 demands material side arc >=632.04 mm, far exceeding either safe guide. A short guide cannot be issued as the material side seam or compressed to fit.

## One length-defined waist return fold (not a length-only contact guess)

Fix the split point at the first guide node at two-thirds of the chord station (lower third of the side). Shorten only its **prefix** by deterministic greedy farthest exact-clear chord shortcut within that verified guide; both actual prefixes become one safe segment of about 264 mm. No split-point optimisation for resulting clearance. Replace the tail by a single cubic return curve with departure tangent equal to the actual last prefix segment (downward), and arrival tangent pointing upward and medially into the same fixed waist endpoint. The latter is a geometric interpretation of a single returned waist fold, not a measured garment shape.

The two cubic control handles have one common length lambda, selected **only** by a one-dimensional material length equation: remaining target = exact H minus midpoint of verified prefix arclength interval. The final chosen curve uses 96 fixed parameter-coordinate samples; each stored spatial edge is independently audited. For fixed sample parameters each edge vector is affine in lambda, so sum of Euclidean norms is convex in lambda and is minimized at lambda=0 (straight monotone chord). Thus on lambda>=0 length is nondecreasing; bracket [0,H], then fixed 56 bisection steps for the target arclength, not iterative clearance tuning. The checked object is the actual finite binary32 polyline, not the continuous cubic between stored points. Smoothing later would need a distinct contact audit.

As a supplemental geometric anti-kink screen (ours, not cloth physics), require finite nonzero segments, maximum local turn <=60 degrees and only downward or downward-then-upward monotone vertical direction sequence (ignore 1 µm numeric increments). Still require exact self line finite clearance, old 0.01 mm uncertainty band and old layer/skin gates; the shape screen is never presented as natural material appearance.

|Final length-preserving side polyline|Left|Right|
|---|---:|---:|
|Verified straight prefix length (mm)|264.000045–264.000046|264.000011–264.000012|
|Remaining chord (mm)|130.771108|127.718165|
|Tail material length target (mm)|422.999955|422.999989|
|Solved cubic handle length (mm)|273.700179|274.516152|
|Actual stored full arclength (mm)|686.999954–687.000051|686.999929–687.000026|
|Material ratio interval|.999999051–1.000000957|.999999081–1.000000854|
|Exact skin candidates / below+band|106 / 0|102 / 0|
|Exact retained lower candidates / below+band|34 / 0|16 / 0|
|Forbidden opening crossings|0|0|
|Max numerical local turn|20.272°|19.219°|
|Depth below waist (mm)|116.003|117.657|
|Maximum outward from waist anchor (mm)|89.924|89.932|
|Vertical sign sequence|down then up|down then up|
|Nonadjacent finite self pairs|4,560|4,560|
|Exact zero self-intersection / uncertainty-band pairs|0 / **1**|0 / **1**|
|Min exact nonadjacent distance (mm)|0.000006219|0.000000117|

**Material arclength and external finite contact pass for both stored curves.** Common side rest height remains exactly 687 mm with rational proportional segment rest assignment; each candidate line meets all its unchanged world/rest edge ratio bounds, body/retained layer and opening-line criteria. The old original outward V's 45/38 below-body defects are absent in these two new length-defined curves. The numerical direction screen also passes (single descent-return, no harsh intersegment kink). However the new exact finite self line oracle finds one near-coincident nonadjacent pair on each curve. Both values lie far inside our existing 0.01 mm numerical uncertainty band. **There is no exact-zero intersection claim, but both are unresolved and inadmissible.** A tiny positive line separation is not meaningful physical cloth space. No new rest or curvature/clothing property can be invented to label it safe. Joint-side PASS requires each side self-contact to pass, so no mutual-side acceptance or upper cloth surface generation.

## Largest remaining problems and conclusion

1. Both returned folds store the needed 292–295 mm length surplus in actual space but create a self-proximate nonadjacent pair. The approximately nanometre/subnanometre separation below old numerical band fails, despite safe external contacts. The exact near-band result is enough to stop this geometry; the offending pair's precise feature/location was not exported or isolated beyond the aggregate independent check. A next geometry should explicitly create distinct finite incoming/outgoing lanes (or differently supported topology) before the arclength solve, not another unconstrained handle/offset search, and cannot invent real cloth thickness.
2. A smooth numerical one-return line is not a naturally supported historical seam. The measured 116–118 mm downward return and ~90 mm outward extent need actual fabric and load-path justification; no belt support or shape appearance is proven.
3. No upper panel area/diagonal rest metric, finite cloth-face/body contact, self contact/coverage, dressing entry, walking or wind response has been established. The previous finer fullness boundary, top openings, shoulders and material graph remain good but do not supply those proofs.

Whole garment remains **HOLD, faces 0**. This is a static side line and necessary material-space experiment; no cloth is forced to grow through the lower and no invalid boundary is passed to a surface builder.

## Reproduce

Same exact original source chain and authorized GNM weights SHA256 262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353, Blender 4.3.2 offline one CPU thread. New side guide/return and independent contact tests total 81.729 s after replaying previous fixtures; exit 0. Both guide graph searches themselves under one second; the exact all-candidate curve and self checks dominate. Nine independent small mathematical controls passed: monotone fixed endpoint graph, 8.02/8.01 and 6.02/6.01 old thresholds with crossing negatives, exact permissible own endpoint, collinear overlap and unrelated ring crossing rejects, fixed-endpoint length-root, numerical smooth-return and sharp/repeated-turn negative. No new package.

```sh
python -B tools/probe_chiton_side_length_controls.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  blender -b --factory-startup --offline-mode --threads 1 \
  --python tools/probe_chiton_side_length.py
```

Aggregate evidence `docs/qa/chiton-side-length-20261225.json`. No raw model vertices, external research images, 3D meshes, upper faces, render or dynamics stored. Both openings and refined fullness endpoints unchanged; fixed lower data/rest byte-exact. Existing 8/6 and self HOLD band maintained; main/runtime untouched.
