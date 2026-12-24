# Ordinary walking: rear-foot recovery experiment

**Unverified continuous-contact experiment.** The earlier angle-only attempt was rejected by its real gate in [CI 51597291158](https://github.com/proofgauge/morphstage/actions/runs/51597291158). It reduced posterior ankle peak by about 29–30% and extended the near-forefoot region to phase 60%, but the non-primary sole penetrated at the 50% handoff, swing clearance decreased, maximum ankle velocity/jerk rose about 32%, and pelvis handoff jump rose 66%. Main did not receive that curve.

The existing ordinary walk can pitch the trailing
leg back and flex its knee strongly before the thigh swings forward. At
phase 62% (the authored toe-off region) hip extension is still 16 degrees,
with 40 degrees of knee flexion; at 76%, the thigh has advanced only 8 degrees
and knee flexion is 68 degrees. The stance anchor changes at 50%, before the
authored toe-off; it pins only one sole, not two simultaneous contacts.
This combination can create a high posterior recovery and an abrupt
transition. A local foot angle alone is not a measurement of heel lift.

This branch tries a quieter terminal-stance knee (12 instead of 26 degrees
at 48%) and earlier thigh advance (5 instead of 16 degrees of extension at
62%); the recovery knee peaks at 58 instead of 68 degrees at 76%. These are
proposed authored curve changes, not captured motion or medical norms.
Ankle/toe roll, heel strike, arm swing, vertical bob, nominal travel, 1.08 s
stride period and nominal 0.56 m step are unchanged. The separate existing
limp, explicit limp and cane gait paths, authored sequences and running retain
their old base curves. Authored posture/pose overrides continue to apply.

Unlike the earlier angle-only experiment, this one eases root lateral transfer
and hip roll through the boundary with a phase-advanced periodic wave while
retaining the previous amplitudes. The direct ordinary-walk X/Z contact
method keeps the initial posed horizontal reference of each source foot
vertex and anchors the current low vertices to their own corresponding
reference positions. Heel and forefoot are not forced onto the same world
point. Only an adjacent support switch sampled within 0.10 s carries the
previous horizontal correction into the new foot reference; rewind, skipped
samples, mode/asset changes reanchor. This still uses the primary stance
sole for vertical rooting and deliberately does **not** lift the whole body to
hide penetration of a lower swing foot. No two-contact IK or force solver is
implemented, so the real non-primary-floor and stride gates can reject it.

References:
- [Van der Zee et al., *A biomechanics dataset of healthy human walking at various speeds, step lengths and step widths* (2022)](https://doi.org/10.1038/s41597-022-01817-1)
  measures joint motion and ground reactions under varied speed and step
  combinations. Step length and speed must be considered when comparing
  curves, rather than treating one peak angle as universally normal.
- [Fukuchi et al., *A public dataset of overground and treadmill walking kinematics and kinetics in healthy individuals* (2018)](https://pmc.ncbi.nlm.nih.gov/articles/PMC5922232/)
  compares 42 healthy participants at multiple speeds and in both walking
  settings. Speed, age, coordinate conventions and recording conditions
  affect comparisons; they do not prescribe a single curve for this rig.
- [Sanchis-Sales et al., *Foot kinematics and kinetics data for different static foot posture collected using a multi-segment foot model* (2024)](https://doi.org/10.1038/s41597-024-04166-3)
  separately measures ankle, midfoot and forefoot joint motion and contact
  pressures; this motivates separating heel rise with forefoot contact from
  an elevated swinging ankle. The articles inform the choice of quantities,
  not the numerical thresholds below. No subject data are downloaded or copied.

## Proposed real-pack comparison

After verified official GNM pack preparation, run
`python -m pytest tests/test_walk_recovery.py -q` and the complete existing
suite plus the Studio test. A test measures both feet at 60 samples/stride
for two cycles with identical default shape and motion settings. The old
curve is restored for the reference; the combined curve and contact experiment uses the ordinary production entry
point on this candidate branch. A third trace holds the legacy hip/knee
profile and enables only the new contact/root method, so its actual handoff
result is isolated from the earlier angled experiment. The contact-only
trace must reduce its maximum handoff jump by at least 2% leg length; that
alone does not establish a natural gait. The previous combined gates remain
unchanged and must all pass before adoption. It evaluates actual GNM foot vertices through the
existing pose, morph/corrective, linear-blend skinning and stance-plant
procedures, rather than generating a replacement body. It confines geometry
work to foot vertices for CPU cost. Upright walk orientation is unchanged;
the renderer's preliminary uniform floor shift is canceled by its
subsequent stance plant in exact arithmetic. The full renderer includes all
body, wardrobe and hair vertices in its first floor calculation and float32
rounding can differ; compare selected vertices against that path before
making full-pipeline claims. The diagnostic does not build or inspect footwear,
garments, renderer output, contact force, joint load or dynamic balance.

The normalized distances use the bind hip-to-knee plus knee-to-ankle length,
the current planted floor offset (0.012 m), and forward coordinates relative
to the pelvis where noted. Fixed low bind-space heel and forefoot vertex
groups are contact proxies, not measured anatomical landmarks. A near-floor
forefoot within 2% of leg length is the provisional contact criterion.
The emitted `MORPHSTAGE_WALK_RECOVERY` marker gives both complete sampled
trajectories and summary values, including primary stance, knee flexion,
ankle height, toe height and heel/forefoot floor gaps, fixed-region heel and
forefoot X/Z centers, and world ankle X/Z. The full sampled non-primary phase
is retained even when it is not confidently classified as true swing. Stance
minimum height is a direct consequence of the existing plant, not independent
evidence of contact quality. Consecutive primary-stance, near-floor samples
of each fixed heel and forefoot center give a horizontal drift proxy; natural
roll can move that proxy, so it is not measured sole slip. World ankle speed
and third-difference jerk include the existing plant handoff discontinuity.

Reject the experiment unless both feet reduce peak posterior ankle height by
at least 1.5% of leg length. Do not accept removal of a natural posterior step:
require at least four rear samples per side in both traces and a posterior
excursion of at least 2% of leg length and 70% of the old value, without
increasing it by over 2% leg length. Require at least four near-forefoot
contact samples per side and trace. A positive heel-rise proxy (at least 1.5% leg length) must remain during
forefoot contact; the last forefoot contact must extend at least halfway into
the stride and not be materially earlier than the reference. Swing sole
clearance cannot materially regress or penetrate over 2% leg length, including
the entire non-primary interval; the mid-swing clearance must remain positive.
The primary stance must stay planted. Require at least two consecutive
near-contact pairs for each of the two foot regions in both traces; their
horizontal speed proxy cannot increase by over 0.30 leg lengths/second.
Maximum world ankle speed and jerk cannot increase by over 15%. The actual
pelvis stride advance must not change by more than 10%, and the maximum
handoff jump must not increase by over 2% leg length. Missing rear/contact
samples are a failed gate, not a zero-valued improvement. These
are preliminary non-regression and comparison gates, **not scientific
normal ranges**. Report real measured results, including failures, before
deciding whether to keep the curve; do not relax gates to get a green CI.

Single-sole vertical support cannot satisfy incompatible heights of two feet,
and stateful horizontal carry can still accumulate travel error or depend on
sampling. Check true double-support geometry and deterministic playback/reseek
before any commercial use; no horizontal correction is a substitute for an
independent leg/foot IK solve if the actual tests fail. A true
acceptance also needs independent visual review of the same side-view
multi-cycle motion, feet, shoes and garments at normal playback speed in
Studio and authorized Blender output, matching speed/step size in reference
footage. Watch for toe drag, loss of natural heel rise, sliding, stuttering
and garment clipping. No real result or production-quality gait is claimed.

## Long-cycle and playback-time gates

The rolling correction carries history, which can accumulate travel error or
respond differently to different frame sampling. A separate actual GNM
foot-only test evaluates eight cycles on a fixed 24-samples-per-cycle phase
lattice, comparing each measured stride, total forward advance and lateral
same-phase drift with the legacy reference. Keep each stride and total
within the existing 10% advancement band, and do not increase cumulative
phase-matched lateral drift by over 2% leg length. No global re-alignment
or later normalization removes the error from these measurements.

Another test evaluates the contact-only and combined profiles at actual
24, 30 and 60 FPS for two cycles, comparing pelvis and ankle world positions
at common timestamps (multiples of 1/6 s) and the same sole gaps. A short
forward skip across a support transition also compares at identical later
timestamps, without resetting or aligning the output. The provisional
tolerance is 2% bind leg length for world pelvis/ankle differences and 0.5%
for sole gap discrepancies. Missing samples or accumulated drift reject
the experiment; they are not a justification for averaging away a failure.
Neither comparison establishes state-independent pose rendering for every
possible seek, nor is the current history-based approximation an IK solver.

## If contact remains incompatible: deterministic two-leg IK (design only)

A horizontal root correction and a single vertical sole constraint cannot
satisfy two incompatible foot heights. Stop rather than relax the clearance
or lower the entire scene. Use fixed phase-defined heel/forefoot contact
intervals at matched speed, with the heel rising while the forefoot remains
planted during terminal stance, followed by release into swing. Determine
absolute world contact targets from the stride schedule and the authored
foot roll, not the first frame any player happens to sample.

For each active contact, calculate the ankle target from the correct heel or
forefoot vertex region, foot orientation and ankle-to-contact offset in the
actual GNM geometry. Solve the hip–knee–ankle chain retaining its bend plane,
leg lengths and ROM. Handle unreachable targets by limiting the correction
and adjusting the pelvis or step timing explicitly; do not manufacture a
second floor contact via whole-body translation. In double support solve both
chains under the same continuous pelvis position, verify both contact
residuals, and blend the knee/ankle solution through toe-off toward the
unconstrained swing without discontinuities. Geometry, placement and both
runtime paths must use the corrected joint transforms before skinning.

Build and compare this as a further isolated implementation. Determine
real symmetric and asymmetric contact residuals, normalized stride timing,
sole gaps/slide, velocity/jerk and phase-consistent playback/rewind on the
same real-GNM traces and actual side-view motion. Keep fixed authored
posture, run/limp/cane and existing regression tests. A failed constraint
or unreachable target is an explicit unaccepted state, not a successful
natural walk. This design has not yet been implemented or exercised.
