# Experimental blink shell constraints (preview only, not production)

This diagnostic follows the source head restoration, eye optics and
five-face-control calibration. It uses the existing verified official
GNM Body mesh, original topology and bundled semantic WINK decoder,
with fixed source revision and decoder SHA. It does not modify any
runtime file, export a new corrective, alter the pose engine, move the
globe, paint eyelids, or change corneal opacity. No new dependencies or
data/model downloads. The previously rejected single-vector blink
experiments remain documented on their separate branches.

## Why a curved target and a local solve are necessary

The source eye_sockets subset's two 40-vertex boundary rings are
already 0.88–1.86mm within the actual cornea shell in an open actor.
They are **internal source geometry proxies**, not a measured external
lid–globe contact line. The actual source skin_exterior orbital region,
away from the socket IDs, also has limited original embedding.
Use each posed actor's observed baseline as the relative contact
floor. A physical baseline overlap is not proof of exact anatomical
contact, and no worsening within the inspected region is not proof of
absence of all mesh intersections.

The official WINK semantic prior is derived from the same local decoder
and expression space as the previous diagnostic. Source eye-region
coefficients alone reduce the visible iris, but linear interpolation
follows chords through the curved globe. Even a closed-looking model
can have new shell penetration or collapsed small triangles at intermediate
weights. The earlier multi-actor coefficient fit on the corrected
face-slider pack reduced strict violations from 149 to 45, still HOLD.

The new target interpolates radial directions along a spherical arc
around the actual source corneal surface. Ray/triangle intersections
with the existing cornea establish the radial envelope; the near-globe
weight is tapered smoothly in source orbital space. New movement
toward the shell is limited by original relative embedding. This is a
geometrical trajectory target, not a change to the globe or external
face mesh. Fitting that target back to a single eye-region PCA
intermediate shape did not meet the existing strict edge/area and
contact gates. The diagnostic therefore applies a bounded local
position-based constraint solve in the already skinned pose. Only
original eye-expression-supported skin vertices are movable. Other
body, eye, teeth, tongue, iris/pupil or non-eye source vertices remain
exactly as before. Local projected constraints use original edges,
triangle area, and actual cornea rays. No topology is invented.

Original edge and area acceptance thresholds remain .25–2 and .15–3.
The solver uses a narrower internal target margin to avoid converging
exactly onto the threshold. Contact projection permits the source
model's existing relative embedding but does not worsen it on the
tested socket/outer-skin subset. It retains the real external cornea
surface, iris and sclera in the fixed depth diagnostic rather than
rendering them opaque or deleting them.

## Actual numerical evidence, not a production gate

The previous official 104 prior on the athletic actor, with the
curved-shell target and local constraints at .5/.75/1, passed measured
edge/area ratios and relative source skin contact (zero newly worsening
outer orbital points), but retained 3 exposed cornea pixels at +15°
at peak, and was not declared complete.

The official symmetrical 138 prior (sample pair index 42, max
coefficient 2.845 within the documented typical ±3) at amplitude 1.0
on the fixed actual athletic actor, with corrected official head and
calibrated facial controls, produced:

| Phase | min edge ratio | max edge ratio | min area ratio | max area ratio | newly worsening left/right inspected outer skin contact |
|---|---:|---:|---:|---:|---:|
| .25 | .628 | 1.240 | .588 | 1.262 | 0 / 0 |
| .50 | .302 | 1.428 | .256 | 1.394 | 0 / 0 |
| .75 | .311 | 1.700 | .244 | 1.504 | 0 / 0 |
| 1.00 | .296 | 1.845 | .194 | 1.668 | 0 / 0 |

All tested edge and area ratios passed; contact projection closed with
no remaining violating vertex. Non-eye-supported vertices differed
exactly zero. Maximum local adjustment from the curved target was
.782mm. True eye-interior iris and sclera visible pixels reached zero
at peak. Actual outer cornea shell visible pixels decreased monotonically
across the four weights and reached zero for both eyes in the
0°, +15°, -15° views. This is one actual model/pose, fixed view and
sampled phase result, not a visual animation test or full skin
self-collision guarantee.

In a five-actor rank of 12 source priors, 138 covered the actual
corneal shell at +15° in neutral/athletic/aged/face65 but the tall actor
still had 9+9 exposed pixels at amplitude 1. Scaling the same
source prior to its typical ±3 upper coefficient bound still left
three exposed pixels at 0°. Candidate 104 attained zero shell
exposure in all three views before constraints at amplitude 1.05 on
athletic, and 1.15 on tall, within typical coefficient limits
(peak maximum 2.489/2.726). An actor-dependent **physical calibration**
is required, not arbitrary universal scaling. User camera should
not change the underlying blink movement. Canonical local geometry
measurements only are used for candidate diagnosis. For the actual tall actor, candidate 104 / scale 1.15 was subsequently
verified with the saved diagnostic: at .5/.75/1, edge minima
.318/.326/.299, maxima 1.432/1.673/1.847; area minima
.234/.213/.190, maxima 1.394/1.553/1.614; no failing ratios or
newly worsening inspected outer skin contact, non-eye vertices exact.
Peak iris, sclera and outer cornea visibility were zero in all three
fixed views. Maximum additional local adjustment .554mm. Actual solver
wall time was 1.83/3.30/3.54 seconds per sampled phase on the local CPU,
excluding the following raster diagnostics, so it is **not a real-time
Studio implementation**. This shows two actual actors have feasible
sampled solutions; actor-adaptive calibration, full time/pose/gaze
coverage, self-collision and cacheable runtime remain unverified.

## Reproduce the preview using verified local assets

```
PYTHONPATH=/path/to/pinned/GNM OPENBLAS_NUM_THREADS=1 \
  python tools/diagnose_gnm_blink_shell.py --weights /path/to/verified/gnm_body.npz \
  --decoder /path/to/pinned/GNM/gnm/shape/data/semantic_sampler/expression_decoder_model.npz \
  --asset-dir /path/to/face-calibrated/assets/gnm \
  --actor athletic --candidate 138 --scale 1.0 --phase 0 .25 .5 .75 1
```

The source script reports shape ratios, relative contact and actual
cornea depth exposure in canonical views, and solver time. It also
keeps `preview_base` and `preview_deltas` in memory (when invoked
via runpy) for an optional same-pose render by a caller. The deltas
are in the evaluated GNM Y-up pose before scene placement. Only use
them on a render whose actual unmodified body matches `preview_base`
up to a verified constant translation (or perform the matching
known placement transform). Otherwise do not apply. Do not apply the
old blink expression in addition. The preview uses a fixed idle pose
at t=0 and does not regenerate hair/eyebrows or prove their motion.

## HOLD before runtime adoption

Complete each actor's actual phase path, prove contact with the genuine
cornea in multiple directions, check exterior skin self-intersections,
individual morph responses and head/eye gaze variations, continuous
frame motion and visible lid shape. Ensure a physically meaningful
sustained closed state for sleep as well as a natural spontaneous blink
timing (primary physiological references in gnm-blink-semantic-hold.md).
Confirm that Blender and Studio share the same actor-specific contract
within measured CPU costs; derive a bounded/cacheable implementation
rather than evaluating expensive per-ray search each interactive frame.
Do not synthesize a dummy eye, use opaque cornea tricks or hide a failed
candidate by changing the regression thresholds. **Production remains
unchanged.**
