# Evaluated native geometry: dense, contact-constrained study (not a renderer)

V2's mild ear tuck improved a silhouette metric but failed the actual
evaluated centreline test. Its 719-row contact-enriched comparison also
found 45 failing *baseline* Catmull-evaluated paths despite zero canonical
straight-link failures. This experiment therefore starts from the older
adaptive comb, not V2's rest flow. It does not change MAIN, PR18, shader
parameters, source assets or production renderer.

1. Build source-stable, strict-refined native hair on the actual private
   calibrated official head. Keep the same material. Read **Blender's**
   evaluated geometry, not an approximation. Its Geometry Nodes Curve to
   Points, EVALUATED mode, gives 85 vertices per eight source controls in
   Blender 4.3.2; also capture the evaluated `Radius` field. Confirm the
   eight knots and their shaft radii equal the stored eight originals.
2. For each candidate trial, retain the root and all seven further original
   knot coordinates exactly; no radius, identity or strand can be dropped.
   Prefer the original fully smooth evaluation. For violating samples,
   attempt a bounded local normal push smoothed across neighbouring dense
   points, testing success at actual stored float32 precision. Only if
   needed, attenuate the original over-bending toward its dense sampled
   source chords, retaining the largest tested interpolation with valid
   shape. Failing rows are returned **unchanged and flagged, not accepted**.
3. Put the resulting 85 positions and measured radii into native Hair
   Curves with explicit Set Spline Type `POLY` (the documented enum, not a
   guessed low-level type ID). Read the resulting object's evaluated
   geometry again. Equal *all* positions and radii and a sample count of 85
   are required; changing the curve type must not add new overshoot. Eight
   sparse poly vertices are not a visual substitution.
4. Check every sampled centre point and ray and the three interior finite-
   radius samples per dense segment against the actual posed head triangles.
   Retain initial root departure, full native-control proxy and the same
   immediate-root physical emergence exception. Require no new sharp corner:
   max added per-vertex turn ≤12°, total turning ≤1.25× original +10°,
   no segment collapse, arc ratio 0.98–1.02 vs original evaluated curve,
   0.90–1.18 vs eight controls, max 8mm change. These extra bounds are
   authored conservative QA bounds, not clinical standards or art approval.

References checked 2026-12-25 JST: Blender's [Curve to Points, 4.3](https://docs.blender.org/manual/ja/4.3/modeling/geometry_nodes/curve/operations/curve_to_points.html), [Resample Curve, 4.3](https://docs.blender.org/manual/id/4.3/modeling/geometry_nodes/curve/operations/resample_curve.html) and [Set Spline Type](https://docs.blender.org/manual/en/3.5/modeling/geometry_nodes/curve/write/set_spline_type.html). The actual running 4.3.2 node enums and radius-field transfer were checked directly: a synthetic eight-vertex float32 hair row produced 85 evaluated positions with genuine knot/radius readback; explicit POLY returned all eight unchanged positions/radii. No reproduction of Blender code.

The offline entry `tests/diagnose_dense_poly_contact.py` tests all strict-
repaired rows within the fixed first 8,192 of the immutable 120k pool
plus stride-128 controls in that prefix. No full-groom, animation,
continuous capsule, performance, final Cycles raster or visual judgment
is possible from this small sample. No private raw positions are saved.
