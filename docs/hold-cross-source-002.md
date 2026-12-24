# Independent actual source Take 002: fixed-contact succeeds, jerk fails

**Generalization audit HOLD**, not a new accepted gait. Take 002 was chosen
before this audit because existing independent source screening had forward
windows (52), whereas 007 had none under that selector. We did not choose
between trials based on successful target IK results. No source 007 retest
or additional acquisition, no curve-condition search, no source time/pose
or target ROM/gate adjustment, no production route/main changes. Prior
004 and previous curvature results remain limited, including the earlier
left extension and R=.5 moving-tangent failures.

Source read 2026-12-25 JST: RAI Institute/Boston Dynamics,
[HOLD original human 100% Take 002](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale/Walk_Random_Take_002.bvh),
[CC BY 4.0](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/LICENSE).
Existing exact 3,113,381-byte source SHA-256
4b8c308a98816e31fca3b735d1c027b15e318b355d48d547dcc8e0c0762cbc9f.
Same verified GNM Body 4.0 source weights SHA-256 as previous 004,
same neutral identity, anatomy-relative native scaling and joint/sole
conventions. No data/pose arrays, captures, video/images, new downloads,
dependencies or paid service. Upper body remains neutral, not full
source actor motion.

## 1. Marker uncertainty, before target solve

Use the exact existing twelve-condition ensemble (official Z=0 and
quiet estimate; 3 height thresholds × 2 speed thresholds; centered
native-source speeds relative to leg length). No condition substituted.
The prior best geometric window's repeat 2200–2294–2349 (150 samples)
has **zero unanimous markers among all 150**, and **24 samples with
no marker passing any condition**. Primary strongest cycle cannot
yield a high-confidence marker stance label. This remains a separate
HOLD, not flight or physical lack of support.

For the bounded independent feasibility comparison, inspect all 52
already defined geometric windows without solving any target pose. Require
a *complete* original unanimous marker run inside the window, minimum
.06 s elapsed (the existing source candidate run-duration rule), never cut
a run to make it feasible. Twelve windows contain an eligible portion;
ten contain a complete run. Rank those ten with the exact previous
source geometry ranking (highest chord/arc, then highest median forward
alignment, then earliest source start); within the first window rank
complete runs by longest original duration then earliest start/marker
index. There is **one** selection, before any target IK:
window 546–691 (chord/arc .994833464, median alignment .997910081,
heading span 4.15617°), right estimated toe complete **609–643**,
35 observed samples / .283322 s. All 35 meet all 12 marker conditions.
This is not measured GRF, ground pressure or a verified contact point.
The opposing foot's support remains unclassified, not inferred flight.

Initial stationary calibration 0–211, native estimated floor
+.001762308; source length units remain unconfirmed. Toe sagittal
pure-X source rotations again satisfy the same matrix oracle on both
sides (<1e-15 residual), and the official target-basis mapping residual
is <3.23e-7. Target true toe ROM remains absent.

## 2. One predeclared world-fixed material-point hypothesis

Use the original source frame mapping, calibrated source root and
actual target bind geometry. Fixed road heading obtained from the
preselected geometry window's actual source chord. The accepted straight
PR19 fixture provides a **constant** SE(2) placement at its first
landing station, as in the prior 004 world-place result; no planner
clock or abstract sole-center synchronization. Original root trajectory
horizontal arc 302.055043 mm maps to 302.055043 mm (numeric residual
1.11e-16 m), original root height/time untouched.

For the right foot in this one complete run, use the same source full
mapped ankle rotations and source leaf toe map. Choose the first lowest
material point of the original geometry seed (real toe influence and
actual foot surface with other influences rigid only for ankle-target
initialization); choose its horizontal station from first predicted foot
position; place station on the unchanged .012 m staging floor. Keep that
material ID and world station for all 35 ticks. The seed finds exactly
one material point among 1,431 that meets both existing floor bands
throughout, and that point is the first lowest, toe influence .65237.
Other foot follows the original mapped source ankle directly, with no
contact constraint or label. Apply the same existing bilateral anatomical
hinge, finite exact reach/twist and deterministic continuous selection,
same rated pelvis/leg ROM, correctives, full actual skin weights and
previous contact and jerk checks. No post-skin translation, extra lift,
temporal smoothing, anchor re-selection, ROM widening or post-failure
tuning attempted.

## 3. Actual 35-frame source 002 result

| Metric | Unclassified left | Modeled right bearing |
| --- | ---: | ---: |
| Analytic reach + existing leg ROM | 35/35 | 35/35 |
| Real fixed point station residual | — | 37.389 nm |
| Real fixed point horizontal slip | — | 0.007373 mm/s |
| Real fixed point floor gap | — | 6.624 nm |
| Actual weighted foot minimum range | +3.766…54.256 mm | −3.725…+6.519 nm |
| Max source ankle position departure | ~0 (numeric) | 8.701 mm |
| Source / target ankle third difference (m/s³) | 2218.478 / 2218.478 | 349.918 / **504.612** |
| Existing ratio guard ≤1.15 | 1.000000 pass | **1.442086 fail** |

Pelvis rated ROM passes all 35; preserved bilateral bone lengths including
foot-to-toe max residual 3.89e-16 m. Observed foot orientation departure
<3.63e-6°. All four original point/stance floor gates and both-foot
nonpenetration pass. The selected complete run nevertheless **fails** the
supporting ankle temporal jerk check (peak stencil ending at 643;
both source and target peak there). That result disproves automatically
generalizing the existing fixed-point direct-orientation solution's
temporal acceptance from source 004. It does not disprove geometric
reach/contact feasibility, all possible retarget methods, true physiological
motion or the independently accepted route-only planner.

Do not hide the failure by comparing to another trial's larger jerk,
smoothing the source, moving the station, selecting a shorter set of
frames or trying another one of the 10 windows. The pre-fixed independent
comparison remains numerically unaccepted.

Worst three remaining issues: (1) real supporting ankle temporal continuity
fails on a distinct actual source even as its material contact holds;
(2) strongest 002 cycle has no robust marker evidence and source/target
toe ROM/physical contact remain unresolved; (3) no full stride, source
upper-body movement, cloth/whole-body appearance or independent visual
acceptance.

Five invented source-selection cases were exercised in memory. Original
002/verified GNM actual 35-frame solve and both weighted surfaces were
checked with the exact previous measurement helper; only its sample-origin
argument is generalized (004 default unchanged, no gate altered).

```sh
python -B -m pytest -q tests/test_hold_cross_source_support.py
python -B tests/diagnose_hold_cross_source_support.py /local/Walk_Random_Take_002.bvh /local/verified_gnm
```
