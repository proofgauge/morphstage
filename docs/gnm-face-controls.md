# Source-calibrated GNM face controls (visual acceptance pending)

The five existing bipolar controls are retained, including their names,
neutral value .5, signed slider convention, and identity source. No base
face, body, eyeball topology, materials, animation, expression, source
weights, new model or raw geometry is added. The calibrated five face
morph endpoints replace excessive undocumented PCA coefficients of
9–12 with a deterministic, bounded fit in the official GNM Body 4.0
residual face space. The supported controls are
`face_depth`, `brow_depth`, `nose_projection`, `cheek_prominence`,
`jaw_sharpness`.

## Basis and semantic calibration

See fixed upstream implementation/documentation:
https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/README_BODY.md
and the existing verified Body NPZ SHA. The 100 `face_000..099` residual
identity modes are not named anatomical effects. The official vertex
groups and neutral source geometry are instead used to define observable
feature metrics, with a positive slider increasing its own feature.
These are calibrated model controls, not clinically measured human
biometric parameters.

| Control | Source feature metric | Actual positive endpoint relative to .5 | Full signed range |
|---|---|---:|---:|
| Face depth | cheek mean +Z minus temple mean +Z | 2.147mm | 4.294mm |
| Brow depth | brow mean +Z minus orbital mean +Z | 1.061mm | 2.122mm |
| Nose projection | absolute +Z on anterior 35% of official nose group | .657mm | 1.314mm |
| Cheek prominence | zygomatic normal projection minus soft cheek | 1.696mm | 3.392mm |
| Jaw sharpness | half mandibular/parotid vs cheek lateral relief, half chin vs lip anterior relief | 1.164mm | 2.328mm |

These modest magnitudes reflect the official residual basis uncertainty,
not a fixed face displacement prescribed by anatomy. The actual feature
standard deviations derived from the official basis are roughly
1.093/.525/.285/.865/.526mm respectively. Each metric's normalized
response is fitted jointly with projected least squares, restricting
other feature reactions and penalizing orbital/socket, eye, teeth,
tongue and lip motion and normalized facial edge distortion. The fitted
relative targets (2/2.05/2.35/2/2.25 times each source feature scale)
preserve measurable, distinct controls and the existing minimum
whole-mesh delta test. Two targeted regularization iterations add
penalty on actual source edges with unsafe ratios across neutral,
athletic, high muscle, heavy, aged and tall feminine actors. This is
fitting source coefficients, not smoothing or writing a hand-authored
shape offset. The strongest off-target mean feature response is about
.06mm.

For each PCA index, the sum of absolute coefficients across all five
signed controls must not exceed the budget 3 minus the maximum
existing age and gender contributions on that index (reserved
2.4, 1.6, 1.2, 1.6 on the first four modes). This triangle inequality
bounds *every continuous combination* of the five controls and
age/gender in [0,1], not just the tested corners. Actual largest
individual fitted coefficient is .979; rounded values include a
1e-6 relative margin for floating-point budget. Official typical ±3
is a coefficient-scale guideline, not a guarantee of realistic geometry;
therefore independent mesh and aperture checks are still required.

The table is tied to the pinned verified GNM source weights. To
reproduce the optimizer on a local already-regenerated, head-restored
pack, without writing or downloading anything:
```
PYTHONPATH=/path/to/pinned/GNM OPENBLAS_NUM_THREADS=1 \
  python tools/calibrate_gnm_face_controls.py --weights /path/to/verified/gnm_body.npz \
  --asset-dir /path/to/head-restored/assets/gnm
```
The script selects the first constrained fit satisfying the original
visible whole-mesh delta and shape-ratio gates; prints its table. The
exporter uses the resulting fixed rounded table so normal asset
generation does not have to repeat a costly calibration. No source
vertices or learned weights are committed. The five face controls do
not appear at default .5. Their actual official shape deltas have
exact zero outside the source head.

## Actual numeric evaluation

The old head-restored pack still failed each of the five face controls
at a single extreme. Face-depth edges >2× numbered 812/659 at low/high;
nose projection 853/885; the old brow-low iris fractions were .259/.352.
The new fixed rounded coefficients were evaluated through the genuine
official GNM model and head-protected export path, not just a linear
approximation. Official source head-outside delta 0 exactly. Actual
whole-vertex delta norms (m) .059895, .052390, .051474, .066023, .052707,
all above the existing .05 threshold. Maximum individual source
vertex motion is about 2.347/2.056/1.820/2.268/1.958mm.

The full grid {0,.5,1}^5 for each of six actual actor reference states
(1,458 total) passed edge ratio .25–2, area ratio .15–3, and zero
corresponding-triangle normal reversals, relative to each actor's
unchanged rest face. Worst observed edge ratio .43646–1.64712, area
ratio .16612–2.08524. Actual face controls at intermediate half-corners
also passed in the calibration evaluation. This is finite sampling of
geometry, not a proof over the continuous shape space. The coefficient
bound is mathematically global; visual fidelity is not.

The official eye_socket boundary rings have 40 points per eye;
upper and lower paths split at source canthi. Their inner source-ring gap proxy at seven central samples across all 1,458 states retained
.8257–1.1743 of each open actor reference. The official socket subset boundary is inside the corneal shell in the open reference; this measures stable source-ring geometry, not the visible outer eyelid margin or physical cornea contact. The official mouth_sock
boundary ring has 58 points, with two paths of 31/29 points;
its internal socket gap change was at most 1.227mm over all tested
states, not external visible lip aperture. At the fixed portrait
camera (15°), all individual endpoint states in neutral and athletic
actors plus the most narrowing eye-corner combination of all six
actors had real iris visible fractions >=.7298 and no projected
teeth or tongue exposure (baseline zero). For the analytically maximum
mouth-margin change sign combination and its opposite, all six actors
viewed at -15/0/+15° (36 cases) also retained zero projected teeth and
tongue. The iris/depth proxy ignores
the corneal shader only to isolate geometry. These are real source
shape/visibility diagnostics, not proof of actual rendered eye color,
skin textures or a solved blink.

## Acceptance and remaining work

The actual verified official pack must be regenerated with unchanged
source hash/license/checker and compared to the head-restored parent.
Exactly the five face morph chunks should intentionally change,
head-outside coordinates, all other meshes/rig/control/appearance
data and neutral .5 must be preserved. Existing full CI, face-relief,
eye-material and shape tests remain. The new regression suite preserves
the prior visible-control threshold and tests the actual grid and eye
and mouth projection, rather than changing expectations to greenwash
the old failure.

Render identical-camera A/B at high/low nose, cheek and jaw (and
ideally all five controls) with the same actor, hair, lighting,
materials and pose, plus distinct actor combinations. Confirm the
effect matches the named anatomical feature and is noticeable without
creating exaggerated or duplicate faces. Source-derived nose residual
is deliberately subtler than the old distorted shape. No actual
rendered difference has yet been accepted from these numerical tests.
The separate official-semantic blink prototype is still HOLD, until
it passes lid-globe contact and phase-dependent full motion tests
on the corrected controls.
