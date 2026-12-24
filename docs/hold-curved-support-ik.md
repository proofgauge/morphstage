# Controlled finite curvature with world-fixed feet: conditional numeric pass

**One bounded lower-body IK feasibility experiment**, not a general route
actor or assessed natural full-body walk. It follows the actual 36-frame
[flat-ground support result](hold-support-roll.md) and the
[failed moving-tangent R=.5 m placement](hold-world-route.md). The accepted
route-only PR19 and production main remain unchanged. Source upper body is
still neutral; source pressure/contact, true toe articulation ROM, full
cycle closure, run/flight, terrain, cloth collision and visual quality
remain unresolved.

Source read 2026-12-25 JST: RAI Institute/Boston Dynamics [HOLD original
human Take 004, 100% scale](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale/Walk_Random_Take_004.bvh),
[CC BY 4.0](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/LICENSE).
Same exact SHA256, source clock, verified GNM Body 4.0 neutral asset
and source axis/scale as previous [reference](hold-reference-comparison.md).
Local CPU only, no new downloads, package, raw mesh, BVH, image, motion
or private pose export.

## Exact finite curve and unchanged source timing

The road geometry is **ours**, not a reconstruction of a real surveyed
route: 5 m approach, 1.5 m radius quarter-turn, 5 m exit, .5 m allowed
centerline fillet corridor. Use existing RouteTrajectory with its original
1.5 rad/s yaw limit, 1.5 m/s² lateral acceleration limit, and declared
1.4 m/s route speed cap. No production setting or planner state modified.

Use the same 2913–2948 observations and .008333 s sample interval. Preserve
the original calibrated forward projection 0.342636 m, root height, lateral
sway (−46.700…0 mm), and all source times. Use that projection to advance
along the single 1.5 m arc rather than the independent planner's clock.
Actual source maximum forward projected speed 1.350951 m/s < 1.4 m/s,
required maximum tangent yaw 0.900634 rad/s < 1.5, heading change over
the same .291655 s is 13.087732°. No speed/yaw clipping or timing
resampling. The original horizontal world root arc is 0.346165 m,
placed arc 0.352106 m: +5.941 mm induced by curvature and original lateral
sway, not clandestine rescaling. Root height change exactly zero.

## World-space station constraints, then actual bilateral IK

The prior good conditional numeric core is re-executed first and its
actual local material point identities/ankles captured only in memory.
Preserve source ankle and leaf orientations in the route tangent frame.
Map the original root/pelvis using the explicit coordinate geometry
above. For the existing modeled phases, transform the material station
once at onset and keep that **world station** fixed thereafter:

- Left 2913–2919 is only an ambiguous optical-marker hypothesis, not
  demonstrated source support.
- 2920–2928 remain **unknown**. No support point or double support through
  this interval. Use the previous corrected ankles in curve coordinates
  as the starting goals, with the identical 9-tick nonpenetrating
  minimum-third-difference-squared gap procedure and fixed boundaries.
- Right old point 2929–2946, right new point 2947–2948. During 2941–2948
  the real source toe marker meets all 12 sensitivity conditions;
  these conditions still do not measure contact forces.
- At the original modeled common-minimum crossing between 2946 and
  2947 (fraction .2710122492 of a tick), transform the prior source
  shape difference by the single route yaw at that instant. Define the
  new fixed world station from the old fixed station plus that difference,
  not by independently moving the new station with its next root frame.
  Both old/new ankle targets coincide to 4.45e-16 m. Their separation
  stays 14.012719 mm. The left–right initial material-station separation
  669.395→665.081 mm under geometry placement is reported explicitly;
  these are nonhomologous skin points, not an anatomical stride length.

Use the actual target mesh as geometry seed. In each phase construct
the ankle goal from the fixed material point, mapped foot orientation
and leaf articulation. Solve both legs with the fixed curved-coordinate
root, anatomical knee hinge, real chain lengths, unedited existing
rated pelvis/hip/knee/ankle ROM, deterministic existing branch selection.
Then apply actual corrective weights and LBS. No translation of already
posed skin and no condition-based threshold tuning. In the unknown
phase the gap solver selects nonpenetrating ankle goals only; its
active left lower bound does not identify a physical support contact.
Maximum deviation from previous tangent-only accepted-pose ankle goals
11.0 mm left, 27.46 mm right, reported rather than concealed.

## Actual measured-frame results

| Same frozen source sample times, curved-world IK | Left | Right old / new |
| --- | ---: | ---: |
| Analytic reach + existing leg ROM | 36/36 | 36/36 |
| Max material station residual | 0.0002481 mm | 0.0002880 / 0.0000102 mm |
| Max material point horizontal speed | 0.02863 mm/s | 0.02861 / 0.000894 mm/s |
| Actual foot minimum over 36 original ticks | −0.00000373 mm | −0.00000838 mm |
| Max mapped-source ankle position departure | 14.246 mm | 28.058 mm |
| Max mapped-source ankle orientation departure | 0.00000363° | 0.00000296° |
| Third difference max (m/s³) | 1586.550 | 1101.522 |
| Target/original **unbent** source jerk ratio | 0.86505 | 0.48686 |
| Target/curved-coordinate observed source jerk ratio | 0.87744 | 0.48979 |

Both feet pass original nonpenetration, both point phases pass all four
original point/floor guards, pelvis existing ROM passes 36/36, max
bilateral segment length residual including foot-to-toe <2.78e-16 m.
The original 1.15 third-difference ratio is checked against **both** original
unbent and curve-mapped source so the new map cannot hide a failure.

### Local transitions, not only whole-window maxima

With the same measured-tick trajectory and fixed actual solved joint
branches, check both local subintervals independently. The
2917–2932 left→right bridge has both modeled station phases and the 9
unknown samples; it passes original gates and local source-relative jerk
ratios (unbent left .71631, right .48686). The primary robust right
toe-marker subset 2941–2948 passes all support/floor/slip gates, with local
unbent-source ankle jerk ratios left .999701, right 1.045696 (curved
denominator left 1.000000, right 1.020023), under unchanged 1.15.

The earlier geometric right old/new crossover is also evaluated independently
at the exact same **interpolated**, not newly observed, sub-tick. Apply
the curve map to the original interpolated source root and orientations,
solve both legs, choose a branch consistent with the incumbent neighboring
measured-sample branches, and apply actual skin. Both fixed stations and
floor checks pass (old/new station errors 50.164 / 10.748 nm, floor gaps
5.588 / 3.725 nm); actual right/left surface minima −5.588 nm and
+67.333 mm, both nonpenetration and existing leg ROM pass. This validates
one sub-tick numerical crossing, not a continuous pressure-patch model.

**Verdict:** the one moderate curve, existing measured 36-frame window
and its local support/gap transitions pass all unchanged bounded numeric
gates. This is genuine world-fixed-contact IK, not moving the entire actor
per frame. The previously failed R=.5 moving placement and earlier left
extension remain failures. No evidence that the same source can turn
arbitrarily, walk a route synchronized to the independent sole planner,
or complete a stride. Full actor/gait/physical support/visual acceptance
remain HOLD.

**Worst remaining faults:** (1) source true contact, force, calibrated
anatomical toe axis and ROM unestablished; (2) left ambiguous source
support and phase/cadence matching to route planner, full cycle and
continuous collision not established; (3) upper body is neutral and no
natural joint-angle/cloth/hair movement or render/independent artist score
yet. The floor/station arithmetic alone cannot evaluate natural walking.

Four data-free contracts exercised in memory; actual local CPU solve and
weighted both feet repeated against the exact original source, including
both local transition guards.

```sh
python -B -m pytest -q tests/test_hold_curved_support_ik.py
python -B tests/diagnose_hold_curved_support_ik.py /local/Walk_Random_Take_004.bvh /local/verified_gnm
```
