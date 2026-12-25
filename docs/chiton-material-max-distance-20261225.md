# Immutable-material animation guide, Max Distance and Anim Drive masks: research contract; physics HOLD

Research successor independent of the rejected upper-surface experiments, base [9603bf28](https://github.com/proofgauge/morphstage/commit/9603bf28c7450df0a5607eb11b2df570e2524641). The previous upper side seams are not modified or approved. Use the same actual studio_turntable current GNM morph, greek_chiton/youtube_safe/linen, exactly numerical walk_cycle t=0 rest band (source material IDs **120–519**, 400 vertices/720 triangles/1,120 edges). Original 40 material cut pins fixed in every actual sampled pose, original rest and geometry ownership unchanged. This is a portable game-style *constraint data* experiment, not a Chaos simulation or implementation, not a new mesh, material law, GPU verification or production integration.

## Primary resources and interpretation

Epic's official [Clothing Tool](https://dev.epicgames.com/documentation/unreal-engine/clothing-tool-in-unreal-engine?lang=en-US) and [Chaos Cloth Max Distance config documentation](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/ChaosClothAssetDataflowNodes/FChaosClothAsset-_20/DATAFLOW_NODE_DE-?application_version=5.8), read 2026-12-25 JST: maximum movement is relative to a particle's animated skinned location; a zero maximum makes it kinematic. The separately weighted Anim Drive pulls toward the animated position with spring/damper behavior. Epic's [UEFN asset configuration tutorial](https://dev.epicgames.com/documentation/en-us/fortnite/configure-the-clothing-asset-parameters-in-unreal-editor-for-fortnite) explicitly treats skin weights, constrained distance, drive, stretch/bending and collision as distinct configuration steps. Do not copy example constants or imply a garment's material is calibrated by those settings. We reuse these abstractions (not Epic code, package or engine); dimensions in this research are metres.

For related mesh-resolution work, Narain, Samii and O'Brien (2012), [UC eScholarship record](https://escholarship.org/uc/item/5s1775xd), [authors' publication](https://jamesobrien.com/papers/Narain-AAR-2012-11/index.html), indexed original paper pp. 2–6 verified 2026-12-25 JST. Full PDF endpoints were blocked on direct open; publisher abstract and page-indexed original excerpts were available. Their adaptive anisotropic approach uses material-space correspondence and directionally weighted curvature/compression/velocity gradients, not more render triangles alone. In the indexed p. 3 text, nodal mass is assigned from incident **material** triangle areas and material areal density; seams have separate material coordinates. Inserting vertices changes the simulation mesh, not automatically the continuum material; coarsening/remeshing needs state and contact safeguards. The authors' implementation has non-profit licensing conditions ([Berkeley official ARCSim page](https://graphics.berkeley.edu/resources/ARCSim/index.html)); no source code or data copied, no actual adaptive/physical mesh refinement in this branch. Other agents handle actual resolution and material mass experiments, independently of this mask.

## Exactly two different maps, determined from material IDs

For each angular material column use the actual immutable rest graph's vertical edge arclength from the pinned row to each row, divided by the column's total length to the hem. Call this s∈[0,1]. Define normalized freedom weight f=3s²−2s³, and independent normalized animation-drive profile a=1−f, both numerical **ours**. They are not factory physics coefficients. For a specified global radius scale L (metres), the maximum-distance constraint is

```
|| x_i - g_i(t) || <= L f_i
f_i=0 ==> x_i exactly equals g_i(t), kinematic.
```

The actual guide g_i(t) is separate from the material rest; the drive profile a_i is a possible weighting for a future calibrated, backend-specific spring/damper, not a force or compliance applied here. In particular a=0 at the hem means no animation-drive attraction, not a stationary hem or no structural force. Pin positions come from the original authored support target and are exact, never moved by the map.

This gives a continuous piecewise-linear material-coordinate mask over existing triangles, monotone in every material column, not reauthored from posed world height. Exactly 40 IDs have f=0 and 40 ID hem values f=1, with no other zeros/ones. The same edge interpolation from either incident triangle agrees; any future conforming physical mesh refinement must interpolate this profile by original material ID/barycentric coordinate, retain the kinematic pin boundary and update binding correspondence explicitly. Render subdivision is not a physical refinement or a newly painted mask.

|Band material row (local)|Actual material arc length range from pins (mm)|Mean maximum-distance weight f|Animation-drive weight near|
|---|---:|---:|---:|
|0|0|0|1|
|1|67.1–69.0|.034728|.965|
|2|134.1–136.2|.126343|.874|
|3|201.2–203.4|.258729|.741|
|4|268.3–270.8|.415775|.584|
|5|335.4–338.3|.581307|.419|
|6|402.5–406.3|.739154|.261|
|7|469.5–474.3|.872664|.127|
|8|536.6–542.9|.965289|.035|
|9|603.7–611.6|1|0|

Maximum adjacent edge weight difference .167514652. Active pre-existing guide skin joints **hips and spine_1 only**; no per-leg or knee attachment is introduced. Knees must influence the cloth through real finite contact and dynamic material response rather than a separately knee-skinned hem.

## One actual kinematic guide, not motion synthesis

Reconstruct pure LBS of the **same immutable walk-rest positions and fixed skin index/weight arrays** using each actual evaluated pose's final oriented/planted joints and corrected world rotations. The same-own-rest LBS comparator matches the evaluated zero-force original authored pose with max transform discrepancy 0.245756 µm across the 25 walk samples. This is a transform validation only: per-pose original authored rest differs from the fixed material by as much as 8.029110 mm, and is never substituted for it.

Keep the pre-existing 40 actual support targets byte-exact. Extend only the residual translations between raw pure-LBS fixed pins and their actual targets by the existing material-edge-weighted graph Dirichlet minimizer. It minimizes a numerical squared residual displacement-gradient objective, not elasticity, material bending or a collision push. Maximum raw pin residual 6.511292 mm in sampled walking; correction does not change the immutable rest or material IDs. Actual force/relative wind/turbulence zero. All 25 ordered walk samples at 24 fps use this same map and source material. The known idle preparation seed from previous research still independently passes fixed-rest material and external contact gates.

Actual guide motion is not itself physical cloth. At 24 fps guide max speed (including authored pose/plant transitions) ranges from 4.873 m/s at the pinned row to 6.452 m/s at the hem; p95 2.870–2.901 m/s. A lawful physical solver might choose different positions within possible bounds; none was run here. Even the numerical guide's true material metric is not always valid. Across all 25 walk poses: true edge ratio range .870390–1.096519, face-area ratio .870114–1.096817, total area ratio .999999956–1.000123183. Six frames (7, 17, 18, 19, 20, 21) exceed the existing [.92, 1.08] local edge/face intervals, with at most three bad edges and three bad faces. Near total-area ratio one is not a proof of local strain.

## Necessary radius witnesses in real skin contact

Choose only one diagnostic global scale large enough to cover:
1. the already independently verified idle same-material seed's actual displacement from this guide (upper bound per fixed f_i); and
2. exact necessary displacements of the actual guide found at predefined walk frames 0, 8, 12, 19, 24, with no claim that a solution exists.

For a true guide vertex close to an actual body face at distance d<8 mm, moving to at least 8 mm from that actual body witness requires a displacement of at least 8 mm−d (reverse triangle inequality). For a finite guide triangle intersecting actual body skin at a material point with barycentric coordinates b_i, the allowed displacement at that point under independent max-distance spheres is at most sum_i b_i L f_i. Therefore the exact crossing supplies a necessary inequality L sum_i b_i f_i ≥8 mm. Compute these witness lower bounds using exact stored binary position rational barycentric and finite noncoplanar segment/face predicates. Use square-root enclosures for the point/face gap; never use a closest-point *distance* to pretend actual physically necessary movement has been fully measured. Exact point/face deficits and both crossing directions are included; edge-edge and coplanar near-deficit witness optimization is not exhaustive. Keep the earlier whole finite face diagnostic and its 8 mm/6 mm and 0.01 mm thresholds unchanged. A positive witness involving total f=0 would be a fixed-boundary contradiction (none in these checked samples).

Also measure material anchor reach necessary bounds: each world-space edge is at most 1.08 times its immutable rest edge, so a world position must be in the intersection of balls centered at all fixed pins with radii bounded by shortest **upper** rest-material graph lengths. Exact picometre upper edge lengths times 1.08 and shortest path sums give conservative necessary leash intersection radii. Positive candidate gaps are validated with exact rational Euclidean brackets; none positive in the sampled states. This does not prove joint feasibility.

|Real guide sample|Skin finite bad|Strict skin crossings|Exact noncoplanar crossing witnesses|Necessary global L from actual skin witnesses (mm)|
|---|---:|---:|---:|---:|
|idle .36 preparation|0|0|0|0|
|walk frame 0|578|126|252|17.695426|
|walk frame 8|483|118|236|10.482755|
|walk frame 12|650|128|256|17.498591|
|walk frame 19|423|106|212|17.307141|
|walk frame 24|661|146|292|13.123450|

The vertex signed proxy at frame 19 reports **zero** wrong-side vertices, while the full finite face gate finds 106 strict skin crossings. Frame 8 additionally has 44 bad right-sandal finite pairs including 16 strict, not counted in the skin-only necessary radius calculation. Geometry-based Max Distance must never replace actual finite face-body and layer contact; only these five walk poses have contact checked, not all 25 or their continuous sweeps.

Actual closest necessary fixed-map witness raised the skin-based global radius floor to **17.695426499 mm** (frame 0, skin edge/material face, material IDs 306/307/346, weighted f=.452094218). The known valid idle seed needs only 0.055020532 mm global scale: max actual seed/guide displacement 7.771 µm. This is a scale required for that particular verified witness seed, not a universal minimum to have any feasible state.

The research trial scale is therefore **17.696 mm** (micrometre-rounded-up observation envelope lower requirement). It is *not an adequate collision deformation radius*, physical measurement, advised production value or solution: actual deep penetration, signs, face area, other layers, material graph, self-contact and dynamics may require more or different freedoms. No simulation is run. The old known valid idle seed lies inside all 400 proposed spheres including exact zero-radius pins, independently of the lack of a feasible walk result.

At this trial scale, sample radius by material local row: 0 mm at pins, about 0.599–0.629 mm next row, 2.203–2.257, 4.531–4.607, 7.301–7.397, 10.231–10.330, 13.032–13.119, 15.412–15.468, 17.071–17.091, and 17.696 mm at hem.

### Why that map alone is insufficient

Each edge's guide-center distance d and independent endpoint radii R_i,R_j permit world-edge distances as large as d+R_i+R_j and as small as max(0,d−R_i−R_j) in isolation. At the above diagnostic scale across the 25 actual poses, 851–853 of 1,120 edges could exceed the 1.08 rest-length maximum; 852–855 could fall below .92. The most permissive individual edge reaches about 3.2453 times its rest length. These are possible independent sphere excursions, not actual simultaneously realized cloth states. They prove the distance cap alone cannot promise material-edge strain, let alone bending, face area, self contact or physical knee-to-hem lag. Anim Drive is not a substitute for those constraints either. No calibrated force or dampers are chosen.

## Portable data structure and reproduction

`docs/qa/chiton-material-guide-map-20261225.json` stores the actual derived source-material-ID-ordered mask arrays: longitudinal fraction, max-distance weight, separate animation-drive weight, and explicitly research-only trial radius in metres. No raw body/rest/world source coordinates or protected model data are stored. It is suitable for a future shared data layout for CPU and GPU constraints, but no backend has executed a cloth solver or compared GPU vs CPU; preserve the same material chart/IDs, exact pins, unit semantics, contact thresholds and separate solver/material before that future experiment.

Same verified GNM weight SHA256 262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353, Blender 4.3.2 offline, one CPU thread. Actual new map/ordered guide and exact witness diagnostics 82.224 s, exit 0. Nine independent exact/small mathematical controls: rational sqrt enclosure, exact barycentric crossing necessity, edge-interior weighted cap, vertex/skin-gap bound, actual intersecting triangle positive and zero-weight contradiction, material-anchor reach lower bound, fixed monotone material map/continuous edge transfer, and radius-alone edge-strain negative control. No physical exercise, dependency or cost.

```sh
python -B tools/probe_chiton_material_max_distance_controls.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  blender -b --factory-startup --offline-mode --threads 1 \
  --python tools/probe_chiton_material_max_distance.py
```
Run from the exact archived runtime tree with verified official asset. Full aggregate evidence `docs/qa/chiton-material-max-distance-20261225.json`. Main/default unchanged. Material rest byte-exact, 40 pins exact, original material ID structure preserved, all prior upper side-fold HOLD retained. **Constraint-map design and measured necessary envelope only; actual natural cloth, material calibration, finite temporal contact, wind, knee response, and physical refinement HOLD.**
