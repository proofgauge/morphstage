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

**Three limitations, worst first:** (1) the unchanged ankle/pivot combination
cannot be used with the direct articulated pose; a different rolling contact
model must handle changing bearing surface without contact-point hopping;
(2) source timing/pressure and the target toe's actual anatomical axis and ROM
are unverified; (3) this is a single neutral-identity quarter-second, not a
loop closure, full walk, run, production path, cloth test or visual evaluation.
The [full-cycle no-go](hold-cycle-geometry.md) and
[fixed-tail failure](hold-cycle-tail-failure.md) stand. No accepted actor gait.

Reproduce (local, no mesh/pose output):

```sh
python -B -m pytest -q tests/test_hold_toe_uncertainty.py
python -B tests/diagnose_hold_toe_transition.py /local/Walk_Random_Take_004.bvh /local/verified_gnm
```
