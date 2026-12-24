# Independent cloth armhole seam / developed strip prerequisite — HOLD

2026-12-25 JST. Parent
[d06bf09 actual material section design requirements](https://github.com/proofgauge/morphstage/commit/d06bf094c6d2310c1d8cb120f73b42ce083129da).
One independent flat material-panel proposal, evaluated through
its necessary sewing/geometric constraints on the same actual
unaccepted C/B/D GNM athletic lower/135° arm pose. No new body,
garment surface, motion, material parameters, production or main
change. No solver or threshold modification, no raw source data
upload, no new dependency/cost.

## Real sewing and anatomical motivation

We previously inspected [Makabe, Momota & Kawai 1988](https://www.jstage.jst.go.jp/article/senshoshi1960/29/8/29_8_322/_pdf/-char/en#page=3),
the marked experimental blouse and actual shoulder relief at
135° oblique raising (Fig. 2 and 4-2): it demonstrates the
need to distinguish the shoulder/armhole connection and
vertical movement ease, rather than inflate a complete sleeve.
[Shimizu, Shimizu & Yuge 1992](https://www.jstage.jst.go.jp/article/fiber1944/48/7/48_7_350/_pdf/-char/en#page=2)
actually varied sewn sleeve cap height, width and hem during
upper-limb movements and compared pressure; Fig.1 distinguishes
bodice and sleeve sewn patterns. Narrowing a sleeve or matching
skin source motion alone does not prove good movement fit.
[Ludewig et al. 2009](https://pmc.ncbi.nlm.nih.gov/articles/PMC2657311/)
bone-fixed elevation measurements establish coordinated
clavicular/scapular/humeral movement. These inform *where*
anchorage, material direction and motion ease matter. Neither
article provides actual parameters for this morphstage shirt,
nor prescribes a uniform annular pattern or justifies copying
a skin cross section as a sewing ring.

We use a **garment-material** distal attachment and proposed
garment-material bodice contour; the independent flat sector
dimensions are explicitly *ours*. No measured fabric property,
garment photograph, real pattern or skin mesh is copied
into a proposed sewing pattern. The body fixture itself
remains unaccepted near the shoulder.

## One design candidate (flat developed strip, not posed skin)

The previously established .20 sleeve section is a genuine
83-segment closed **cloth material** loop at roughly
106.576mm from the model GH along the actual chain.
Its length about 518.1616mm and widths 178.051 / 152.939mm
stay practically identical in lower and raised; prior full
finite edge/skin screen shows zero 8mm deficits/crossings
for that particular loop. These are retained as a fixed
boundary. It is not a skin cross-section.

Cut the existing garment chart along that material section:
interpolate the original 83 edge intersections and
subdivide their incident triangles with identical cover.
Use stable undirected topology to separate the distal
closed sleeve branch from the proximal bodice region.
No new cloth shape — this is an analytical subdivision.
Original top 14,674 triangles; subdivided 14,840, proximal
11,226/distal 3,614. Actual rest/lower/raised per-original-face
area conservation residuals 1.504/2.087/1.843e-18 m². Cut edge
incidence is exactly two, so both charts share the same
unchanged 83-point material boundary.

On the remaining proximal CLOTH material chart, compute
shortest graph-edge distances from the fixed ring using
the neutral garment edge lengths. This is a discrete graph
coordinate, not exp-map or true continuous surface
geodesic. Preselect ONE proposed armhole seam level at
**106.576364mm**, the actual GH-to-.20 model bone-chain
distance, as the declared uniform meridional developed reach
of a putative *separate* material strip. This choice is ours,
a nominal test dimension, not a measured fabric allowance
and not fitted to the output. Interpolate the graph distance
linearly within original triangles. The contour and distal
ring are actual fixed garment-material identity paths, not
body contours or skin normals. The material endpoints remain
barycentrically attached to their original garment triangles
in lower/raised.

The proposed strip has one flat annular-sector material chart
and would sew its radial end edges together. Fix distal sewn
arc length to the measured garment section 518.161584mm and
the proximal bodice attachment material arc to 709.368427mm
(rest). Uniform meridional reach R_o-R_i=106.576364mm. The
nominal flat-sector relation is alpha=(C_p-C_d)/reach.
One possible flat sector *in rest dimensions*, explicitly ours:
alpha=1.794083 rad = 102.793384°, R_i=288.816952mm,
R_o=395.393316mm (radii, not diameters), arc lengths as
above. Angle smaller than 360° passes the simple nonoverlap
precondition for this nominal flat sector. It does not
prove either an appropriate actual sewn pattern or motion
cap; no seam allowance, weave, friction, stretch, pressure,
or ease distribution is inferred.

![The proposed flat sector dimensions, HOLD](evidence/armhole-independent-strip-schematic.svg)

This authored mathematical schematic is not a cutting
template, physics claim, or copied pattern. It makes the
single tested dimensions/direction explicit. The proximal
seam curve is the new garment attachment proposal independent
of the skin; the old shoulder LBS interior is *not* proposed
as the new cloth surface.

## Actual material topology prerequisite: possible to define one seam

The selected level produces **one actual closed material
contour** of 109 nodes through 109 material triangles,
no open components, duplicate segments, near-level
degeneracies or nonmanifold components. The proximal
region has 229 other original open-boundary edges; nearest
existing opening material graph distance from .20 is
206.575062mm along an explicit verified 23-node path
(the graph witness sum exactly matches shortest path).
No proposed seam intersects an existing opening.
No extra boundary within the collar's sublevel, as defined
by this graph metric. Thus the topology prerequisite is
met, but not sewing/physical feasibility. Do not falsely
say the body or source chart made it impossible to define
a nominal armhole curve. We isolated a one-seam proposal.

## Actual two-pose material reach: decisive impossibility for this fixed strip

| Fixed material seam (mm) | Rest | Lower actual | 135° actual |
|---|---:|---:|---:|
| Distal .20, 83 nodes | 518.161584 | 518.161603 | 518.161518 |
| Proposed bodice attachment, 109 nodes | 709.368427 | 741.050538 | 771.172299 |
| Bodice change to rest | — | +31.682111 (+4.46624%) | +61.803872 (+8.71252%) |

The same proximal cloth material edge-intersection identities
are fixed. 102 lower / 103 raised of its 109 segments change
length beyond the original 0.01mm numerical comparison band.
Largest segment absolute change 4.958344/16.578417mm;
segment ratio ranges .746454–1.497440 lower and
.490968–3.866362 raised. Distal segments are unchanged
within float32 (<.00007mm). The bodice seam itself already
deforms due to the old shell geometry; no new sewn material
of exact fixed length 709.368427mm can be sewn onto both
these unchanged material paths without deformation or
slip/re-anchoring. This follows from equality of the sewn
boundary material line, independent of which direction
the new panel is attached or how interior cloth is solved.
It is not a physical fabric-specific forbidden-strain
threshold; the proposal is explicitly a fixed-length strip.

For one phase correspondence, start each cloth ring
along projected neutral anterior direction, ensure consistent
projected winding, and pair both fixed material arcs by
normalized *rest* arclength at the union of their vertices'
normalized fractions (191 pair samples). This is one defined
material correspondence, not new endpoint mapping per pose.
Any material meridional path has length at least the
straight-line distance between its unchanged real posed
seam points.

| Necessary meridional reach measurement | Lower | 135° raised |
|---|---:|---:|
| Largest required chord (same phase correspondence) | 103.475839mm | **253.420901mm** |
| Samples exceeding declared 106.576364mm reach + numeric band | 0/191 | **142/191** |
| Maximum corresponding reach shortage | 0 | **146.844536mm** |

A fixed meridional path of 106.576364mm cannot join those
raised endpoints by the triangle inequality; adding a
solver, extending normals, or repositioning a seam vertex
cannot maintain the specified fixed endpoints and that
material length. This is a necessary contradiction for
this one pattern/correspondence.

**Independent of correspondence**: for every sampled
material vertex of each seam, compute its minimum distance
to every *finite* segment of the other closed real posed
seam. Take the maximum of these two sampled directed
distance lower bounds. Any pointwise seam correspondence
must have some connecting path at least this long. This
is a rigorous sampled lower bound, not exact continuous
Hausdorff distance. Lower 103.162364mm
(satisfies this necessary lower bound), 135° **224.492314mm**.
Consequently any correspondence with the same endpoints'
seams and uniform 106.576364mm material reach is missing
**at least 117.915950mm** on the raised real pose. Simply
reassigning circumferential pairing cannot fix this bound.
The rest seam shape is geometric information; no source
skin or cloth-solver contact target was used.

This is a mathematically necessary rejection of this
one fixed-anchor **no-stretch uniform meridional strip**
and original attachment-seam geometry. It is not a proof
that all sleeve caps, nonuniform gussets, genuine armhole
motion, fabric fold/slip or other material patterns are
impossible. Measured alteration in old deforming cloth
seam is not a measured fabric strain allowance. Do not
make an invalid surface and cosmetically choose a new
length, width, or solver tolerance in response.

## Actual old geometry overlay

![Actual unchanged source garment seams in rest, lower and raised; front and side](evidence/armhole-independent-strip-research.jpg)

Actual source mesh CPU geometric depth-render, same clothes
and body; columns rest/lower/135°, rows front and −45°.
**Cyan:** protected .20 garment material loop, **magenta:**
one proposed garment material contour, **orange:** shortest
material graph path to a different old opening. Lines are
diagnostic overlays on the existing shape, not sewn seams
or a fabricated revised 3D panel. The existing cyan isolated
loop is visually stable. Proposed magenta bodice armhole
is much more stretched/distorted down into the axilla and
lateral torso at elevation; orange path points toward outer
neckline. Quantitative seam elongation/reach witnesses,
not visual interpretation alone, give the rejection.
Actual derived GNM render (Google GNM Body4.0, official
[fixed source](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781)
and [model card](https://huggingface.co/google/gnm-v4),
Apache 2.0 and retained official provenance).
No raw model, weight or external photographs/textures uploaded.
JPEG SHA cbe403dd033c9e59fdcb8195c9fb7e0a9c8a2e38303a0a2e02fb00171c1cfecd.

## Decision: no fabricated mesh/physical pass

**HOLD.** There is a topologically valid nominal armhole
contour but this one independent fixed material strip is
not sewable under the measured same-material, fixed-boundary
and uniform-length assumptions in both actual poses.
Because prerequisite feasibility has been disproved, no
new cloth triangles, nearest-skin projection or costume
simulation are generated. The actual lower/135° body,
garment surface, sleeve dimensions and all old checks stay
unaltered; source gates PASS/PASS in both just as before.
The already accepted local .20 loop remains fixed.

No candidate finite triangle/self/other-layer/width pass is
claimed, or new physical comparison, because assembling a
violating strip would be a fake material solution. The
previous exact existing wide-body evidence is still 280
strict finite crossings/3,579 8mm deficits and the previous
local/self/other-layer comparisons are not changed. The
prior existing right sleeve root width 196.849mm raised vs
192.658mm lower and unchanged cuff remain as independently
measured; this source-only design does not modify them.
A future actual new surface must compare material dimensions,
full finite body/self/other-layer contact, root width and cuff
on the same changed positions, without weakening old gates.

Three highest-priority defects:
1. The skin-derived bodice seam boundary itself must acquire
   distinct material-consistent motion rather than stretch
   31.682/61.804mm at the two poses; the underlying shoulder
   source shape still has unaccepted 135° skin crossings.
2. Root/axilla relative seam displacement needs nonuniform
   motion ease or different valid attachment geometry; at
   least 224.492mm uniform reach under these fixed seams at
   135° despite only 106.576mm nominal. Do not enlarge all
   sleeves or arbitrarily select a new armhole size.
3. Actual physical cap/gusset sewing parameters, oriented
   shoulder/axilla motion, seam slip/deformable material,
   and coupled exact face contact are still missing. A
   topologically closed geometric cut and flat sector formula
   alone cannot certify an actual sewn cloth pattern.

First address the bodice attachment's material freedom and
anatomically valid shoulder motion, then design a nonuniform
gusset/armhole with measured directional ease. Preserve the
isolated .20 boundary and existing distal sleeve size. No
further cut distance or uniform pattern candidate trial.

## Reproduction and controls

```sh
PYTHONPATH=/path/to/pinned/google/GNM python tools/diagnose_independent_armhole_strip.py \
 --weights /private/gnm_body.npz --asset-dir /private/legacy-pack --draw
```
Run in this exact research checkout. Authorized official
Body4.0 weights SHA
262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353,
D corrective SHA
3cf75840ac7c0e52a9cd3843dab18d85bf152b7c4d7f8b45f4eca5d371757f8a
match the prior fixture. Independent controls: square prism
finite section; synthetic material tube cut area conservation,
two manifold material components, geodesic closed contour,
uniform same-dimension strip necessary positive, shifted
endpoint triangle-inequality negative. Both actual visual
and added numeric verification runs exit 0. The second
run only adds correspondence-independent metric and seam
strain measurements, not a new candidate. Rendering uses
the already present Pillow encoder and existing mesh shape
visualization. No installation or extra spend. Elapsed about
six minutes including actual render and independent numeric
repeat.
