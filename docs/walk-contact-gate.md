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
subsequent stance plant. The diagnostic does not build or inspect footwear,
garments, renderer output, contact force, joint load or dynamic balance.

The normalized distances use the bind hip-to-knee plus knee-to-ankle length,
the current planted floor offset (0.012 m), and forward coordinates relative
to the pelvis where noted. Fixed low bind-space heel and forefoot vertex
groups are contact proxies, not measured anatomical landmarks. A near-floor
forefoot within 2% of leg length is the provisional contact criterion.
The emitted `MORPHSTAGE_WALK_RECOVERY` marker gives both complete sampled
trajectories and summary values, including primary stance, knee flexion,
ankle height, toe height and heel/forefoot floor gaps.

Reject the experiment unless both feet reduce peak posterior ankle height by
at least 1.5% of leg length without a materially greater posterior excursion.
A positive heel-rise proxy (at least 1.5% leg length) must remain during
forefoot contact; the last forefoot contact must extend at least halfway into
the stride and not be materially earlier than the reference. Swing sole
clearance cannot materially regress or penetrate over 2% leg length; the
mid-swing clearance must remain positive. The primary stance must stay
planted, the actual pelvis stride advance must not change by more than 10%,
and the maximum handoff jump must not increase by over 2% leg length. These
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
