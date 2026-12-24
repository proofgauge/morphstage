# Authored one-step lateral pelvis transfer: HOLD (2026-12-25 JST)

**Do not merge.** One kinematic hypothesis, not a natural gait, body
balance simulation or a captured person's motion. No changes to main,
route planner, source HOLD/BVH, support labels, ankles or ankle targets,
clock, upper body, knee corrective scope, IK tolerances, foot orientations
or rated ROM. The baseline is exact private geometry entry research
`a30de87a862d69a74898777f7fd20c189df37942`. This branch is not a rebase
onto production main: the independently accepted scoped knee fix on
main `6413c02fa7c0965f87d2a03e722037fe7ba79347` remains untouched.
Both tests rebuild the exact old verified runtime's knee corrections and
use the previous hardened scope, not a newly generated motion asset.

## Motivation and reference

The fixed-camera private actual GNM full-body comparison (ticks 0, 120,
170, 240 viewed on 2026-12-25 JST) shows less squat than the previous
50 mm uniform lowering, but the neutral arm spread remains, the right
foot stays flat, the body does not visibly transfer sideways before
lifting the left foot, and the final pose remains staggered. This is
not an accepted natural first step.

Honeine et al., 2016, *The Neuro-Mechanical Processes That Underlie
Goal-Directed Medio-Lateral APA during Gait Initiation*, Frontiers in
Human Neuroscience 10:445, DOI 10.3389/fnhum.2016.00445.
https://www.frontiersin.org/journals/human-neuroscience/articles/10.3389/fnhum.2016.00445/full
(read publisher study, 2026-12-25 JST). Fourteen adults initiated
self-paced gait at three stance widths; the study used optical motion,
force-platform and EMG measurements. Prior to swing-foot lift, lateral
pressure displacement and body mass motion in opposite directions were
observed; hip-abductor and stance-knee strategies varied. That motivates
studying a pre-lift lateral transfer; it does **not** validate our
amplitude, timeline, static support test, proxy mass distribution or
whole-body pose. No article data, figures, photos or code copied.

## One prespecified geometric intervention

Use the same independent two-second authored plan: distance 0.25 m,
world route +Z, existing initial and terminal 0.25 s stops, left lift
0.95 s and land 1.75 s, right immutable reference X=-0.10 m. Only add
a pelvis lateral DOF relative to the unchanged route's centerline:
for t<=0.25, 0; from .25 to .95 use -0.10 m times the quintic
`10u³−15u⁴+6u⁵`; for t>=.95, hold -0.10 m. This is **ours**, the
amplitude comes from the existing anchor, no force or anatomical
calibration. The lateral polynomial has zero first and second derivative
at both boundaries. Do not recenter the pelvis after landing: 0.10 m
recenter within the remaining 0.25 s would require average lateral speed
0.4 m/s, faster than the original route's 0.25 m/s nominal top speed.
The new final pelvis X is explicitly -0.10 m, not the original endpoint.
No claim the pelvis is still following the exact physical XZ path.

Use the same reach-height soft minimum and reserve (1 mm each), with
the continuous horizontal bound updated for X in [-.10,0]; no alter
ankle goals. Same analytic hinge solver fixed zero twist, no search
over variants, no speed clipping or post-fit position adjustment.

## Actual weighted results: old -> one candidate

Verified old GNM runtime, official Body 4.0 source revision
`69a73d4e70c0daacdb2af9e71cc8e52260868781`, frozen official weight
SHA256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`;
37,105 vertices, 64 control joints. Same actual neutral mesh and scoped
knee corrective arrays as earlier private body comparison. Only aggregate
metrics printed: no captured/derived body pose arrays, raw mesh, weights,
image or video committed.

| Metric (SI unless noted) | Original reachable height / zero twist | Lateral DOF |
|---|---:|---:|
| Full numeric gate / frames | pass / 241 | pass / 241 |
| Zero-twist/ROM/reach rejected left/right samples | 0/0 | 0/0 |
| Continuous lower reach margin certificate | .522218 | .513756 |
| Sampled height range | .877352–.913849 | .872426–.913808 |
| Max bone length residual | 1.665e-16 | 1.110e-16 |
| Max actual floor error in stance | 1.863e-9 | 1.863e-9 |
| Max immutable patch residual | 3.040e-8 | 3.040e-8 |
| Max patch horizontal slip | 3.576e-6 | 3.576e-6 |
| Left ankle jerk ratio | 1.0000000000215 | .9999999999917 |
| End standing phase reported pelvis speed | 0 | 0 |
| Actual pelvis horizontal peak speed | .250000 | .325745 |
| Full root third difference peak, m/s³ | 31.4727 | 110.3188 |
| Left knee local angular jerk, deg/s³ | 50,022.35 | 228,656.22 |
| Right knee local angular jerk, deg/s³ | 56,866.66 | 253,024.11 |
| Right-only support X-axis proxy gap max | .089376 | .003945 |
| Right-only support Z-axis proxy gap max | .036353 | .035989 |
| Right-only support geometric hull proxy distance max | .110693 | .042759 |
| Right-only support proxy in nonzero-area hull | 0/96 | 0/96 |
| All support ticks proxy inside hull | 145/241 | 145/241 |

All contact labels and route station Z remain exact. Actual paired ankle
position difference <=3.369e-16 m, weighted support patch difference
<=2.981e-8 m, upper-body relative-to-pelvis difference <=2.221e-16 m.
The new lateral component peaks at .267756 m/s; original planner speed
limits are not asserted for the displaced body's physical path. The
right near-floor patch in both variants remains stationary; the left
swing follows the identical goals. Root patch-bbox outside count
96→49 differs from the positional proxy's hull result. The latter
weights are explicit ours, not subject segment masses, true COM, COP,
pressure, or force. Static projection into a hull is not a valid sole
criterion for dynamic gait.

## Verdict and three worst remaining faults (worst first)

1. Serious dynamic regression: both local knee angular third differences
   increase >4x and full root third-difference peak increases 3.5x.
   Geometric reach and anchor tests do not prevent these abrupt changes.
   No joint torque or dynamic realism claim. Do not tune new thresholds
   to bless this result.
2. The lateral target reduces proxy error substantially, but the proxy
   is still outside the nonzero-area right hull throughout 96 single
   support ticks. Residual AP gap alone reaches 35.99 mm. No force
   instruments, mass model, trunk counter-motion, or moving support.
3. Arms remain neutral and rear foot remains rigidly flat; the terminal
   stagger and separate pelvis endpoint remain. No visual acceptance,
   rear-foot push-off, natural arm swing or walk/run production adoption.

This is a useful failed narrow intervention, not a score improvement.
A load-aware path should ultimately coordinate pelvis and trunk, support
phase/sagittal placement and a measured or validated pressure/contact
model rather than forcibly centering a static proxy inside the foot.
Study of the angular-jerk cause may be useful before another hypothesis.
Do not compensate with arbitrary post-filtering or new clamps. No
automatic main integration.

## Reproduction

In a local authorized runtime, with source code of official GNM already
prepared under its published license:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=OFFICIAL_SOURCE python -B tests/diagnose_authored_lateral_transfer.py VERIFIED_OLD_RUNTIME OFFICIAL_GNM_WEIGHTS
python -m pytest -q tests/test_authored_one_step_diagnostic.py tests/test_authored_lateral_transfer.py
```

2026-12-25 JST: actual old and new numerical 241-tick runs completed
(exit 0), and 7 data-free source contract tests invoked directly
successfully in an exact in-memory source overlay (read-only workspace).
No new network/assets/packages, no new renders, no paid work. Approx.
several minutes of CPU and about 10 minutes research/validation/writing;
not a production CI run. This branch is source-only.
