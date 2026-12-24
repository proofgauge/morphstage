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
