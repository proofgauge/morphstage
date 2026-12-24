# Local right shoulder corrective transport on candidate C (research HOLD)

This is candidate D on the separate arm source C research baseline
`a2eb9eb6c5fd5b06a959f7aadf67e432003315f8`. No production exporter,
runtime, pose, bones, source morphology, garment solver or collision
threshold changes. **Do not merge this candidate**. Free CPU-only, no
additional package, no raw source/model/mesh upload.

## Source and anatomical constraints

- Approved official [GNM Body 4.0 source/rig](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/README_BODY.md)
  revision `69a73d4e70c0daacdb2af9e71cc8e52260868781`. Exact official
  weights SHA256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
  Accessed 25 December 2026 JST. Verified legacy packed body SHA256
  `4653de8455f695a63054072c2cb59fa110da983afae12b0ef65b835eb3524295`;
  exact shape-only candidate C body SHA256
  `c8082e759d18659407215d3abd6ee993c0ae3e256f26d371957c89d6c1d8da3f`.
- [Sakoma et al., Anatomical and functional segments of the deltoid muscle,
  J Anat 2011](https://pmc.ncbi.nlm.nih.gov/articles/PMC3042752/), Figs 1 and 6
  viewed directly (dissected anatomical photographs and axial MRI/PET),
  25 December 2026 JST. Fig 1 shows the deltoid wrapping the shoulder and
  tapering toward a humeral shaft insertion, not a spherical balloon;
  anterior and posterior fiber paths differ. Fig 6 shows multiple proximal
  activity regions and a more contiguous middle/distal pattern during
  scaption. The reported study involved 60 cadaveric shoulders and PET/MRI
  in six volunteers. Its 7-segment interpretation motivates future
  anatomically directed regional deformation, but it does NOT validate our
  surface amplitude, whole-shoulder volume or all motion angles.
- No third-party figures, photos, geometry or textures have been copied.
  All numerical choices in D's empirical smoothing/ramp are ours.

## Cause isolation

The present exporter forms `raise_arm_r` from a 0.008 m deltoid Gaussian
and a 0.005 m trapezius mask, both multiplied by warped neutral vertex
normals. Candidate C restores official raw arm source shapes while keeping
the old corrective unchanged. Its neutral-reach strict skin contact test
(.36s) had 13 arm-region crossings instead of 12: 6 genuinely new pairs
and 5 removed pairs. Zeroing a correction is only a diagnostic, not a
solution: with right raise excluded (including all other correctives), the
neutral old/C arm-region crossing count is 0/0. C's new six pairs are all
right upper-arm/arm, near the posterior axillary shoulder fold at official
raw x≈−197, y≈1291, z≈−33…−46 mm. The affected vertices' old shoulder
bulge magnitudes are 4.64–5.13 mm; arm skin weight .637–.990, shoulder
.010–.256, elbow 0. Old-to-C normal dot products .973–1.0 explain why
simply substituting the new direction may be insufficient. The runtime
right shoulder/upper-arm/elbow neutral bind agrees with official neutral
joint positions; profile-specific joint endpoint mismatch remains
separate.

The adjusted local source support is 1,306 vertices on official skin,
not head, with nonzero arm alpha, right side of official raw geometry
and original corrective magnitude >0.01 mm. Within it, mean official
shoulder/arm/elbow weights are .084/.796/.109. The unchanged exterior
contains original shoulder corrections up to 5.56 mm, so retaining its
exact bytes is essential. The original morph envelope is not removed
and none of the other nine correction fields changes.

## Candidate D

Regularize the candidate C neutral normals with four equal-weight
skin-one-ring iterations (half previous value, half neighboring mean).
Multiply this smoothed vector by the original corrective displacement
magnitudes, not an arbitrary new global scale. Apply the original arm
weight smoothstep with a small (.01–.2mm magnitude) smooth ramp at
the fringe. Preserve the original signed first-order outward-displacement
area integral by solving one positive scale factor in the blended
support. This does NOT claim anatomical muscle-volume conservation.
All positions, normals, 20 morphs, bones, joint weights, anatomy, and nine
other corrective arrays are unchanged from C; all values of the one
changed correction outside the protected support are byte-identical.
Zero-corrective static results are exactly the same for all profiles.

Actual changed-array SHA256 little-endian float32:
`3cf75840ac7c0e52a9cd3843dab18d85bf152b7c4d7f8b45f4eca5d371757f8a`.

| Measure | Old C field | D |
| --- | ---: | ---: |
| Local area | 0.097861120 m² | same |
| Local signed area-displacement proxy | .00030308712591357466 m³ | .00030308712607918215 m³ |
| Proxy ratio | 1 | 1.00000000055 |
| Maximum magnitude | 7.293239 mm | 7.204618 mm |
| Within-scope corrective gradient p95/max | .150343 / 2.173924 | .145107 / 1.240231 |
| Boundary-crossing 187 edges gradient p95/max | .094945 / .127370 | .094822 / .136314 |

The worsening maximum on one boundary metric is retained as a defect.
This vector smoothing is deliberately limited, not a full simulation.
Simple C-normal substitution in the neutral reach produced five crossings,
all new relative to legacy. Raw-neutral normals alone produced 12 contacts.
Several broader smoothed, radial and curvature-aware directions could
remove local neutral contacts, but heavy kept dozens of contacts. We retain
the smallest successful four-iteration direction adjustment for diagnosis;
no profile-specific tuning or disabling motion. Scope-relative motion
displacement stays about 1.033 mm at .36 seconds reach. The root's earlier
actual C renders should not be mistaken for a D render.

## Reproduce using already verified local source/weights

```sh
# Default measures all whole-skin and existing garment gates.
python tools/diagnose_arm_raise_corrective.py \
  --weights /private/gnm_body.npz \
  --asset-dir /private/legacy-pack
# --only metadata / --only body / --only cloth are independent modes.
```

For controlled real render, pass the same verified inputs:
```python
from export_gnm import _load_gnm
from lib.gnm_io import load_gnm_asset
from lib import character
from diagnose_arm_source_protection import prepare_poisson_candidate
from diagnose_arm_raise_corrective import prepare_raise_arm_candidate
old = load_gnm_asset(legacy_pack_directory)
model = _load_gnm(official_weights)
C, _, _ = prepare_poisson_candidate(model, old)
D, _, metadata = prepare_raise_arm_candidate(model, C)
# Identical actual renderer, same character, same pose/time, lighting,
# camera and clothing. Draw C and D independently after history reset.
character._ASSET = C
# ... render C ...
character._ASSET = D
# ... render D ...
```

## Actual full-skin / unchanged motion results

Exactly the actual Py3.12 GNM evaluator's existing pose coefficients and FK/LBS
at .36 s. Unlike a selected-face arm-only test, this enumerates all 63,496
skin faces (nonadjacent, noncoplanar interior crossings; ocular and other
separate components excluded). Arm counting uses dominant source joint
families. Every trial confirms posed body outside D's support is
byte-identical to C and static morph arrays are identical everywhere.

| Profile | Clip | Whole skin old / C / D | Arm-region old / C / D | D new vs old / C | Removed vs C |
| --- | --- | ---: | ---: | ---: | ---: |
| Neutral | Reach | 253 / 254 / 241 | 12 / 13 / 0 | 0 / 0 | 13 |
| Athletic | Reach | 796 / 258 / 235 | 561 / 23 / 0 | 0 / 0 | 23 |
| Tall | Reach | 793 / 252 / 235 | 558 / 17 / 0 | 0 / 0 | 17 |
| Heavy | Reach | 1478 / 329 / 323 | 1204 / 55 / 49 | 42 / 15 | 21 |
| Neutral | Walk | 237 / 237 / 237 | 0 / 0 / 0 | 0 / 0 | 0 |
| Athletic | Walk | 668 / 232 / 232 | 436 / 0 / 0 | 0 / 0 | 0 |
| Tall | Walk | 661 / 232 / 232 | 429 / 0 / 0 | 0 / 0 | 0 |
| Heavy | Walk | 1367 / 287 / 287 | 1080 / 0 / 0 | 0 / 0 | 0 |

Heavy is a **strict failure even though the total count decreased**:
43 arm/arm and 6 arm/torso contact pairs remain in the selected shoulder
region; 15 genuinely new pairs vs C, 42 vs legacy. Turning off the old
right raise entirely as a diagnostic still yielded 27 local right-arm
crossings (25 new vs legacy). Heavy's fixed runtime bone/posed shape
is therefore not resolved by changing shoulder bulge directions.
The remaining distinct head/neck and heavy leg/trunk artifacts are not
part of this change, and remain untouched.

## Real garments, same existing checks

Actual `evaluate_character` on the same scene, long sport sleeves
(`sleeve_length=1`), no wind, hair/beard absent in all comparisons. Each
call resets plant/wind histories. Existing outside-body and layer
assertion functions are reused, not changed. Constants remain
`BODY_CLEARANCE=.008` / `LAYER_CLEARANCE=.006` /
`SHELL_LAYER_CLEARANCE=.014` m. Their existing numerical roundoff
tolerances are unchanged. Matched source IDs/indices between C and D
are exact; a single source-space right sleeve path (root ≤.2, cuff
.8–1.0) is measured at rest and final within each pose, not recalculated
after deformation.

| Profile | Clip | C→D minimum top body source gap mm | C→D minimum bottom gap mm | C/D existing body + layer assertions | C→D final right sleeve track mm |
| --- | --- | ---: | ---: | --- | ---: |
| neutral | reach | 16.1895→16.1895 | 12.0027→12.0027 | PASS/PASS | 297.33197→297.25790 |
| neutral | walk | 10.7110→10.7273 | 12.7441→12.7441 | PASS/PASS | 297.13898→297.12598 |
| athletic | reach | 10.2950→10.2002 | 10.1879→10.1879 | PASS/PASS | 307.47891→307.41269 |
| athletic | walk | 14.2545→14.2706 | 9.7819→9.7819 | PASS/PASS | 307.21701→307.20529 |
| tall | reach | 11.8200→11.8996 | 12.2676→12.2676 | PASS/PASS | 317.32037→317.24939 |
| tall | walk | 16.6927→16.6927 | 11.6933→11.6933 | PASS/PASS | 317.10968→317.09714 |
| heavy | reach | 8.000004→8.000006 | 7.999995→7.999995 | PASS/PASS | 303.39993→303.34259 |
| heavy | walk | 7.999996→7.999996 | 7.999993→7.999993 | PASS/PASS | 302.96033→302.95035 |

All 16 sampled C/D sport evaluations pass the unmodified numerical
outside-body and layer gate. Same-pose rest/final fixed-source track
difference no greater than .000122 mm, and C→D final track length
changes ≤.0741 mm. This is a proxy track, NOT the entire sleeve nor
proof of no sleeve spreading. Pose-to-pose differences are not hidden.
The source topology is unchanged here, but C's earlier pattern change
vs legacy remains.

Business (actual same athletic/heavy morph, explicit full sleeve,
zero wind) is still a strict layer failure:
- athletic: C/D top/belt pokes 3667/3667, top body gap
  10.6498→10.7282 mm; bottom gap 10.6635mm.
- heavy: C/D top/belt pokes 4858/4857, top body gap
  7.999999→8.000007 mm; bottom gap 7.999998mm.
Body assertions pass, layering does not. These numbers use this
specific control fixture, not the earlier C branch's differently
parameterized business scene.

## Disposition and next work

HOLD, no production integration. Three worst unresolved faults:
1. Heavy reach produces 49 arm-region crossings and 15 new vs C, even
   with the small correction. The exact source and skinning correspondence
   should be addressed, not a stronger volume removal.
2. Business top/belt intersections remain severe. Some correction
   boundary maxima worsen even though the local field is smoother.
3. No direct D art/render acceptance and no continuous motion or
   seven-segment deltoid biomechanical verification. The old raised arm
   semantic/rig behavior remains; a better local skin appearance cannot
   substitute for a realistic actual hand elevation.

Next research: an explicit official bone-frame and morph-aware source
binding strategy with strict non-target preservation, isolated from C
and D, followed by a shoulder-specific anatomically directed shape
response and genuine temporal fabric verification.

### Follow-up: actual sleeve section widths, same source correspondence

The existing sleeve diagnostic's PCA width pair in a plane normal to the
posed local arm at the fixed source-progress bins `.2/.5/.9` (±.08) was
measured for all eight C/D sport poses. In particular the shoulder-root
bin broadens during reach. Values below are mm, sorted along the
diagnostic's two principal axes, which may rotate between poses; these
are section extent proxies, not seam allowances or exact cloth volume.

| Profile | C walk→reach at root .2 | D walk→reach at root .2 |
| --- | --- | --- |
| neutral | 154.52/139.72 → 174.46/148.72 | 154.54/139.65 → 174.40/148.06 |
| athletic | 180.48/149.17 → 185.48/163.72 | 180.50/149.18 → 185.60/163.49 |
| tall | 180.57/149.88 → 186.48/171.20 | 180.60/149.86 → 186.59/170.71 |
| heavy | 227.51/168.64 → 232.79/172.30 | 227.51/168.65 → 232.77/172.33 |

Across all 48 section/axis measurements the largest absolute C→D width
change is 0.6581 mm (neutral reach root second axis). Mid and cuff widths
change no more than .0032 mm from C to D. But legacy motion's root
expansion still measures up to 19.86 mm first axis (neutral) and 20.85 mm
second axis (tall). The user's requirement not to widen a raised sleeve
therefore remains unfulfilled; the length track alone cannot establish
that. Preserve this failure; do not call the garment natural.

Elapsed for this independent D research, real full-skin and garment
trials, source review and record: approximately 11 minutes, including
shared CPU rendering/tests, excluding earlier C research and no D render.
