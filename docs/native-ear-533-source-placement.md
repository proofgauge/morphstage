# Pool 533 structural root-placement feasibility — new contract required, HOLD

Parent `aaaab4c0df172cdd8b22d7926cc5999dd2c5522f` (single source-angle trial rejected; existing guarded 155/163 finite-radius-clear actual native cohort unchanged). Study only fixed maximum residual pool 533. Same formal migrated source/actor idle t0/nominal 0.10m, 163 fixed sample digest `2f382b2b172afc23f1feb59e4cf5cbd35fe7395e0f03dea00bfcb518034c605d`. No generalization, no new native candidate object, no authored source/repository production changes, no 120,000-row claim. The existing 155/7/1 and 88 hard HOLD result remains the last whole-cohort actual contact proof; the separate source study does not claim another full-cohort contact run.

Actual Blender 4.3.2 CPU source-measurement execution exit 0 on 2026-12-25 JST. Reconstruct earlier guarded native arrays to measure current 533. Independently rebuild the existing child source guide blend/divergent-dominant fallback, tip selection, adaptive parameter sampling and unchanged local control projection. **All 163 original generated eight-position control arrays and radius arrays match their pre-contact builder bytes exactly; the current untreated 533 row matches those source control bytes too.** This is a source reconstruction, not measurement of an alternate native candidate. No raw coordinates or upstream assets stored.

## Parameterization from source facts, not smoothing guesses

The pinned `hair_rest_comb_adaptive.py` selects a small nominal first parameter (root_u=min(1/7,.0035/nominal_length)), then inserts remaining curve parameters by maximum squared chord error from the guide partition. No constraint balances consecutive physical chord lengths. Normalized parameters correspond to underlying shortened **guide index**, not exact arc length. Native Blender by contrast evaluates ordinary noncyclic Catmull-Rom at uniform per-interval parameter increments, using duplicated endpoint controls. Ordinary uniform interpolation of highly nonuniform physical samples can generate unwanted folds.

Primary references, read 2026-12-25 JST:
- Cem Yuksel, Scott Schaefer, John Keyser, *Parameterization and Applications of Catmull-Rom Curves*, Computer-Aided Design 43(7), 2011, DOI [10.1016/j.cad.2010.08.008](https://doi.org/10.1016/j.cad.2010.08.008), [authors' article and diagrams](https://cemyuksel.com/research/catmullrom_param/). In their distance-power family of cubic Catmull-Rom parameterizations, centripetal (α=1/2) uniquely guarantees no cusp/local self-intersection within individual curve segments. This is **not** a guarantee of global strand/skin clearance, arc preservation, curvature minimum or collision-free path through a different geometry.
- Blender 4.3.2 [native uniform/noncyclic evaluator](https://github.com/blender/blender/blob/v4.3.2/source/blender/blenkernel/intern/curve_catmull_rom.cc). Standard first-interval polynomial on duplicated P0 is independently recomputed below, not copied external model/code.
- Blender 4.3.2 [generic evaluated attribute dispatcher](https://github.com/blender/blender/blob/v4.3.2/source/blender/blenkernel/intern/curves_geometry.cc) and [Bézier generic attribute interpolation](https://github.com/blender/blender/blob/v4.3.2/source/blender/blenkernel/intern/curve_bezier.cc). Merely switching the shape to explicit cubic Bézier handles (one avenue to a nonuniform Catmull-Rom shape) does **not** preserve the current evaluated radius signal: generic Catmull attributes use its cubic interpolation, while Bézier generic attributes use linear interpolation. Matching the same eight radius values therefore does not establish the required actual 85-radius byte equality. No new curve type was used in this source study.

## Actual same 533 source

Source has 21 guide segments, divergent fallback true, tip factor 0.91379535, adaptive amount 1.0. Normalized source positions and real underlying arc:

| authored index | source u | actual reconstructed source arc mm |
|---:|---:|---:|
|0|0|0|
|1|0.035000|1.708116|
|2|0.312668|15.361023|
|3|0.416890|20.512507|
|4|0.469002|23.105445|
|5|0.521113|25.709564|
|6|0.625335|30.937271|
|7|1|49.760877|

Original authored consecutive chord lengths (mm): 1.708118,13.638144,5.144559,2.592938,2.604119,5.224537,18.823449. No point projection displacement occurred on any of these eight original control positions. First-two chord ratio 7.984310. Underlying source first-polyline departure from actual source face 22.358467°, but native first evaluated link only 45.921114µm and 18.000731° departure.

For normalized t in original interval 0, the duplicated-endpoint standard cubic displacement is A(t)(P1−P0)+B(t)(P2−P0), A=(t+4t²−3t³)/2, B=(−t²+t³)/2. Both authored chords point away from the root in a general sense, but B<0 pulls backward. At t=1/12 the separate contribution magnitudes are 93.412704 and 48.767025µm; by t=4/12 they are 569.372673 and 567.470832µm in opposing directions relative to the relevant source. The source-normal cubic derivative on the original first interval is the measured polynomial

    0.007131524272 t² − 0.004104578731 t + 0.0003248853915  (metres per unit t).

It crosses zero at t=0.094750095 and 0.480804103, negative in between. The t=0.5 predicted source-plane height of the displacement from root is −53.482801µm, actual native −53.484523µm; model max error for the entire original evaluated curve only 0.300495µm. This is direct measured evidence of the uniform spline fold-back normal motion, beyond a generic literature analogy. Original current actual native total arc length 49.977894mm (the local material length, not the nominal 0.10m style parameter).

## Exactly one source-placement design (analytic only, rejected by current contract)

Keep root P0, P2...P7, other 162 rows, native mode and every original shaft control radius immutable. Select P1 once at the **true source arclength midpoint** of its original P0 to P2 guide portion, no alternative parameter search. This is source u=0.156557636, arc=7.680512mm. Same existing local control projection evaluated at the source point and unchanged original P1 radius; its correction displacement is 0. The predicted authored chord lengths become 7.649867 and 7.680194mm (ratio 1.003964). Other authored positions remain exact binary values. No actual candidate curve was created, so no claim of actual radius readback/contact or visual acceptance.

This source midpoint mathematically requires moving P1 **5.959463mm**, already much greater than the earlier strict first-control-movement cap **0.75mm**. Independent geometry lower bounds with P2 fixed: exact equal-chord constraint requires moving P1 to the perpendicular bisector of P0/P2; minimum perpendicular displacement **5.974571mm**. Triangle inequality alone shows any P1 within 0.75mm of its original position must have first-two chord ratio ≥5.233107. Thus balanced near-root spacing in this fixed layout cannot be achieved under the existing local adjustment cap. Merely retuning a root tilt repeatedly does not fix this source-layout conflict.

Analytic-only uniform interpolation of the source-midpoint controls (not actual native pass) would have total geometric arc 49.745863mm, ratio 0.995357325 to prior actual native length, and proximal minimum curvature radius 66.379983mm (the earlier floor 0.391231mm). This strongly suggests the pathological fold/curvature is a knot-placement component, but even the predicted initial evaluated departure is only **25.309005°**. The planar exposure angle needed at arclength 2r is about 30° for a root on the source face; so source placement alone is not evidence of finite hair/skin clearance. No actual new geometry was constructed because the old P1 displacement gate is already conclusively violated.

## Necessary ingredients of a new explicit research contract

1. **Separate resampling from small fixed-control corrections.** Authorize/prove changed source knot *placement* only under a separately reviewed bounded support and actual whole material arc/shape measure, not by pretending that a 5.959mm control change satisfies the 0.75mm local repair ratchet. Root source triangle, barycentric/actual root bits, old root rounding status, whole actual arc, other authored support and all untouched strands must remain explicit checks. No requirement changed on the existing branch.
2. **Resolve near-root parameterization.** One source-path placement rule can bound neighbor chord ratios, or a separately reviewed nonuniform parameterization may avoid uniform spline fold-back without reauthoring control positions. Neither theorem nor chord-ratio appearance establishes actual skin clearance. The former also changes knot locations relative to physical material arc; the latter cannot be represented by the existing uniformly parameterized native Hair Curves path without a new verified evaluator/handle representation.
3. **Keep material radius an independent invariant.** The same eight source scalar bits do not automatically preserve evaluated radius under another curve type. Explicitly establish original taper at authentic material arc, actual scalar sample readback and same root radius; reject any represented radii mismatch. No taper value was changed in this study.
4. **Couple source departure and finite skin on measured path.** Balanced spacing must additionally meet the true finite 2r clearance and source/adjacent triangles, canonical root and centerline checks, old exact location slots, expanded local curvature stencil floors, arc and added-turn safeguards in actual render representation, not solely theoretical uniform curve or cusp theorem. Require whole affected support and all untouched rows to remain exact or independently pass where intentionally varied.
5. This is a one-case study. The current prior improvement is held and no branch is nominated for main/PR18/production or 120,000 strands. Any new contract and local candidate must be explicit before investigating broader roots.

Scalar-only evidence `docs/native-ear-533-source-placement.json`; reproducible source-measurement script `tests/diagnose_native_ear_533_source_placement.py`. No new source or curve assets published.
