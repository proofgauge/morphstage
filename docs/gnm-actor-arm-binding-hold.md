# Actor arm binding and material-reference separation (research HOLD)

This is an independent source/pose diagnostic on the protected C source view
and prior D corrective research, parent `a564c0d6a45068d1873dee37901344ceedf65be0`.
Only one sampled existing legacy **reach** pose, t=.36 s. No production
exporter, full-rig joint-morph schema, eye-pivot pack, motion clip, wardrobe,
render system, or machine check is changed. No new package, paid service, or
mesh/model data upload.

## Source and measured anatomy

Approved pinned [GNM Body 4.0 rig and source](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/README_BODY.md)
and [actual official joint-bind implementation](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/gnm_xnp.py),
consulted 25 December 2026 JST. Exact official weights SHA256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
Legacy body SHA256 `4653de8455f695a63054072c2cb59fa110da983afae12b0ef65b835eb3524295`;
source C body `c8082e759d18659407215d3abd6ee993c0ae3e256f26d371957c89d6c1d8da3f`;
prior independent local D right shoulder correction SHA256
`3cf75840ac7c0e52a9cd3843dab18d85bf152b7c4d7f8b45f4eca5d371757f8a`.

Use exactly the same official signed additive identity endpoints
as source C, including its .28 rad whole-arm slouch endpoint multiplied by
the scene coefficient. `joint_positions_bind_pose(identity)` applies the
official identity regressor; the stored official bone orientation matrices
are the template matrices, not per-profile calibrated frames. A minimal
no-extra-twist transport from neutral child direction to actor child
direction is included only as a diagnostic. Right template Z points
toward the child; left template Z points oppositely. Mirrored handedness
must not be mistaken for a 180° orientation defect. The right shoulder,
upper arm and forearm axis changes are only about 0.066/0.422/0.456° in
athletic/heavy, and 0.069/0.400/0.456° in tall. The anatomical elbow
hinge direction differs from template Y by 0.308° neutral,
0.732° athletic/heavy and 0.714° tall. World-aligned legacy Euler
commands still do not implement this official local-frame contract.

The source arm geometry moves substantially despite static runtime joints.
Example right arm, mm (exact profile fixture from previous C/D experiments):

| Profile | Shoulder control→upper-arm pivot | Upper arm | Forearm | Upper-arm pivot shift | Wrist shift |
| --- | ---: | ---: | ---: | ---: | ---: |
| neutral/fixed | 162.526 | 258.349 | 253.947 | 0 | 0 |
| athletic official endpoint | 175.720 | 279.129 | 253.753 | 108.05 | 96.43 |
| tall official endpoint | 185.277 | 294.320 | 253.753 | 178.47 | 158.73 |
| heavy official endpoint | 175.720 | 279.129 | 253.753 | 108.05 | 96.43 |

Right shoulder x/y/z (mm) neutral [-14.64,1376.04,5.27],
athletic/heavy approximately [-14.64,1483.5,8.6], tall
[-14.64,1553.7,8.5]; respective elbow points approximately
[-356.52,1185.80,-26.71], [-384.3,1278.5,-28.0],
[-404.4,1337.5,-30.0]; wrists [-533.9,1014.9,35.1],
[-561.7,1107.2,31.9], [-581.8,1166.2,29.8]. Left mirrored
lengths are not forced equal. In this official model's actual arm
subtree, the weight, belly and muscle morph endpoints have **zero arm
joint displacement**. Athletic and heavy's arm joint endpoints are
identical, despite their different body surface. Heavy's contact defect
cannot therefore be explained by a heavy-specific arm bone length.
The height and limb-length endpoints move the arm joints (max endpoint
117.711mm and 63.866mm on the right). Slouch endpoint max 91.005mm.
These numbers are source/rig measurements, not reference anatomical
patient data.

The same neutral skin-ring source vertices (dominant segment weight>.8)
are tracked at segment fractions .15/.50/.85. At the right forearm
distal .85 fraction, fixed-bone drift of the shifted ring center
relative to its source axis changes from 97.868→1.758mm athletic,
160.160→1.758mm tall, 97.277→2.180mm heavy with actor binding.
This is a center-shift correspondence metric, not a direct measurement
of an anatomical bone center. The raw skin and all C source arrays
remain unchanged.

## Which neighboring skin is legitimately shared?

Use actual full official weights and deployed top-four weights. On each
side, 23 arm/elbow/hand/finger descendants affect 5,202 vertices.
Adding the shoulder control makes 24 joints and 6,775 affected vertices
(1,573 additional). Full-weight and runtime support counts agree.
The shoulders have shared upper torso and neck control: 1,379 affected
vertices per side are non-arm-family dominant (spine3 550, neck 769,
spine2 57, opposite shoulder 3). A total of 1,847 per side are outside
the earlier C source arm shape mask. This is not a reason to move distal
body or head; it is an explicit distinction between changed bind source
shape and skinning influence.

The official head mask contains neck/clavicle surface, not just face.
Arm descendants affect 37 of these head-mask vertices per side, max
weight .0161569; shoulders included affect 1,010 per side (767 neck
dominant, 100 spine3 dominant, 143 own shoulder), max .860166.
The hockey facial mask, every face region, ears and eyes have exactly
zero arm/shoulder weights. All these distal facial points and feet, and
all vertices with no changed bind weight, are byte-identical in the
actual tested pose. All non-arm joint bind rows and posed joint rows
are unchanged. If the whole broad head mask must remain byte-identical,
B fails that stronger contract; do not hide its shared neck motion.

## Independent arm binding candidates

- A: replace only arm descendants with their official actor endpoint
  bind positions, leave the shoulder control old. Upper/forearm lengths
  exact but the shoulder→upper-arm control segment becomes 202.45mm
  rather than official 175.72mm (athletic/heavy), 251.885mm rather than
  185.277mm (tall).
- B: include shoulder bind position and every arm descendant endpoint.
  Do not change other bones. Keep the actual old balanced torso/root
  transform and all ordinary local Euler rotations exactly. Interpret the
  shoulder attachment relative to a virtual actor spine-three landmark
  on the legacy torso's affine transform, not the old fixed spine
  position itself: for right side the raw fixed-spine→shoulder distance
  is 283.106/353.174mm (athletic/tall); virtual actor spine anchor
  restores official 175.631mm in both. No other rig bones are changed.
- S: shift the whole B arm subtree to match the fixed old spine-three
  anchor. Relative lengths remain correct, but absolute official
  source→bone correspondence loses 107.737/177.876mm and contacts worsen.
  This is the wrong solution to the apparent attachment gap.

The diagnostic starts from actual ordinary `solve_pose` positions/
rotations and recomputes the arm subtree only. It deliberately does
not recompute the old center-of-mass root balance, which includes arm
mass and would otherwise move distal body surfaces. A future actor
balance contract must be validated separately. These views are not
stored packs or runtime schema changes. The prior D corrective is
applied only in an explicit factorial follow-up; B alone remains
independently tested.

## Real full-skin crossings, existing pose at .36s

All 63,496 skin triangles, strict nonadjacent noncoplanar interior
crossings; no solver gate modifications. C source rests are unchanged,
all inverse-bind/posed pairs matched locally. Separate ocular and mouth components are not mixed into the skin metric.

| Profile | C whole/arm | A whole/arm | B whole/arm | S whole/arm | B+D whole/arm |
| --- | ---: | ---: | ---: | ---: | ---: |
| neutral | 254/13 | 254/13 | 254/13 | 254/13 | 241/0 |
| athletic | 258/23 | 235/0 | 235/0 | 260/25 | 235/0 |
| tall | 252/17 | 235/0 | 235/0 | 252/17 | 235/0 |
| heavy | 329/55 | 312/38 | 281/7 | 333/59 | 274/0 |

A heavy removes all 55 old arm pairs but creates 38 new ones;
B removes all 55 and creates 7 new right arm self-crossings. S creates
22 new (including 4 arm/torso), removes 18. B+D removes the residual
7 in heavy, introduces none, and removes all 13 neutral shoulder
pairs. All 7 B residual pairs lie in the right posterior shoulder
near x −190…−192, y 1297…1302, z −62…−67 mm raw, each involving six
D-corrected vertices. D retains its previous local area-integral
thickness constraint. This is a useful controlled factorial result,
not a production acceptance. Remaining head and leg/trunk pairs are
outside the arm change.

All these poses still use the old semantic reach motion. In B athletic/
heavy the right hand is about 249mm below its upper-arm pivot, in tall
256mm below; **this is not an actual raised-hand success**.

## Shoulder mesh continuity

Measured maximum movement of C source-arm-exterior vertices:
A 6.726/11.168/6.726mm athletic/tall/heavy (241/303/241 verts over 1mm);
B 17.701/29.334/17.701mm (1,196/1,341/1,196 verts over 1mm).
B broad head-mask shared neck motion max 13.281/21.952/13.281mm.
S tiny exterior motion (<1mm) does not solve anatomy. Facial, ear,
eye, foot and non-weighted skin stay byte-identical.

The 218 edges crossing the C source-arm mask need absolute strain
measurements, not merely B/C ratios. Some formerly compressed C edges
lengthen; others over-stretch. Ratios are posed length divided by the
same profile's corrected rest length:

| Profile | C min/p95/max | B min/p95/max | C→B <.5 | C→B >1.5 |
| --- | --- | --- | ---: | ---: |
| neutral | .894/1.433/1.701 | same | 0→0 | 6→6 |
| athletic | .445/1.366/1.961 | .771/1.475/2.005 | 1→0 | 5→9 |
| tall | .334/1.301/1.842 | .683/1.431/1.858 | 4→0 | 6→7 |
| heavy | .372/1.429/2.605 | .788/1.493/2.536 | 1→0 | 8→10 |

B/C edge ratios p95/max 1.385/2.141, 1.745/2.871, 1.370/2.434
for athletic/tall/heavy. Across the broader joint-weight shared-edge set
(not just seam), B maximum length ratios can reach 7.20 athletic,
2.80 tall, 5.13 heavy. These include small reference edges; they are
recorded, not waived. B head-mask seam min ratios improve .763→.869
athletic, .709→.871 tall, .753→.858 heavy, but integration is
not justified without visual and stronger strain validation.
Three-dimensional shoulder continuity remains incomplete.

## Real sport/biz clothing: split pattern reference from actor bind

Actual runtime `evaluate_character`, same fixture and .36s, long
sleeve=1, no wind, hair and beard absent. Existing `BODY_CLEARANCE=.008`,
`LAYER_CLEARANCE=.006`, `SHELL_LAYER_CLEARANCE=.014` and assertion
routines untouched.

Feeding B actor bind directly into the current neutral source pattern
selection removes 506/792/506 sport top source IDs for athletic/tall/heavy
(7468→6962/6676/6962), and indices no longer correspond. Even though
the old body/layer numerical tests may pass, this is a functional sleeve
regression. Separate the immutable neutral/material/pattern bind from
the actor bind used by the actual skinning. A diagnostic wrapper for
`build_wardrobe` does exactly that; all C/A/B and C/B+D fixed-pattern
top source IDs/indices correspond exactly in these four profiles.
No source topology or collision threshold is changed.

| Profile | C top minimum gap mm | B | B+D | B+D bottom min mm | B+D fixed source path rest→final mm |
| --- | ---: | ---: | ---: | ---: | ---: |
| neutral | 16.189 | 16.189 | 16.189 | 12.003 | 297.257965→297.257904 |
| athletic | 10.295 | 16.692 | 16.849 | 10.188 | 307.412720→307.412781 |
| tall | 11.820 | 17.974 | 17.974 | 12.268 | 317.249420→317.249390 |
| heavy | 8.000 | 10.994 | 10.994 | 7.99999 | 303.342621→303.342682 |

All fixed-pattern sport A/B and B+D cases pass both existing body and
layer gates; the same-pose path length difference is no more than
.000122 mm for A/B and .000061 mm for B+D. This path uses the same
neutral source IDs and does not establish complete sleeve length or
natural draping.

Width along the two principal axes of a local-arm-normal root section
(source-progress .2±.08), C→B+D:
neutral 174.46/148.72→174.40/148.06mm;
athletic 185.48/163.72→192.66/158.29mm;
tall 186.48/171.20→198.04/163.14mm;
heavy 232.79/172.30→232.02/171.92mm. The tall upper sleeve
width grows about 11.56mm on one axis despite the improved gap.
This fails the user's actual goal of a sleeve not widening on a raised arm.
The same former business layering fault remains: athletic top/belt
pokes 3667→3242, heavy 4858→4405; outside-body passes (B+D top
17.679 / 11.284mm) but layer does not. Business fixed pattern source
IDs/indices remain 8629/8629.

## Reproduction and disposition

```sh
python tools/diagnose_actor_arm_binding.py \
  --weights /private/gnm_body.npz \
  --asset-dir /private/legacy-pack
# --only geometry / --only cloth
```

The diagnostic accepts verified locally authorized weights. To examine
a real same-camera pose, import `source_endpoints`, `actor_endpoints`,
`actor_arm_binds`, `fixed_actor_pose`; construct an in-memory actor
view of C or independent D with B bind. Use the diagnostic's neutral
pattern reference wrapper and keep the actual legacy balanced root.
Never publish a new pack from these views, and never treat a C render
as a B+D render.

Three worst faults, worst first: (1) shoulder/shared-edge over-stretch
and no real raised-hand semantics, (2) persistent business layer
penetrations and upper sleeve widening, (3) no independent artistic
render score, temporal motion, or actor-local-frame/Studio parity.
The absence of strict arm crossings at .36s is not a full pass.
Next: one explicit actual hand-raised target on official B source/
actor frames, biomechanically bounded shoulder/elbow, material-reference
invariance, and a real body/clothing continuity gate. Do not change
all old motion clips or merge full joint/eye pack contracts as a
workaround. Research HOLD.

Elapsed approximately 12 minutes for this actor-source study, actual
CPU geometry and garment trials, excluding earlier C/D research.
