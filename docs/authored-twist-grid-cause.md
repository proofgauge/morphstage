# Authored reach-height twist-grid causation and one analytic zero branch

Independent follow-up to
[reachable-height research](authored-reachable-root-height.md).
The height candidate improved initial stand but increased left hip/ankle
local angular jerk to ~3.456 million deg/s³. This audit separates
exact discrete candidate switching from the underlying continuous
geometry. It then tests **one** branch: the existing zero-twist
shortest neutral alignment at all instants. No alternate twist angle
trial, interpolation/smoothing of a chosen solution, or hidden
branch switching. No production adoption or natural-gait claim.

## Static and exact real log evidence (2026-12-25 JST)

The existing
[constrained solver](https://github.com/proofgauge/morphstage/blob/d60e1bb1b5312c9de8b8f06b40632cdc5a87d997/blender/lib/constrained_retarget_prototype.py)
enumerates `TWISTS = deg2rad(arange(-180,180,1))`, applies the exact
hinge and each twist, rejects nonrepresentable/ROM-invalid hips/ankles,
then its DP minimizes preference + one adjacent local chordal rotation
cost. That cost is not a continuous twist, acceleration or jerk constraint.
Here the exact original GNM reach-height root, footfall timing, ankles,
upper/foot-neutral orientations, knee scope hardening, 120Hz/241 samples
and existing numerical gates are unchanged.

Original grid replicate has left 40–42 and right 40–41 ROM-valid
finite candidates on every tick, one analytic hinge root each. The
left uses 0° until one switch at **tick 140** to 1°; right uses 0°
throughout. Scalar twist increment 1° at 120 Hz predicts
120°/s angular increment, 14400°/s² second difference, and
3,456,000°/s³ third difference on the transition stencil.

Actual peak left hip and ankle both occur at ticks 138–141,
twists [0,0,1,1] and original grid candidate indices [18,18,19,19].
The same recorded hinge flex values progress continuously
[24.10336,25.20835,26.29408,27.35847] degrees.
Reconstruct the analytic zero-twist base using exactly the original
hinge, desired hip-to-ankle vector and neutral alignment contract;
multiply by the exact selected axis twist. The actual selected
hip/ankle matrices reconstruct with max residual **zero**.
No pose correction is used for this diagnosis.

| Actual angular diagnostic (same original stencil 138–141) | Hip | Ankle |
|---|---:|---:|
| Actual grid-selected angular jerk | 3,455,906 | 3,455,966 °/s³ |
| Exact zero-twist base on same original geometry | 1,822 | 1,752 °/s³ |
| Scalar selected twist third difference | −3,456,000 | −3,456,000 °/s³ |

Rotation composition is not linear vector addition, but the exact
reconstruction, isolated single tick switch and matching magnitude
establish the dominant jerk cause. Right has no twist switch. Left knee
largest jerk occurs at different ticks 124–127 with all-zero twists;
right joint peaks occur at 120–123 with all-zero twists. Those are
distinct remaining temporal-geometry defects. They are not explained
away as the grid spike.

## One geometric branch, not an arbitrarily smoothed grid pose

Enumerate using the unchanged original IK implementation as before;
on each original frame require exactly one analytic hinge root and
exactly one supported 0° twist candidate. Reject if either fails.
Use that unique member for every frame; never invoke a lattice
transition selector on this branch. The grid comparison still runs
untouched to provide exact evidence.

Reach height already supplies a continuous positive geometric height
margin. In the existing whole hinge ROM, squared reach D²(theta) is
strictly monotone decreasing. The achieved continuous lower target
distance bounds the knee flex range. For all time, conservative lower
bounds on downward target component and the analytic upper bounds on
the neutral resultant's Y remain strictly negative-direction:
both vectors point down, so alignment cannot become antipodal.

| All-time geometric proof | Left | Right |
|---|---:|---:|
| D² derivative range m²/rad | −.319596…−.008775 | −.320609…−.008802 |
| Target downward vertical component lower | .719545 m | .755350 m |
| Continuous hinge angle upper bound | 50.203° | 37.333° |
| Neutral resultant Y range | −.792829…−.622652 m | −.794117…−.690350 m |
| Min sampled direction alignment dot | .912239 | .980603 |

This gives a continuous unique non-antipodal geometric inverse branch
for this exact analytic authored geometry. It does not certify
continuous other semantic ROM, actual weighted skin, collisions,
mass/force, balance or gait. Those existing discrete gates must be
tested on all 241 original samples. The only final small proof guard
adds explicit zero/nonfinite hinge-axis rejection; actual left/right
proof output checked byte-identical with before that guard.

## Actual GNM result (one branch, no success selection)

Both candidates use exact same verified GNM Body 4.0 official
source-weight identity as prior scope/height branches. Original grid
44.82s and zero branch 35.03s, one CPU thread under concurrent load.
Three new numeric tests pass (exact single-grid-jump signature,
strict monotone/nonsingular branch and malformed geometry/rotation).

| All original sampled gates and metrics | Height + grid | Height + fixed zero |
|---|---:|---:|
| Both reach/ROM feasible ticks | 241 each | 241 each |
| Fixed 0° candidate/unique root failures | not applied | 0 each |
| L twist switch count | 1 | 0 |
| L/R bone maximum residual | 1.665e−16 m | unchanged |
| Actual fixed lowest floor gap, max | 1.967 nm | unchanged |
| Actual stance minimum floor gap, max | 1.863 nm | unchanged |
| L/R fixed patch anchor max | 30.40 / 23.15 nm | unchanged |
| L/R max fixed horizontal slip | 3.576 / 0 µm/s | unchanged |
| L actual ankle-position jerk ratio | 1.000000000015 | 1.000000000022 |
| R zero-goal ankle numeric jerk | 1.556e−9 m/s³ | unchanged |
| Root height and XYZ jerk | .877352–.913849 m / 31.473m/s³ | unchanged |
| Initial L/R knee geometry | 7.112° / 8.239° | unchanged |
| Full L/R knee median | 7.879° / 7.314° | unchanged |
| Terminal L/R knee geometry | 35.467° / 5.811° | unchanged to numerical roundoff |

Both old numerical gates and exact continuous geometric branch witness
pass for this one authored candidate. This is not yet a natural step.

| Local angular jerk (deg/s³) | Height + grid | Height + zero |
|---|---:|---:|
| L hip | 3,455,906 | 23,541 |
| L knee | 50,022 | 50,022 |
| L ankle | 3,455,966 | 26,518 |
| R hip | 27,429 | 27,429 |
| R knee | 56,867 | 56,867 |
| R ankle | 29,478 | 29,478 |

Dominant left hip/ankle angular jerk reduced by 99.32%/99.23% and
left peak angular rates 136.39→68.87°/s and 133.00→78.16°/s.
Those joints' remaining jerk is still above the older constant-50mm
height's 6928 / 6399 deg/s³; knee peaks remain high compared to
10651 / 6192 at the old constant height. Thus no claim of a sufficient
new smooth natural gait, nor physical joint torque measurement.

Same explicit positional COM proxy still lies outside the actual
right-support patch hull at all 96 single-support ticks:
93.35–110.56 mm → 93.35–110.69 mm, median 100.67→100.84 mm.
This small worsening, terminal left knee bend, zero lateral pelvis
motion, static upper body and flat feet remain major visual/dynamic
limitations. True body mass, force, toe ROM and continuous contact
are not known. No new angle-jerk pass threshold is invented.

## Reproduce and preserve

```
python -B tests/diagnose_authored_twist_audit.py OLD_VERIFIED_GNM OFFICIAL_GNM_WEIGHTS
```

Existing authorized official source local PYTHONPATH. Aggregate scalar
and small critical-stencil evidence only; no source or actual full pose
arrays, raw mesh, images, network, writes, new dependencies or paid
service. The earlier failed height-grid branch and constant-root
benchmark remain intact. Existing real wardrobe old full 17 cases passed;
candidate scope full wardrobe comparisons still running; no clothing
quality claim. No main/actor change. **Whole gait and visual adoption HOLD**.
