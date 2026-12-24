# Continuous candidate near left-to-right support: numeric HOLD

This is one continuous, finite 36-sample experiment, **not an accepted walk**.
It follows the [actual right-toe bearing benchmark](hold-toe-transition.md)
(31 frames, separate conditional pass). The full-cycle rigid and hypothetical
double-support no-go results are preserved. No scene, production solver,
root path, source time, target ROM, weight, check or use of physical forces
changed. No raw BVH, mesh, photo or pose array redistributed.

Source read 2026-12-25 JST: RAI Institute/Boston Dynamics
[HOLD Take 004, unmirrored original human 100% scale](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale/Walk_Random_Take_004.bvh),
[CC BY 4.0](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/LICENSE).
Same authenticated source and GNM Body 4.0 verified neutral export as
[reference comparison](hold-reference-comparison.md) and
[toe benchmark](hold-toe-transition.md), with the same hashes. CPU only,
no new dependencies or downloads. Source scale remains explicitly
anatomy-relative, not a claimed official physical unit.

## Evidence first, never direct contact labels

The prior twelve-condition classification rates each estimated sole marker,
rather than actual force/contact. For this exact cycle:

- Left: last heel evidence 2893; last toe evidence 2919. Left has
  no marker unanimous across all 12 conditions anywhere in the 145 ticks.
- 2920–2928: neither foot has *any* qualifying marker; unknown, not flight.
- Right: heel evidence starts 2929, unanimous only 2931–2934;
  2935–2940 ambiguous; toe unanimous 2941–2983. These are **marker** states,
  not a measured heel-strike-to-toe-off sequence.

In particular, during the right unanimous heel window the source toe
marker is actually 0.500–1.436 mm **below** the heel marker on
anatomy-relative target scale. The target preliminary articulated geometry
using source full ankle orientation similarly puts the posterior bind
quarter 15.936–16.773 mm above its foot minimum. It is not defensible to
force the modeled rear heel flat based solely on the word "heel".

## Exactly one conditional path

Prespecify 2913–2948 (36 ticks, 0.291655 s). The last seven left-associated
samples 2913–2919 are an explicitly ambiguous *modeled* bearing hypothesis,
and right 2929–2948 a different modeled bearing hypothesis. In each, choose
the first lowest point from the target's geometry seed and keep that
material ID unchanged. The seed deforms the toe's local geometry by its
observed canonical source rotation and actual skin influence, treating
other influences rigidly at the foot only for the purpose of choosing an
initial ankle goal. The left/right station comes from the predicted material
point at the first phase sample, not a claim that an optical marker is the
same material point.

Each ankle goal is source ankle plus the respective modeled station
residual blended with the quintic on the fixed gap endpoints 2919 and 2929.
No contact constraint in the nine unknown ticks. This interpolation still
has a hypothesized transition path; it is not measured physics. Keep the
direct observed full mapped ankle orientation (including measured pitch,
yaw and roll), actual bilateral mapped source leaf toe rotations, source
pelvis, joint length, clock and unchanged existing ROM. Solve **both leg
chains** at every tick and select continuous branches with the existing
solver. Then apply actual correctives and full skin weights to both feet.
No post-pose translation or floor clamping; never change the pivot identity
to obtain a pass.

The geometry-only all-material search predicts a left fixed point can
serve for all 7 samples, weight 0.88807 on its toe-base. For the right
20-sample hypothesis, it predicts **zero** of the 1,431 candidate material
points can meet the original two floor bands for all ticks, even with
arbitrary uniform vertical translation of the same geometry. The unique
best worst-error bound is 0.036515 mm, above the ±0.016021 mm tolerance.
Its chosen first point has 0.13104 toe influence and is not in the posterior
bind quarter. This provisional shape prediction needs the actual weights
below; it is not a proof for every possible coupled orientation.

## Actual GNM, all 36 frames solved but three important failures

| Metric | Left | Right |
| --- | ---: | ---: |
| Reach and existing leg ROM | 36/36 | 36/36 |
| Fixed point station error in conditional phase | 0.0000744 mm | 0.0001084 mm |
| Fixed point horizontal slip | 0.01599 mm/s | 0.01431 mm/s |
| Fixed point floor gap | 0.00000362 mm | 0.00000828 mm |
| Actual surface floor minimum (whole window) | −2.89693 mm | −0.07303 mm |
| Max source ankle position deviation | 6.271 mm | 8.260 mm |
| Max source foot orientation deviation | 0.00000363° | 0.00000270° |
| Source / target max third difference | 1834.060 / 1921.281 m/s³ | 2262.497 / 2617.323 m/s³ |
| Target/source third-difference ratio, guard ≤1.15 | 1.04756 pass | **1.15683 fail** |

Pelvis existing ROM passes 36/36; preserved chains including toe-base
segment lengths (max error 2.23e-16 m). Left four conditional support gates
pass across 2913–2919. Right three point-related gates pass while stance
surface floor gate fails 2947–2948. Left nonpenetration fails 2920–2926,
worst at 2925, **inside the evidence-unknown transition**. Right third
difference peaks at 2925 (4-sample stencil ending there) with the source
also peaking there; guard unchanged. Numerical third differences are
diagnostics, not measured physiological limits. This is a real failure
despite small right floor penetration and small jerk excess.

**Worst three remaining faults:** (1) the modeled transition penetrates
the actual floor in the unknown interval and fails temporal continuity
guard; (2) direct full source foot orientation and one fixed right bearing
point cannot keep the actual surface at the required floor for 20 ticks,
with likely anatomical support-label mismatch during the earlier phase;
(3) no measured GRF / toe clinical axis or ROM / inter-stride closure
or judged character motion. The full 36-frame joint solution is genuine
progress, not a visual or physical pass. Even a valid numeric transfer
would not establish true left/right contact in the unknown phase.

Reproduce offline with the same local sources:

```sh
python -B -m pytest -q tests/test_hold_support_transfer.py
python -B tests/diagnose_hold_support_transfer.py /local/Walk_Random_Take_004.bvh /local/verified_gnm
```

Nine invented contract cases were exercised in memory; exact actual CLI
was rerun with the local verified inputs. No rendered image or animation,
and no accepted human artist review.
