# Actual overhead shoulder-swing failure isolation (research HOLD)

Independent study on `7b2490d454f6d7de87dfb250045fa910d9fe53f7`
(C source, B actor bind, D shoulder corrective, nominal actual right
135° overhead scaption). No production body source, runtime rig,
motion clip, cloth solver, workflow, collision tolerance or main
change. No model/mesh/texture copied, uploaded or published. CPU only.

## Source references and purpose

Pinned official [GNM Body 4.0 source](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape)
and locally verified source/weight hashes from the preceding studies.
The actual trial retains official vertex topology, weights and same
C/B/D rest arrays, other body joints and exact 135° humeral target.

- [Ludewig et al., JBJS 2009](https://pubmed.ncbi.nlm.nih.gov/19181982/),
  [Braman et al.](https://pubmed.ncbi.nlm.nih.gov/19395283/) and
  [Giphart et al.](https://pubmed.ncbi.nlm.nih.gov/23389787/) from
  the preceding static pose study motivate separate, plane-dependent
  scapulothoracic rotation and modest clavicular elevation; the present
  GNM rig does not model those joints independently.
- [Kavan et al., Geometric Skinning with Approximate Dual Quaternion
  Blending, ACM TOG 2008](https://dcgi.felk.cvut.cz/home/zara/papers/KavanEtAll-TOG08.pdf),
  Figures 1,2,4 visually inspected directly 25 December 2026 JST:
  rigid rotation averaging mitigates the familiar compressed joint
  and twisted-wrapper behavior of linear matrix blending. No paper
  figures, model or implementation were reused. This is not a human
  physiological contact model, and DQS can itself bulge joints:
  [Bulging-free dual quaternion skinning, 2014](https://doi.org/10.1002/cav.1604).
- [Sorkine and Alexa, As-Rigid-As-Possible Surface Modeling, SGP 2007](https://igl.ethz.ch/projects/ARAP/arap_web.pdf),
  DOI10.2312/SGP/SGP07/109-116, consulted 25 December 2026 JST.
  Local/global rigidity optimization can reduce deformation strain
  but is not a muscle or body contact solver. The empirical bounded
  inverse-edge weighting and tether here are ours, not their exact
  published discretization.
- The [2021 full body surface variation study](https://www.sciencedirect.com/science/article/pii/S0169814121001554)
  records meaningful real skin area changes with shoulder posture.
  Do not confuse local computational rigidity with natural human
  skin inextensibility. The target is removing geometric folding and
  extreme artifacts, not forcing human skin to be rigid.

## 1. Direct localization and causal evidence

All actual B+D lower poses contain zero arm-region strict crossings.
The nominal overhead pose remains a full 135° elevation and its wrist
actually lies above the skin crown. Existing strict nonadjacent noncoplanar
skin intersection definition preserved. In the most challenging
athletic/heavy samples, every new pair is classified right-arm/right-arm.
These are **proximal shoulder**, not wrist, fingers or lower arm:

| Measure | Athletic | Heavy |
| --- | ---: | ---: |
| New crossing pairs | 119 | 133 |
| Crossing faces / unique vertices | 118 / 121 | 131 / 135 |
| Official raw x/y/z range mm | −202.81…−140.19 / 1285.92…1426.98 / −72.82…73.26 | −202.81…−140.19 / 1279.53…1424.37 / −76.19…79.47 |
| Source upper-arm progress min/max | −.2337/.2877 | −.2441/.2978 |
| Dominant right arm / shoulder vertices | 68 / 53 | 76 / 59 |
| Mean official arm / shoulder / spine3 weights | .5051 / .4061 / .0887 | .5060 / .3855 / .1078 |
| Mean elbow / hand weights | 0 / 0 | 0 / 0 |
| Local D shoulder corrective amplitude min/max | 4.140 / 6.137mm | 3.722 / 5.945mm |
| Min singular value of weighted LBS rotation matrix lower min / p50 | .9825 / .9893 | .9825 / .9900 |
| Same measure overhead min / p50 | .5107 / .7472 | .5107 / .7563 |
| Overhead determinant min / p50 | .2618 / .5594 | .2618 / .5722 |
| Crossing-face area ratio to corrected rest lower min/max | .862 / 2.840 | .260 / 6.827 |
| Same area ratio overhead min/max | .147 / 13.102 | .112 / 30.416 |

The singular/determinant measures are of the frozen per-vertex
linear combination of skin rotations; they do not include the
spatial derivative of neighboring skin weights. The explicit face
area measurements establish the actual surface strain. Together
they support mixed shoulder/humeral swing contraction and severe
spatial strain as significant contributing causes, not merely
forearm axial twist. They do not prove that one scalar singular
value predicts all contact. The prior D shoulder correction is
relatively small compared with the actual failing pose deformation.

### Single-variable diagnostic differences

Same explicit shoulder/humeral target and exact actor bind unless
otherwise stated. Off experiments are diagnostic only and are not
candidates. Counts include all strict pairs involving right-weighted
faces, using a common conservative AABB across all sampled poses.

| Diagnostic | Athletic arm pairs (new vs nominal) | Heavy arm pairs (new vs nominal) |
| --- | ---: | ---: |
| nominal D | 119 (0) | 133 (0) |
| previous C old raise field | 117 (21) | 128 (13) |
| D right raise disabled, cause only | 106 (52) | 125 (51) |
| D right elbow corrective disabled, cause only | 119 (9) | 126 (9) |
| Clavicle proxy neutral, same GH target | 91 (91) | 97 (95) |
| No clavicle axial increment only | 112 (107) | 130 (127) |
| No clavicle elevation increment only | 118 (55) | 141 (70) |
| No clavicle retraction increment only | 89 (64) | 110 (96) |
| Minimal GH swing without upper twist | 108 (108) | 128 (128) |
| Lower pose's shoulder matrix retained, same GH target | 85 (85) | 86 (86) |

The no-upper-twist control keeps the 135° humerus angle but fails
the raised-wrist requirement in heavy; do not suggest it as a pose
solution. Holding lower shoulder matrix also violates the intended
girdle rhythm, even though the high wrist remains. All control
experiments retain new intersections; disabling old muscle
compensation is not an acceptable remedy.

## 2. Narrow source-derived deformation support

All following limited geometry views retain the actual high
humeral angle, hand position, elbow angle, B/D rest geometry, and
all joint transforms. Source neutral proximal right arm progress
is projected onto its existing source upper-arm axis, not inferred
from failed poses. Smooth source-band support is the product of
the progressive ramp −.45…−.30, fade .35… .55 and the official
right-arm influence ramp 0… .05. No change outside the 966 supported
source vertices (269 outside the previous C arm *shape* mask;
32 in the broad official head mask's neck/shoulder region; **zero**
actual facial regions, ears, eyes or feet). All initial failing
121/135 vertices are in that region; the C shape mask alone
covers 86/121 and 96/135. The raw support bounding box is
x −295.67…−77.36mm, y1233.31…1451.79mm, z−96.15…86.15mm.
The support derives solely from official skin source/masks/weights,
not choosing individual failing triangle IDs.

Several candidates use a continuous contraction ramp from 2% to 20%
loss of the minimum blended-rotation singular value. The low
B+D pose max contraction is below 2%, so those candidates are
byte-identically skipped at the lower pose. They do not change
the pose in order to obtain a smaller count.

### Rotation-correction trials

Independent DQ quaternion/translation blend; the alternate simple
polar response restores the closest proper rotation around either
the common GH pivot or weighted skeletal pivot while retaining
the LBS transform of that pivot. This is not a complete optimized
center-of-rotation model. Both retain existing skin weights.
Pure DQ on single-weight vertices agrees with old rigid action
within .00050mm; exterior writes are excluded exactly.

| Limited condition | Athletic overhead pairs | Heavy overhead pairs |
| --- | ---: | ---: |
| nominal 119/133 | 119 | 133 |
| DQ full proximal band | 135 | 153 |
| DQ only overlapping C source-protection band | 87 | 124 |
| DQ contraction gated broad | 180 | 179 |
| DQ contraction gated C-overlap | 111 | 141 |
| DQ half-strength contraction broad | 108 | 127 |
| GH polar contraction broad | 202 | 189 |
| GH polar contraction C-overlap | 126 | 154 |
| GH polar half contraction broad | 121 | 127 |
| Weighted pivot polar contraction broad | 161 | 188 |
| Weighted pivot polar contraction C-overlap | 109 | 133 |
| Weighted pivot polar half contraction broad | 107 | 131 |

All still have new contacts and fail. Pure DQ broad and C-overlap
also change the low pose, though low contact remains zero.
Contraction-gated cases preserve the low pose byte-for-byte.
A lower total is not a pass: e.g. athletic weighted half-polar
still has 76 newly introduced pairs while removing 88 nominal.
Quaternion/rotation correction alone is insufficient.

### Local surface corotational relaxation

Use the same 966-vertex proximal band, full one-ring source
topology, positive capped inverse-edge weights and an explicit
pose tether. Alternating proper-rotation SVD and matrix-free CG
repositions only the posed skin patch; every exterior vertex is
fixed exactly. 12 local/global iterations; this is our
ARAP-inspired diagnostic, not a soft-body simulator or a contact
solver. No overlap tests in the objective, no triangle removal,
nor pushing contact vertices away arbitrarily.

| Tether | Athletic edge RMS error mm / arm pairs | Heavy edge RMS error mm / arm pairs |
| --- | --- | --- |
| baseline | 6.219 / 119 | 7.513 / 133 |
| .02 | 5.179 / 176 | 6.224 / 194 |
| .10 | 5.628 / 154 | 6.826 / 164 |
| .30 | 5.822 / 132 | 7.053 / 165 |
| 1.00 | 6.011 / 113 | 7.269 / 136 |

All low poses exact, all high poses still fail. At strong tether
1.00, maximum displacement 6.999/9.993mm, new pairs 29/39.
A strain-only surface regularizer cannot solve anatomical contact
and may drive one folded layer through another.

### Virtual scapular swing separation

The actual arm/shoulder frame difference includes about 86.25°
of humeral directional swing. Leave actual clavicle control and
all joints/hand positions untouched. Create a virtual frame about
the matched actor GH pivot, carry a chosen fraction of the minimal
humeral directional swing relative to the actual clavicle-like
proxy, and transfer **only** the source shoulder-weight
contribution in the fixed proximal band to that virtual frame.
This is an independent local deformation reference, not a claim
to modeling a real scapula bone or a source weight edit.
The scapular swing share is anatomically motivated (about .33
or .4 of 86°, consistent with substantial scapular upward motion
and variable GH:scapular ratios); do not transfer axial humeral
twist to the scapula. Entire low B+D remains exact through gate.

| Virtual swing fraction / source weight transfer | Athletic pairs | Heavy pairs |
| --- | ---: | ---: |
| .25 / broad 100% (21.56°) | 70 | 102 |
| 1/3 / broad 100% (28.75°) | 60 | 93 |
| .4 / broad 100% (34.50°) | 47 | 95 |
| 1/3 / broad 50% | 88 | 104 |
| 1/3 / contraction gate | 64 | 98 |
| 1/3 / C shape-mask overlap | 114 | 132 |

Unlike generic rigidity correction, separating shoulder swing
can substantially remove the nominal collision clusters. But
the 1/3 candidate removes all original 119/133 pairs and
introduces 60/93 new pairs. Max changed position 38.116/42.529mm.
The residual shifts medially/posteriorly:
athletic raw x −198.55…−107.86, y1291.29…1415.74,
z−98.83…70.52mm; heavy x−199.99…−118.14, y1287.53…1427.94,
z−98.83…72.73mm. Mean shoulder/arm/spine3 source weights
.532/.343/.125 and .504/.365/.130. Band p5 .0039/.0073,
median1 and min0. Thus the new failure involves actual upper
chest/back/scapular attachment and the transition, rather than
only pure arm vertices. The residual faces still have area ratio
p95/max 11.43/15.95 athletic, 15.82/19.91 heavy.
**HOLD even though reduced count**. Do not increase virtual
scap rotation or erase shape merely to drive this metric.

## 3. Virtual 1/3 reference through actual body and clothes

Explicitly evaluate this single anatomy-motivated variant through
the ordinary actual CPU character entry. Use the same C neutral
source/material pattern and B actor bind; both body and every
source-mapped garment's exact shoulder weight/virtual band use
the corresponding split. The collision normal follows the same
linear normal transform plus the shoulder contribution change,
and is normalized; the existing solver and thresholds unchanged.
The diagnostic assertion reads the **actual normal array supplied
to the solver**, not a differently recomputed one. No source
garment pattern or rest vertex moves; no nonmatching garment
source/skin weights are altered. The actual skin patch modifies
only source band, true distal/non-weighted geometry and all actor
posed joint arrays remain exact, arm elevation stays 135°.

| Profile | Nominal full/arm | Virtual full/arm | Virtual genuinely new vs nominal | Virtual removed vs nominal | Existing sport body/layer |
| --- | ---: | ---: | ---: | ---: | --- |
| neutral | 251/10 | 269/28 | 25 | 7 | PASS/PASS |
| athletic | 354/119 | 295/60 | 60 | 119 | PASS/PASS |
| tall | 367/132 | 324/89 | 89 | 132 | PASS/PASS |
| heavy | 407/133 | 367/93 | 93 | 133 | PASS/PASS |

Thus this variant worsens neutral, and fails all four skin gates;
it is not a production improvement. Sport top source 591 affected
(by mapped shoulder band), bottom 0; exact source IDs/indices/rest
arrays maintained. Source-matched existing body minimum gaps mm
nominal→virtual: neutral 11.696→13.098; athletic 9.927→10.842;
tall 12.322→11.397; heavy 9.225→7.99999 (same preexisting
roundoff tolerance, 8mm target). All 5 fixed material track
measurements per profile retain the previous approximately
.000153mm maximum lower→raised difference.

| Profile | Nominal raised sleeve root width pair mm | Virtual pair mm | Nominal sleeve strain p95/max | Virtual p95/max |
| --- | --- | --- | --- | --- |
| neutral | 172.897 / 144.671 | 172.888 / 144.822 | 1.467 / 51.802 | 1.644 / 49.991 |
| athletic | 196.849 / 155.526 | 194.484 / 155.312 | 1.542 / 43.695 | 1.725 / 26.575 |
| tall | 195.739 / 155.541 | 194.053 / 155.520 | 1.533 / 30.375 | 1.706 / 27.796 |
| heavy | 233.197 / 174.176 | 232.729 / 173.941 | 1.628 / 24.359 | 1.817 / 18.945 |

The root width proxy narrows somewhat, but the user needs a sleeve
not widening relative to lowered pose; athletic first axis
192.658→194.484mm and heavy second 171.920→173.941mm still
widen. Mid/cuff bins remain essentially unchanged. Severe local
edge strain persists and its p95 worsens in all four. Numeric
body/layer gate success is not a visual or physically credible
cloth result.

Business remains layer-failed; the athletic top/belt poke count
3170 nominal→3170 virtual, top gap10.388→11.377mm, fixed
source top 623 affected, bottom and lapel 0. Source material path
correspondence unchanged, but sleeve local edge ratio p95
1.492→1.692, no garment acceptance.

Heavy business top/belt count 4061→4061, top gap9.525→8.000mm,
fixed top 623 and bottom/lapel 0, track paths identical to
nominal, but sleeve local edge ratio p95 1.563→1.788. Both existing
business body checks pass, both layer checks fail. All failures
retained.

## 4. Reproduce, disposition, actual render entry

```sh
python tools/diagnose_overhead_shoulder_swing.py \
    --weights /private/gnm_body.npz --asset-dir /private/legacy-pack
# --only cause / --only candidates / --only cloth / --only residual
```

The numerical candidates use the already verified official C/D
research input, same actor B static pose. To inspect the real
same-camera candidate, initialize the separate study with
`configure_study(model,C,D)`, use preexisting
`diagnose_actual_overhead_reach.overhead_pose(C,view,pose)` and
`virtual_scapula(rest,posed,view["joint_bind"],joints,rotations,1/3,1.,"broad")`.
The cloth diagnostic's matching shoulder transform and normal
wrapper is the complete comparison fixture; do not render a
different source or body pose. No actual candidate art pass claims.

Three worst remaining faults, worst first:
1. Local high-elevation shoulder swing/axillary deformation:
   all 4 profiles fail the strict skin test, the neutral one worsens
   in the shoulder-split candidate, and severe area/stretch
   persists. Generic DQ, polar, ARAP and simple virtual swing
   transfer are insufficient.
2. Natural material shape is not reached even with stable longitudinal
   tracks: upper sleeve width still changes, p95 strain worsens and
   business top/belt collisions remain thousands.
3. Physical scapulothoracic/clavicular surface support, a calibrated
   pose-dependent shoulder/soft-tissue deform model and temporal
   motion/independent visual review remain missing.

**No adoption**. The measured failure is no longer simply wrong
arm weights or insufficient pose amplitude. The above evidence supports
research into a coherent scapular/clavicular/glenohumeral support
contract and anatomically constrained dynamic shoulder shape/skin
sliding rather than increasingly aggressive rigid blend or smoothing.
Do not deploy these broad shoulders as an artistic success, do not
change the successful lower B+D geometry, and do not merge the
old clip into production. Elapsed approximately 14 minutes including
actual 4-profile geometry, source/weight/rigid and corotational
factorials, plus full sleeve probes and source readback.
