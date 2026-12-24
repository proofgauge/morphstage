# Shoulder support: source identifiability before further high-reach work (HOLD)

**This is a read-only negative-result study, not a new rig or a pose fix.** The
attempt to achieve a genuine 135° overhead scaption with research B+D failed
strict body contact and local distortion. Its lower-pose control, exact
distal/other-source boundaries and sleeve material correspondence must remain
untouched. The prior shoulder-swing report records why removing the shoulder
rotation, changing twist allocation, DQS, polar/ARAP blending, or assigning a
heuristic virtual scapular swing did not solve this. There is no basis to repeat
such parameter sweeps or to accept the old below-shoulder reach as an overhead
pose.

## Exact source, and what does *not* exist in it

Local [Google GNM](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781)
revision `69a73d4e70c0daacdb2af9e71cc8e52260868781`;
official [Body 4.0 model card](https://huggingface.co/google/gnm-v4), SHA-256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
The same existing exporter verifies the local NPZ (no download, no pickle,
no new dependencies). Source and research papers read 2026-12-25 JST.
No raw weight, mesh, photograph, learned corrective, or subject data is added.

Both the actual NPZ arrays/API and
[README_BODY.md](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/README_BODY.md)
agree:

- 64 control joints and 88 deform joints. Actual parent chain per side is
  `spine_3 -> shoulder -> arm -> elbow -> hand`. Each of 24 extra deform
  rows is a limb twist helper (left/right arm, elbow, leg, knee, fractional
  0.25/0.50/0.75). Elbow twist follows hand, knee follows foot. No extra
  independent shoulder-support or scapular/clavicular actuator is present.
- The 53 actual group labels do not include clavicle, scapula, acromion,
  glenoid, axilla, thorax, coracoid, or SC landmarks. The mesh includes
  skin and facial interior components, not bones or the rib-cage contact
  surface. [Landmark API](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/gnm_landmarks.py)
  provides only `head_sparse_68`, a head correspondence, not shoulder
  anatomy. The template bone-aligned orientation matrices are known and useful
  for *GNM control frames*. They do not come with a measured transform to an
  ISB clavicular/scapular frame. A label "shoulder" or template axis is not
  evidence for a separately identifiable anatomical articulation.
- The official identity model distinguishes 61 skeletal PCs from 100 body
  soft-tissue PCs. The latter alter skin geometry without changing the 62
  non-eye joint positions. Its own limitations explain that trained
  body pose-correctives are absent; a twist rig does not eliminate local
  extreme-bend volume loss and self-intersections.

## Falsifiable source diagnostic

`tools/diagnose_shoulder_anatomical_identifiability.py`, Python 3.12.16/NumPy,
uses the official model with direct combined identity coefficients from the
same Morphstage preset endpoint convention. No additive vertex approximation,
C arm-source mask, slouch warp, actual pose, interpolation, skinning, or
renderer is involved. Source neutral is official zero identity. Athletic is
the existing preset; tall changes only height/limb_length to 1; heavy only
weight .85 and belly .65 from athletic.

The question is deliberately narrower than anatomical prediction: **even if
the two source shoulder and upper-arm pivots were endpoints of a single
rigid segment, could they identify its 3D orientation?** Normalize by their
actual separation L. For an endpoint p in this dimensionless frame, the
linearized rigid-motion observation is `[I | -[p]x]`, with unknown translation
divided by L and rotation. One point must give rank 3, two noncoincident
points rank 5, and a strictly synthetic third noncollinear point rank 6
(positive control of the test, not a proposed anatomical marker). With two
points the rotational nullspace aligns with the inter-pivot axis. The actual
3D GNM control frames are **not** being claimed ambiguous; the test shows what
the points can establish about a different, unmeasured anatomical frame.

Both sides' actual source pivots satisfy the counterexample at all profiles.
Hypothetical ±30° rotation around their shared S-H axis preserves both
endpoints, while arbitrary off-axis points can move. These angles are simply a
mathematical non-identifiability demonstration, not a biomechanical estimate.
The useful geometric proxy is only an actor-specific origin, length and axis.
It cannot be promoted to a clavicular/scapular coordinate system without
independent measurements.

For a second part of the same test, select **fixed rest skin** IDs using the
actual collapsed 64 official weights: shoulder and arm each >=.15,
combined >=.5, normalized projection along neutral S-H from -.2 to 1.2,
posterior relative to projected axis (negative model Z), and actual skin
membership. 114 left, 113 right. Mean left shoulder/arm weights .4761/.4444;
right .4798/.4380. These are intentionally not anatomical landmarks.
Compare the hypothetical rigid rotations only mathematically on these skin
points to show scale of the unconstrained motion; the script does not move
actual mesh vertices or use such a rigid rotation in FK. Also compare the
same fixed skin points across actual athletic and heavy source identities.

| Direct raw profile | Left S-H mm | Right S-H mm | Hypothetical left +/-30° point delta median/max mm | Right median/max mm |
|---|---:|---:|---:|---:|
| Neutral | 161.950 | 162.526 | 71.618/98.287 | 71.091/102.011 |
| Athletic | 175.101 | 175.724 | 78.624/102.971 | 79.860/107.053 |
| Tall | 184.623 | 185.280 | 78.869/103.413 | 80.075/107.493 |
| Heavy | 175.101 | 175.724 | 92.487/119.375 | 95.395/121.502 |

Ranks one/two/three were 3/5/6 in all eight tests; max endpoint residual
2.776e-14 mm. Athletic/heavy 62 non-eye joint rows compare byte-equal,
yet their fixed posterior source skin IDs move median/RMS/max
15.538/16.244/25.480 mm left and 15.902/16.294/25.425 mm right.
Skin position, centroid, weight region, or contour therefore cannot
substitute for a bone-fixed third point merely because the skin retains
the same vertex IDs. The identical anatomical skeleton under these two
statistical identities is a model contract, **not** a measurement of actual
subjects. No skin sliding during movement was inferred from this identity
perturbation.

Reproduce using existing official source and approved local weights only;
the script asserts rig metadata, rank positive control, exact non-eye
identity equality and nontrivial skin displacement:

```sh
PYTHONPATH=/approved/local/GNM PYTHONDONTWRITEBYTECODE=1 \
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
python tools/diagnose_shoulder_anatomical_identifiability.py \
  --weights /approved/local/gnm_body.npz
```

No library, asset, runtime, or production tests were modified; no new skin or
garment evaluation was run because there is no proposed deformation.
All prior failing contacts, sleeve width and strain conditions therefore remain
HOLD rather than being replaced by this successful diagnostic.

## Primary observational grounding (no copied figures or fitted constants)

1. [Wu et al., ISB recommendation, J Biomech 2005, p.983 Fig.1–2,
   p.984 Fig.3–4](https://media.isbweb.org/images/documents/standards/isb_jcs_part_ii.pdf).
   The actual skeletal drawings show the distinction between thorax, clavicle,
   scapula and humerus. ISB thorax uses IJ, PX, C7 and T8; clavicle uses
   SC and AC, which do not fix true axial rotation by palpation alone.
   Scapula requires distinct AA, TS, AI anatomical points (with PC a
   corroborating landmark), and GH is a functional humeral rotation center.
   A third noncollinear bone-fixed point or equivalent measured orientation
   is essential to a rigid frame. ISB's clavicular frame choice relative to
   thorax is a coordinate convention, not evidence of actual clavicle roll.
2. [Ludewig et al., 2009, bone-fixed 3D measurement,
   Figs.2/5](https://pubmed.ncbi.nlm.nih.gov/19181982/) /
   [author full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC2657311/).
   Bone-mounted data separately resolve SC/clavicle, AC/scapula and GH.
   Elevation in several planes involves clavicular elevation/retraction/
   posterior twist, scapular upward rotation and posterior tilt, and
   humeral rotation. These are simultaneous motions, not a single
   upper-arm rotation around a GH center. The exact means are not a
   required 135° actor curve.
3. [Karduna et al., 2001, direct bone-pin comparison to external trackers](https://pubmed.ncbi.nlm.nih.gov/11340880/)
   ([author PDF](https://biomechanics.uoregon.edu/obl/articles/2001_karduna_jbiomecheng.pdf))
   compared noninvasive skin trackers with invasive bone reference. It
   supports approximate skin-based tracking especially below 120°, but
   not assumption of perfect skin-to-bone attachment at extreme elevation.
   [Braman et al. 2009](https://pubmed.ncbi.nlm.nih.gov/19395283/) measured
   raising versus lowering differences.
   [Giphart et al. 2013](https://pubmed.ncbi.nlm.nih.gov/23389787/)
   used biplane fluoroscopy and found plane-dependent rhythm and small GH
   translation. These directly preclude adopting one fixed textbook ratio
   across phases/planes/identities.
4. [Skin Strain Analysis of the Scapular Region and Wearables Design,
   Sensors 2021, Fig.9 and Table 5](https://www.mdpi.com/1424-8220/21/17/5761).
   Actual posterior 6x5 optical skin-marker grid, five healthy volunteers,
   435 pair distances. In scaption the largest averaged marker-pair
   extension was 40.89% at 90° and 48.20% at maximum elevation, both for
   markers 19--20 near the axillary fold. Distribution includes compression,
   not uniform inflation. The signed/absolute distributions and actual
   marker arrangement in Fig.9 were examined. These are finite inter-marker
   distances relative to arms down, not GNM triangle stretch relative to
   the model A-pose, nor bone-to-skin displacement or universal limits.
5. [Shoulder skin strain 3D DIC, 2018, p.5 Fig.6](https://web.mit.edu/aeroastro/www/people/dnewman/pdf2/SkinStrain_2018.pdf).
   The front/side/back speckled-subject photographs and strain-direction
   maps compare 75° flexion and abduction. Stretch and compression have
   different distributions and directions across the shoulder and underarm.
   This is one subject, two movement directions, Green-Lagrange principal
   strain in material coordinates. It does not supply a profile-independent
   135° field, nor the skeleton’s absolute position.

## Minimal required anatomical scaffold/data contract (not implemented)

| Quantity | Identifiable from GNM Body 4.0 now? | Additional calibrated requirement |
|---|---|---|
| Actor-specific S-H segment | Yes, as a GNM control proxy only | Preserve endpoints/parent/units; explicitly distinguish proxy axes from anatomical landmarks |
| Thorax intrinsic frame and support geometry | No anatomical calibration | IJ, PX, C7, T8 in rest coordinates; actual underlying thoracic contact envelope or validated subject-specific surrogate, not outer skin assigned bone thickness |
| SC/AC and clavicle rigid axis/length/axial orientation | No explicit joint landmarks | Identified SC & AC, independent axial orientation measurement or validated model with uncertainty, per-side continuity; preserve length and connect AC to scapula |
| Scapular frame and contact glide | No scapula deform control or landmarks | Bone-fixed AA, TS, AI, corroborating PC and glenoid/GH correspondence; a noncollinear rigid frame with uncertainty; rotation plus translation against calibrated thoracic surface |
| GH orientation relative to scapula | GNM arm frame only | Calibrated GH center/humeral axis with explicit small allowed translation from data; retain actual humerus/elbow/hand length, no hidden reach easing |
| Temporal coupling | No trained scapular-specific pose model | Same calibrated data at down/A-pose/90/120/high reach in scaption, abduction, flexion, lowering and raising; measured local transforms and uncertainty, not a constant scapulohumeral ratio |
| Skin attachment and slide | Source outer surface + fixed scalar LBS weights only | Source-corresponding, repeatable material markers around anterior/posterior axilla, deltoid, trapezius/pec; measured bone-relative tangential displacement, directional stretch/compression, normal thickness/contact/support and uncertainty |
| Profile variation | Actual statistical skin/identity endpoints | Independent actor-scale and attachment calibration, or explicitly restricted validated profiles; do not invent anatomical bone geometry under changing soft-tissue thickness |

A future *limited* proxy experiment may use a properly calibrated rest-frame
and independently observed scapular support motion for one subject-compatible
shape and one raising/lowering plane. SC/AC coupling and relative scapular
translation must be explicit, with anatomical landmark and motion
residuals measured on held-out poses; rank/uncertainty must be reported.
The scapulothoracic articulation is a support/sliding relationship, not a
new ball joint at the existing arm pivot. The arm and distal chain remain
separate. Skin response must be validated against observed material
correspondence, not obtained by silently converting a weighted skin centroid
into a bone landmark. A fitted smooth tangential skin displacement field
would need local strain and support/volume constraints, exact zero displacement
outside its defined influence, and a separately identified anatomical
scaffold. Garment patterns remain fixed neutral material correspondence,
not reselected on the changed actor. None of these quantities was fabricated.

**Acceptance before any later integration:** evidence for a noncollinear,
bone-fixed frame plus actual rib/shoulder support geometry and motion data
with permitted use/provenance; known uncertainty and matched reference
pose, scale, orientation and direction. Independent skin calibration and
separate validation for elevated and lowered poses, all four actual profiles
(or narrower explicitly supported scope) and both sides. Verify genuine
wrist above crown/clinical reach, parent/child bone lengths, no new strict
body triangle pairs, measured local surface strain/support rather than
arbitrary smoothing, exact far-region and low-angle output, actual sleeve
material lengths and transverse widths/8/6/14-mm clearance and layer gates.
Use the same local lighting/camera views, actual observed shoulder motion and
independent visual judgment; Py/TS agreement only after geometry/pose gates
pass. A source-backed virtual frame without independent landmarks remains
rank-deficient or anatomically uncalibrated; a successful matrix test is not
successful animation.

**HOLD.** Current source has enough for a useful shoulder-to-arm proxy axis,
not evidence for an anatomical clavicle/scapula/soft-tissue slide model at
135°. Next work requires legitimately accessible calibrated anatomical/
motion/skin data; not more uncontrolled angle or smoothing retries.
