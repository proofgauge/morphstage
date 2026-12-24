# Fixed material path and proximal sleeve relaxation at actual 135-degree reach – HOLD

2026-12-25 JST. Parent `7b2490d454f6d7de87dfb250045fa910d9fe53f7`.
One static geometric candidate on the existing **unaccepted** C/B/D
right-arm 135° pose. No runtime/asset/wardrobe/rig change, no main
write, no new dependency, no cost. The athletic full-sleeve sports
shirt is the first measured case, exactly the preceding fixture;
this is not a new short-sleeve or arbitrary pose promise.

## Primary anatomy and real clothing references

- [Ludewig et al. (2009), bone-fixed dynamic shoulder measurements](https://pmc.ncbi.nlm.nih.gov/articles/PMC2657311/).
  Clavicle, scapula, humerus motion all contribute to elevation;
  not just a rigid humeral rotation. The prior pose candidate has
  no independently verified scapular/axillary solution.
- [Makabe, Momota and Kawai (1988), upper-limb movement and garment pattern](https://doi.org/10.11419/senshoshi1960.29.322),
  [actual PDF](https://www.jstage.jst.go.jp/article/senshoshi1960/29/8/29_8_322/_pdf/-char/en#page=3).
  Inspected photographs of the gridded experimental blouse (Fig. 2,
  PDF p.3), shoulder relief (Fig. 4-1, p.5), and arm elevation
  including oblique 135° (Fig. 4-2, p.6). In the raised blouse the
  folds gather locally near the armhole rather than uniformly
  inflating a cylinder. The comparative surface relief alters
  through shoulder and axilla. Eleven polyester-sheer trial
  patterns and the study's ease findings support localized vertical
  allowance, not global radius shrinking.
- [Shimizu, Shimizu and Yuge (1992), clothing pressure across sleeve styles](https://doi.org/10.2115/fiber1944.48.7_350),
  [actual PDF](https://www.jstage.jst.go.jp/article/fiber1944/48/7/48_7_350/_pdf/-char/en#page=2).
  Inspected Fig. 1 actual blouse pattern and Fig. 2 measured posing
  schedule including overhead arm elevation (PDF p.2). Their
  cotton blouse construction, different sleeve cap/width and
  cuff conditions affected shoulder and upper-arm pressure.
  Narrowing the sleeve arbitrarily can increase pressure.

All sources read and the above PDF images observed 2026-12-25 JST.
No photograph, figure or source mesh copied to this branch. Neither
experiment is a measurement of Morphstage's sports material, its
stretch coefficient, nor a universal numeric width tolerance.
A sleeve's same material seam length is not the same as its screen
projected length. Changes in folded cross-sections may be physical;
a widening caused by the old distorted shell is not a design goal.

## Single limited experiment

Reconstruct official GNM Body 4.0 from the authorized local weights
SHA-256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`,
using exactly the parent's C/D asset preparation (D corrective SHA
`3cf75840ac7c0e52a9cd3843dab18d85bf152b7c4d7f8b45f4eca5d371757f8a`).
Use immutable C neutral pattern and B actor bind. Same .36s fixture,
right 135°/40° plane/105° transport twist, unchanged body/arm
matrices, zero wind. Rest positions, source IDs, indices, weights,
all other garment objects, body, joints, rotation and rest arrays
are unchanged. The lower reference remains untouched.

Use the same five source-correspondent seam-path proxies and the
same arm-normal width bins as the parent. Freeze every path vertex
and all rows outside the selected right-arm source group and
normalized progress <= .32 (including the shared sleeve-root
neighborhood, excluding cuff). 1,069 of 7,468 top rows may move;
6,399 remain byte exact. Not a new pattern or added material.
Only one candidate: 24 equal-endpoint rest-edge projections with
fixed Jacobi incidence divisor, each projected by the original
body nearest-vertex + source-normal 8mm solver. The length
constraints and scope/iteration count are **ours**, a numerical
geometry probe, not physical stiffness, mass, friction, contact
dynamics or a constitutive cloth solver. No rescaling the garment,
changing skin, removing vertices, or adding new folds.

Existing legacy body/layer gates are unmodified. Additionally check
all 2,258 incident affected faces against all 63,496 actual skin
faces through expanded AABBs; both vertex-triangle distances and
all nine edge pair distances, strict finite interior segment-face
hits in both directions; self triangle pairs exclude shared
topology. Compare both old and candidate over the same face IDs,
including strict introduced sets. Same affected faces vs lower
garment with 6mm clearance. This extra static metric is not
continuous collision detection nor complete coplanar or inside
volume classification. Positive separated and negative strict
intersection fixtures validate the measured path.

## Actual result (athletic, before/after)

| Quantity | Lower | Raised legacy | Candidate |
|---|---:|---:|---:|
| All right source sleeve edge ratio p95 | 1.052917 | 1.541606 | 1.525160 |
| All right sleeve max edge ratio | 4.167712 | 43.695448 | 23.332956 |
| All right sleeve abs(log edge ratio) p95 | .139224 | .617080 | .476005 |
| Root section major width (mm) | 192.657804 | 196.849451 | **204.460161** |
| Root section secondary width (mm) | 158.286642 | 155.525530 | 154.667776 |
| Mid and cuff | fixed | virtually fixed | legacy exact |
| Same shortest material track (mm) | 307.412781 | 307.412689 | 307.412689 |

All five paths are byte-identical (positions) between legacy raised
and candidate, so path lengths and cuff remain intact. Width error
on the major root axis worsens from +4.192mm to +11.802mm. The
affected edge abs(log ratio) p95 1.128699 -> 1.005914 and affected
face area abs(log ratio) p95 1.652789 -> 1.152732 improve, but
local expansion p95 ratio 2.672967 -> 2.704623 increases. Maximum
displacement 58.645mm is excessive. 116 affected triangle normals
now oppose their **old posed** counterparts (dot <= 0; a
large-orientation-change warning, not proof of an intrinsic flip
under arbitrary 3-D bending).

Legacy source-normal body and interlayer gates PASS/PASS both
before and after; candidate minimum source gap 7.999981mm.
These sampled source-normal and shared-source layer tests are
insufficient to certify actual cloth contact.

| Finite incident pair metric | Old | Candidate | Introduced pairs |
|---|---:|---:|---:|
| Exact strict body-triangle crossing | 280 | 4 | 4 |
| Body pair below 8mm (1e-5m numeric tolerance) | 3579 | 3927 | 3648 |
| Strict nonadjacent sleeve/self crossing | 412 | 1659 | 1576 |
| Bottom-layer 6mm deficit/crossing | 0 | 0 | 0 |

These are pair counts, not distinct vertices or collisions over time.
The candidate removed many body surface crossings, but introduced
new crossings and many more self-contact and clearance violations.
Neither a complete lower-pose finite mesh clearance result nor a
full-garment pass is implied. The all-body raised old skin already has 119 new
right-arm pair intersections in the parent. That body has not been
changed here. The garment's large distress starts before collision:
the true captured LBS output on these same edges has p95 1.476244,
max 26.880871 and RMS absolute edge error 4.460100mm, compared to
raised collision output 1.541606, 43.695448 and 5.170672mm. Thus
old deformed skin-following starts the problem and the post-skin
point projections amplify it. The two causes must not be confused.

## Decision

**HOLD:** (1) actual finite body deficits/new crossings and greatly
increased self-crossings, (2) root widening despite protected
material tracks, (3) local large orientational changes and underlying
unaccepted shoulder skin. The result is worse in the user's
priority and in strict contact, despite improved average metric.
No subsequent tuning, no rendering of this obviously invalid
candidate, no neutral/tall/heavy candidate run, no claim about
dynamic or artistic quality. Previous source baseline and all
accepted clothing/main remain untouched. Research on shoulder/root
body deployment and genuine sewn material construction should
precede further relaxation. Exact source and aggregated numeric
record only; no private asset or render upload.

Reproduction using the prior exact parent and authorized official
assets:
```sh
PYTHONPATH=/path/to/pinned/google/GNM python tools/diagnose_overhead_local_material.py \
  --weights /private/gnm_body.npz --asset-dir /private/legacy-pack --profile athletic
```
Actual CPU run completed exit 0. Original diagnostic helper path
wrapping captured the actual LBS top before downstream fields were
discarded; no evaluator implementation change. The first execution
had a diagnostic-only missing `skinned` key; fixed the capture, not
the candidate, and reran once. Elapsed about 5 minutes including
source/photo inspection, CPU runs and review. 
