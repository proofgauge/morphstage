# Root-to-shaft transition: distinguish emergence from middle-curve faults

Follow-up to the independently rejected 85-point dense candidate. The
private GNM asset is the same actual calibrated source, with no upload.
A fresh reconstruction of the 71 measured strands matched all four prior
raw event totals exactly. Of the 58 unresolved rows, **55 had all residual
events in the first 1 mm** of arc from the unchanged follicle. Three also
had events beyond 3 mm. No event occurred from 1 to 3 mm. All middle
events were in the fifth and sixth of the seven original source spans.

Residual category | <1 mm | 1–3 mm | >3 mm
---|---:|---:|---:
Actual negative centreline vertices | 7 | 0 | 13
Actual ray intersections | 6 | 0 | 6
Actual radius sample failures | 107 | 0 | 52
Original near-head vertex-normal proxy failures | 100 | 0 | 18

Twenty-four of the 58 had **only** a proxy failure; they still fail the
existing engineering condition. At the actual barycentric roots the old
nearest-vertex normal plane gave −322 / −92 / +80 µm at minimum / median /
maximum. That plane is not the source triangle itself: these numbers do
not establish displaced or buried follicles. Actual first-link emergence
angle relative to the source triangle tangent plane was 10.48° / 23.14°
/ 33.68° (min / median / max). The most negative true centreline sample
in this residual set was −0.312 mm. These are specimen-specific measured
quantities, not general anatomical claims.

## One constrained candidate with one diagnostic comparison

At an unchanged true follicle, gently lift the first few millimetres in
the direction of the actual face normal and compatible local proxy
normal, bringing the strand back to its existing shaft with a smooth
fade. Compare the same bounded family with the fade ending at original
knot one versus extending toward knot two (at most 12 mm). Thus one
comparison can tell whether moving the first interior knot is necessary,
without shifting the root, pretending that the near-head plane is the
skin, reducing shaft radius, or changing contact thresholds. Try the
smallest feasible lift first, explicitly limiting the permitted first
interior knot move to 0.75 mm, root tangent to ≤60° and additional
departure angle to ≤30°. No adjustment extends beyond knot two. The dense
arc, local turn, aggregate turn, displacement, old proxy, actual head
triangle ray/points and radius thresholds remain. All stored dense radii
must be exactly what Blender returns from the original evaluated hair.
Evaluate and inspect the effective native POLY object; candidate failures
stay flagged and unchanged. This is not a method to repair middle faults.

Reproduce: `tests/diagnose_native_root_transition.py` (Blender 4.3.2 CPU).
This sample cannot certify full density, continuous swept radius, full
head motion, real texture, perceived motion or artistic approval.

## Measured native output: reduced failures; not ready

The exact predecessor had 58/71 failing whole curves and 57/71 with a
proximal event. Here “proximal” means the first two original spans. The
previous localization established that all these events occurred within
the first 1 mm, not throughout those spans. All variants were read from
actual native Blender geometry after explicit dense POLY conversion;
position/radius byte comparisons passed, and no trial moved the root.

Actual event or limit | Previous dense | First internal knot fixed | First internal knot may move
---|---:|---:|---:
Failing whole paths / 71 | 58 | 23 | **20**
Failing proximal paths / 71 | 57 | 20 | **17**
Proximal negative centreline / ray | 7 / 6 | 0 / 0 | 0 / 0
Proximal radius sample / old proxy | 107 / 100 | 21 / 49 | 18 / 43
Whole negative centreline / ray | 20 / 12 | 13 / 6 | 13 / 6
Whole radius sample / old proxy | 159 / 118 | 73 / 67 | 70 / 61
Negative initial departure | 0 | 0 | 0
Max first internal knot movement | 0 | 0 | 0.484 mm
Maximum root-stage change from incoming dense path | — | 0.298 mm | 0.496 mm
Maximum emergence angle among changed rows | — | 55.63° | 56.89°
Final arc/original evaluated arc | 0.99553–1.00017 | 0.99553–1.00069 | 0.99553–1.00127

For the first-knot-movable variant, 40 proximal paths gained a feasible
transition; only 38 whole paths became clear because some have a separate
middle defect. All remaining original knots were exactly retained. Across
both variants, maximum additional local turn over the *original native
baseline*, including the six predecessor repairs, was 11.252°; no original
shape guard (arc, per-vertex added turn, aggregate turn) failed. The
three nonproximal defect paths retain 13 negative samples, six ray crossings,
52 radius failures and 18 proxy failures beyond 3 mm. They were deliberately
not “fixed” with a root-specific modification. The 17 remaining proximal
paths no longer have negative centres/rays after accepted modifications
but the physical-radius and proxy gates still veto them.

**Decision: HOLD.** Departure geometry explains much more of the initial
failure count than pinning the first interior knot alone; keeping all original
knots still produced a large improvement, and allowing just knot one won
only three additional whole paths. No full 120k test, render, production
integration or artistic pass. No missing hair hidden or threshold changed.
