# Frozen-core neighboring-sample check: right passes, left HOLD

This is a finite, no-retuning feasibility check of six adjacent observations
before and six after the [gated 36-tick transition](hold-support-roll.md),
using exact source clock and neutral GNM geometry. It does **not** claim a
walk, cyclic closure, measured contact forces, foot-pressure transfer,
anatomically validated toes or realistic full-body motion. Upper body is
neutral, not the source person's upper-body motion. No main, production
scene, weights, raw mesh, capture, pose output, new download or dependency.

Source read 2026-12-25 JST: RAI Institute/Boston Dynamics, [HOLD original
100% human Take 004](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale/Walk_Random_Take_004.bvh),
[CC BY 4.0](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/LICENSE).
Same exact source/target hashes as [reference notes](hold-reference-comparison.md).
Source native units remain unconfirmed; previous anatomy-relative conversion
is unchanged.

## One bounded extension; no search for favorable endpoints

The accepted conditional numeric core is 2913–2948. Add exactly 6 samples
(0.049998 s on each side) at **2907–2912** and **2949–2954**; test them
separately. The six before have nonzero but nonunanimous left toe marker
votes (10 at 2907, 5 for 2908–2912) and no reliable measured pressure.
Right toe marker passes all 12 conditions 2949–2954. The core unknown
2920–2928 remains explicitly unknown: no contact or flight assertion.

The original full 36-tick and one-subtick numeric gate is run unchanged
before emitting six nearby core boundary poses in memory. Recreate the
exact old left material station and the new right station by the previous
geometric algorithm; verify the same right exchange time. Make no new
point exchange. In each added interval, hold that earlier/later modeled
bearing material point stationary and keep the opposite ankle on its
direct observed source position. Both feet use the actual original mapped
ankle and leaf toe rotations. Preserve the source clock, pelvis, all
existing rated lower joint restrictions and actual chain lengths. Both
additional leg chains are solved at every observed tick. Use the previous
DP objective with the **fixed previously accepted endpoint matrices** as
one immutable terminal or initial boundary; no re-optimization of old
samples. Re-skin actual GNM feet with correctives.

Per boundary measure six new samples and the nearest three unchanged
core samples together for jerk (boundary callback uses exactly the
float32 joint arrays previously used by LBS). Evaluate each fixed point
only on its original declared phase, including 2947–2948 after the right
exchange, never expect the new point to be fixed at 2946. Require the same
four point/floor gates, both-foot nonpenetration, existing ROM/reach,
unchanged segment lengths and ratio ≤1.15 for both ankle third differences.
Apply the jerk guard locally at the seams as well as preserving the
already-passed core; a large interior source jerk cannot conceal a bad
short local extrapolation.

## Actual CPU GNM results

The original core gate passes again. All 12 additional measured frames
pass both legs' reach and their existing rated ROM, and pelvis ROM.
Maximum added chain-length residual including toe-base 2.23e-16 m.
Observed full foot orientation difference at most 3.82e-6 degrees.
Source pose is not copied from any photo and no joint angle is clamped.

| Added six-tick interval, actual weighted | Left precursor | Right continuation |
| --- | ---: | ---: |
| Fixed station residual (includes adjoining core) | 0.0000977 mm | 0.0000353 mm |
| Fixed point max horizontal speed | 0.01599 mm/s | 0.00715 mm/s |
| Fixed point floor gap | 0.00000176 mm | 0.00000290 mm |
| Supporting foot surface floor error | **0.04439 mm fail** | 0.00000279 mm pass |
| Other foot min clearance | ≥34.955 mm | ≥51.333 mm |
| Left ankle local source / target third difference (m/s³) | 201.513 / 361.217 | 561.881 / 561.960 |
| Right ankle local source / target third difference (m/s³) | 1719.696 / 1719.746 | 67.148 / 35.034 |
| Local left ankle ratio (≤1.15) | **1.79252 fail** | 1.00014 pass |
| Local right ankle ratio (≤1.15) | 1.00003 pass | 0.52175 pass |
| Max supporting ankle source departure | 3.496 mm | 2.761 mm |

The left foot's lowest actual skin point penetrates at **2907**. The
old bearing point itself is correctly fixed; this is a surface-minimum
issue, consistent with the provisional first-point clearance 44.4 µm at
2907 and 7 µm at 2908 before the earlier material point becomes the
lowest. The left tolerance is approximately 16 µm. The left local jerk
also fails independent of the material-point floor error. No support
point replacement, added lift, time adjustment or new threshold was
tried after this failure.

The six right neighbors pass all original bounded point/contact/floor,
joint and local jerk tests with the original new point. Together with the
frozen successful core, this is evidence of a **conditional +6 tick
right continuation only**, not a successful 48-tick window. There is no
claimed combined accepted full stride, true measured double support,
toe ROM or artistic score. Further extension needs a distinct measured
left bearing transition model, not loosening floor or temporal bounds.

**Worst remaining faults:** earlier left surface/temporal failure;
unmeasured actual support/contact and unrated true toe joint; incomplete
cycle and neutral upper body with no visual or cloth/joint dynamics proof.

Reproduce with the verified local inputs only:

```sh
python -B -m pytest -q tests/test_hold_support_extension.py
python -B tests/diagnose_hold_support_extension.py /local/Walk_Random_Take_004.bvh /local/verified_gnm
```

Four data-free boundary contracts exercised in memory; actual full core
and both neighboring intervals executed against local official sources.
