# Whole reference cycle: rigid rolling geometry and continuous ROM denial

Independent candidate based on right partial fit
`94f915a7c3ee52a5f45d9b0b37c1aacc1a14149a`. Local authentic source
HOLD 004 and verified official neutral GNM Body4.0 pack same pinned
identities, licenses and source calibration as [earlier report](hold-constrained-retarget.md).
No new raw source, download, dependency, main or production actor.
No scientific source contact/GRF is available.

## Source-clock support hypotheses and exact rolling geometry

Actual original source sample range 2859–3003 inclusive, 145
samples, dt=.008333 s, span 1.199952 s, morphology-relative source
pelvis displacement 1.241079890m. Source pelvic XYZ and local
rotation unchanged. Target real geometry lengths/ROM unchanged.
Observed source candidate contact onsets previous right2793,
left2859, right2929, left3003. Source conservative kinematic contacts
have no simultaneous observed candidate support and substantial gaps;
they cannot establish real walking contacts.

For **one explicitly simulated support schedule only**, propose
12 original-sample ticks (.099996 s) of double support after the
next candidate onset. Active inclusive intervals previous R2793–2871,
L2859–2941, R2929–3015; new L3003–3004 initializes final sample.
Do not search alternative DS durations to make the sequence pass.
Within whole-cycle range, single support118 samples, double27,
unresolved0 under this hypothesis. These are not measured phases.
In particular source moderate left estimated toe support ends
2919, while simulated left extends to2941.

For each support event derive constant yaw from measured estimated
heel-toe direction at onset. Actual mapped source sagittal pitch
sets orientation, yaw/roll components not automatically copied.
Actual neutral rigid target foot sagittal convex hull (material
vertices, unique projected coordinates) gives support envelope.
Each lower-hull pair change angle solves
`dy*cos(alpha)-dz*sin(alpha)=0`. At onset the actual lowest material
vertex must be a declared heel or toe-semantic point, anchored to
the corresponding estimated source marker XZ and existing floor.
For each angular subinterval between all hull-vertex equal-height
events, rotate exactly about the current actual material point:
`A_next = A_prev + (R_prev - R_next) q_pivot`.
Switch at a common-height boundary only, not by shifting to a
closest point each requested frame. The actual full rigid foot
lowest plane and fixed material point invariance are rechecked
at every subinterval endpoint. No toe articulation or force claim.
Angle-subdivision-independent and reverse path pure controls.

Actual four event initial pivots all toe-base weight1.0, not
observed heel strike! Rigid model cannot establish natural full
heel-to-toe rolling or elastic foot behavior. Measured pitch ranges
degrees previous R4.751–71.336, L5.642–75.379, R5.226–53.047,
new L7.848–8.237. Actual yaw/roll-omitted foot orientation max
departures respectively 16.705°,25.587°,24.929°,6.503°.
Sagittal hull sizes32/27/32/27, pivot switches6/6/5/0.
Rigid floor error ≤9.37e-17m, fixed subsegment anchor error
≤2.22e-16m. These are actual target rigid geometry transition
invariants, **not weighted skin or physically simulated gait**.

## Actual entire-cycle constraint scan, strict NO-GO

At each of all 145 original samples use the exact analytic
two-segment geometry hinge and original 1° finite twist search.
Non-support ankle XYZ and orientation use original scaled source
references, support uses exact rolling target transform. Same
source-preference orientation fit; no dropping frames, no ROM
relaxation, no root shift, no toe-angle invention.

| Actual kinematic constraints | left | right |
|---|---:|---:|
| Analytic hip-knee-ankle exact reach |145/145|145/145|
| Hip/ankle ROM with geometry knee |144/145|145/145|
| Hypothetical stance reach|84/84|88/88|
| Hypothetical stance ROM|83/84|88/88|
| Hypothetical swing ROM|61/61|57/57|

Pelvis ROM145/145. Only original source index **2941**, last
hypothetical extended left support sample, failed. Do not discard
it or silently change the synthetic support timing. The entire
candidate remains NO-GO. No complete actual weighted LBS/contact
evaluation, no body motion, no visual output.

### Continuous twist audit of that exact rejected frame

Determine whether the 1 degree lattice missed a narrow feasible
twist. Given the exact reach, unique knee flex25.728838°.
For fixed hip-to-ankle correspondence, hip rotation and compensating
ankle local rotation have matrix coefficients in
`a+b*cos(t)+c*sin(t)`. Existing hip/ankle SIGN and principal
Euler ROM (each flex/roll arc length <pi, yaw excludes singularity)
are twelve linear trigonometric inequalities. Flex/roll atan2
arc uses two halfplanes; yaw bound uses monotonic sin on the
principal branch. Split the full twist circle at every analytic zero,
intersect all inequalities, check all interval midpoint/boundary
candidates through the unchanged exact ROM decoder. Numerical
root tie tolerance is not acceptance; all reconstructed accepted
matrices must pass actual decoder.

Result at2941: **0 continuous trigonometric feasible intervals,
0 exact decoder candidates**, not a coarse grid miss.
Independent full 0.01° dense diagnostic nearest maximum ROM
violation2.04526476°; at that test angle left_leg flex violates
2.04526476° and left_foot flex .62608528°. Do not relax either.
This proves no solution in the declared exact rigid rolling / fixed
root / support station / foot orientation 1D twist constraint
representation, not general impossibility of human gait,
different independently justified support timing, explicit
source-relative angle fitting or true toe articulation.
Actual source contact uncertainty and very high rigid terminal
pitch are explicit.

## Verification and limits

RO direct exact new pure8/8 (not formal pytest) including proper
2-event support switches, subdivision/reverse invariants, stationary
angle, invalid input rejection, narrow sub-lattice trig feasible arc
and exact semantic decoder. Actual fixed whole source/target numeric
scan plus continuous ROM analysis above. Existing short left and
right constrained actual fits preserved. No source motion data
or derived target arrays stored or emitted.

```sh
python -B -m pytest -p no:cacheprovider tests/test_rigid_sagittal_roll_prototype.py tests/test_constrained_retarget_prototype.py -q
python -B tests/diagnose_hold_cycle_geometry.py /private/local/Walk_Random_Take_004.bvh /private/local/verified_gnm_pack
```

All-gait **HOLD**. No actual whole-cycle weighted contact, floor,
swing, supported transition timing, periodicity, upper-body posture,
toe articulation, dynamics, collisions, clothing or visual quality
claim. A future alternative must keep this failed hypothesis and
evaluate the target physics honestly, not declare frame144/145 a
pass or stitch independent visual intervals.
