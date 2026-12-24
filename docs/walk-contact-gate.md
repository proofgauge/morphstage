# Ordinary walking: rear-foot recovery experiment

**Unverified candidate.** The existing ordinary walk can pitch the trailing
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
Ankle/toe roll, heel strike, arm swing, root motion, 1.08 s stride period
and nominal 0.56 m step are unchanged. The separate existing limp, explicit
limp and cane gait paths and running retain their old base curves. Authored
posture/pose overrides continue to apply.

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
curve is restored for the reference; the new curve uses the ordinary
production entry point. It evaluates actual GNM foot vertices through the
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

The single-sole stance anchor and half-cycle pelvis-roll transitions can
still produce discontinuities and need separate contact-aware work. A true
acceptance also needs independent visual review of the same side-view
multi-cycle motion, feet, shoes and garments at normal playback speed in
Studio and authorized Blender output, matching speed/step size in reference
footage. Watch for toe drag, loss of natural heel rise, sliding, stuttering
and garment clipping. No real result or production-quality gait is claimed.
