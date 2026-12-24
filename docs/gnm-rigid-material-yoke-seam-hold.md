# Independent chest material yoke boundary and directional reach — HOLD

2026-12-25 JST. Parent
[8f92afdc independent annular strip prerequisite](https://github.com/proofgauge/morphstage/commit/8f92afdc127d21e0157d224df36937bdd4b05964),
which rejected the fixed 106.576mm strip on a skin-following
garment bodice contour. This study isolates a **single**
body-side intrinsic material seam transport and native
directional material path budgets with the existing .20
distal sleeve loop fixed. Same genuine unaccepted C/B/D
athletic lower/.36s 135° static overhead fixture. Body,
pose, clothes, old source/layer gates, solver, renderer,
runtime, main, cost and dependencies unchanged. No new
fabric property or raw model publication.

## Firsthand clothing construction reference evidence, read 2026-12-25 JST

- Makabe, Momota and Kawai (1988),
  [actual article and figures](https://www.jstage.jst.go.jp/article/senshoshi1960/29/8/29_8_322/_pdf/-char/en#page=7),
  Fig.5 (p.328) compares ordinary set-in and semi-raglan
  bodice/sleeve material patterns; Table 4/5 (p.329)
  compares allowance arrangements and motion. Their real
  experiments indicate allocating shoulder/armhole/axillary
  vertical ease, and a semi-raglan cut with separate front/back
  change, can improve movement at the same percentage of ease.
  This supports independent shoulder-side material geometry;
  not a rigid human skin attachment.
- Takahashi, Saijoh et al. (1974),
  [actual sleeve orientation, slit and gusset figures](https://www.jstage.jst.go.jp/article/jhej1951/25/3/25_3_225/_pdf/-char/en#page=3),
  Fig.2–4 (p.227) and Fig.5–6 (p.228). Inspected their
  actual drawn cloth-angle choices and directional shoulder/
  armpit insert diagrams. Their kimono sleeve study varied
  slit positions, sleeve slope 45°/60°/70° and tested
  real arm movement. Gusset form is a lozenge or split
  triangular inserts depending on action. This supports
  direction-specific accommodation, not uniformly increasing
  the entire sleeve circumference or copying the body surface.
- Yanagisawa et al. (1974),
  [actual armhole/sleeve-cap pattern experiment](https://www.jstage.jst.go.jp/article/jhej1951/25/3/25_3_231/_pdf/-char/en#page=2),
  Fig.1/2 showing independently adjustable armhole depth
  and sleeve cap height. Real wearing trials varied both
  and assessed multiple actions. The chart should distinguish
  bodice attachment, sleeve cap and underarm freedom.
- Watanabe et al. (2009),
  [jacket gusset and motion camera study](https://doi.org/10.11428/jhej.60.111)
  analyzes real elderly dressing tasks, including diamond
  underarm gusset and additional back ease. It is evidence
  of independent pattern ease and slipping movement,
  **not** a direct 135° performance measurement for this garment.
- The earlier shoulder anatomy reference
  [Ludewig et al. 2009](https://pmc.ncbi.nlm.nih.gov/articles/PMC2657311/)
  identifies coordinated clavicular/scapular/humeral motion.
  Our high elevation body is not that validated anatomy.

No numeric material allowance, cap height, fabric properties,
literal patterned pieces, human measurement, image or
photograph transferred from these references. A real semi-raglan
or gusset is NOT rigid. This one rigid **body-side panel seam
transport** is a controlled material-invariance test for an
independent cut; all observed seam movements, material metrics
and lengths below are from the actual model, not fabric
specifications or claimed replication of their garments.

## Single fixed material anchor hypothesis (ours)

Use the identical clean 109-node armhole level contour from
8f92 on the existing *garment's neutral material chart*,
not a skin surface cross-section. It was constructed on
the fixed garment mesh via cloth graph distance and
subdivided .20 ring, 106.576364mm developed collar parameter;
unchanged closed contour, no extra open boundary. Its
neutral intrinsic 3D circumference is 709.368427mm.
Retain the exact all-83-segment distal .20 established
cloth material loop (518.161584mm rest). Do not replace
the distal geometry, silhouette, sleeve size, or alter
root/cuff/skin. No pattern geometry extension or guessed
ease amount is added.

The proposed independent body-side material seam is rigidly
carried by the actual thorax `spine_3` rigid joint frame,
using the same neutral garment coordinates. This explicitly
stops skin-weight stretching of that seam. Use actual B
actor bind and posed joint positions, actual orientation
matrix; polar-fix the existing FK matrix's float32 rotation
only for the cloth reference (max matrix correction
4.13215e-8, determinant positive). No change to the real
body rotations or transforms. The hypothetical seam's
intrinsic edge lengths are therefore invariant. This is
not the old stretched garment seam, no skin-following
or contact-based target, no garment mesh built or moved.
The line exists in the experimental world geometry only.

For **both actual poses**, compare:
(1) circumference and every original material seam segment;
(2) old and independent seam curves versus every actual
skin triangle (finite point–triangle and edge-edge distance,
strict edge/face crossing, original 8mm with unchanged
numeric band) and 6mm lower cloth finite edge test;
(3) source correspondent interpolated normal offset purely
as a diagnostic, not as a new seam design or certified
solid inside/outside; (4) four fixed neutral material
graph meridian paths in the proposed collar and actual
connecting chords to the new body-side anchor. The entire
original geometry is unchanged and old source/layer
legacy gates still PASS. This seam-only test never
represents complete candidate cloth face or self contact.

## Material metric invariant, but boundary itself collides

Same official authorized source Body4.0 weight SHA
262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353
and prior D corrective hash
3cf75840ac7c0e52a9cd3843dab18d85bf152b7c4d7f8b45f4eca5d371757f8a.
Old lower and raised fixture, 135°/40° scaption, same
torso pose, no motion intervention. Actual distal/material
source and rigid yoke line data only, no source geometry
publication.

| Fixed seam length (mm) | Rest | Lower | Raised |
|---|---:|---:|---:|
| Old bodice material, deforming | 709.368427 | 741.050538 | 771.172299 |
| Rigid independent yoke material | 709.368427 | 709.368427 | 709.368427 |
| Established .20 distal | 518.161584 | 518.161603 | 518.161518 |

All 109 rigid-yoke seam segment length errors <=2.3983e-13mm,
0 outside original numeric band, ratio practically one.
The distal seam stays invariant to prior float32 precision
(69.2 and 48.0 nanometres max individual segment error).
This solves the **intrinsic metric** subproblem without
new material. But it does not solve valid seam placement:

| Finite seam edges against full 63,496 skin faces | Lower old | Lower independent | Raised old | Raised independent |
|---|---:|---:|---:|---:|
| Strict edge-face crossing pairs | 0 | **2** | 2 | **2** |
| Below 8mm pairs | 0 | **362** | 33 | **122** |
| Distinct seam segments with deficit | 0 | 36 | 4 | 12 |
| Queried AABB subset minimum (mm) | 15.426 | 0 | 0 | 0 |

The hypothetical independent seam has 2 piercing segments
in each actual pose, and the measured below8 pair count
significantly worsens. Absolute pair counts are reported,
not a claimed pair identity-set comparison. Neither
independent seam curve is a safe boundary even at lower pose.
New line vs bottom layer has 0 6mm candidate AABB pairs in
both poses for these segments; no full lower-garment assertion.
Interpolated source-normal diagnostic has minimum
−5.633mm lower / −69.520mm raised for rigid yoke
(16/42 negative source gap samples, 32/60 below8).
This is not an exact signed solid classification, but the
actual finite strict crossings suffice for rejection.
Maximum displacement from legacy contour about 45.281mm
lower / 160.277mm raised. No actual body/garment coordinates
changed.

## Measured directional ease requirement without inventing material

Define four directional meridians in the old, unchanged
neutral collar. Rest distal ring and proposed attachment
contour vertices nearest each cardinal direction about the
actual bone normal plane are fixed once. The plane basis'
positive cross-axis y-component is .700415, so positive
is superior and negative inferior in this model rest.
Choose the shortest **material graph** path from one
distal ring vertex to the corresponding cut-contour point,
with a final partial original fabric edge. Restrict the
path to the selected sublevel collar (no route through
outer bodice), and measure its actual neutral polyline
edge length. This is one defined available material path,
not a global shortest surface geodesic or actual flat
fabric pattern. Use these measured lengths; do not add
arbitrary material. The paths are part of the hypothetical
independent anchor switching construction, not the existing
five measured axial sleeve seam proxies.

For two fixed endpoints, any connecting material path
must have length at least their Euclidean chord. A shorter
neutral assigned material path is insufficient under the
hypothetical **fixed-length path** and fixed-anchor model;
different material routes or genuine seam freedom are not
disproved. The same minimum also bounds combined necessary
anchor displacement or additional legal material path
length under this specific model.

| Rest direction | Native neutral path budget (mm) | Lower rigid anchor chord (mm) | 135° rigid anchor chord (mm) | 135° necessary shortage (mm) |
|---|---:|---:|---:|---:|
| Anterior | 107.041 | 85.502 | 243.238 | **136.197** |
| Superior | 119.579 | 76.806 | 65.031 | 0 |
| Posterior | 113.154 | 83.884 | 202.115 | **88.960** |
| Inferior / axillary direction | 110.567 | 61.353 | 243.558 | **132.991** |

All four lower chord bounds fit the old path lengths,
but finite boundary contact fails. Upper arm elevation
requires very different relative reach by direction.
The superior path has spare chord budget — uniformly
lengthening the panel would unnecessarily alter an
already accommodated direction. Under rigid thorax anchor,
maximum of sampled material-vertex minimum distances to
the other whole closed curve (all finite segments) lower
bound is 91.606mm lower and **226.679mm** raised, which
also rules out the old 106.576mm uniform reach regardless
of pairing in the raised pose. This is a conservative
sampled-vertex bound, not exact continuous Hausdorff or
real fabric length requirement.

If preserving one assigned neutral path and all fixed
distal ring points, by triangle inequality the body-side
endpoint must gain at least 136.197 / 88.960 /
132.991mm displacement relative to the rigid chest
hypothesis for those anterior/posterior/inferior
meridians, respectively; alternatively change the
hypothesis through justified material allowance and
panel anchorage. These are **necessary conditional
chord shortages**, not material-to-buy or biological
displacements. Physical shoulder mobility, panel
orientation, seams and gusset geometry are missing.
No arbitrary amount of added material, fabric stretch
or imposed body movement is proposed.

## Real fixed-geometry diagnostic overlay

![Same actual garments with old and independent material seam hypotheses](evidence/rigid-yoke-seam-hold.jpg)

960x758 actual old GNM geometry, columns lower and 135°,
rows front and −45°. Cyan fixed .20 sleeve loop,
magenta old body-following garment contour, green rigid
thorax seam. Existing CPU depth-render debug colors,
same geometry/light/camera. These diagnostic lines are
overlays, not stitched or simulated cloth, and may be
visible through geometry for clarity. Green remains
intrinsically the same while the cyan raised arm departs;
anterior/back and axillary reaches grow, the body-facing
region does not acquire real material freedom. The actual
finite seam crossing/clearance measurements, not the
apparent tidy green line, decide the rejection. No new
body or sleeve shape rendered. Actual derived authorized
Google GNM source
[fixed revision](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781),
[official model card](https://huggingface.co/google/gnm-v4),
Apache-2.0 retained provenance. No raw assets or third-party
photograph imported. JPEG SHA256 3054984530826586e2d730c99f91a264d28c53cf25930c17b2c4a6c4426796e5.

## Decision

**HOLD.** Independently invariant body-side seam material
metric does not by itself establish independent safe
motion. The **rigid chest anchor** also fails finite skin
clearance and directional reach. No small new fabric
panel can be meaningfully assembled with these unchanged
invalid boundary conditions. Do not paint an extra
arbitrary-width/length sleeve, substitute a body skin
cross-section, relax original 8/6/14, or adjust the
previously established .20 loop. Results apply to this
single fixed rigid body-side anchor and four assigned
native material paths only; no global garment impossibility,
no proof that a legitimate movable bodice seam
and locally measured cap/gusset would fail.

Three largest outstanding faults:
1. Actual source shoulder body remains self-intersecting
   at 135°; rigid body-side seam penetrates and violates
   finite 8mm in both tested poses.
2. The material-metric invariant anchor remains tied to a
   rigid chest; real motion needs independently mobile
   body-side attachment and directional fabric freedom.
   Fixed neutral meridians lack reach anterior/posterior/
   axillary, despite the stable distal sleeve and spare
   superior budget.
3. No body-side seam mobility or actual sewn fabric
   properties, contact-safe surface (whole-face, all self
   and layer), dynamic simulation or real motion range
   evidence for an assembled candidate. Existing old
   finite sleeve failure is not repaired. No new full
   triangle, self/layer or root width/cuff claim.

Preserve the stable .20 loop and original garment. Further
design must establish an intrinsically invariant **and
geometrically/finite-clearance valid** mobile body-side
seam in the anatomical shoulder context; only thereafter
try a measured directional sewn panel with all old gates.
Do not repeat local smoothing or a rigid anchor scan.

Reproduce from the exact trusted prior research chain:
```sh
PYTHONPATH=/path/to/pinned/google/GNM python tools/diagnose_rigid_material_yoke_seam.py \
 --weights /private/gnm_body.npz --asset-dir /private/legacy-pack --draw
```
Authorized Body4.0 checksum
262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353,
D corrective
3cf75840ac7c0e52a9cd3843dab18d85bf152b7c4d7f8b45f4eca5d371757f8a.
Controls from parent exact plane/cut/contour and uniform
strip proof, additional rigid-metric invariant and finite
edge-cross positive both passed. Actual script exit 0;
same fixed geometry, no second candidate. The read-only
cloud execution loaded exact needed prior function definitions
from pinned source; omitted unrelated CLI reports from
in-memory loader only. Optional already present Pillow
JPEG encoder, no installation. Elapsed about five minutes
including actual geometry, finite edge and visual tests.
