# Rest-flow V2: root-conserving crown turn and ear tuck (experiment)

This independent candidate does not repeat V1's full guide-field replacement.
V1's ear-side maximum grew and 27 native paths strayed outside the original
arc window. V2 operates on complete native paths **after** adaptive sampling:
the two authored parts gently change the direction of existing crown fibres
in the posed head frame, and descending temple fibres roll slightly down
and inward instead of flaring sideways. The sign follows the head rather
than the camera. A single small rigid rotation about control one for each
operation retains all later segment lengths, full follicle count, original
material and physical radii. No opaque scalp cap, omitted fibres, new
random seed, copied data, new dependency or renderer setting.

The first point is calculated from the original measured posed triangle and
stored neutral barycentrics, using one double-precision sum and one float32
conversion, independent of style. Control one is unchanged. The resulting
departure segment can differ only by that root rounding; a mismatched
incoming follicle farther than the original 0.5 µm gate aborts. The old
near-head radius gate limits the rotation on affected shafts (four
halvings, before identity fallback); limited and entirely retained shafts
are counted, not called successful new styles. Source is opt-in offline
only. A complete fresh true-triangle audit remains essential: an exact
input replay for the pre-style bundle is not evidence for the new shape.

**References.** Ziering & Krenitsky's [photographic series of 534 patients](https://pubmed.ncbi.nlm.nih.gov/12859380/) motivate a selectable crown direction, not a universal or demographic inference. Marschner et al.'s [measured directional fibre scattering](https://www.cs.cornell.edu/~srm/publications/SG03-hair-abstract.html) supports preserving material in the geometry A/B. Both sources consulted 2026-12-25 JST. No reference images/code distributed. The earlier 10cm side portrait visibly shows an abrupt helmet-like frontal hairline, loops hovering over the ear and tails of similar length pointing straight down. A numerical tuck cannot establish a fix for all three.

Three isolated synthetic geometry tests: both authored modes and length
preservation with exact canonical roots/first controls; rigid yaw/pitch/
translation covariance and detached-input refusal; enumerated unchanged
shafts under an intentionally strict test surface. No artist score is
inferred from these tests. Source: `blender/lib/hair_rest_flow_isometry.py`.

## Actual full-pool geometry comparison, idle at 10 cm

Blender 4.3.2, athletic morph in its idle pose, calibrated head pack
`4653de8455f695a63054072c2cb59fa110da983afae12b0ef65b835eb3524295`,
new-pool sampling blob `1252b498e9137e3ad2f519e4aff73f4fd60bc5d6`.
Canonical stored float32 roots matched all 120,000 genuine posed
barycentric roots; maximum difference to the same double-precision sum
was 0.060 µm. Compared with the previous raw float representation,
maximum movement was 0.239 µm. The first nonroot control and every
native radius were unchanged on all curves. 91,641 shafts changed
beyond these first two controls. The local-radius safeguard limited 11
rotations; zero shafts needed an identity fallback. A separate check
over all 840,000 nonroot controls found zero local proxy failures.

**Length.** Median stored native path length 94.040525 → 94.040516 mm;
all-fibre new-to-baseline arc ratios 0.99999569–1.00000715; zero outside
[0.90, 1.18]. Nominal 100 mm is the authored length, not a claim every
individual strand measures exactly 100 mm.

**Ear-side profile.** On the 36,900 roots with neutral lateral-membership
weight >0.5, take each path's maximum signed-outward head-frame displacement
relative to its own root. Median / P95 / P99 / max: 3.664 / 16.646 /
22.112 / 27.849 mm → 3.526 / 16.298 / 21.333 / 26.680 mm. Crown rise
5.40018 → 5.40006 mm; not a meaningful change. This is a same-body,
same-membership comparison, not a comparison to other selected subsets
and not an assertion of natural photographic hair. The change is small.

## Actual eight controls versus native evaluated spline: HOLD / reject

The actual all-120k strict audit of **straight** controls first found
8 control, 7 departure, 11 first-link, 89 other-link, and 99 interior
radius-sample events on 97 distinct paths. All 97 were corrected; every
remaining count and original proxy/arc/kink/displacement failure was zero,
max correction 5.257 mm. Root and radii stayed exact. Final side maximum
26.680 mm and final per-path arc bounds were unchanged to the digits above.
The V2 candidate thus required more repairs than the 63 baseline at idle.

But this did **not** survive actual Blender interpolation. With the unaltered
native curve API used by the renderer, eight stored controls evaluate to
85 centreline positions, not eight straight points. Geometry Nodes Curve
to Points in EVALUATED mode, followed by Points to Vertices, was read back
in Blender 4.3.2. Every twelfth position equals the corresponding native
control exactly, including both end points (all maximum knot errors = 0).
Against the actual posed head-skin BVH, each nonroot evaluated point was
checked for a negative signed gap (<−0.1 µm), and every evaluated interpoint
segment was ray-tested. This diagnostic considers centreline, not continuous
shaft radius, the final Cycles raster, every temporal frame or all 120k curves.

Sample | adaptive corrected | V2 corrected
---|---|---
Uniform stride 193 through original pool (622 curves, 52,870 evaluated points each method) | 0 affected, 0 negative, 0 ray | 2 affected, 10 negative, 4 ray, deepest 0.481 mm
Same sample + all 97 V2 changed rows (719 curves, 61,115 evaluated points each method) | **45 affected**, 222 negative, 112 ray, deepest 1.849 mm | **46 affected**, 212 negative, 107 ray, deepest 1.395 mm

The second sample deliberately over-represents repaired curves; do not
extrapolate its rates to the full hair. The identical subset of baseline
paths received its own strict correction. Rare crossings are missed by
the uniform-only sample. Both methods are **rejected for adoption** on
actual native centreline contact. Root attachment, small ear-side improvement
and all-eight-controls numerical PASS cannot outweigh a true intersection.
The prepared same-camera portraits are diagnostic only; no portrait,
human/photographic score or visual acceptance asserted here. No main,
renderer defaults, assets or public user controls changed.
