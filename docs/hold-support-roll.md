# Limited 36-frame contact-path and rolling-point feasibility

**Conditional numeric pass**, not a physically measured gait or visual pass.
This is a single prespecified follow-up to the [failed measured-source
continuous transition](hold-support-transfer.md), commit
[50f9267b](https://github.com/proofgauge/morphstage/commit/50f9267bc9353d90aa8f270ec359d67102b33b06),
on the exact same neutral GNM pack and exact 36 source samples 2913–2948.
The previous rigid cycle/tail no-go, source uncertainty and prior one-point
failures remain intact. No production actor, scene, root, source sample clock,
target ROM, skin weights or quality threshold changed. No new download,
package, raw data, mesh, video or network at runtime.

Source read 2026-12-25 JST: RAI Institute/Boston Dynamics, [HOLD original
human 100% Take 004](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale/Walk_Random_Take_004.bvh),
[CC BY 4.0](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/LICENSE),
same authenticated file hash and Google GNM Body 4.0 export as
[references](hold-reference-comparison.md) and [toe axis](hold-toe-transition.md).

## A. Actual evidence-derived geometric point exchange

The older hypothesis fixed the right foot's first lowest material point
2929–2948; it penetrated the actual floor at 2947–2948. The same target
geometry seed with the observed full mapped ankle and toe rotations shows
exactly one minimum-ID change, 2946→2947. The new point's height relative to
old: +11.981 µm at 2946, −32.222 µm at 2947, −73.029 µm at 2948.
These two geometry points are separated (no common mesh edge); treating
them as an infinitely divisible contact patch would be an error.

Use only one candidate change, no sliding/reselecting material IDs within
each separate phase. Interpolate the **already measured orientation samples**
with short proper SO(3) geodesics for leaf and foot, and solve equality of
the two geometric heights between those two samples. Sampled monotonicity
of the difference and true all-point minimum are checked; the crossing root
at fraction **0.2710122492** of the way from 2946 to 2947 is a modeled
interpolation, **not** ground-contact timing measured at extra resolution.
At the crossing, the two provisional geometry points are 14.012719 mm
apart and exactly co-lowest. Define the second station as the first
station + their geometry difference at that instant. The two ankle goals
meet with zero geometric positional closure error; there is no global
post-skin foot translation.

Keep old right station identity 2929–2946, new station identity 2947–2948.
The bind geometry seed still uses rigid non-toe influences solely to
construct ankle targets; actual weights and existing ROM decide if those
targets are feasible. The phase change provides positions not evidence of
actual load distribution, an adjacent mesh edge, or continuous surface
contact throughout every fraction of every tick.

## B. No contact assertion in the nine unknown ticks

2920–2928 still have zero marker votes among all four markers across all
12 floor/height/speed conditions. No flight or double-support assignment.
The 7 earlier left-associated samples are ambiguous; the two right
unanimous-marker periods are not ground-reaction-force states.

Only in those nine unknown ticks, replace the earlier quintic ankle-goal
bridge with the unique KKT-certified minimizer of the sum of squared
third finite differences (original output sample spacing; common constant
dt^6 factor omitted). The 27 measured-tick ankle goals outside the unknown
window are fixed except for the explicit right point exchange above.
Constrain ankle Y to the provisional articulated surface's nonpenetration
envelope, not to a contact condition; X/Z unconstrained. Solve the small
convex system directly, enumerating at most 512 lower-bound active sets
and checking KKT feasibility; no smoothing-strength tuning, selecting
success-only clips, extending the gap, toe ROM guesses, pose clamp or
editing the source pelvis trajectory.

| Gap calculation | Prior sum of squared third differences (m²) | Optimum (m²) | Max change to prior ankle goal |
| --- | ---: | ---: | ---: |
| Left | 6.26238e-6 | 3.31584e-6 | 3.334 mm |
| Right | 7.89185e-6 | 1.15999e-6 | 4.726 mm |

Left has one active lower bound, right none. Free gradient max <9e-16.
This objective is a mathematical motion preference; it does not minimize
physical energy or provide physiological acceleration bounds by itself.

## C. Actual bilateral IK and GNM skin: same 36 ticks

Maintain observed full mapped ankle rotations, original root/orientations
and time, anatomical hinge, fixed chain lengths, and existing rated
hip/knee/ankle/pelvis ROM. Use the same actual morph/corrective/LBS pipeline.
One full sequence is evaluated, no stitched success-only blocks.

| Metric | Left | Right |
| --- | ---: | ---: |
| Existing leg ROM & reach | 36/36 | 36/36 |
| Conditional phases, all four point/floor gates | 2913–2919: pass | 2929–2946: pass; 2947–2948: pass |
| Fixed point position error | 0.0000744 mm | old 0.0001084 mm; new 0.0000249 mm |
| Fixed horizontal point speed | 0.01599 mm/s | old 0.01431 mm/s; new 0 in the two samples |
| Worst actual foot floor residual over full window | −0.00000373 mm | −0.00000838 mm |
| Max source ankle position deviation | 6.774 mm | 5.148 mm |
| Max source foot orientation deviation | 0.00000363° | 0.00000270° |
| Source / target max third difference (m/s³) | 1834.060 / 1587.024 | 2262.497 / 893.699 |
| Target/source jerk guard (≤1.15) | 0.865307 pass | 0.395005 pass |

Existing pelvis ROM passes 36/36; max preserved bilateral segment length
error including foot-to-toe <2.78e-16 m. Both feet nonpenetrating under
unchanged numerical bands at all 36 original ticks. Left unknown-interval
penetration (−2.897 mm) and old right stance penetration (−0.073 mm)
are removed. Source position departure is reported rather than hidden.

### Interpolated common minimum with actual weighted skin

Independently solve both legs at the declared crossing fraction, using
linearly interpolated source pelvis position and a short SO(3) interpolation
of the measured orientations; keep the original measured-tick solution
branches and choose the sub-tick branch consistent with its neighbors.
No synthetic observation added to the source clip. Apply actual real skin
weights and toe rotations at this sub-tick.

Both legs pass existing ROM, both weighted points meet their respective
fixed stations (17.713 nm and 7.093 nm errors) and floor (5.588 nm and
3.725 nm gaps). The real right foot minimum is −5.588 nm and the opposite
foot is 67.333 mm above the floor. The prior same numerical contact/floor
bands pass. This is one additional sub-tick check, **not exhaustive
continuous-time collision proof**.

**Worst three remaining faults:** (1) source support and load states remain
uncertain and the right "heel unanimous" marker's anatomic support interpretation
is still not established; (2) target true MTP articulation axis and clinical
ROM remain unrated, right transition uses two nonadjacent modeled contact
points, and only one interpolated crossing instant is checked; (3) no full
gait loop, road-following integration, whole-body/cloth collision, joint-level
jerk evaluation, varied morphology or visually judged natural movement.
Neither physical transfer nor whole gait is marked accepted.

Run offline with the original local files. Seven data-free contract cases
were exercised in memory; actual local CPU diagnostic checked both feet,
whole 36-sample solve and the separate interpolated sub-tick.

```sh
python -B -m pytest -q tests/test_hold_support_roll.py
python -B tests/diagnose_hold_support_roll.py /local/Walk_Random_Take_004.bvh /local/verified_gnm
```
