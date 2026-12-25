# Continuous 3D forbidden-distance sections: three static openings pass; garment HOLD

Base research [b54722f](https://github.com/proofgauge/morphstage/commit/b54722f182ffe3b8d4cf9e01a058bd0c0c73290c). Same actual GNM morph, idle .36 s, lowest independent neck **sampled** station .5 with 231 wholly neck-dominant cut faces, original left/right proximal arm station .25 with 81 wholly arm-dominant cut faces each. The earlier candidate expanded the isolated **2D** contours by 8.02 mm and failed due to off-plane triangles. Neither the anatomical location nor material, pose, radius, existing contact gate, lower seed, or default runtime is changed here. Historical releasable-shoulder entry interpretation and Metropolitan Museum of Art source [Koda 2003](https://www.metmuseum.org/essays/the-chiton-peplos-and-himation-in-modern-dress), read 2026-12-25 JST, remain as documented in the preceding studies. No new ancient measurements are asserted.

## Geometry instead of offset tuning

For a world-space skin triangle T, use its closed Minkowski sum with the Euclidean ball of exact radius r=8 mm. Its intersection with the one fixed anatomical plane Π is a compact convex set. In the plane, this set is the union, over points p of T with signed distance z in [−r,r], of disks centered at the orthogonal projection of p, with radius sqrt(r²−z²). The union of these convex pieces over **all 63,496 skin triangles** is exactly the continuous unsigned skin-distance forbidden section (including the boundary). It is not a sampled grid, a dilation of the original zero-thickness contour, or a measure of the full body solid.

For a direction d tangent to Π, and any fixed z, the linear support of the plane slice of T occurs at a source edge endpoint or a whole degenerate edge, since a plane slice is a segment or point (coplanar triangle: its own vertices suffice). Consequently the support over the inflated triangle section can be found exactly using just the three edges. For nonunit rational plane normal n and rational tangent direction d, define Z = n·(p−origin), X = d·(p−origin), N²=n·n, W²=d·d. Along an edge with distinct Z endpoints, X=c+mZ. The support objective is

```
c + m Z + sqrt(W²/N²) sqrt(r² N² − Z²)
```

over that edge's Z interval intersected with the closed radius slab. Its unrestricted stationary maximum is c+r sqrt(N²m²+W²), at Z*=r N² m / sqrt(N²m²+W²). Compare the sign and squared magnitude of Z* to exact rational endpoints; if outside, use the nearest valid original endpoint. If Z is constant, use the larger X endpoint and the disk term, including slab tangency. All frame vectors, stored world positions and plane-origin values are interpreted as exact binary rationals. The chosen tangent basis is rational and exactly orthogonal to n; its squared norms, rather than an assumption of perfectly normalized floating axes, enter the formula. Squared slab tests are exact. Square roots are enclosed by integer-square-root-derived rational intervals of width at most 10⁻¹⁴ in the radicand's square-root unit. Support upper and lower bounds are rational, never inferred from a finite set of directional position samples. The 16 predetermined rational tangent directions of the enclosing polygon are a finite **outer construction**, not a discrete approximation to candidate contact or proof of a minimum perimeter.

To certify connected components, include every triangle whose exact signed interval intersects the slab. If two active faces share an actual source vertex or source edge meeting the slab, their convex plane sections meet at its orthogonal projection. Thus every such witnessed group is connected. Compute exact interval support along both axes for each witnessed group. A group strictly separated by its cardinal support bounds from every other group is an actual distinct connected component of the union. If bounds touch or overlap, do not infer separation, and HOLD (extra non-source intersections might connect groups). This proves compact connected components, not simply connected boundaries, not how the head or an arm moves through a sewing hole. The model’s triangulated unsigned surface distance is not a proof of the body's solid interior. The chosen candidate convex loop encloses the selected anatomical skin contour, and the exact finite loop audit checks skin surface distance, not a complete garment.

## Actual continuous fixed sections

|Fixed r=8 mm section|Neck (.5)|Left arm (.25)|Right arm (.25)|
|---|---:|---:|---:|
|All active skin faces|1,178|631|632|
|Witnessed connected groups|1|2|2|
|Target connected faces|1,178|237|237|
|Target width (mm)|174.286641|140.157824|138.424896|
|Target height (mm)|157.022742|148.789077|149.922009|
|Certified cardinal separation from other group (mm)|none other|≥49.940075|≥49.594668|

Here width/height are the two orthogonal axes of the **same fixed transverse section**, corresponding to the existing basis convention. They are not anatomical limb length, not historical sewing dimensions. The reported interval endpoints are rounded for display; the rational width bracket was calculated using signed support and exact squared direction norm. The actual neck component includes 1,177 neck-dominant and one left-shoulder-dominant face; an off-plane shoulder face belongs to the radius band despite not crossing the original skin plane. The arms are fully arm-dominant active components. Their other components are mainly lower torso/contralateral leg. No ambiguous group isolation for the measured target.

## A single enclosing loop per component

Construct each loop using the prior unchanged **8.02 mm** outer construction radius (8 mm criterion + prior 0.01 mm hold band + prior 0.01 mm construction allowance). Recompute exact continuous components at this radius, still isolated; neck adds only two skin faces, each arm none. Compute a 16-direction circumscribed outer support polygon from the continuous inflated-triangle section, using exact rational adjacent support-line intersections and exact verification of convexity and all support halfspaces. No radius tuning, local push-off adjustment, pose search, or loft is used. Convert once into candidate binary32 world-space segments and independently audit against the entire original skin with exact integer expanded AABB and exact rational finite segment/triangle distances. This catches representation rounding and any unexpectedly close separate group; no distance band is waived.

|Opening|Prior 2D perimeter (mm)|3D-section outer loop (mm)|All finite candidate pairs checked|Prior number below 8 mm|New below 8 mm / band|Minimum actual exact distance (mm)|
|---|---:|---:|---:|---:|---:|---:|
|Neck|516.250|529.939|1,568|458|0 / 0|8.019961|
|Left arm|456.972|459.959|512|88|0 / 0|8.019983|
|Right arm|455.981|459.276|509|81|0 / 0|8.019981|

**All three isolated static opening loops pass the unchanged finite skin criterion**, including the existing 0.01 mm hold band. No degeneracy or unchecked pairs. This is stronger than a visually plausible section, but it is strictly a line-geometry result for this pose. It does not supply cloth panels, prove section topology under movement, measure signed finite cloth-body contact, or solve seam closure.

## Shoulder connection and remainder HOLD

Using the exact same predeclared maximum-up armhole endpoint and then lateral neck selection, the necessary path-length lower bound for these fixed polygon endpoints is the straight Euclidean chord: left **261.339 mm**, right **265.407 mm**. Both endpoints belong to individually cleared loops, yet both straight connectors cross actual skin, distance exactly 0. Left 378 finite candidates, 62 below 8 mm; right 426 finite candidates, 63 below 8 mm and four in the band. The old 25 mm join (ours) cannot span these endpoints even before contact. This does not rule out other historical fastening locations or routes. No direct shoulder seam candidate is accepted, and no new shoulder path, upper cloth, entry, state transition, image or wind was attempted.

The three largest remaining faults are (1) no finite-safe shoulder connection between these cleared openings; (2) no material-compatible two-panel sewing placement satisfying fixed openings, body/other layers and self-contact; (3) no continuous cloth/pose or real cloth parameter verification, so natural motion is still HOLD. The actual lower seed remains unchanged and its existing material/external checks pass: 40 pins exact, edge ratios .946421962–1.064926206, area .946332000–1.064876827, total ratio 1.000018734. All existing 8 mm body and 6 mm external layer candidates zero in that lower check. No raw GNM vertices, copied images or other third-party model outputs are stored.

## Reproduction and limits

Actual Blender 4.3.2 offline one-thread CPU, same fixed GNM source SHA256 262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353. Opening diagnostic took 45.711 s after fixture (fixture 2.298 s); exit 0. Independent small exact controls: 21 passed, 45 synthetic triangles, 3,707 rational barycentric disk checks against continuous support bounds. These include nonunit normals/directions, tangent slab, analytic interior/clipped extrema, reversed edge, irrational interval, source-edge/vertex connectedness, unshared exact touching/graphed overlap HOLD, strict separation pass, coplanar and crossing finite segment contact, exact 8 mm equality and under-threshold negative controls. Synthetic points are mathematical fixtures, not a validation claim for measured cloth.

```sh
python -B tools/probe_chiton_forbidden_section_controls.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  blender -b --factory-startup --offline-mode --threads 1 \
  --python tools/probe_chiton_forbidden_section.py
```
Run against the exact archived source tree; code checks local source blobs and the official weights. See aggregate `docs/qa/chiton-forbidden-section-20261225.json`. The archived exact distance helper and prior lower fixture remain unchanged. Active-face or exact finite audit resource limits abort or HOLD, not accept. Section measurement is exact continuous geometry *within each of the three fixed plane sections*, not along changing anatomical sections or nonlinear motion. Ring rounding is checked by the independent finite-distance oracle. No packages added, no cost, no main or runtime modification.

**Conclusion:** replace the previous 2D-only opening reasoning in research, not the production clothing model. The next distinct geometric question is whether fixed clear neckline and armhole anchors can be connected by a finite-distance-safe spatial route with material-length budget and no crossing of other openings. The certified loops alone are not sufficient to release a real garment or attempt wind.
