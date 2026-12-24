# Genuine GNM sleeve design: fixed material section and shoulder transition requirements

2026-12-25 JST. Research-only on the prior unchanged
[1d97152 source/pose fixture](https://github.com/proofgauge/morphstage/commit/1d9715286ccc6c89738317504c4fd61198ae0312).
No new garment, mesh, weights, body shape, pose, runtime,
validator, motion, dependency, main or paid resource. Earlier
failed geometry candidates are not reused. This intentionally
returns to the initial pattern/material geometry. Two static
poses (lower legacy arm and genuine 135° humeral target) and
common corrected source rest, not a full movement trajectory.
The 135° body itself has not passed anatomical skin contact.

## Primary anatomical and clothing references

Previously inspected directly, consulted 2026-12-25 JST:
[Ludewig et al. 2009, bone-fixed multiplanar elevation](https://pmc.ncbi.nlm.nih.gov/articles/PMC2657311/),
[Makabe et al. 1988, actual marked blouse photo/135° shoulder relief](https://www.jstage.jst.go.jp/article/senshoshi1960/29/8/29_8_322/_pdf/-char/en#page=6),
[Shimizu et al. 1992, actual blouse patterns/sleeve pressure](https://www.jstage.jst.go.jp/article/fiber1944/48/7/48_7_350/_pdf/-char/en#page=2).
The shoulder girdle includes clavicle and scapula movement,
not a free rigid humerus pivot. Real blouse alteration and
pressure concentrate at the armhole/axilla and sleeve-root fit;
vertical movement allowance is not synonymous with extra
width in all sleeve sections. No literal garment pattern,
material coefficient or external image copied. Our source
does not contain a validated scapular/axillary deformation
or measured sewn clothing. Do not infer real anatomy/ease
numbers from the model below.

## Methods and necessary mathematics

The same authorized exact GNM Body4.0 source weights SHA
262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353,
C/B/D D corrective SHA
3cf75840ac7c0e52a9cd3843dab18d85bf152b7c4d7f8b45f4eca5d371757f8a.
Same .36s legacy lower and explicit 135°/40° scaption/105°
transport trial; existing old procedural joint proxy, no
new angle or bone fitting. Fixed neutral C pattern/source IDs,
same corrected rest material positions between poses.
The measured right glenohumeral proxy–elbow–wrist chain
rest lengths 279.12894 + 253.75288 = 532.88182mm;
lower/raised bone lengths agree within .0001mm.
These are model coordinates, not measurements of a person.

Define station f along that actual total bone-chain arclength.
Fixed station plane perpendicular to actual segment through
the corresponding axis point (GH at f=0). Use the rest
bone-normal basis and transport with the existing segment
rotation, then reproject onto the actual plane. Trial f =
.20/.35/.50/.70/.90 initially, then add .00/.05/.10/.15 to
examine the proximal region that the farther plane cuts
demonstrated was different; no changing pose, candidate,
or physical threshold. Distances from GH approximately
0/26.64/53.29/79.93/106.58/186.51/266.44/373.02/479.59mm.

Intersect each finite actual skin (all 63,496 skin faces)
or top garment triangle (all 14,674 top faces) with the
station plane. Use strict signs beyond 1e-10 m numerical
band. Intersections are points on distinct material edge IDs,
with exact corresponding fractional/barycentric location,
never nearest spatial welding. Follow the graph, report open
or non-degree-two components, duplicate intersection segments,
near-plane vertices and ambiguity. Of closed components,
require a single inside-axis, simple loop, with **both**
endpoints of every source edge belonging to the previous
right-arm-majority/nonhand group (same .5 source grouping).
Mixed/torso components, self-crossing projected loops or
intersections with other closed components remain unresolved,
not arbitrary sleeve circumferences. Open component counts
are retained; an isolated qualifying loop does not establish
full-body geometry clearance.

For each qualifying fixed **rest garment** section use the
same actual material intersection edge and fraction in lower
and raised. Thus circumference `L0` of this material path,
3D material arc length, two transported-axis projected widths,
and actual planarity are distinct from a newly cut posed
section. No nearest skin tracking or recalculated pattern.

For a closed planar simple sleeve ring enclosing the closed
skin section at that exact station and maintaining positive
finite clearance d=8mm, its convex hull contains the convex
hull of the enclosed skin region expanded by a radius-d
disk. For a closed planar curve, its length is at least the
length of its convex hull's perimeter. Therefore necessary
material circumference and widths for this **restricted
planar, same-station, non-stretch enclosure model** are:
```
L >= P(conv(skin section)) + 2*pi*d
W_u >= width_u(conv(skin section)) + 2*d
W_v >= width_v(conv(skin section)) + 2*d
L >= 2*sqrt(W_u^2 + W_v^2)  (total variation of both axes)
```
For the last inequality, each axis total variation around a
closed loop is >= twice its width. Apply the triangle
inequality to the sum of the absolute-component edge
increments. The convex hull of a region expanded by disk
has the hull's perimeter plus 2*pi*d. Compare upper clearance
demand across the two measured poses and baseline lower width
proxy, using the unchanged 0.01mm numeric diagnostic band to
mark definite shortage. This is a necessary lower bound **not**
a cloth solution or absolute weave stretch allowance. The
rest curve is the procedural model material, not measured
flat fabric; material loops can slide/nonplanar in real
clothes and the source body can be nonmanifold. This diagnostic
does not establish feasibility for any other constraints/poses.
Never weaken the 8/6/14mm full existing gates or assume positive
unsigned distances prove global inside/outside.

The five fixed source longitudinal tracks (shortest + four
azimuth sectors) are checked simultaneously. Their lower
3D arcs range 307.4128–334.7794mm; maximum change from lower
to raised .0001831mm. Their endpoint chord lengths are
computed separately (296.1331–333.4533mm lower).
These are source-based curve proxies, not a proven seam
along the real armscye. Length observation alone tells nothing
about actual body/cloth finite contact, especially at the
shoulder attachment.

## Actual measured segment conditions and the missing armhole

| f | Rest skin / material | Lower skin / material | 135° skin / material |
|---|---|---|---|
| .00 | Mixed whole-body/torso ring (right source fraction .302/.313) | Mixed skin; cloth open | Mixed skin; cloth open |
| .05 | Mixed rings (.299/.300) | Mixed skin; cloth open | Mixed axis skin ring (.649); cloth open |
| .10 | Mixed skin; cloth open | Mixed skin; cloth open | **Axis skin ring not simple (self-cross)**; cloth open |
| .15 | Mixed skin; no cloth ring containing axis | Simple arm skin; no cloth ring containing axis | Simple arm skin; arm cloth ring **crosses another closed section component** |
| .20–.90 | Isolated simple closed arm/material ring | Same type | Same type |

At .10 (53.29mm), source 135° skin ring is a non-simple
180-node loop, with arm-only edge fraction .8556. The
body itself is malformed; a figure-of-eight-like projected
relief is shown in the rendered diagnostic. At .15 (79.93mm),
the posed actual pure body loop requires planar circumference
at least **452.355mm lower, 449.502mm raised**, widths
162.239/126.333mm lower, 162.239/120.142mm raised including
8mm clearance. However the **fixed material rest has no
axis-containing closed ring** at this station. Old raised
cloth has one enclosing simple 87-node ring of 532.162mm,
but that ring overlaps another closed component and thus is
not a valid standalone seam. Do not derive a fake numerical
"material shortage" by subtracting its posed circumference
from the body hull threshold or from an open/torso rest slice.
The underlying armhole and shoulder geometry are outside the
isolated tube model. No claim that root garment is impossible
under all possible legitimate patterns.

All five farther fixed material rings have sufficient
measured circumference and width margins for this necessary
model:

| Station | Rest material loop mm | Minimum over lower+raised mm | Margin mm | 2-axis preserved lower width slack mm |
|---|---:|---:|---:|---:|
| .20 | 518.162 | 439.048 | +79.113 | +25.425 / +26.336 |
| .35 | 459.258 | 381.874 | +77.384 | +24.419 / +24.346 |
| .50 | 414.386 | 336.743 | +77.643 | +25.122 / +23.899 |
| .70 | 399.115 | 319.900 | +79.216 | +25.075 / +25.224 |
| .90 | 322.615 | 241.624 | +80.991 | +25.742 / +25.837 |

The dimensions of these isolated body cross sections and
same-material sleeve loops are invariant between the two
actual poses almost to float32 arithmetic (the old rig
effectively rotates the sections rigidly). An earlier near-root
PCA width bin mixed proximal shoulder and sleeve geometry;
it should not be treated as a true constant-material cut.
The measured width and circumference reserves are not a
real-world pattern allowance, but they are concrete evidence
**against a simple whole-sleeve material shortage hypothesis**.

## One existing constructive local section witness, not a new candidate

At f=.20 (106.58mm from GH, about 38.2% of actual humeral
length), follow the same exact 83-segment material loop at
lower/raised. Compare every finite path segment against the
entire actual skin triangle array by the independent existing
segment/triangle finite distance probe (expanded AABB; both
endpoint-face plus EE and strict interior hits). In both
poses the projected loop is simple and all actual body
convex-hull vertices are inside it; this test alone is not
proof of the whole convex hull region inside a concave loop.
The body lies in the slice plane; that curve cannot cross
the projected material path without a 3D approach within
its measured submicron thickness of the plane, which the
independent positive 8mm finite-edge screen excludes.

| Actual loop evidence | Lower | Raised |
|---|---:|---:|
| Body finite edge/triangle strict hits | 0 | 0 |
| Body 8mm deficit pairs | 0 | 0 |
| Minimum of queried AABB body subset mm | 18.044448 | 18.812471 |
| Material circumference mm | 518.161603 | 518.161518 |
| Two local-axis widths mm | 178.051457 / 152.939129 | 178.051404 / 152.939032 |
| Max off-plane distance mm | .00005290 | .00007463 |

Circumference change .00008425mm, greatest width component
change .00009710mm. Both omitted skin triangle boxes
provably lie outside the 8mm candidate band; the displayed
minimum is only that of the queried subset, not a certified
global minimum beyond the threshold. This existing isolated
material path **meets the measured local loop requirements**
at the two poses; the actual current sleeve *surface* and
armhole are still not certified: no incident-face clearance,
self/layer, full body containment, new material properties,
or continuous trajectory proof. The prior wide raised
diagnostic measured 280 strict skin/cloth crossings and
3579 finite 8mm deficits across the proximal incident faces.
No contradiction: a valid seam ring away from the defect
does not certify the surrounding triangles.

## Actual geometry and section figure

![Actual GNM section comparison; rest, lower, raised columns](evidence/sleeve-material-sections-research.jpg)

Same source-matched actual skin/clothing at lower and 135° in
the header, existing depth-tested CPU shape diagnostic,
not a beauty render or actual photo. Marked axis stations.
Rows near GH and two representative farther sections, with
rest/lower/raised columns; cyan same-material curve,
tan actual qualifying skin contour, yellow skin convex hull,
blue actual garment section, orange/purple unresolved
mixed/overlapping contours that fit the fixed panel aperture.
Large mixed torso loops outside the aperture cannot be
shown at the same scale and are omitted; the corresponding
text says the loop is not pure or not uniquely closed.
No missing loop is substituted by a circle. The observed
figure shows actual 135° .05 mixed relief, .10 self-crossing
skin relief, .15 overlapping cloth ring decision, while .20
and .90 have essentially identical valid section outlines.
Each station uses the same declared scale across all poses;
near-root and farther rows use different scale bars as
marked. Exact numerical evidence for all nine stations is
kept in the attached JSON, not raw geometry.

Derived visual from the authorized exact Google GNM Body4.0,
[pinned source](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781)
and [official model card](https://huggingface.co/google/gnm-v4),
Apache 2.0 with repository provenance. No raw source model,
weights, real photograph or external texture copied. JPEG
SHA-256 9fc769be0f1a8f5a4e282a7b7d95782474db15b7b203a3fd63deeb51f845a1fc.

## Design decision

No claim the entire existing garment is impossible, or
already possible, from two static station measurements.
The isolated sleeve at least from .20 onward has measured
reserve; at .20 there is one actual constructive local loop
witness. Do not widen, shorten, thin or re-smooth that
working cuff/isolated sleeve region merely to hide root
defects. That upper-arm ring is a measured candidate
**boundary constraint** for a future sleeve-cap/armscye
material chart, not an adopted garment. The upstream
GH–.15 band needs independent shoulder/scapula/body
motion and a genuine authored non-cylindrical sleeve-cap and
armhole/axillary connection with vertical movement allowance,
plus independently measured material edge paths. A true
pattern must separate shoulder/torso from isolated sleeve,
use a sewn or otherwise physically meaningful seam/freedom
contract, then simultaneously preserve circumference and
longitudinal material length, width, area, body/layer/self
contact under all intended motion. We cannot derive actual
seam allowance or safe motion extent from the current
distorted source body. A new pattern trial on that unknown
root would be blind; no new candidate is asserted.

Three worst remaining deficiencies:
1. Underlying 135° skin shoulder deformation is still
   physically invalid (prior 119 additional intersections,
   actual .10 skin section non-simple).
2. Current cap/armhole in GH–.15 is an unresolved mixed/open
   source shell rather than a distinct material attachment,
   and actual .15 raised garment sections overlap.
3. Only two static positions and one isolated full finite
   curve screen, not an all-face garment, time-continuous
   contact or measured fabric/sewing model. Earlier width
   and finite-face evidence is not reversed by the good ring.

**HOLD on whole-garment adoption.** Preserve the existing
working local geometry and stop blind smoothing. No solver
or production change, no threshold relaxation.

Reproduce with the unchanged exact source-research modules
and authorized official source and pack:
```sh
PYTHONPATH=/path/to/pinned/google/GNM python tools/diagnose_sleeve_material_sections.py \
  --weights /private/gnm_body.npz --asset-dir /private/legacy-pack --scope all --draw
```
Numeric controls: closed 400mm square-prism slice, exactly
450.265mm perimeter bound and 116mm width bound at +8mm,
open strip and self-crossing loop rejection; correct restricted
impossibility of its unexpanded 400mm/100mm ring. Actual
9-station numeric and actual derived visual final exit 0.
Optional Pillow was already present on the computer; no install.
Some large image transport outputs were truncated, so the
same numeric definitions were rerun with a smaller reporting
image and no geometric changes. Total elapsed approximately
eight minutes, including actual diagnostic render/transport.
