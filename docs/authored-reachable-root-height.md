# Reach-derived authored pelvis height: upright initial stand, angular-jerk HOLD

Independent follow-up to the
[actual 004 vs authored gait-cause audit](authored-gait-cause-audit.md).
The prior 50 mm constant lowering was a major demonstrated cause of the
crouched stand. This research asks whether the *same* authored one-step
geometry can instead determine a continuous reachable pelvis height.
Not a captured gait, balance solver, force simulation, clinical model
or production actor.

## One candidate specified before fitting

All trajectory inputs remain exact: +Z .25 m straight route, original
0.95–1.75 s swing, immutable left/right world anchors, authored foot
goal paths, root XZ, 241 points at 120 Hz, 2 s total, neutral upper and
toe/foot orientations, unchanged knee corrective scope (hardened source
arrays), same exact existing ROM/reach/continuity lattice and material
anchor/floor/slip/ankle-jerk gates. No source BVH is read or retimed.
No new IK preferences, clamp, heel/toe motion or ankle/root-XZ compensation.

Let actual bind upper and lower vectors be u and v, existing geometry
hinge axis n, and existing ROM theta in [theta_min,theta_max].
The squared reach is analytically C+A*cos(theta)+B*sin(theta):
separate v into components parallel/perpendicular to n and evaluate the
ROM endpoints and stationary extrema. This yields exact continuous
distance range [Dmin,Dmax] for the hinge, not a tolerance-selected
sample of successful poses.

For root XZ r, fixed hip offset h and authored ankle goal a, horizontal
distance H = |r+h_xz−a_xz|. The positive-hip-above-ankle root Y range
is [a_y−h_y+sqrt(max(0,Dmin²−H²)),
a_y−h_y+sqrt(Dmax²−H²)]. Intersect both sides. Rather than choosing
the minimum reachable height over the whole walk (still a crouched
initial pose), prescribe one smooth-lower height approximation to
the two instantaneous **upper** bounds:

`y(t)=min(high_L,high_R)−tau*log(sum exp(−(high_s−min_high)/tau))−reserve`

tau=1 mm and reserve=1 mm are **ours** engineering smoothing/reserve,
not measured anatomy, clinical knee goals or modified acceptance
tolerances. One candidate only. The height is always no higher than
both analytic ceilings minus reserve, and no lower than their min
minus tau*ln(2)−reserve. It depends only on original geometry/targets,
not a visually or numerically successful pose selection. Original
constant-height candidate remains available by default and preserved.

The exact plan's XZ bounds and the quintic swing progress [0,1] and
lift [0,.035] give conservative all-time horizontal box bounds; these
certify upper cap square roots are strictly positive, and a global
lower bound on the softened height exceeds both possible lower
reach ranges. The analytic prescribed root position is C1 because
original route position is C1, swing is C2, positive-root expressions
and soft-min are smooth. Original piecewise root acceleration joins
are not made C2. This proof is only continuous **geometric reach**,
not all-time other-joint ROM/branch continuity, actual skin contact,
collision avoidance, or dynamics.

The final helper independently verifies the original route and event
identity, exact 241-point grid and byte-exact regenerated ankle goals,
and rejects inconsistent/nonfinite derived reach values. Confirmed
both guarded and initially tested valid height paths are byte-identical
at all 241 points and report identical certificate. Deliberate altered
ankle goal rejected. No physical geometry or numerical threshold
was relaxed for success.

## Actual 241-point results, pinned GNM (2026-12-25 JST)

Exact existing neutral official GNM 4.0 source weights SHA256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
The new geometry certificate:

| | Left | Right |
|---|---:|---:|
| Existing hinge geometric reach range | .197326–.799672 m | .197765–.800969 m |
| Conservative continuous horizontal distance upper | .259960 m | .242450 m |
| Global root lower-bound ceiling | .348091 m | .312723 m |
| Global root upper-bound floor | .872002 m | .878352 m |
| Sampled upper cap range | .907462–.947213 m | .878352–.915830 m |

The global continuous lower reach clearance is >=.522218 m;
upper reach clearance >=.001 m; sampled lower clearance minimum
.546120 m. Actual root Y [0.87735175,0.91384878] m, initial
.91379866, terminal .87735175. This vertical change comes from
reachable geometry, not copied or fitted source hip motion.

| Both actual authored candidates | Constant -50mm root | Reach-derived Y |
|---|---:|---:|
| Both rated-leg reach / ROM samples | 241/241 each | 241/241 each |
| Other neutral rated ROM | all pass | all pass |
| Bone-length residual max | 1.665e−16 m | same |
| Actual stance minimum floor abs max | 1.863 nm | same |
| L/R fixed material anchor residual max | 30.40 / 23.15 nm | same |
| L/R max fixed horizontal slip | 3.576 / 0 µm/s | same |
| L actual ankle jerk/identical authored goal | 1.000000000015 | 1.000000000015 |
| R zero-goal ankle numeric jerk | 1.733e−9 m/s³ | 1.556e−9 m/s³ |
| Root horizontal speed max | .25 m/s | same |
| Full XYZ root speed max | .2500 m/s | .25646 m/s |
| Root Y speed max | 0 | .05740 m/s |
| Root Y sampled jerk | 0 | 24.45 m/s³ |
| Full root sampled jerk | 30.00 m/s³ | 31.47 m/s³ |

All *existing* authored numerical gates pass on both. Full body
dynamic quality remains **HOLD**, with additional failure evidence
below. The root Y candidate does not change any actual fixed
weighted foot contact because the ankle paths/orientations and scoped
foot correctives already have the previously verified exact support behavior.

## Stationary knee/hip improvement and residual trailing-foot limitation

| Actual geometric knee angle | Constant Y | Reach-derived Y |
|---|---:|---:|
| Initial L, 0–30 | 43.342° | 7.112° |
| Initial R, 0–30 | 43.514° | 8.239° |
| Full L median (range) | 43.342° (39.976–54.314) | 7.879° (7.112–44.810) |
| Full R median (range) | 39.843° (24.788–43.530) | 7.314° (5.811–8.239) |
| Terminal L 210–240 | 43.342° | 35.467° |
| Terminal R 210–240 | 24.788° | 5.811° |

Initial hip sagittal segment angles L/R +21.84/+21.76° → +4.16/+4.57°.
Pelvis vertical range 0 → 36.497 mm. The terminal rear right planted foot
limits available root height while the forward left ankle is underneath:
left knee remains deeply bent at the final stop. Do not silently change
the original anchors or finish a second step to hide this.
No natural stop/stand claim for the terminal asymmetric step.

Same explicit positional COM proxy and actual material hull as preceding
audit (not true mass, force or dynamic stability). Double support remains
145/145 inside; all 96 right-only support ticks remain outside, distance
range 93.97–112.75 mm → 93.35–110.56 mm. No real balance solution.
Lateral root sway, pelvis pitch/roll/yaw and upper-arm swing stay zero,
and flat foot pitch stays effectively constant.

## Important new quality failure: angular temporal dynamics

The existing ankle-position jerk gate passing is *not* equivalent to
well-behaved joint rotation. Inspect consecutive actual local rotation
matrices using proper SO(3) relative logarithmic increments expressed in
the parent-local coordinates at the unchanged sample rate. Derive
per-joint angular velocity, its first and second differences. These are
relative articulation diagnostics, not torques, clinical ranges or new
thresholds. The near-extension candidate has significant new peaks:

| Joint | Peak angular rate old → new (°/s) | Peak angular accel old → new (°/s²) | Peak angular jerk old → new (°/s³) |
|---|---:|---:|---:|
| L hip | 44.64 → 136.39 | 391.84 → 14411.69 | 6928 → 3455906 |
| L knee | 62.19 → 140.06 | 534.15 → 2079.10 | 10651 → 50022 |
| L ankle | 48.21 → 133.00 | 322.92 → 14413.92 | 6399 → 3455966 |
| R hip | 31.89 → 34.62 | 84.95 → 438.56 | 5099 → 27429 |
| R knee | 28.47 → 34.23 | 103.13 → 910.35 | 6192 → 56867 |
| R ankle | 15.40 → 18.28 | 39.80 → 472.44 | 2375 → 29478 |

This invalidates any claimed natural movement improvement, even though
our initial stand height and all prior numeric position/contact gates
improved or pass. The source of high angular jerk may be the fixed
finite twist candidate lattice or sensitivity near extension, but this
has not yet been isolated. No branch search or temporal smoothing
was changed to force a pass.

## Reproduction

```
python -B tests/diagnose_authored_reachable_height.py OLD_VERIFIED_GNM OFFICIAL_GNM_WEIGHTS
```

Use existing exact official source on PYTHONPATH. Direct old/new
comparative actual runs 28.63 s / 25.94 s on one CPU thread; initial
candidate run 37.51 s depending on concurrent load. Final hardened exact
source run 26.48 s produced every aggregate field exactly equal to the
previous actual candidate result. Five new
asset-independent numeric tests passed; final proof hardening confirms
all genuine 241 height bytes unchanged, malformed goal input rejected.
No raw capture, posed meshes, network, file writes, new dependencies,
paid service or source asset publication.

Worst faults: (1) severe newly exposed local angular jerk peaks, not
captured by the prior ankle gate; (2) unverified geometric/physical
balance and asymmetric terminal knee; (3) neutral upper body and flat
foot orientation, no repeated gait or visual validation of this candidate.
The ongoing full real old/new cloth regression from knee scope is
separate; original 17 cases passed, candidate wardrobe results pending.
Both prior failures and separate branches retained. No main/production
change; whole-gait acceptance remains **HOLD**.
