# Greek chiton: necessary pattern reach, not a body-shaped garment

2026-12-25 JST. Actual-model study based on the prior local
contact/region rejection
[fbc2bf5a7430ac8b9fae41fd2b91c5c42bac1d31](https://github.com/proofgauge/morphstage/commit/fbc2bf5a7430ac8b9fae41fd2b91c5c42bac1d31).
No runtime modification, new fabric coefficient, model export, pattern
shape, change to hem control, body or non-target garments. The accepted
sport hem and prior research are preserved. The old chiton remains HOLD.

## Existing actual model and measurement domain

The existing athletic .88 Greek chiton has a connected 40 x 13 lower
chart, linen style, youtube-safe coverage. We evaluated 25 ordered
poses at 24 fps (0–1 s), with zero external wind, gust and turbulence;
the existing body-velocity airflow remains active, exactly as in
the earlier contact experiment. Same full posed body and verified
morph-aware GNM 4.0 data. The lower cloth uses the exact rank-isolated
existing collision pass; the earlier ea376 four full-vs-isolated
comparisons are byte-exact. This is not an all-garment certificate.

The authored lower construction (chiton_lower.py, schema
chiton-lower-experiment.json) computes a directional loft from the
morphed lower body, fills to the maximum hip/knee envelope, adds
engineering clearance, overlaps and hem ease, and attaches the upper
ring at the pelvis/spine. That already creates circumferential room;
it is **not a measured rectangular woven pattern**. The body is a
verified synthetic anatomical model; the source photos below are
observational, not actual GNM participant measurements.

Use the actual 15,632 lower-body skin triangles and 23,481 distinct
material skin edges, selected by the existing hips/spine/leg weight
eligibility (faces that contain at least one eligible lower skin
vertex). Transform all points into the actual rotating hip-local
frame. For each of the 12 non-waist material rows and each of 25
poses evaluate two planes: the original authored rest height relative
to the hip, and the observed material ring's mean height. There are
**600 row-plane observations**, plus 50 sections at the actual left
and right knee-joint heights. The last are descriptive comparisons
to the nearest authored row, not a coincident-height measurement.
The waist top ring is never moved. Arms/upper garments are excluded
from this anatomical leg-envelope study; this is not a substitute for
the full body/layer contact gates.

## Necessary conditions and what they do NOT prove

### Circumference and supporting width

The geometry of every lower-body triangle crossing a height plane
gives its actual edge/plane intersections. A closed planar cloth
curve enclosing those section points has perimeter at least that
of their convex hull. If it must contain the in-plane section
expanded by the existing 8-mm engineering clearance, its necessary
perimeter is at least convex hull perimeter + 2π·8 mm.

We also evaluate the more conservative containment interpretation:
the intersection of the 3D skin-surface radius-8-mm expansion
with the plane, including actual nearby skin triangles above/below
it. At a fixed height and horizontal direction, a triangle's
maximum linear projection is attained on an edge; along the
edge the radius cap support is projection plus
sqrt(8²−height_difference²). Its endpoint/analytic stationary
maximum is measured in 144 evenly distributed directions. Every
computed maximizing point lies in an actual radius disk. The
convex hull of these points gives a *lower bound* on the
circumference of a curve containing the entire enlarged section;
this does not require the real cloth to be convex, smooth or equal
to that envelope. The axis widths use the actual ±X/±Z supports.
The same-plane analytic bound is retained separately.
Three independent simple geometry/meridian numeric checks passed,
including dense edge samples for the sloping-edge support oracle.

This is a **conditional** necessary test for a planar enclosing
material ring at a specified height, not a test that a general
nonplanar textile surface has to match a body-section silhouette.
The full 3D contact width has not become a cloth pattern. The
engineering 8 mm is not fabric thickness.

### Fixed-waist meridian reach

The unchanged rest material arc along a fixed column from the
waist to a row bounds the Euclidean distance of that row's vertex
from its own fixed waist point, even if the fabric bends. To use
a *level row* at y, for meridian length L and fixed waist point p,
we must have L >= |y−p_y|. Its maximum horizontal support in unit
direction n is then n·p_xz + sqrt(L²−(y−p_y)²). Any column may supply
the support: we use the maximum over all 40, not an invented
fixed angular correspondence. If that maximum is below the actual
skin-envelope support in any measured direction, no row with the
specified planar height and meridian lengths can satisfy that
necessary enclosing condition. A passing set of sampled directions
is still only necessary.

For each direction and each possible waist column the required
arc length is at least
sqrt((y−p_y)² + max(0, support−n·p_xz)²).
Take the minimum over columns, max over measured directions, also
respect each vertical reach. This is a lower bound on the maximum
additional meridian allowance required **under the planar condition**.
Use fixed frame-zero rest material and the per-frame existing rest
material separately. For sensitivity only, also test the generous
old no-worsened-strain edge upper bounds from ebdc
(L_rest·exp(|log(L_old/L_rest)|+1e−5)); old overstrain does not
define a physically acceptable material length.

Separately, without requiring planar rows, compare the actual
posed waist to each actual posed material vertex by direct 3D
chord. If that distance alone exceeds its authored meridian arc,
those existing endpoints cannot both remain at their exact old
positions without change in material lengths. Free endpoints
may of course move in a true cloth solve. These tests do not
assume a cloth outline hugging a leg, or require a free hem to
remain horizontal during actual walking.

## Observed distinction: circumference vs axial reach vs solver

All quantities below are model millimetres, not dimensions inferred
from an image. At the actual knee-height observations the closest
authored row has at least **312.701 mm** circumferential surplus.
This nearest-row comparison is descriptive. The coincident nominal
material plane of knee row 7 has at least **390.750 mm** surplus
in all 25 poses, row 8 at least **275.387 mm**, and row 9 at
least **100.786 mm**. There is no ring-perimeter obstruction at the
knee with this existing material model.

But available circumference can be distributed in the wrong
directions. In pose 3, row 8's rest X/Z widths are 644.567/535.630 mm;
the necessary plane-expanded lower-body widths are 488.862/590.458 mm.
The row has ample total perimeter (1868.170 vs necessary bound
1590.247 mm), despite insufficient *current depth*. A free cloth
could redistribute reserve into the fore-aft direction; this does
not prescribe an ellipse around the body or more total material.
The existing collision solver's previous crossing and severe
old material stretch are not excused by that ample circumference.

| Material row | fixed frame0 rest circumf. | smallest nominal perimeter surplus (negative if short) | worst additional uniform axial arc lower bound, nominal |
|---|---:|---:|---:|
| 7 (near knee) | 1846.217 | 390.750 | 3.570 |
| 8 | 1867.925 | 275.387 | 24.187 |
| 9 (below knee) | 1893.309 | 100.786 | 78.804 |
| 10 | 1915.552 | 119.404 | 75.485 |
| 11 | 1935.648 | 189.227 | 60.062 |
| 12 (hem) | 1957.146 | -57.968 | 47.436 |

Numbers are the worst measured necessary bounds across ordered poses,
not a one-pose target shape. Row 9's conditional axial shortage
occurs in 23/25 nominal-plane observations; its worst (78.804 mm)
is pose 3. The observed-mean-plane variant reaches 84.806 mm.
For the old actual pose 3 row 8 the endpoint chord already
exceeds the currently authored meridian arc by 165.970 mm.
The old material-ring height spread reaches 186.852 mm across
the sequence on row 8, so a level-ring claim clearly does not
describe all current poses. Do not "repair" this by shortening
the user's garment or forcing the hem horizontally flat.

At **hem** only, material circumference is insufficient for a
horizontal enclosing section in poses 0 and 13. At pose 13:
frame0 rest circumference 1957.146 mm, the original actual
section convex perimeter with an in-plane 8-mm offset is
2002.937 mm, and the 3D expanded-section supporting polygon
lower bound reaches 2015.115 mm. The stronger conditional deficit
is 57.968 mm; even the simple in-plane condition fails.
The generous old upper perimeter budget 1963.015 mm still lacks
52.100 mm under the stronger model. The observed-mean plane
also fails at both poses. In a free cloth, hem can tilt or lift
and use nonplanar material coordinates, so this is not a theorem
that the entire authored garment is impossible. But if fixed
horizontal level and current circumference are demanded together,
this subset of the constraints is contradictory.

A separate **reference material identity** defect is observable
before adding any cloth response: the lower loft is rebuilt from
the current pose-corrected anatomical rest surface. Across the
25 sampled poses the current rest pattern's largest individual
edge-length change among the measured circumferential and meridional
edges relative to frame 0 is 8.026 mm (frame 20);
the largest ring circumference change is 0.734 mm (frame 7);
largest waist-to-hem meridian change 2.429 mm (frame 20).
Thus the current algorithm does not even supply one fixed set of
material reference lengths for a later dynamic simulation.

## One conditional pattern-budget study, explicitly HOLD

We did not generate another 3D candidate or add a fabric property.
The one research hypothesis is **reserve extra axial material
length in the lower garment, without changing any reference
ring circumference, waist position or nominal row/hem level**.
It is an abstract material-length budget, not a measured historical
cut or valid mesh. A real garment could store material in folds;
an above-belt fold is not a usable reserve below a strictly fixed
waist unless its material is actually allowed to pass that
attachment. No such release is granted here.

For the fixed-frame0 material, take the largest nominal extra-arc
lower bound for each row across the 25 frames and the prefix
maximum from waist downward. Giving this same cumulative reserve
to all meridians keeps the scalar allowance nonnegative and
satisfies the **individual sampled meridian support inequalities**
in this conditional planar model. This is one uniform-across-column
budget class, not a minimum actual cloth cut or a proof for
a pattern with redistribution/shear.

The resulting one budget is 3.990 mm accumulated by row 1 and
unchanged through row 7, 24.187 mm cumulative at row 8, 78.804 mm
cumulative at row 9 and unchanged through the hem. That is
extra material arc-length below the fixed waist, not a change
to visible garment length or a prescribed real-world allowance.
It would still miss some of the distinct observed-mean-plane
reach inequalities (worst 9.149 mm at row 8 and 6.002 mm at row 9).
More decisively, the unchanged planar hem perimeter still
fails in frames 0 and 13. **HOLD even in the necessary-condition
stage.** No actual 3D sewing pattern, geometry modification,
optimization, rendered candidate or production integration.
Do not add 78.804 mm to a real garment based on this conditional
model. A physically validated chart could instead use nonplanar
motion, genuine fabric redistribution, or a different measured
construction. We do not know which is sufficient.

## Actual objects / historical references, looked at 2026-12-25 JST

- [The Met, linen tunic 33.10.48](https://www.metmuseum.org/art/collection/search/475116),
  Coptic / Byzantine Egypt, 4th–7th century. Viewed the actual
  public whole-object photograph and close-up of the fabric:
  a broad, nearly straight-sided body, integral T-shaped upper
  cut, visible woven texture and joins. The collection lists
  overall 136 x 104 cm. No dimensions were extracted from
  pixels, nor used as this GNM character's fabric measurements;
  the later Roman-style tunic is not an ancient Greek linen
  chiton pattern for this wearer.
- [Met Greek dress account](https://www.metmuseum.org/essays/ancient-greek-dress),
  covers rectangular lightweight chiton fabric, side seams,
  gathering at the belt, and the fabric folded over a belt.
  This supports the *possibility of stored cloth length*, not
  a numerical amount, fixed waist-slip condition or exact
  construction for our lower garment.
- [Met Late Classical marble woman](https://www.metmuseum.org/art/collection/search/247004?od=on)
  photograph directly viewed: narrow descending lower folds and
  large asymmetric folds of the layered himation. The museum
  differentiates the lighter chiton from heavier outer fabric.
  The sculpture is artistic observation, not a photographed
  moving textile or dynamics dataset. It argues against using
  a smooth expanded body envelope as the intended visual fabric.
  No model, picture, texture or cloth scan copied.
- Independent [finite-contact contract](https://github.com/proofgauge/morphstage/blob/19f8e7b11b95f374a336b8cf519bbdffaf2bfa9f/docs/finite-cloth-contact-validation-20261225.md)
  and [graph contract](https://github.com/proofgauge/morphstage/blob/e4f0afce3b34ec8083f670d811e5feb07d701dc0/docs/cloth-material-graph-region-20261225.md)
  distinguish exact endpoint geometry, contact/strain constraints
  and true dynamics. The current single-pose local scheme cannot
  resolve all simultaneously; extra circumference alone is not
  an evidence-based response.

## Reproduce and verify

```sh
python tools/diagnose_chiton_pattern_envelope.py --self-test
python tools/diagnose_chiton_pattern_envelope.py --compact --frames 25
# optional already-installed diagnostic acceleration only:
python tools/diagnose_chiton_pattern_envelope.py --compact --frames 25 --accelerated-nearest
python tools/summarize_chiton_pattern_envelope.py docs/qa/chiton-envelope-samples.json
```

The compact stream prints column names before samples. The supplied
QA JSON wraps that unchanged schema and all 25 ordered records
(no model vertices, images or textures). The summary script uses
the complete ordered packet rather than selecting successful
frames. This is no production dependency or automated workflow
change. It requires the existing authorized local pack. No fees. A separate replay of frame 0 through the final published
diagnostic sources (including the optional existing KD nearest path)
reproduced the entire aggregate frame JSON exactly; all three
synthetic geometry oracles passed again.

[All 25 aggregate records](qa/chiton-envelope-samples.json) ·
[Summary and one conditional axial budget](qa/chiton-envelope-summary.json).
