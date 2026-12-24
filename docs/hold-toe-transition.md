# Right heel-off: what the observed toe can and cannot establish

This is a local research instrument, not an actor control. No scene, default
pose, source clock, limits, weights or test thresholds changed. Do not adopt
an arbitrary toe range, infer double support, or silently zero a source angle.

**Source read 2026-12-25 JST:** RAI Institute and Boston Dynamics,
[HOLD Take 004, original human 100% scale](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale/Walk_Random_Take_004.bvh),
[CC BY 4.0](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/LICENSE).
Measurements below are new analyses of the unmodified, already-local source.
Source identity, size and hash are in [the reference registry](hold-reference-comparison.md).
GNM uses the previously verified local export from [Google GNM Body 4.0](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781);
see [notices](../THIRD_PARTY_NOTICES.md). No capture, mesh, pose arrays,
image, new download, additional package or runtime network request.

## Uncertainty is part of the contract

HOLD sole heel/toe channels are postprocessed kinematic estimates, not
measured ground reaction forces. A marker gets one vote for each combination
of (official floor 0, first stationary estimate), height (1%, 2%, 3% of source
leg length), speed (3%, 6% of source leg length per second). All must apply
to **the same marker at the same tick**. Speed uses centered source samples
of the original clip, not padded window ends. Zero votes means no evidence
under these tests; it does not mean flight. Intermediate votes are ambiguous.

The preserved Take 004 inclusive cycle 2859–3003 has 145 ticks. At 98, **no**
marker passes all 12 conditions. At 20, none pass even one: 2920–2928 and
2992–3002. All-12 counts by marker: left heel 0, left toe 0, right heel 4,
right toe 43. These counts cannot label 98 unsupported frames, nor uniquely
assign any pressure distribution or double-support duration.

## One fixed experiment, not a search over clips or poses

Use the same fitted-right-pitch baseline [94f915a](https://github.com/proofgauge/morphstage/commit/94f915a7c3ee52a5f45d9b0b37c1aacc1a14149a).
The new comparison is the prespecified right 2941–2971 subset, 31 samples
(0.249990 s). Its right-toe estimate passes all 12 tests at every sample;
heel rises 0.0098374 **native source units**, horizontal toe deviation from
the first sample at most 0.0017014, without asserting native units are metres.

Source rotations come from actual foot/toe FK with the neutral relative
orientation removed, not from copying the first Euler channel. The source
toe's explicit neutral End Site defines forward. The GNM toe is a leaf,
so as a declared hypothesis we take the centroid of the distal fifth of
bind vertices with toe weight at least .8 (80 of 400 per side), ranked
along horizontal ankle-to-toe. Together with projected pelvic left this
fixes a **proper** target geometry basis T; it is not a clinical axis.
With B the official bone orientation and A=BᵀT, compare T D Tᵀ with
B A D Aᵀ Bᵀ. Actual max element error <3.23e-7. No copied native-X,
guessed opposing left/right signs, nominal toe ROM or clamping. Canonical
source cycle signed rotations, degrees: left −52.11…−26.51, right
−46.05…−20.75; pure-X matrix residual <9e-16. The right test window is
−22.10…−20.75. Neither target toe has a declared range in the rig.

## Actual weighted target: negative result

We preserve the old material pivot (selected once in the original 39-frame
baseline), ankle orientations/positions, correctives, root and clock.
Change **only the right leaf rotation**; run the same real foot skin weights
and actual material point through CPU LBS again. No point reassignment.

| Same 31 ticks | Neutral toe control | Absolute source-angle hypothesis |
|---|---:|---:|
| Max material point distance from old station | 0.0000553 mm | 19.756 mm |
| Max material point gap from floor | 0.00000197 mm | 19.188 mm |
| Weighted stance lowest point relative to floor | ±0.00000186 mm | +5.981 to +9.125 mm |
| Max horizontal material speed | 0.0080 mm/s | 7.545 mm/s |
| Max third finite difference of material position | 0.440 m/s³ | 89.690 m/s³ |

Neutral passes all four unchanged stance gates. The articulated hypothesis
passes horizontal slip only; it fails the fixed point, point-at-floor and
stance-floor gates. Material third differences include float32 skinning
precision; do not interpret them as measured forces or physiological jerk.

There is also a geometric obstruction: with the articulated orientation
fixed, the old pivot is **10.062–12.613 mm above the current lowest
surface**. At all 31 samples this exceeds twice the unchanged floor-band
tolerance. No uniform translation of the same posed foot can simultaneously
put the old pivot and the true minimum inside the floor band. This is not
an impossibility result for coupled IK with a different angle or pivot.

## One additional comparison: a different, fixed bearing point plus coupled IK

Do not move the old pivot from frame to frame. For a second hypothesis only,
choose the single lowest **actual articulated** vertex at 2941, then keep
that material ID forever in this window. The new horizontal station is
the candidate's predicted first-frame location, not measured pressure or a
new observation. An exhaustive translation-only check rates all 1,431
right-foot material points (same old right-foot mask). Exactly **one** can
keep both itself and the foot minimum within the original ±0.0160 mm floor
band for the full 31 ticks. The first-lowest point is that point: toe-base
skin influence 0.17350 (not 100% as in the old test). This supports a
distinct bearing surface; a skin weight alone does not identify a clinical
bone contact. The counterfactual translations at the stance ankle are
−9.125 to −5.981 mm vertical, at most 0.5511 mm horizontal; no moving
floor, pelvis height edit or re-selected point.

Now **re-solve both legs** with the original source pelvis, fixed original
clock, same neutral bone lengths, anatomical knee hinge and existing
leg-joint ROM. Re-skin the actual surfaces with the resulting joint poses,
including the mapped right toe. No double-support assumption and no
post-LBS floor clamp. The finite solver found a candidate for every tick
on both sides. This is forward evidence of conditional feasibility, not
proof that all solutions or all people are natural.

- New fixed-point residual 0.0000843 mm; maximum horizontal speed
  0.01431 mm/s. Right-surface minimum −0.00000466…+0.00000279 mm;
  opposite surface minimum +0.82195…+49.72022 mm.
- Source/target third difference of stance ankle position: 149.819/3.792
  m/s³. Swing source/target 1,775.700/1,775.687 m/s³. Both
  source-relative guards pass; these high-frequency finite differences are
  not clinical motion/force limits. Max bilateral segment-length error
  4.02e-9 m (incl. foot-to-toe). All seven bounded numeric gates passed.
- 116–130 actual stance-foot triangles have all three vertices within
  4 mm of the floor, 23.96–29.64 cm² combined. This is a near-floor
  *surface area*, not pressure area or a load-bearing measurement.
- The geometry-only old-pivot failure above remains valid. This second
  result changes the *modeled* bearing location and re-solves the leg; it
  does not correct a capture label, show a measured GRF, certify the GNM
  toe ROM, or describe the switch between old and new contacts.

**Three limitations, worst first:** (1) these 31 ticks do not connect to
a neighboring stance; contact timing, pressure and continuity through
a real transfer are unverified; (2) the target toe hinge and ROM remain
unrated, as do gait naturalness/material appearance; (3) this is a single
neutral-identity quarter-second, not a loop, run, path, cloth or visual test.
The [full-cycle no-go](hold-cycle-geometry.md) and
[fixed-tail failure](hold-cycle-tail-failure.md) stand. No accepted actor gait.

Reproduce (local, no mesh/pose output):

```sh
python -B -m pytest -q tests/test_hold_toe_uncertainty.py
python -B tests/diagnose_hold_toe_transition.py /local/Walk_Random_Take_004.bvh /local/verified_gnm
```
