# Source-preserving route attachment: rigid placement only

**Straight-coordinate feasibility; finite-curvature moving-frame failure.**
No production path-following or running is accepted. This diagnostic first
reruns the successful 36 measured-tick and one interpolated sub-tick
[HOLD/GNM support check](hold-support-roll.md), which remains unchanged.
It then exposes only local in-process, actual skinned foot samples to
this analysis; no pose arrays, mesh, images, videos or capture material
are committed or serialized. The upper body remains neutral, source contact
forces and true toe anatomical ROM remain unverified.

Keep exactly the original 36 samples and source root trajectory
(2913–2948, .008333 s/sample, elapsed .291655 s), including the 9 evidence-
unknown samples 2920–2928. No root retiming, procedural step synthesis,
changing stance IDs or threshold adjustment. Source read 2026-12-25 JST:
RAI Institute/Boston Dynamics [HOLD original human 100% Take 004](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/data/bvh/100_percent_scale/Walk_Random_Take_004.bvh),
[CC BY 4.0](https://github.com/rai-opensource/hold/blob/f80b04d384d4ec8922c88deada878c88597a3cf9/LICENSE).
Same exact authenticated file and GNM Body 4.0 export as the
[reference notes](hold-reference-comparison.md). No new downloads,
dependencies or paid use.

## Preserve the independent route-only contract

This research branch imports the exact two Python planner source blobs and
fixture already on accepted route main
[c3a9c06f](https://github.com/proofgauge/morphstage/commit/c3a9c06f5055184daaf5b7eca776394a10bc492a),
[PR19](https://github.com/proofgauge/morphstage/pull/19):

- `route_trajectory_prototype.py` blob `adc3642beb476615c921bbec8e200dc4424acb3f`
- `world_footfalls_prototype.py` blob `02684e1c59bed05cab9acfa89db61f6b7b331d08`
- `world_footfalls_v1.json` blob `4d5d2f0daa0667a098b2fe58d7f64cac2804a8d3`

The existing planner logic, tests, fixture and accepted production main
are untouched. The existing straight fixture (start at its first landing
station 0.5 m) and rounded fixture (arc entry 1.5 m with actual radius
0.5 m) are used once. No phase/case selection to match observed feet.

The captured core root has forward **projection** 0.342636 m in its fixed
calibrated path-heading direction, lateral sway −46.700…0 mm, actual
horizontal polyline arc length 0.346165 m. This is not a retimed path.
The latter arc length includes the original lateral sway.

## Coordinate contract and one counterexample

Let source horizontal origin O lie below the first source root; source
fixed heading H; P the actual skinned point in that source-world frame;
s its tick's original root longitudinal displacement. Define

    p_local = R(H)^T (P - O)
    P_route = C(s0+s) + R(routeHeading(s0+s)) (p_local - [0,0,s])

with Y preserved and R a proper vertical-axis rotation. This is one rigid
transform at each original tick; no scaling, altering the source pose
clock, re-solving leg IK, adding lifts or reselecting support vertices.
It preserves instantaneous limb/foot distances, but can change world
distances over time on a curve. The alternative fixed map uses C(s0),
routeHeading(s0) and **no** subtracted s in every original frame.

On the straight line the moving formula is algebraically exactly the
same as one fixed SE(2) map: the centerline's forward movement cancels
the source-distance term. Actual maximum transformed-vertex discrepancy
against the fixed map is 2.23e-16 m; both feet preserve floors exactly,
all three original fixed support phases retain unchanged anchor/slip/floor
gates, max material residual 0.0001084 mm, and source root arc/relative
material-station separations are preserved (errors <1.2e-16 m).
Root-to-centerline sample offset max 46.700 mm is the original lateral
sway; this is straight coordinate placement, not enforcement of central
travel or the planner's cadence.

The curved moving map keeps each material identity but lets the map change
with the tangent. We measure against the original modeled point's
transformed station frozen at that phase's first sample. Actual real GNM
weighted-foot results:

| Conditional phase | Fixed station error / drift | Max horizontal slip | Original point gates |
| --- | ---: | ---: | --- |
| Left 2913–2919 | 27.995 mm | 0.63178 m/s | anchor + slip fail |
| Right old 2929–2946 | 76.505 mm | 0.77484 m/s | anchor + slip fail |
| Right new 2947–2948 | 2.974 mm | 0.35687 m/s | slip fails |

Both feet's floor behavior is unchanged, foot-to-ankle instantaneous
geometric distance errors <4.2e-16 m; these checks alone would miss the
sliding. Heading changes 39.2632° during the original .291655 s; max
imposed heading rate 2.70190 rad/s exceeds independent route limit 1.5.
Mapped horizontal root arc increases by 17.825 mm. Separation between the
left and old-right modeled material stations (not a stride measure)
changes 669.395→651.276 mm; old-to-new right stations 14.013→80.316 mm.
Thus simple moving-tangent placement does **not** preserve step/contact
geometry. It is rejected, not a route actor.

The one constant map also preserves fixed points when initially placed
on the curve tangent, but now deviates from the corresponding curved
centerline samples by up to 161.712 mm (including original lateral sway).
It preserves the original local passage, does not follow the curve.

## Independent planner timing is a distinct problem even on a straight

Invert the independent route's time only once at the declared start
station, then query **t0 + exact original elapsed time** without retiming.
Planner anchor identities remain exactly fixed (0 world drift) in both
existing cases. Its mapped route-clock position and assumed gait phases
are nevertheless distinct from the original measured-source timeline:

| Same elapsed window | Straight | Rounded |
| --- | ---: | ---: |
| Source projected station minus planner clock station, max | 31.373 mm | 123.895 mm |
| Planner speed in window | 1.0–1.2 m/s | 0.75 m/s |
| Original maximum projected source speed | 1.35095 m/s | same |
| Planner labels during the modeled original right support ticks | left 20/20 | left 14, double 6 |

The original modeled support labels are not authentic measured support
truth; independent plan labels cannot repair the 9 unknown source ticks.
A planner sole-position reference is not an anatomical GNM contact vertex,
so its distance from a modeled material point is reported only as a
mismatch/provenance warning, not an anchor acceptance test. Neither
synchronizing source cadence to route nor replacing the unsupported
states was attempted.

**Worst remaining faults:** (1) time-varying tangent placement slides
fixed material points and distorts path/step geometry; (2) planner
cadence/sole semantics and source timing/support uncertainty remain
unreconciled, even when one straight rigid placement is safe; (3) source
upper body and real toe ROM, full step cycle, collision/cloth, road slope,
visual quality and arbitrary run/turn coverage remain untested.

A defensible future route actor needs world-fixed contact targets passed
to coupled pelvis/leg/foot IK and source-derived timing constraints, then
actual weighted floor/contact and temporal verification. Do not move the
entire body on the path per frame and claim planted feet.

Four invented mathematical/route tests exercised in memory; actual 36
weighted source samples checked in both existing route fixtures. Reproduce
offline with the original local inputs:

```sh
python -B -m pytest -q tests/test_hold_world_route.py
python -B tests/diagnose_hold_world_route.py /local/Walk_Random_Take_004.bvh /local/verified_gnm
```
