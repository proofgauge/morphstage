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

## Actual result, idle 10 cm: HOLD

Authentic calibrated source pack SHA256
`4653de8455f695a63054072c2cb59fa110da983afae12b0ef65b835eb3524295`.
In the initial 8,192-strand prefix all eight-control straight checks passed
after seven repairs (pool row indices 243, 610, 1352, 1537, 4970, 5265,
7679). The seven repaired paths plus 64 evenly spaced comparison paths
yielded 71 rows for independent dense physical testing, not a statistical
sample of the whole groom. 6,035 native evaluated positions/radii per
method. Explicit dense POLY readback matched **every** proposed stored
position and radius exactly and retained all eight original knots including
the roots. No effect from an implicitly smoothed output was assumed.

Metric (actual re-evaluated geometry) | Baseline dense | Trial dense
---|---:|---:
Negative centreline vertices | 24 | 20
Straight rays crossing posed triangles | 14 | 12
Centre/interior shaft-radius sample failures | 180 | 159
Near-head vertex-normal proxy failures | 125 | 118
Negative initial root departure | 0 | 0
Paths with one or more failures | 64 / 71 | 58 / 71

Six failing paths were corrected within all bounds; seven initially clear
paths remained clear. Failed rows were preserved and reported. 65/71
shafts remained byte-identical. Across all rows final arc ratio vs native
baseline 0.995535–1.000173, vs eight original controls 1.000141–1.041155;
max displacement 1.4291 mm and max extra turn 11.2516°. Example row 610
retained its original curved starting shape (attenuation 1.0) and its four
negative samples, two ray hits and seventeen radius errors all cleared
with 0.704 mm maximum displacement and 3.91° max extra turn. That local
success does not establish a method for all rows or a full-groom fix.

**Decision: no integration and no artistic acceptance.** The API-level
85-point poly representation is now verified as an exact storage and
readback alternative for subsequent work, not as an automatic physical
fix. The dominant unresolved categories are actual shaft-radius and
near-head proxy clearance; several centreline crossings persist. Simply
joining eight points as a sparse poly is not the solution. No source
mesh/groom arrays, render or paid service were used or distributed in the
repository.
