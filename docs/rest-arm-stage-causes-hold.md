# One-pose rest-arm cause decomposition: HOLD (2026-12-25 JST)

**Do not merge.** This is one actual t=0 condition from the exact failed
rest-arm experiment `39884b4b2daf48c646f046c2bfdad7905f91bd67`. No new
pose, angle search, source morph candidate, mesh repair, corrective
removal in production, body weight edit, garment/cape edit or main
integration. Current main `b337` remains unchanged. The same existing
original A-pose and the single previously evaluated static quiet
direction candidate are analyzed at distinct existing pipeline stages.
No source motion poses, vertex arrays, asset weights or images are
published.

## Official primary source and limits

Official google/GNM Body 4.0 source revision
`69a73d4e70c0daacdb2af9e71cc8e52260868781`, published pinned weight
SHA256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
Read local verified primary documentation and implementation
2026-12-25 JST:

- [Body 4.0 model description and Limitations](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/README_BODY.md):
  64 control joints, 88 deformation joints including 24 limb-twist
  helpers; no trained pose-corrective model in this release, so localized
  intersections/volume loss can occur. The published model is geometry,
  not a clothing model or photoreal surface.
- [Official evaluation and rotation-frame implementation](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/gnm_xnp.py)
  documents local bone-aligned input, explicit conversion from
  world-aligned axis-angle, official FK and optional helper rig.
- [Official full linear blend calculation](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/gnm_common.py)
  defines FK and how joint transforms, bind positions and existing
  weight arrays combine. This diagnostic calls those functions; no
  altered weights or copied external implementation.

Source HOLD 004 frozen SHA256
`b06a93b3b3f885f13792e27bcd63c3e3a6697e75e9ce21683ad8d9fa79540576`.
Only the previous static median quiet directions are re-read. Neither
world kinematics of a natural whole-body walk nor humeral axial twist,
pressure, target skin muscle behavior or hand poses were measured in
the previous probe. The source direction minimum-rotation convention
is ours and is not equivalent to a clinical anatomical retarget.

## One actual control geometry and strict contact identity

Keep 37,105 vertices, identical skin mask, all 74,000 triangle indices,
actual bind skeleton and original time/root. Rebuild exact old runtime
and accepted scoped knee corrective via the previously verified
entry; recompute the original 241-tick lower gate once, capture
original t=0 only, apply the exact previous static arm rotations once.
Official and runtime control parent names/rest positions are exact.
Official world-aligned local rotation vectors are converted via the
official bone-aligned API, then round-trip checked; root translation
is derived solely from the original t=0 root position and identical
bind root.

| Exact conversion / source contract | Result |
|---|---:|
| Actual local rotation matrix roundtrip max abs | 1.041e-7 |
| Official global control rotation max abs difference | 1.284e-7 |
| Official global control position max abs difference | 0.137 µm |
| Official control root position residual | 0.02955 µm |
| Official native pose-corrective offset max | exact 0 |
| Official collapsed control weights -> runtime top4 | exact |
| Skin mask and triangle material topology | exact identical |

The 64-full diagnostic uses the exact previous runtime world control
matrices, not a new fitting branch. The collapsed full64 representation
and official 64 control transforms differ by at most 0.358 µm in
computed skin coordinates, separately measured. Official native88
direct evaluation uses the exact matched control rotations and
translation.

The strict intersection helper measures overlapping nonadjacent
noncoplanar skin triangle interiors; shared-topology, coplanar and
tangential contact are excluded. Face identities and coarse/detailed
material categories are derived once from the original source
top4-weight dominant joint family and never relabeled per stage.

## Stage result, actual single pose (all stages finished)

| Stage | Strict all skin pairs | Arm-related pairs | Right hand/right leg |
|---|---:|---:|---:|
| Runtime previous A-pose |250|0|0|
| Same runtime rest geometry, new arm transforms only |699|449|202|
| Exact previous failed rest-arm including existing right raise corrective |704|451|202|
| Runtime uncorrected neutral bind, same failed arm pose |696|446|199|
| Official raw neutral bind, exact same runtime top4 and transforms |481|247|0|
| Official raw, actual full64 source control weights, same runtime transforms |481|247|0|
| Official raw, native88, same verified control pose |481|247|0|
| Official raw, native88, original A upper pose |234|0|0|

The original exact report 250/0 -> 704/451 is reproduced. Same t=0
output, no variation of target arm angle, shoulder pose, skeleton,
timing or root.

**Cause 1: rest-arm rig placement and skin contact.** Rotations alone
already generate 449 arm crossings (0 -> 449). Remaining 247 on raw
official geometry classify as left arm/shoulder family 46, left arm
vs torso 61, right arm/shoulder family 48, right arm vs torso 92.
No right-hand/right-leg pair remains on official raw. The candidate
direction placement is not itself a safe arm pose even on official
data.

**Cause 2: old runtime bind distortion.** With identical top4 and
world transforms, removing all existing pose-corrective offsets for
the bind observation and then comparing the existing runtime neutral
shape to the official raw neutral shape yields arm crossings
446 -> 247. Only 88 original pair IDs persist; 358 removed and
159 different pairs introduced. Thus this is not simply the exact
same crossings globally reduced. Crucially, right-hand/right-leg
199 -> 0. The raw-vs-runtime neutral arm-weight region max position
difference is 79.655 mm, and the posed difference max vector
79.655 mm. See exact legacy origin below. This use of existing official
raw body is diagnostic only, not a shape replacement proposal.

**Cause 3: old authored corrective is a small local perturbation,
not the primary cause.** Isolating only the existing right
`raise_arm_r` coefficient 0 -> .06131698 gives 449 -> 451 pairs
with 441 pair IDs unchanged, 10 added, 8 removed, arm-weight-region
max vector change .436 mm. Existing other corrections change the
same posed runtime bind 446 -> 449 (436 common, 13 new, 10 removed)
with .105 mm max arm-region displacement. Do not disable the
correctives to hide these crossings.

**Cause 4: weight truncation and helper rig are not the cause for
this single chosen direction.** Raw existing top4 -> raw actual
full64 gives the identical 247 arm pair IDs with zero added/removed,
max arm-region vector difference .479 µm. Full64 -> actual native88
still gives all 247 identical arm pair IDs; arm-region max vector
difference .400 µm. Native helpers can change other limb geometry
(the whole skin max-coordinate delta is .537 mm), but not these
intersections. General native helpers must still be treated as
valuable for axial twist elsewhere; this conclusion applies only
to the exact rest-arm pose, not arbitrary walking or arm twisting.

## Exact historical offender: legacy neutral world-Y band

Reconstructed original runtime neutral basis **byte-for-byte**, not
just a similar neutral shape. Legacy source is the exact repo
[`bd97aae1537e3a8d0f2148bd6bfaa051378fae8f` exporter]
(https://github.com/proofgauge/morphstage/blob/bd97aae1537e3a8d0f2148bd6bfaa051378fae8f/tools/export_gnm.py),
blob `7a6d54d98547dea51de1dbf3cb168c3bfdb780e9`, whose
`apply_proportion_warp` uses world Y height bands for shoulder
breadth, pelvis breadth and gender waist/pelvis width. The exact old
`export` neutral settings pass 0 for shoulder, hip and gender
(not the no-op midpoint .5 in this particular formula). The old
code selects only coordinate heights, not anatomical identity.
Both original hands in A-pose happen to be at hip-band height.

| Dominant official source anatomical family | Vertices in hip band / total | Max actual neutral old-X change |
|---|---:|---:|
| Left hand |2641 / 2641|79.655 mm|
| Right hand |2641 / 2641|79.625 mm|
| Left forearm |544 / 1123|62.065 mm|
| Right forearm |562 / 1123|63.808 mm|
| Left upper arm |0 / 1054|26.768 mm|
| Right upper arm |0 / 1054|26.669 mm|
| Left clavicle |0 / 578|19.647 mm|
| Right clavicle |0 / 578|19.240 mm|

All 2641 hand vertices in both groups move in X only. At each hand's
maximum displacement, existing Y-band weight for hip is
.99946/.99960; shoulder and waist weights are zero. This implicates
legacy hip/gender hip-band misclassification independent of any
speculation about the new pose. Lower arms also fall into old hip
and waist bands; upper arms fall into shoulder/waist bands.
Raw official zero-pose evaluation vs actual bind is only .238 µm
(max), so the observed hand error cannot be attributed to numerical
neutral LBS drift.

No replacement shape generated. No official data or old exporter
rewritten. Do not infer that global hand protection alone solves the
247 remaining shoulder/torso intersections, or that all historical
body warp is invalid.

## Worst three remaining problems (not passed)

1. Verified legacy world-Y width bands misclassify hands/forearms and
   drive the published body shape away from its fixed skeleton. In
   this candidate they amplify right-hand/right-leg contact by
   about 199–202 strict pairs.
2. The raw official geometry still has 247 same-pose arm/torso and
   local shoulder intersections, independent of the weight truncation
   and helper joint stages. The fixed quiet direction convention
   lacks validated axial twist, shoulder/clavicle and whole-body
   contact-aware anatomical placement.
3. Existing shoulder corrective shifts strict pair membership and
   retains lower skin leakage; both earlier actual garment results
   fail (source-gap checks by themselves missed the problem).
   Sleeve/contact repair and whole gait remain distinct HOLDs.

Future work can independently target the proven anatomical
classification defect and source-to-bound-skeleton consistency
rather than squeezing the captured direction, modifying weights
blindly, adding a hidden limiter, suppressing intersections or
claiming that an 88-joint helper toggle solves it. Any proposal
must be independently tested against the full actual body and
garment contact gates. Main unchanged.

## Reproduction

Authorized local paths only; both scripts print aggregate JSON and
write no mesh, raw data or other output file.

```sh
PYTHONPATH=OFFICIAL_GNM_SOURCE OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B tests/diagnose_rest_arm_stage_causes.py VERIFIED_OLD_RUNTIME OFFICIAL_GNM_WEIGHTS VERIFIED_004
PYTHONPATH=OFFICIAL_GNM_SOURCE OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B tests/diagnose_legacy_bind_origin.py VERIFIED_OLD_RUNTIME OFFICIAL_GNM_WEIGHTS EXACT_LEGACY_EXPORTER
```

Legacy exporter hash is checked before importing the existing trusted
repository source. Exact same previous geometry report assertions
pass. Both actual local analyses exit 0. CPU workload approximately
two minutes and overall development/verification approximately six
minutes (2026-12-25 JST). Only two source diagnostics and this aggregate
note added; no main or original HOLD changes, no paid provider,
new package, external data fetch, or rendered asset publication.
