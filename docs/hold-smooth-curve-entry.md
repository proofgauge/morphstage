# Fixed smooth-curvature entry: conditional actual-foot feasibility

**One new illustrative straight-to-finite-curvature design.** The prior
[positive R=1.5 m](hold-curved-support-ik.md) and
[opposite R=1.5 m](hold-curved-support-reverse.md) results remain limited;
the earlier [R=.5 m moving-place failure](hold-world-route.md) and
[left +6 failure](hold-support-extension.md) stand. Neither this result
nor the previous ones establish natural full-body gait, an arbitrary
route actor, complete cycle, running or production adoption.

Source read 2026-12-25 JST: RAI Institute/Boston Dynamics
[HOLD original human 100% Take 004](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale/Walk_Random_Take_004.bvh),
[CC BY 4.0](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/LICENSE).
Same authenticated source, verified GNM Body 4.0 neutral runtime, native
source axis/scale, original 36 ticks and source clock as
[reference](hold-reference-comparison.md). No raw capture/geometry/pose
data, images, dependency, download or cost. Existing independent
RouteTrajectory/WorldFootfallPlan/fixture and PR19 unchanged.

## Static design first: smooth curvature, not only tangent continuity

The fixed geometry is **ours**, one declared case:
0.10 m straight, then a 0.15 m ramp, then constant radius 1.5 m.
The longitudinal source station s is passed unchanged; no speed or
distance multiplier. A simple line joining a circle is tangent-C1 but
has a curvature jump, so this experiment uses a smoothstep curvature
ramp instead. Let s_a=.10, L=.15, u=(s-s_a)/L, k=1/1.5:

    curvature(s) = k (3u² - 2u³)
    heading(s)   = k L (u³ - .5u⁴)
    C'(s)        = [sin(heading(s)), cos(heading(s))]

For the straight, curvature and heading are zero. At ramp end curvature
is k and its derivative k' is zero. For the arc after s=.25, curvature
is constant k, heading extends with slope k. Integrate the ramp unit
tangent using 24-point Gauss-Legendre; independent 48-point reevaluation
max difference 2.78e-17 m. The arc is evaluated analytically. The two
separate formula evaluations at each join give zero position, tangent,
heading, curvature and curvature-derivative jumps. This is a
curvature-continuous centerline, stricter than C1 tangent continuity.

The original measured longitudinal samples increase 0.342636 m, original
source elapsed time .291655 s. A separate **declared** monotone Hermite
station interpolator is constructed only as a design witness: common
harmonic interior slopes, original one-sided endpoint secants, and
analytic quadratic derivative extrema. It passes all original sample
stations (max residual 3.47e-18 m), velocity jump at internal measured
ticks 6.67e-16 m/s, minimum .971803 m/s and peak 1.352892 m/s.
No measured position or original sample time edited; no new source
observations created and no actor resampling. True between-tick source
velocity is unmeasured.

| Two fixed geometry joins | line → ramp | ramp → arc |
| --- | ---: | ---: |
| Station | 0.10 m | 0.25 m |
| Witness bracketing original source samples | 2922–2923 | 2937–2938 |
| Witness elapsed time | 0.0781277 s | 0.2006336 s |
| Curvature on both sides | 0 | 0.666667 rad/m |
| Witness station speed | 1.352843 m/s | 1.093584 m/s |
| Yaw speed on both sides | 0 | 0.729056 rad/s |
| Yaw speed jump | 0 | 0 |

For this declared C1 station witness, yaw derivative = curvature × station
speed and is continuous at both road joins. The continuous upper bound
is 0.901928 rad/s < existing 1.5, centerline lateral acceleration bound
1.220212 m/s² < 1.5, station speed peak 1.352892 m/s < declared 1.4.
All checks precede actual IK; no hidden speed clipping. Continuous-time
source human velocity and full-root dynamics are not thereby measured.

## Same actual original poses and world-fixed support IK

Re-run the original gated 36-frame source lower-body solution. Use the
new curve coordinate map for the root's original longitudinal station,
height and lateral sway. The original forward projection remains
342.636 mm, horizontal root arc source 346.165 mm versus placed 350.522 mm
(+4.358 mm induced by coordinate bending); root height change zero.
Measured secant forward speed max 1.350951 m/s, imposed discrete heading
rate max .731478 rad/s, total turn 6.403225°.

Analytic world-fixed material station targets, actual bilateral IK,
source ankle and toe orientations in tangent frame, existing rated pelvis/
hip/knee/ankle ROM, original source clock, bone length and quality
thresholds exactly as prior R=1.5 tests. The earlier ambiguous-left
modeled point phase is retained. No physical contact assigned to the nine
unknown samples **2920–2928**; the same deterministic minimum-squared-
third-difference gap/nonpenetration solve, no new tuning. Retain the
source right material point IDs and earlier crossing fraction
.2710122492 of 2946→2947. Derive the new point station from the old one
and the same shape difference in the curve map at that instant; the
14.012719 mm separation stays unchanged, ankle closure 5.60e-17 m.
Source left/right first material-station separation 669.395 mm, placed
669.324 mm; not an anatomical stride measure.

### Actual exact 36 samples

| Metric | Left | Right old / new |
| --- | ---: | ---: |
| Existing rated ROM/analytic reach | 36/36 | 36/36 |
| Fixed material station error | 20.36 nm | 36.17 / 7.05 nm |
| Max horizontal material slip | 0.00369 mm/s | 0.00715 / 0.000894 mm/s |
| Worst actual skin floor over window | −3.73 nm | −8.38 nm |
| Max source ankle position deviation after route map | 6.792 mm | 24.915 mm |
| Max source foot orientation deviation | 3.42e-6° | 2.70e-6° |
| Source unbent jerk / target jerk (m/s³) | 1834.060 / 1586.550 | 2262.497 / 892.530 |
| Target/unbent source jerk ratio | .865048 | .394489 |
| Target/curve-mapped source jerk ratio | .871541 | .384557 |

Original pelvis ROM 36/36; max actual bilateral segment length error
including foot-to-toe 2.23e-16 m. Every existing contact point/floor,
nonpenetration and both source-relative temporal ratios passes. The
additional local guards 2917–2932 (left→unknown→right) pass original
source ratios .575075/.394489 and actual endpoint support/floor tests;
2941–2948 (right toe-marker unanimous, still not pressure) passes
.999701/1.045696. Both also pass original 1.15 guard using curve-mapped
observed source denominators.

The right old/new same interpolation fraction receives an independent
actual IK/LBS evaluation using the curve map, with both stations and both
feet checked: point errors 8.84/9.22 nm, point floor gaps 5.588/3.725 nm,
actual right minimum −5.588 nm, other foot +67.333 mm. Existing ROM and
both floor bands pass. One sub-tick is only one sub-tick, not continuous
collision/contact proof.

**Verdict:** geometric joins are explicitly continuous through curvature
derivative under the declared design; the actual 36 measured-tick
conditional world-fixed IK, both local transition guards and specific
right exchange interpolation pass the existing numeric checks for this
one case. No physical-gait, full-body, production or artistic pass.
Unknown left contact and true toe ROM remain unknown; head/upper skeleton
neutral; independent route planner scheduling, arbitrary turns, cycle
extension and cloth are still separate unsolved requirements.

Worst three remaining faults are unmeasured authentic support/toe limits,
partial-cycle and arbitrary-route synchronization, and lack of assessed
natural whole-body/cloth appearance. Neither speed nor curvature settings
were changed after examining the result. Nine data-free mathematical
contracts and actual verified local source/weighted CPU check executed.

```sh
python -B -m pytest -q tests/test_hold_smooth_curve_entry.py
python -B tests/diagnose_hold_smooth_curve_entry.py /local/Walk_Random_Take_004.bvh /local/verified_gnm
```
