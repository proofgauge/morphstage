# Why the authored one-step looks like a crouch (research HOLD)

Independent actual 004 source vs the authored route/body diagnostic after
[knee scope hardening](knee-corrective-numeric-domain.md). No source,
target pose, route, IK, time, joint ROM or acceptance threshold edited.
This is a cause audit, not a new gait, visual improvement or clinical result.

## Evidence and comparison scope (2026-12-25 JST)

- Original human-scale HOLD Take 004 source at fixed official
  [revision f80b04d](https://github.com/rai-opensource/hold/tree/f80b04d384d4ec8922c88deada878c88597a3cf9),
  CC BY 4.0; exact original file SHA256
  `b06a93b3b3f885f13792e27bcd63c3e3a6697e75e9ce21683ad8d9fa79540576`,
  3824 samples, declared dt=.008333 s (nominal120Hz), no interpolation,
  smoothing, retiming or synthesized source poses. Existing authenticated
  parsing and anatomical calibration/scale 0.940447765572, calibrated leg
  length native .85108, actual target mean leg length .800396. This is an
  explicit morphology-relative transformation, not a new native unit claim.
  See [observation audit](hold-observation-source-audit.md) for capture
  filtering/pressure/uncertainty limitations.
- Authored GNM step: exact prior world plan, 241 × 120 Hz samples, duration
  2 s, neutral upper, pelvis and flat foot orientation, .25 m path, peak
  .25 m/s, mean .125 m/s. Same source-only scoped, numerically hardened
  corrective arrays and previous IK solve. Actual GNM sample observer
  measures original pose/skin results in memory; no raw data exposed.
- All 3,584 native consecutive 240-interval (241 point) windows of 004
  evaluated, duration 1.99992s, with no clock rescale. Rank solely by
  horizontal root speed-profile RMS difference, not by desired posture.
  Ours comparison tolerances fixed independently of body results:
  chord within .025 m of .25 m; chord/arc >=.95; peak within .05 m/s;
  speed profile RMSE<=.05 m/s; first/last 24 intervals peak <=.05 m/s.

**No matched full two-second capture exists (0/3584).** Even distance +
straightness alone accepts zero windows. The nearest speed-profile-only
window 1994–2234 is not a substitute: 0.101394 m/s RMS difference,
0.177125 m chord, 0.362358 m arc, chord/arc .488813, mean .181186 m/s,
peak .382816 m/s, endpoint band max .198663 m/s, pelvis yaw span
204.43°. It is a turn-like interval, not equivalent forward step.
No averaging actual human movement into ours, speed selection by
successful knee pose, or replacing it with another source.

To separate the crouch *at actual comparable rest*, compare the first
31 raw samples of the existing source quiet calibration 0–114 with the
initial authored 31 samples. Those durations .24999 and .25 s differ only
from original header rounding. Separately display the predeclared source
2859–3003 forward cycle (145 native points; 1.199952 s, root speed
.78246–1.37175 m/s) as **unmatched-speed contextual movement**, not a
same-speed quality threshold. The complete authored step is measured at
its own original 241 instants. Disjoint same-speed aggregate bins below
are also explicitly not matched phases.

## Measurement definitions

- Knee: unsigned angle between actual thigh and shank segment vectors
  (not implementation's semantic knee flex field). Hip: sagittal/frontal
  angle of actual thigh segment relative to pelvis anatomical geometry
  frame and downward axis. Upper arm: sagittal shoulder→elbow segment
  relative to same pelvis frame. Report actual ranges, and correlations
  of arm/thigh sagittal angles over a window; correlation undefined at
  zero variation. At tiny stationary motion correlation has no meaningful
  rhythmic interpretation.
- Pelvis: root vertical relative to the fixed stage floor convention,
  cross-chord displacement using fixed chord horizontal heading;
  quiet uses mean pelvis forward instead of tiny noisy chord as reference.
  Yaw span and pitch/roll are geometric pelvis-frame measurements.
  No state-dependent frame rotations to hide sway.
- Source foot pitch/direction: actual estimated sole heel→toe marker
  vector. Authored: fixed material heel (existing lowest neutral actual
  vertex) and fixed foremost-quarter near-floor-patch lowest toe vertex,
  both evaluated with actual GNM skin. Distinct observation types;
  not assumed identical anatomical marker placement. No heel/toe roll
  invented for the authored step.
- Source supports: **only** estimated sole markers unanimous over the
  previously fixed 12 kinematic sensitivity conditions. A missing
  unanimous marker is unknown, not absent physical contact or flight.
  A point or line is only that geometry, not a support polygon.
  Authored support: declared world footfall schedule and actual weighted
  fixed near-floor material patches. Convex hull distance in XZ is
  diagnostic geometry, not pressure or contact wrench.
- Positional COM proxy (ours, **not human mass, COM, COP or force**):
  .20 pelvis; .25 trunk midpoint (hips/neck); .10 head; .08 each thigh
  midpoint; .05 each shank; .015 each heel/toe midpoint; .04 each
  upper-arm midpoint; .04 each forearm midpoint. Total 1. Same
  corresponding geometric definitions for raw source and authored body.
  No true mass properties are available for either subject.

## Actual quiet comparison: cause isolated before taking any step

| 31 original near-rest samples | Actual HOLD004 0–30 | Authored initial 0–30 |
|---|---:|---:|
| Horizontal root speed range | .00564–.01129 m/s | 0 |
| Pelvis Y median (morph-relative) | .903425 m | .858835 m |
| Pelvis Y span | .0188 mm | 0 |
| Left knee geometric median | .195° | 43.342° |
| Right knee geometric median | 4.093° | 43.514° |
| Left/right hip sagittal geometric median | −10.719° / −12.415° | +21.842° / +21.757° |
| Pelvis pitch median | 4.333° | 0 |
| Pelvis roll median | −.771° | 0 |
| Upper-arm sagittal span L/R | .427° / .587° | 0 / 0 |

The severe knee bend is already present during **stationary rest**, before
any source-speed or gait-phase mismatch could explain it. Source quiet
support labels are still not force-defined: all 31 supply only the right
two unanimous point markers (one line; left unknown), so no actual source
support area or force/COM relation can be certified.

### One causal geometric witness, not posture correction

The authored input explicitly lowers the pelvis by .05 m relative to its
neutral floor reference and then keeps it constant. At the existing initial
actual hip/ankle positions and exact segment lengths, the knee bend is
predetermined by the law of cosines. Keep the same ankle goals/anchors,
relative rest hip, bone lengths and XZ; calculate *only* what the
initial geometry would imply if that one 50 mm lowering were absent.
No new IK, pose, floor or time acceptance is attempted.

| Initial geometry | L current | L without lowering | R current | R without lowering |
|---|---:|---:|---:|---:|
| Hip–ankle distance | .743258 m | .793246 m | .744023 m | .794014 m |
| Total segment length | .799748 m | unchanged | .801045 m | unchanged |
| Extension margin | 56.49 mm | 6.50 mm | 57.02 mm | 7.03 mm |
| Geometric knee bend | 43.342° | 14.626° | 43.514° | 15.200° |

This isolates the **authored constant 50 mm pelvis lowering** as a major
cause of the visually deep crouch: at rest it alone accounts for roughly
28° excess knee geometry in each leg. The hypothetical remaining ~15°
is still not the source quiet knee; initial anchor positioning and actual
anatomical/rig geometry also matter. The witness is not a proposed final
pelvis height, actual IK feasibility, clinical posture instruction or
permission to loosen a gate. A later experiment must check support
transfers, pelvis vertical/lateral trajectory and all existing constraints.

## Unmatched movement evidence (context, not equal-speed score)

| Actual geometry | HOLD004 2859–3003, 1.2s | Authored 0–240, 2s |
|---|---:|---:|
| Knee median L/R | 8.51° / 7.78° | 43.34° / 39.84° |
| Knee L range | .05–66.57° | 39.98–54.31° |
| Knee R range | .15–65.47° | 24.79–43.53° |
| Pelvis vertical span | 35.82 mm | 0 |
| Cross-chord sway span | 52.60 mm | 0 |
| Pelvis yaw span | 13.61° | 0 |
| Pelvis pitch range | 3.05–6.39° | 0 |
| Pelvis roll range | −5.27–5.99° | 0 |
| Heel/toe pitch L range | −69.25–26.61° | essentially .541° fixed |
| Heel/toe pitch R range | −56.28–22.31° | essentially .008° fixed |
| Upper arm sagittal span L/R | 23.19° / 26.26° | essentially 0 / 0 |
| Arm correlation with ipsilateral thigh L/R | −.979 / −.935 | undefined (static) |
| Arm correlation with other thigh L/R | +.971 / +.902 | undefined (static) |

Source is faster and has contact/marker ambiguity; these are evidence of
missing coordination, not values to transplant at arbitrary times. The
actual source cycle supplies 98 unknown ticks and 47 right single-point
unanimous marker ticks, **zero** nonzero-area geometric support hulls.
Distance to those sparse points cannot establish physical balance or be
equated to an authored patch hull.

The authored step has 145 double and 96 right-support samples. The
explicit positional COM proxy falls inside the actual material convex hull
at all 145 double-support samples, and outside at all 96 right-support
samples, distances 93.97–112.75 mm (median 101.77 mm). This does not prove
falling because dynamics, force and actual body mass are unknown. It
does expose the fixed centerline/lack of weight transfer geometrically.

Disjoint actual one-interval speed bins, source004 whole file vs authored
whole step; values are median unsigned knee geometry only. These samples
are not paired gait phases and may include turning/standing.

| Horizontal speed bin m/s | Source / ours sample count | Source L / R | Ours L / R |
|---|---:|---:|---:|
| [0,.05) | 348 / 84 | 4.00° / 3.98° | 43.34° / 34.41° |
| [.05,.15) | 339 / 48 | 11.53° / 5.85° | 44.05° / 36.19° |
| [.15,.25] | 322 / 108 | 7.89° / 7.52° | 43.05° / 39.91° |

Full proxy/hip/foot/arm and support distributions are reproducible via
the scalar diagnostic; no raw capture or posed meshes exported.

## Reproduction and hold

```
python -B tests/diagnose_gait_cause.py ORIGINAL_HOLD_004 OLD_VERIFIED_GNM OFFICIAL_GNM_BODY_NPZ
```

Existing official source local PYTHONPATH as before. Four asset-independent
numerical tests passed; actual run 29.23s, no writes, network or new
dependency. The prior scoped authored numeric pass remains pass; the
visual/dynamic gait and full wardrobe adoption remain HOLD. Independent
existing cloth old 11-case group was verified; subsequent groups and
candidate wardrobe checks are still executing separately, not asserted
passed by this diagnostic.

Worst faults: (1) fixed pelvis lowering/deep knee even at stand, (2)
unresolved physical support transfer and centerline vs actual pelvis
sway, (3) flat feet and static arms/pelvis orientations; true toe ROM,
official helper rig and actual synchronization remain separate research.
No adopted actor, main, paid service, raw BVH, mesh or image publication.
