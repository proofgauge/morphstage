# Official bone frames, shape mismatch, and static long-sleeve reach — research HOLD

Independent 2026-12-25 JST investigation. No production pose schema, no main
change, no alteration of existing clip outputs. The static target is a new
explicitly measured right-upper-arm pose, not an automatic rewrite of
authored legacy semantics.

## Sources inspected

Official [GNM Body 4.0 README](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/README_BODY.md)
and [rotation-frame conversion](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/gnm_xnp.py):
Body uses bone-aligned local axis-angle rotations. Its 64 control joints
drive an official swing-twist deformation rig with 24 additional helpers.
Morphstage currently exports the 64-control-joint runtime and uses
world-aligned Euler sign/scale mappings; it does not use the 88-joint
deformation helper system. The input weights are the already verified
Body 4.0 digest. No upstream mesh or weights are redistributed.

## Independent source/frame measurements

Run locally with the approved official package and weights:

```sh
python tools/diagnose_gnm_arm_frame_mismatch.py --weights /private/gnm_body.npz
```

Actual official upper-arm B columns: +X rotation 30° displaces the elbow
133.7–133.8 mm and changes projected abduction −29.83°; +Y 30° similarly
displaces the elbow but mainly changes sagittal projected angle (+41.11°).
Projection angles are diagnostic, not intrinsic Euler descriptions. B +Z
rotates around the bone axis with no significant child-pivot displacement.
The original semantic arm flex maps into official bone coordinates
approximately (0.0164, 0.1061, 0.1048) per input unit, a weak mixed swing/twist
rotation rather than a true calibrated anatomical angle. Original elbow
roll maps primarily into B +X (0.965) with only 0.244 axial component.
The true +Y elbow hinge is separate. The measured +Z forearm axial twist at
30° leaves the hand pivot almost stationary (<0.00011 mm) while moving the
middle-finger base roughly 5.15 mm. Axial rotation must not be confused with
elbow flex or forearm displacement; full twist distribution is not yet used.

Official additive identity endpoint shifts (shape/slouch convention kept
explicit) and residuals:

| Identity | shoulder/upper-arm root shift | elbow/wrist shift | left official upper-arm length | distal right-forearm runtime vs raw additive vertex RMS |
| --- | ---: | ---: | ---: | ---: |
| neutral | 0 mm | 0 mm | 258.45 mm | 32.13 mm |
| athletic | ~108 mm | ~97 mm | 279.24 mm | 44.98 mm |
| tall | ~178 mm | ~159 mm | 294.44 mm | 80.99 mm |
| heavy | ~108 mm | ~97 mm | 279.24 mm | 44.43 mm |

The fixed runtime skeleton's left upper-arm length remains 258.45 mm in
all four states. Even the raw official matched endpoints alone do not
align the runtime's local shape-processing result: the distal-forearm
cross-section source centroid residual to the additive skeletal shift was
43.7 mm athletic and 77.08 mm tall. Source rings are fixed selected source
vertices, not measurements of an anatomical bone center; these residuals
show a representation mismatch, not a clinical claim. Raw direct combined
identity evaluation and additive endpoint evaluation are measured
separately; the raw direct model does not include Morphstage's procedural
slouch endpoint.

## Single static explicit target

```sh
python tools/diagnose_static_bone_frame_reach.py --full-skin --weights /private/gnm_body.npz
```

For an independent actual render, import `fixture_scene` and
`solve_static_target` from the diagnostic after preparing the verified
pack. These methods can be called through the existing character renderer
within a local scoped patch; no change to public scene contract is needed.

The test chooses the actual athletic morphs and Sport set with full sleeve
length 1.0. Legacy conversion is explicitly retained for all ordinary
joints; the new research solve replaces only the right upper-arm local
rotation to an achievable thorax-relative two-bone target on the neutral
bend sphere, right elbow flex increment zero. It records the equivalent
official bone-frame axis-angle. The authored pose does not require a
wrist twist or stretching either bone.

At t=1.45 s the right rotation vector in official bone coordinates was
[22.824°, 96.088°, 37.105°]. The right wrist reached above the shoulder
by **183.638 mm**, forward 469.295 mm, lateral −51.01 mm in thorax
coordinates. Upper/forearm bone lengths 258.349/253.947 mm. The
official-endpoint arm-only test (BODY only, not garment source selection)
reached above by 190.961 mm and forward 488.011 mm, with lengths
279.129/253.632 mm. Do not redefine neutral garment source correspondence
by passing morphed joint positions to its source topology classifier.

Actual dressed fixture, identical identity, sleeve setting, and time:
existing body and inter-layer assertions passed old and new. The source
IDs and edges were unchanged across diagnostic poses. The fixed right
raised sleeve track arc ratio was **1.00000001097** (length change
+0.00000313 mm), nonraised left **1.0000000598** (+0.00001709 mm).
The raised sleeve root section's width changed 194.97→192.77 mm
(rest→posed) and its midsection did not expand. The cuff stayed at the
previous measured width. Minimum right shoulder/root and cuff signed
source gaps were 8.00 and 18.33 mm. These are single sampled source-path
measurements, not a full sewing/physics or temporal conservation claim.

On an earlier variant using the elbow hinge for ordinary joints, the
raised right sleeve was equally stable but the nonraised left sleeve
shortened 6.3 mm; the explicit-right-only contract avoids changing it.

## Whole skin rejects the fixture

Strict nonadjacent, noncoplanar interior skin triangle crossing count
(without the globe/cornea/teeth/tongue part surfaces) and approximate
semantic dominant-source pair classification:

| Body | all | head/neck self | left arm self | right arm self | right arm/torso |
| --- | ---: | ---: | ---: | ---: | ---: |
| official raw template | 234 | 234 | 0 | 0 | 0 |
| athletic bind | 741 | 232 | 187 | 322 | 0 |
| legacy reach | 798 | 235 | 195 | 368 | 0 |
| static fixed bone target | **907** | 235 | 195 | 469 | 8 |
| static official-endpoint arm body only | **930** | 235 | 187 | 501 | 7 |

Fixed target vs legacy had 156 new pairs (147 right-arm self, 8
right-arm/torso, 1 head/neck) and 47 removed. The arm-matched body-only
trial had 187 new, 55 removed. The sampled unsigned axillary source
vertex distances were legacy 68.207 mm, fixed target 39.883 mm and
endpoint arm 81.841 mm. Distance alone does not establish a natural
axilla; exact arm/torso hits fail. Whole skin includes preexisting
head/neck baseline crossings; an arm-only pose cannot establish whole-
body zero.

The top three remaining failures, worst first:

1. Preexisting morph-stage arm self-crossings are already present before
   posing; neither an isolated arm rotation nor an endpoint-only arm bone
   shift repairs the shape path. The raised target increases actual
   right-arm and torso crossings even though the garment gates pass.
2. Single-pose measured sleeve length conservation does not establish
   cloth strain, shoulder clearance, visual realism or continuous motion.
3. The full 88-joint twist distribution and coherent shape-specific
   shoulders/elbows/wrists, hand articulation and source geometry are not
   preserved by global legacy Euler mappings. Different identities require
   separate anatomy and garment validation.

**HOLD.** The minimal next research direction is arm-region official raw
source protection with smooth shoulder transition and matching articulated
bone endpoints (not an isolated hard vertex mask or whole-body shape
rewrite), plus explicit bone-frame pose channels and actual contact gates.
Keep existing legacy clips stable; migrate individually only after
independent full-body/contact and visual checks. The old business sleeve
layer failure remains unresolved; the sports-long-sleeve fixture here is not
a disguised business-suit acceptance.
