# Source 002 temporal failure: vector and skin decomposition, no correction

The [independent actual Take 002 audit](hold-cross-source-002.md),
[aae0df13](https://github.com/proofgauge/morphstage/commit/aae0df13406c8c036beba8795a8547e157ab3c2b),
selected the entire 35-tick right estimated toe run 609–643 before target
solve. Its fixed material point and weighted floor checks passed but
supporting ankle source-relative jerk ratio 1.442086 exceeded 1.15.
This diagnostic re-runs that exact attempt and verifies the original
failure and original max third differences numerically. **No change**
to sample, support material point, station, original source rotations,
root/clock, target ankle goal, deterministic IK objective, weights,
existing ROM, or any check. No alternative source/interval or tuning.

Source read 2026-12-25 JST: RAI Institute/Boston Dynamics
[HOLD original Take 002](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale/Walk_Random_Take_002.bvh),
[CC BY 4.0](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/LICENSE).
Same exact SHA-256 and neutral verified GNM export; only aggregate
finite-difference diagnostics committed. Source contact force, pressure,
toe clinical ROM, and actual between-sample uncertainty unmeasured.
No raw data, poses, meshes, image, render, download, dependency or cost.
Upper skeleton neutral, not the source person's full-body movement.

## 1. At the same peak stencil, exact vector identities

Let source ankle position S_i, target ankle goal G_i, world fixed station
A, target bind material point p, ankle bind f, toe bind t, mapped source
full ankle rotation R_i, mapped source toe local rotation D_i and actual
toe weight w=.652370. The existing geometry seed defines:

    Q_i = R_i (p-f) + w R_i (D_i-I)(p-t)
    G_i = A - Q_i
    correction_i = G_i - S_i
    J_i(x) = Delta^3 x_i / dt^3, dt=.008333 seconds

These identities are checked against the original exact goals (max
position residual 1.12e-16 m, derivative identities residual 4.73e-10
m/s³). The original source point-to-ankle bind lever 164.125 mm, actual
rotated lever up to166.408 mm; point-to-toe bind lever33.705 mm.
The toe term contains both R and D; it is a direct additive geometric
term, **not** an independent physiological cause.

At the actual common peak stencil ending **643**:

| Contribution | X | Y (vertical) | Z | Vector norm (m/s³) |
| --- | ---: | ---: | ---: | ---: |
| Original source ankle | −211.765 | 57.704 | 272.523 | 349.918 |
| Additional fixed station correction | −106.340 | 235.230 | −12.461 | 258.451 |
| **Fixed target sum** | −318.106 | 292.934 | 260.062 | **504.612** |
| Negative rigid ankle-rotation lever term | −325.221 | 289.834 | 279.429 | 517.545 |
| Negative toe-articulation term | 7.116 | 3.100 | −19.367 | 20.865 |

Source/correction vector alignment cosine +.361546; their vector
resultant 504.612 rather than the scalar sum of the maxima. The vertical
component grows 57.704→292.934; correction vertical component 235.230.
Rigid/leaf terms align negatively (cos −.632281), so the toe term partly
cancels the substantially larger rigid-rotation term at the failure
stencil. The toe term's own norm peaks27.146 at 636, not643.
The original 1.15 guard corresponds to 402.406 m/s³; target exceeds it by
about 102.21 m/s³. The diagnostic does not change that guard.

The observed mapped world foot rotation increments have sampled maximum
geodesic rate 166.559°/s, rate first difference 3413.570°/s², rate second
difference 215584.343°/s³ (stencils ending643). Mapped toe local rotation
maximum rate157.674°/s (643), first difference2612.369°/s² and second
difference231234.147°/s³ (636). These are finite derivatives of rotation
increments via SO(3) matrix log; not direct angular accelerometer
measurements or clinical jerk limits.

## 2. Exact same IK path and actual weighted skin

The actual IK ankle target reproduces the original fixed position goal
and its jerk, 504.6121874 m/s³, with goal-residual third difference
5.94e-9 m/s³. Thus the original ankle-position temporal failure comes
from the fixed station requirement combined with mapped observed rotations,
not numerical failure to solve the specified ankle goal.

The actual weighted right surface's lowest material ID is the SAME
selected vertex in **35/35** samples, no ID change; its clearance above
the actual minimum is always zero. Its actual world station residual
37.389 nm and floor −3.621…+6.624 nm. The third difference of its
tiny station residual is at most .413 m/s³ (high-frequency numeric
diagnostic, not measured force). Skin minimum was never used to generate
a revised ankle goal. Therefore neither moving/reselecting a support
point nor skinning-induced correction explains the reported 504.6 m/s³.

Separate local joint angular dynamics do show an independent risk.
SO(3) local increment-vector rates and their first differences for this
exact deterministic solution compared with the original mapped source
local preferences (not measured clinical joint angles):

| Joint | Source→actual max sampled rate (deg/s) | Source→actual max rate first difference (deg/s²) |
| --- | ---: | ---: |
| Left hip | 130.223→141.450 | 4143.104→14700.306 |
| Left knee | 442.542→305.931 | 8282.103→5858.969 |
| Left ankle | 172.601→210.302 | 10335.552→13649.355 |
| Right hip | 96.908→107.272 | 3375.450→14188.846 |
| Right knee | 153.234→58.026 | 4241.139→1880.774 |
| Right ankle | 81.068→101.079 | 3313.642→14293.002 |

Most notably, source-preference → actual local rate first difference
increases ~4.20× right hip and ~4.31× right ankle, peaks ending643;
on left hip ~3.55× and left ankle peak621. Actual local rate second
differences for right hip/ankle ~1.87e6/1.85e6°/s³. These new
diagnostics expose potential visible discontinuity/branch-selection
behavior even where ordinary ROM and ankle positional tests pass.
No clinical limit is invented and no new acceptance claimed.

## 3. Measurement uncertainty and what is missing

A third finite difference has stencil coefficients −1,+3,−3,+1,
so a bounded hypothetical per-tick position error epsilon can influence
its norm by up to 8 epsilon/dt³. At this fixed sample interval,
1 µm → 13.826 m/s³; 10 µm → 138.257 m/s³. Those are worst-case
mathematical sensitivity bounds, **not** evidence that optical source
noise is 1 or 10 µm or caused this failure. The source/dataset does not
provide true material-point contact forces or uncertainty of these
particular postprocessed estimated sole markers and rotations. No
biomechanically measured pressure distribution, anatomical toe axis/ROM
or direct time-resolved measurement of the target contact point exists.

One cannot decide whether the observed source rotation fluctuations
are real physiology, capture/solve noise, an incorrect fixed-point
support hypothesis, or morphology transfer error from this recording
alone. Further improvement design needs explicit uncertainty of
source marker positions/orientations, real contact evidence and
anatomical target toe limits; any future temporal regularization or
rolling/contact change must be a distinct measured candidate against
the same original clock/guard. Do not reduce jerk by silently smoothing
or changing the measured source, padding away the end sample, or
inventing a different support timing. This turn deliberately changes
nothing and preserves HOLD.

Five invented mathematical contracts exercised in memory; same actual
35 samples, same source rotations, same point, same fixed goal and same
original checker failure reproduced on the local CPU assets.

```sh
python -B -m pytest -q tests/test_hold_cross_source_jerk.py
python -B tests/diagnose_hold_cross_source_jerk.py /local/Walk_Random_Take_002.bvh /local/verified_gnm
```
