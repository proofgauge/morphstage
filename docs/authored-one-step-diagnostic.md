# Ours-only one-step route/body bridge (HOLD)

This is independent authored research, not a recovered or corrected capture,
HOLD reference benchmark, production actor, or a human walking validation.
No BVH file is read. The previous 004 conditional 36 samples, 002 independent
failure, source-observation audit and route-only PR 19 are not altered.
No external data is published.

## Prespecified setup

Inputs are **ours** unless a model/implementation is explicitly named.
Existing unchanged WorldFootfallPlan and RouteTrajectory modules are used.
The GNM Body 4.0 neutral pack is the same verified official target
sourceWeightsSha256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`,
37,105 vertices, 74,000 triangles, 64 joints. See existing official asset
intake/licensing documentation at this revision. No package, paid service,
network request or raw source data is needed by the implementation.

- Straight world +Z, 0.25 m; 0.25 m/s speed limit, acceleration/deceleration
  0.5 m/s², initial and terminal holds 0.25 s each; 2.0 s total.
- Exactly one left step. Existing planner returns lift 0.95 s and land
  1.75 s. 120 Hz, 241 authored ticks; 145 double-support ticks and 96
  right-support ticks. This is a specified kinematic support schedule,
  not measured ground force or force-defined contact timing.
- Right reference stays (-0.10, 0, 0), left starts (+0.10, 0, 0) and
  lands (+0.10, 0, 0.25). The y=0 route plane maps to existing stage
  FLOOR=0.012 m. Each reference is the corresponding fixed *lowest*
  neutral material vertex of the actual GNM foot mask. Fixed near-floor
  patch includes all vertices within 4 mm of that material vertex:
  153 left, 279 right. Their relative positions are preserved.
  No per-tick lowest-point substitution, post-skin whole-body shift,
  independent contact refit, or fictitious contact pressure.
- C2 swing from immutable old to new world station using quintic
  horizontal progress u³(10−15u+6u²) and h=.035 × 64 u³(1−u)³ metres.
  Both world ankle orientations and toe local orientations remain neutral.
- XZ pelvis root equals the exact unmodified route center sample. Y is
  neutral bind hip height plus floor offset minus mean neutral sole
  minimum and 0.05 m authored lowering (0.858834512 m); no per-frame
  adjustment. Root acceleration is piecewise and not globally C2.
  All upper bones remain neutral. None of this asserts anatomical balance.
- Existing analytic hinge/reach, exact existing hip/ankle semantic ROM,
  existing finite 1° twist search and continuity-selection cost. No
  arbitrary fit against a capture. The geometry-defined hinge is the same
  prior diagnostic hinge, not a new clinical joint measurement.
  Neutral remaining rated joints have explicit existing SIGN and zero in
  all their stored ranges; toe-ROM metadata is still absent.
- Same fixed material anchor <= .02L, slip <= .30L/s, floor absolute
  tolerance 2e−5 L, and both foot minimum nonpenetration >= −2e−5 L
  gates. Existing FK reconstruction tolerance 2e−8 m; measured segment
  length residual also checked at that bound. For moving ankle, unchanged
  numerical 1.15 jerk ratio compares computed actual ankle to the
  **authored** ankle goal, not to observed human jerk. For exactly
  immobile right ankle, no ratio is mathematically defined: check third
  difference no larger than 8 × existing 2e−8 m FK limit / dt³
  (0.27648 m/s³ at 120 Hz), and preserve actual numerical result.

## Reproduction and direct result

Run `python tests/diagnose_authored_one_step.py /verified/local/gnm`.
No capture, writes or network. Report aggregate evidence only. The four
asset-free tests validate the fixed clock/events, C2 endpoint polynomial,
material reference, and immutable stance/endpoint goals; all four pass.

Actual official GNM run (2026-12-25 JST, one CPU thread; initial run
39.79 s; final evidence run 29.42 s, wall times depend on concurrent CPU
load). Both legs satisfy reach and existing rated ROM for every one of the
241 ticks, remaining neutral rated range rejections zero. Max bone length
residual 1.67e−16 m, actual FK ankle residual 3.03e−16 m.

| Actual weighted / geometric check | Left | Right |
|---|---:|---:|
| Lowest foot range above nominal floor | −0.3551 to +34.5534 mm | −0.3750 to −0.2075 mm |
| Max fixed patch anchor residual | 0.4186 mm | 0.4255 mm |
| Max fixed patch horizontal speed | 0.08412 mm/s | 0.18078 mm/s |
| Fixed lowest floor gap max | 0.3551 mm | 0.3750 mm |
| Knee flex range | 38.40–52.74° | 23.21–41.96° |
| Authored ankle jerk | 34.225491 m/s³ | 0 |
| Actual ankle jerk | 34.225491 m/s³ | 1.733e−9 m/s³ |
| Jerk test | ratio 1.000000000015, pass | zero-goal numeric pass |
| Nonpenetration / stance floor touch | FAIL | FAIL |

The coefficient of the nonzero knee-flex corrective in fixed lowest
vertex Y is −1.1893876 mm left and −1.2511769 mm right (weight normalized
by existing knee corrective calculation). Over all 241 samples its actual
Y displacement is −0.44806…−0.32625 mm left and −0.37497…−0.20747 mm right.
Using the known 100% ankle weight, the formula
`actual expected point = uncorrected prescribed point + sum(weight_k * corrective_k)`
predicts the actual evaluated fixed material position to max 21.34 nm
left and 9.33 nm right. This establishes the corrective displacement
rather than a guess about foot sliding or a raw capture problem.

The floor failures make the partial kinematic result **FAIL / HOLD**.
No root shift, corrective change, timing or anchor retune, new threshold,
or alternative success-selected case was attempted.

## Remaining failures (worst first)

1. Actual weighted feet fail the unchanged floor constraints. They would
   penetrate the stage; neither the old threshold nor anchor timing has
   been relaxed. A neutral-reference ankle goal is not the deformed
   material contact. The lowest vertices are 100% ankle weighted and the
   flex-knee corrective moves them vertically; this is an independently
   identifiable source of the mismatch, not a justification to turn off
   correctives or shift the whole actor after skinning.
2. Even this low speed is not physically verified. The exact centerline
   root projection leaves the actual right sole bounding box throughout
   all 96 single-support samples (98.93 mm worst). This root projection
   is not a measured center of mass / center of pressure. It detects a
   geometric limitation, not a whole-body fall prediction. No actual
   mass/force/dynamics, pelvis weight transfer or natural upper body or
   roll-off are demonstrated. Existing route acceleration has discontinuous
   joins (sampled 30 m/s³ root third difference).
3. Constant flat/toe-neutral orientations and comparatively deep knees,
   missing toe ROM, and discrete 120 Hz only cannot establish natural
   stepping, visual quality, continuous contact, foot/leg/body collisions,
   true heel/toe roll, varied morphology, repeated walking, turns or running.
   The swing polynomial itself is C2 and reaches 35 mm; it is ours,
   not captured or medically validated.

An evidence-based next investigation (not implemented here) can solve the
pre-FK goals to keep the *same* corrected material vertex at every fixed
world reference. Its exact ankle-weighted displacement is evaluated from
the existing corrective weights and changes with the IK knee angle.
Use the coupled effect in the solve, then recheck all weighted surface
points, full fixed patch, original timings, bone lengths, ROM, no slip and
the unchanged jerk gates. Do not turn off flex_knee corrective, identify
a different support vertex each tick, or use a global post-FK translation.
A distinct support-transfer design would have to address centerline route
vs anatomical pelvis sway and physical balance transparently. No production
change or whole-gait approval follows from this failure.
