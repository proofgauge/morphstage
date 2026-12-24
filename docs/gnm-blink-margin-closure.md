# Fixed-pose upper-lid margin closure diagnostic

Status **HOLD for production**. Based on `194d4c215b25d906424a927e1748e39e88125b6e`
(the exact self-contact index). No production runtime, asset, renderer or
Studio implementation is changed. The earlier self-crossing and residual
aperture evidence is preserved.

## Ophthalmic source and scope

Primary observation of actual human blinks:
- Doane, 1980, [Interactions of eyelids and tears in corneal wetting and
  the dynamics of the normal human eyeblink](https://pubmed.ncbi.nlm.nih.gov/7369314/):
  high-speed observations of unforced blinks show predominant upper-lid
  descent with a substantial horizontal component in lower-lid motion.
- Pult, Korb, Murphy, Riede-Pult, Blackie, 2015,
  [A new model of central lid margin apposition and tear film mixing in
  spontaneous blinking](https://doi.org/10.1016/j.clae.2015.01.012):
  human observations in 15 participants and a tear-film model support
  central upper-lid overlap of the lower lid without implying every
  posterior margin point meets. The observed/modelled millimetre values
  are not imported as GNM offsets.
- [High-speed camera characterization of voluntary eye blinking
  kinematics](https://pmc.ncbi.nlm.nih.gov/articles/PMC4043155/), 2013:
  25 voluntary blink subjects exhibited a brief zero visible aperture.
  This is not a claim that every natural spontaneous blink is complete.
- Kim et al., 2025,
  [Human eyelid behavior is driven by segmental neural control of the
  orbicularis oculi](https://doi.org/10.1073/pnas.2508058122):
  eight participants' EMG/motion data show behavior-specific coordinated
  two-dimensional muscle activity. A single universal amplitude/pose
  is not justified.

These observations motivate localized upper-lid exterior motion and
retaining real depth and contact rather than collapsing two surfaces
onto one plane. Source socket paths are only proximity labels; actual
projected **exterior skin edges** in front of the true cornea identify the
remaining aperture. No clinical/anatomical validity claim, muscle
simulation, eye rotation as a concealment technique, extra surface or
shader opacity is asserted.

## Local geometry experiment

On the earlier strict noncrossing closed pose we audit residual cornea
rays at the same 768, 1536 and 3072 equivalent projection grids, camera
yaw -15/0/+15 degrees, both real corneas. A pixel sample's closest
eligible source upper-lid exterior edge is selected in perspective,
and its depth must be in front of the true cornea. The sample-to-edge
displacement is converted to local metric world displacement. Add a
20 micrometre numerical margin (a solver setting, not an anatomy
measurement), spread from these edges through a 2.5mm source-edge
geodesic neighborhood, restrict to actual movable upper/exterior/orbital
vertices under the existing ocular contact set, and project to the
actual globe tangents. The adjacency and chosen side refer to the open
source skin, preventing a closed-position Euclidean blur across both
lids. Solve strict self-contact and original edge/area/cornea gates.
A trial is rejected for new rounded strict or determinant sensitivity
crossing, shape threshold failure, radial violation, non-eye change,
normal reversal, or nonreducing multi-view sample count. The old
thresholds remain unchanged.

For a fixed actor/pose only, invariant nonmoving skin and ocular
triangles can be rasterized once. Dynamic skin triangles are rerasterized;
the minimum of their depth and invariant depths is the correct full
depth. Crops must agree, other-vertex changes use complete rasterization.
The final residual sample lists are compared against complete depth
computation. This is not screen-space pixel painting.

## Initial actual peak evidence

Athletic, official symmetric decoder sample 138 scale 1.0:
- 3072 count 10 was localized to four real upper-lid source edges,
  1.94–2.80mm in front of the actual cornea. Required local projected
  descent was approximately 0.001–0.056mm.
- 52 upper-source vertices, maximum added movement .076783mm,
  resolved all rays at 768/1536/3072 and all three views. No additional
  PBD pass, strict pair/sensitivity/area/edge violations, other-vertex
  changes or new local normal reversal. Minimum changed-normal dot
  .99895. Rounded ocular deficit max 2.36189e-8m.
- On the first 4x-derived correction, 61/61 sampled phase float32
  geometry passes, max step unchanged .182802mm, second difference
  .078251 -> .078265mm. Rounded peak all three resolutions returned
  zero in all six view/side combinations.
- The simultaneous three-grid input was then executed: 11 residual
  samples, same four edges, 52 vertices and exact .07678280667mm maximum
  local movement. All 18 counts became zero on the first step, complete
  depth and cached depth sample lists agreed. Rounded geometry remained
  valid. The guarded dense rerun then reproduced all 61/61 rounded
  geometry gates and all 18 peak sample counts zero. No rounding guard
  activation was needed; max radial 2.36189e-8m. Motion max step
  .182802mm unchanged, second difference .078251 -> .0782645mm. All six
  view/side aperture columns at 1536 across nine normalized phases were
  monotonically decreasing.

Tall, official sample 104 scale 1.25:
- Ten original 3072 residuals had upper exterior edges about
  1.57–2.86mm ahead of the globe, max required descent around .114mm.
  The 4x-only experiment moved 86 source vertices max .134854mm and
  removed the 1536/3072 samples, but one front pixel remained at 768.
  Reject that version, preserve its geometry evidence.
- The simultaneous three-grid version handles all 14 residual samples.
  Seven source edges, 91 local vertices, max .134854mm: one step
  reduced all 18 grid/view/side counts to zero. Strict shape and
  rounded geometry checks at peak pass, min normal dot .99074, no
  new normal reversal. No eye mesh movement.
- The earlier dense check exposed two **pre-margin** phases .5333/.55
  with rounded radial deficit up to 1.0706e-7m, exceeding the existing
  1e-7m tolerance. No threshold relaxation is allowed.
- With the subsequent numeric rounding guard, the simultaneous-grid
  patch was rerun: 61/61 strict actual float32 geometry passed. Only the
  two earlier excess-deficit phases required correction, one contact
  vertex each, maximum .34745 micrometre outward movement. Max rounded
  radial deficit 2.57504e-8m, source non-eye exact, all strict/sensitive
  pair/edge/area/local normal gates passed. Max step .181177mm and
  second difference .0992375mm both unchanged from the earlier
  self-contact path. Peak rounded 768/1536/3072 each all six counts
  zero. All six view/side columns in the nine-phase 1536 aperture
  series decreased monotonically.

The margin correction is deterministically tapered with a cubic smooth
weight between .75 and 1 normalized phase on the earlier contact-safe
path. A separate numeric guard evaluates the actual float32 rounded
positions and only for an excess ocular deficit projects that contact
vertex radially outward by the measured deficit plus two local float32
ULP norms; the original floating-point, shape and contact gates are
rechecked. This is a numerical output correction, not a larger allowed
penetration or a physical tissue assumption.

## Fixed gaze negative result and micro-margin scope

A separate athletic test set the existing bilateral eye joints to yaw
+5 degrees and flex +3 degrees before solve_pose. The realized local
rotation was [0.0523599, 0.08726646, 0] radians per eye. It recomputed
the source pose, radial shells and all 17 keys. Those keys passed the
sampled strict self-cross/shape/contact tests, but the underlying
posed closure was visibly wrong: at the 768 equivalent peak the six
view/side cornea counts were 537, 520, 589, 535, 603, 519. At 3072
they were 8536, 8217, 9500, 8642, 9657, 8330. The old arc projection
also needed up to 2.898mm local radial/shape correction. This is not a
small margin opening and the geometric-only sample pass cannot
authorize closure. The trial was stopped before applying the margin
patch.

The micro-margin diagnostic now explicitly refuses more than 128
residual samples across its three grids or any individual estimated
edge movement over .25mm; this limits the local solver's scope, not
a weakening of the zero-residual or geometry acceptance gates. The
verified two default fixtures (11/14 initial residual samples and
.077/.135mm maximum applied movement) lie within those bounds. A
separate pose-space arc experiment is needed for rotated gaze.
No general gaze or motion claim is made.

## Reproduce / gate

```sh
PYTHONPATH=/path/to/official/gnm/source OPENBLAS_NUM_THREADS=1 \
  python tools/diagnose_gnm_blink_margin.py \
  --weights /path/to/gnm_body.npz \
  --decoder /path/to/expression_decoder_model.npz \
  --asset-dir /path/to/calibrated/assets/gnm \
  --actor athletic --candidate 138 --scale 1 --phase 0 .25 .5 .75 1
```

Use `--peak-only` to diagnose only the fixed peak (no dense preview
permission). Optional `--gaze-yaw` and `--gaze-flex` values in a
bounded +/-8 degree **diagnostic** range set the real existing eye
joint before solve_pose; this recomputes the entire source pose and
cache, never reuses a different gaze. No generic gaze quality is
claimed before actual tests. The default old pose is unchanged.

Via runpy this wrapper exposes `preview_base`, `margin_preview_delta`
and `margin_check_render_coordinates`. The preview refuses a run
without all 61 rounded geometry sample gates, the 768/1536/3072 peak
counts all zero and a monotone sampled 1536 visible aperture series.
Each requested phase is checked independently in actual numeric
geometry; compare rendered mesh coordinates before asserting a rendered
result. The initial and guarded evidence above was measured with read-only local
official packs and exact underlying index/geometry functions,
instrumented to avoid repeated legacy display/benchmark work. Exact
final wrapper checkout and dynamic tests are not implied.

HOLD remains for continuous-time swept collisions, unmeasured angles,
actual high-resolution images/animation, all actor morphs, free gaze
and body poses, tissue thickness and pressure, other expressions,
groom collision, and Python/Studio parity. Do not use this diagnostic
as a production blink or model of human physiology.
