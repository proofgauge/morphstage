# One opposite 1.5 m road-curvature condition, same original person

**Conditional numeric feasibility on the reverse-direction road only.**
This is the one additional condition following
[positive-yaw R=1.5 m](hold-curved-support-ik.md) at
[0d7a72a3](https://github.com/proofgauge/morphstage/commit/0d7a72a332ae67506fc651e34b40bdc7877b3c8c).
It is not a mirrored human gait, full stride, production route follower,
proof of arbitrary turning/running, or artistic pass. It preserves the
R=.5 m simple-tangent failure, earlier left +6 extension failure,
and accepted route-only PR19 untouched.

Use the exact same 36 measured sample indices 2913–2948, .008333 s
interval, source projection .342636 m, original root lateral sway,
height, direct mapped ankle/leaf rotation and all source/target provenance.
**Only road turn direction changes:** endpoint X changes from +5 m to
−5 m. Both illustrative roads are ours, with the same 5 m approach/exit,
1.5 m radius, 1.4 m/s speed cap, 1.5 rad/s yaw cap and planar route
contract. Proper yaw rotations have determinant +1; no body, rig, mesh,
source rotation, material point identity or left/right side is mirrored
or interchanged. No source resampling, speed clipping, different contact
thresholds, nominal toe ROM or new dependency.

Source read 2026-12-25 JST: RAI Institute/Boston Dynamics [HOLD original
human 100% Take 004](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale/Walk_Random_Take_004.bvh),
[CC BY 4.0](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/LICENSE).
Same authenticated BVH and verified Google GNM Body 4.0 neutral pack
as [reference notes](hold-reference-comparison.md). Offline actual CPU
weighted skinning only; no source/pose/mesh/image or personal data output.

## Same numerical method, different road direction

Rerun the original 36 + one sub-tick numeric gate before the curve
experiment. On the opposite road, place the original modeled material
stations once in world coordinates, keeping fixed left 2913–2919
(ambiguous marker hypothesis), right old 2929–2946, right new 2947–2948.
At the original modeling exchange fraction .2710122492 of 2946→2947,
the world station separation is derived from that instant's proper
yaw-mapped geometry; it is not a per-frame replanted point.

The nine missing-evidence frames 2920–2928 remain unknown, impose **no**
support or flight label, and use the exact same bounded third-difference
minimization with nonpenetration only. Apply the existing actual
bilateral ankle-target IK, pelvis/leg rated ROM, unchanged lengths and
source orientations in route frame. Check actual corrective LBS on both
feet, all original point/slip/floor checks, both feet nonpenetration,
source-relative ankle third-difference ratios ≤1.15 against both original
and curved-source denominators, plus the same local bridge, right robust
subset, and interpolated crossover checks as the prior direction.

The required max source path projection speed is still 1.350951 m/s
(<1.4); max yaw rate 0.900634 rad/s (<1.5). The original sample clock
is unchanged (elapsed .291655 s).

| Path geometry (measured root source shape, no retiming) | Original positive road | New opposite road |
| --- | ---: | ---: |
| Signed yaw change | +13.087732° | −13.087732° |
| Source longitudinal projection | 342.636 mm | same |
| Original horizontal root arc | 346.165 mm | same |
| Placed horizontal root arc | 352.106 mm | 340.224 mm |
| Arc difference due to route coordinate bending | +5.941 mm | −5.941 mm |
| Root height difference | 0 | 0 |
| Initial left/right modeled station separation | 665.081 mm | 671.955 mm |
| Original same source material station separation | 669.395 mm | 669.395 mm |
| Right old/new material stations separation | 14.012719 mm | 14.012719 mm |

These world material-point separations are not homologous anatomical
stride measures. Their coordinate-dependent differences are reported
rather than claiming that curving a source trajectory changes no world
distance. Positive-direction values are the earlier independently
executed result; only the opposite condition is newly executed here.

## Actual opposite-direction results

All 36 original ticks have valid reach, pelvis and both leg existing
rated ROM. Max actual bilateral segment-length error including toe-base
3.34e-16 m. Direct mapped full ankle orientation departure <3.42e-6°
(left), <2.70e-6° (right).

| Same measured sample times | Opposite road left | Opposite road right old / new |
| --- | ---: | ---: |
| Point station residual max | 0.0002482 mm | 0.0001433 / 0.0002299 mm |
| Max point horizontal speed | 0.05725 mm/s | 0.02861 / 0.02861 mm/s |
| Point floor gap max | 0.00000362 mm | 0.00000828 / 0.00000269 mm |
| Worst actual skin floor over whole timeline | −0.00000373 mm | −0.00000838 mm |
| Max mapped-source ankle position departure | 11.385 mm | 26.783 mm |
| Max ankle third difference (m/s³) | 1587.248 | 1212.435 |
| Ratio to original unbent source | 0.865429 | 0.535883 |
| Ratio to curved-coordinate observed source | 0.852616 | 0.533149 |

Every unchanged measured-tick support and floor gate passes. Local
2917–2932 ambiguous/unknown/right transition passes both ankles' original
source jerk ratios L .692879, R .535883 and actual modeled contact/floor
tests. Nine unknown samples retain no contact assignment. The right toe
marker satisfies all 12 conditions on 2941–2948; this specific subset's
unchanged local guard passes L 1.000141, R 1.024389 against original
unbent source (curved denominators L 1.000000, R 1.058448).
The interpolated geometric old/new right crossover is also separately
solved and actually skinned with the same neighboring sampled branches:
point errors 95.887/10.630 nm, floor gaps 5.588/3.725 nm, actual right
minimum −5.588 nm and opposite foot +67.333 mm. Existing joint ROM and
both floor/point checks pass.

**Outcome:** both tested constant ±1.5 m finite-curvature placements
permit these 36 source-derived measured ticks and the one modeled
sub-tick with world-fixed supports and unchanged numerical gates. This
does not establish the real person's pressure state, toe ROM, upper body,
arbitrary left/right turn behavior, varying curvature, line-to-curve
transition, loop closure, route planner timing, foot interactions,
natural joint dynamics or visual quality. Source upper body remains
neutral. Positive and opposite results stay research-only, not merged.

Worst three remaining faults: (1) actual contact uncertainty and
unrated toe ROM; (2) partial passage, no full source stride or alignment
with independent planner; (3) no full-body anatomy/visual/pacing or cloth
assessment. No further radius or threshold adjustment was tried.

Five data-free tests exercised in memory (including invalid turn input).
Same exact local CPU GNM source actual check performed for the opposite
road. Reproduce:

```sh
python -B -m pytest -q tests/test_hold_curved_support_reverse.py
python -B tests/diagnose_hold_curved_support_reverse.py /local/Walk_Random_Take_004.bvh /local/verified_gnm
```
