# Stable-ear 163: the control samples already miss the root collision

**HOLD.** No production/PR18/main changes. Not an acceptance of explicit POLY or of the full 120,000-strand groom. This is the same fixed 163-row sample (digest `2f382b2b172afc23f1feb59e4cf5cbd35fe7395e0f03dea00bfcb518034c605d`), formal pack and athletic idle t0 as the preceding `95f5685e943c93c7bcdb47776e6b2d9cf6d3846c` migrated result. It does not transfer old-cap 71-row results or combine a fresh ear root pool. The original exact body/official local archive fingerprints are asserted by the entry checks.

## Actual run (Dec 25 2026 JST)
Blender 4.3.2 CPU single thread, actual native 8 control points and evaluated 85 positions/radii (12 evaluated subdivisions per original interval). The readback at all original knots and at the root is bit-identical. Actual evaluation points/radii were also explicitly read back as unchanged POLY **only for exact tessellated span geometry auditing**, not as a replacement renderer candidate. First run completed all geometry but failed aggregation because NumPy int64 was not JSON-serializable. The sole correction was aggregate serialization/conversion plus additional group counters, followed by a complete rerun, exit 0. No reporting-only error is treated as contact success. Reproducer `tests/diagnose_native_ear_interpolation.py`, aggregate-only observations `docs/native-ear-interpolation-results.json`.

All 163 pass the existing 8-knot sampled true-triangle proof before this comparison. Same strict continuous finite-radius actual skin triangle metric, same 2r exposure boundary on each geometry's own arc length, same +0.1µm uncertainty band plus separate numerical guard, same canonical root coordinate ≤0.5µm and fail-closed root status:

| row stratum | n | 8-knot straight definite collision | native 85 definite collision | 8 / native clear radius | 8 / native hard HOLD |
| --- | ---: | ---: | ---: | ---: | ---: |
| all |163|159|158|4 / 4|161 / 161|
| retained |94|91|91|3 / 3|93 / 93|
| relocated |69|68|67|1 / 1|68 / 68|
| prior historical IDs retained |65|65|64|0 / 1|65 / 64|
| new boundary |45|41|42|4 / 3|43 / 44|

One native radius-only uncertainty; no control radius-only uncertainty. Both collide 157; one straight-clear/native-collision and one straight-collision/native-clear. Existing dense sampled proxy/triangle gate reports 0 failing straight rows / 138 native failing rows. This is **not** a threshold replacement. Actual control exposed spans: 982 clear, 0 uncertain, 159 collision. Actual native exposed spans: 13,502 clear, 1 uncertain, 181 collision. Counts of spans with different tessellation are not directly comparable percentages.

## Location, slope and radius separation

181 native definite events: 177 in original interval 0 (first, within 0.051280–0.413031mm of root); 4 in original interval 3 (fourth, 34.7469–35.4709mm). 156 occur exactly at the strict 2r boundary, including 151 in native first stored link. A total of 165 are in first two native stored links. Near-root first-link directions relative to the actual source-face normal: median straight 22.5893°, native 23.4955°. Collision-witness native tangent relative to the actual BVH witness normal: median 22.9507°, maximum 29.5343°. For all 181 events, source versus witness local normal difference p95 0.02171° (isolated other-surface event up to 94.815°). These witness normal and tangent numbers are diagnostic float32 BVH measurements; finite-radius decisions use the separate analytic finite-triangle span audit and independent point-distance witness, not projected distance alone.

At each actual minimum collision witness, compare the parameter-matched straight control chord position and radius without altering its own 2r gate, and compare the unchanged native center using the corresponding linear scalar radius. Every matched control position is outside its own root exception and is clear at that parameter (181/181); every unchanged native center remains a definite collision with linear radius (181/181). This matched-parameter comparison is diagnostic, **not** matched arc length. Straight itself collides at its own exposure boundary (159 rows). Thus missing shallow root emergence between old sample locations is the dominant cause, not solely native Catmull interpolation or taper radius. Interpolation also creates genuine individual new/removed events, including four middle-shaft events in original interval 3. Do not call a straight-polyline renderer a pass or claim simplification fixes underlying root contact.

Native collision center relative to matched chord center: median local normal displacement −26.341µm (min −1045.306µm); median Euclidean displacement 71.171µm. Native radius minus linear radius at collisions: median +0.000104µm, max +0.075870µm. Definite native finite shaft overlap magnitude 0.3202–39.1225µm (median 7.9243µm). Interval 3 has med inward center displacement 654.414µm and 4 collision witnesses; diagnose separately.

## Measured interpolation itself

Source: [Blender 4.3.2 curve_catmull_rom.cc](https://github.com/blender/blender/blob/v4.3.2/source/blender/blenkernel/intern/curve_catmull_rom.cc), read 2026-12-25 JST. Its noncyclic endpoint evaluator duplicates the first and last control, and subdivides each interval uniformly in its curve parameter; evaluated count is interval-count × resolution plus one. Independently recomputing the standard uniform Catmull-Rom formula confirms the actual 85 positions within 0.420396µm (float32 arithmetic); pretending endpoints are extrapolated misses by 5.784618mm. Native radius evaluates by the same cubic scalar formula within 0.0000111µm. Across all points, linearly interpolated radius can differ by up to 2.83976µm, while position can differ by up to 5.50509mm. This confirms actual evaluation, not a theoretical assumption about a rendered curve.

These results are limited to the tested evaluated tessellation, actual head+skin triangles and static actor. No proof of the analytic spline between evaluated samples, other body parts, clothes, self-hair impacts, arbitrary motion/morph/length, or full-groom/artistic acceptance. The root coordinates and all scalar radii are kept unmodified. Root rounding and previous old contact gate remain mandatory HOLD conditions.

Next research direction: one deterministic same-native-curve initial control tangent correction using the measured true source-face clearance at 2r, unchanged roots, radii, shape and old gate; never enlarge the root exception or remove the existing gate. Preserve failures, and do not claim full acceptance merely from finite-radius improvement.
