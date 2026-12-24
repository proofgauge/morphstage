# Right observed heel-off: actual constrained partial fit

Independent continuation of `039839fc0b7bd7ac40bd31db720021aab3f640fd`.
Original right flat hypothesis on source 004 2933–2971, 39 samples
(.316654 s) failed 14 exact reach samples. The actual solved source
pitch increases +6.385998→+10.881129 degrees, estimated heel rises
-.234→+11.182 mm, estimated toe stays within -1.550…+.615 mm (source
morphology-scaled estimated floor). This is evidence of heel-off
kinematics, not a measured ground reaction. All source/pack provenance,
licenses, original sample clock and limitations in
[original fit](hold-constrained-retarget.md) and [bilateral check](hold-bilateral-support.md)
unchanged. No new data/download, no main or production edit.

Use actual measured sagittal pitch relative to the same fixed world
yaw, source estimated toe median as a simulated fixed horizontal
station. Initial actual target lowest vertex at that orientation:
toe-base skin weight **1.0**. Keep that exact material point as one
fixed world pivot at floor, derive pre-FK ankle goal
`A(t)=anchor-R(t)(q-A_bind)` with actual foot geometry. No arbitrary
ankle elevation or post-skin position correction. No material ID
switch through this interval. Neutral target toe joint still has no
ROM/true articulation. Measured source yaw/roll are not silently
claimed reproduced; actual global foot orientation departure max 7.646°.
Actual rigid sole envelope min −1.74e-17…+1.04e-17 m across this
support segment. Apply the same constrained geometry knee, existing
hip/ankle ROM, fixed source root/clock and actual weighted LBS gates.

Additional near-floor surface **diagnostic**, not force/contact area:
actual target triangular faces all within 4mm of the floor and
inside the existing foot mask, with toe semantic subset all three
skin vertices toe-base weight≥.8. Also measure both stance and
swing ankle third-difference relative to their source paths.
No existing numeric contact thresholds changed. New stricter local
frame hook requires both source-relative jerk guards ≤1.15.

## Actual right measurement, authentic source and target

Flat candidate: right reach/ROM25/39 (14 rejected), no LBS.
Measured-pitch rigid pivot: pelvis and both sides 39/39 exact
analytical reach and recorded ROM; actual 5 contact gates pass.
However stance ankle third-difference becomes 193.747 vs source
149.819 m/s³ (1.2932), so reject that candidate's smooth-motion
guard; no demo callback.

One bounded source-angle fitting comparison uses the same source
sample times, exact first/last pitch, unchanged observed range and
fixed actual material pivot. Solve the interior strictly convex
source-deviation / second-/third-difference objective at .05 s
scale, no clipping or phase shift; reject if range left.
Max source pitch departure only .262084°. All constraints and
actual weighted measurements repeated.

| Actual scalar | exact measured pitch | source-relative fitted pitch |
| --- | ---: | ---: |
| Real pelvis and both legs reach/ROM | 39/39 each | 39/39 each |
| Real weighted fixed point anchor max, m | 5.53046e-8 | 5.53046e-8 |
| Fixed point slip max, m/s | 1.01156e-5 | 7.99712e-6 |
| Lowest fixed point abs gap, m | 1.96695e-9 | 1.96695e-9 |
| Right actual sole floor range, m | ±1.86265e-9 | ±1.86265e-9 |
| Left actual sole floor range, m | .000821954… .049720205 | same |
| Actual near-floor triangles | 80–119 | 80–119 |
| Actual toe-semantic near-floor surface area, m² | .000983702… .001469918 | .000983702… .001469917 |
| Actual five limited support/floor gates | 5/5 | 5/5 |
| Source-relative swing ankle jerk | 1.000000000000508 | 1.000000000000508 |
| Source stance ankle max third difference, m/s³ | 149.819492 | same |
| Target stance ankle max third difference, m/s³ | 193.746755 | .750517 |
| Target/source stance ankle jerk ratio | 1.293201 (FAIL) | .00500948 (PASS) |
| Target/source stance ankle XYZ departure max, m | .062902095 | .062871919 |
| Target stance ankle peak speed, m/s | .079640607 | .069182447 |
| Source stance ankle peak speed, m/s | .051609856 | .051609856 |

Target foot global orientation departure remains at most 7.646°.
Fitted local angle source RMS hip/knee/ankle degrees right
12.6976/21.1643/23.9093; left 8.7585/5.7479/11.4246. Right knee
17.3181…33.7156°. Exact bone lengths, fixed source pelvis, timing,
original scaled stride and right-swing (left leg) ankle XYZ unchanged;
support ankle morphology-relative departure still ~62.9 mm, unlike
exact source performance. One fixed lowest vertex rather than 153
fixed flat patch points, so no claim equivalent flat support footprint.

**Partial contact+local continuity numeric pass for fitted right
hypothesis. No natural whole-cycle gait, clinical contact transfer,
source GRF, phase transitions, full body/garments or production
integration.** Differences in source ankle station and source
orientation are reported, not hidden. Native toe articulation
unresolved. Full cycle still HOLD. Do not stitch this interval into
the left demo as if transition solved.

Private local explicit reproduction:

```sh
python -B -m pytest -p no:cacheprovider tests/test_constrained_retarget_prototype.py -q
python -B tests/diagnose_hold_constrained_retarget.py --support right --mode observed_right_pitch /private/local/Walk_Random_Take_004.bvh /private/local/verified_gnm_pack
python -B tests/diagnose_hold_constrained_retarget.py --support right --mode fitted_right_pitch /private/local/Walk_Random_Take_004.bvh /private/local/verified_gnm_pack
```

RO direct exact 13/13 synthetic assertions passed (not formal pytest).
RO exact actual diagnostics both evaluated at all source sample
times. No raw poses, recordings, geometry or pictures written.
