# Aggregate material-area inequality coupled to local pair solver — first failure step20 (2026-12-25)

**NO-GO for sustained motion.** This one separate candidate advances the material-limited local pair solver from its first failed step8 to step20. It does not validate wind, gait, full-robe rendering, or commercial quality.

## Independent baseline recovery and unchanged material

After runtime reset the exact [previous local-pair trajectory](planar-chiton-local-pair-first-failure-20261225.md) was independently rerun against the verified actual fixture. The entire retained 25 phase scalar records exactly match the new observation, and the previous actual total-area failure value 1.0012999840096835 matches exactly. [Independent baseline rerun](planar-chiton-local-pair-independent-rerun-20261225.json) restores intermediate logs as a separate record; it does not overwrite or retroactively claim the old interrupted log was complete.

Separate candidate began from the same independently rerun ten-gate static distributed pattern PASS, same verified official GNM posed body, 960 vertices/1,728 faces/2,688 true edges, original two rectangular cut dimensions/area/total mass, exact 40 reference cut supports, flat rest curvature, K500 N/m, D.00011968549 J, 1/120 s, eight solver iterations, actual body/other collision surfaces, same gravity and scheduled 2m/s wind field. No original source, material gate, coverage threshold or physical coefficient changed. Root examined the privately rendered distributed static crop: visible alternating folds but rigid tube-like, intended upper crop gap, not a full-robe visual approval.

## One numerical area inequality

Inside each existing membrane edge → local pair curvature → **aggregate area** → actual contact/support iteration, add a single scalar area constraint **only when the unchanged +/-0.1% aggregate area gate is exceeded**. Target true original planar area, not fitted current area; C=A(x)-A0, area gradient from actual triangle area derivatives, correction delta x = -W grad(A) C / (grad(A)^T W grad(A)), where W is inverse area mass with fixed support weights zero. C has m², gradient m, inverse mass kg⁻¹, scalar multiplier kg, displacement m. It is a hard aggregate-area constraint, not a new calibrated linen compliance or rest-shape adjustment. Actual gradient central differences 12 cases, max error 1.316e−9 m, rigid translation invariance and zero summed gradient verified. Test all true edges and all individual true face areas after each finite trial; fixed halving schedule rejects any new material gate violation or worsening existing failure, requires actual aggregate error reduction. Contact projection follows; accepted positional correction remains in the physical velocity update. No post-render scaling.

## Actual measured trajectory

At steps1–5 the aggregate area condition was never active; numerical material and local bend results exactly match baseline. First active step6. At the previous baseline failure step8, this candidate passes: true aggregate area ratio .999427972; five active/two accepted area projections. Continuous material gate passes to step19. At authored step15 true edge .920474–1.026156, individual area .921362–1.037270, total area 1.000157, all actual body/self/other overlaps and body samples zero. Energy is not frozen; flat-reference bend energy .020279131 J initial → .005087335 J at final step20 (about 75% reduction).

**First completed internal material failure at step20 (0.1666667 s, before the wind begins)**; full independent source/contact/view scores measured at that step:

| Gate | Actual result |
|---|---:|
| Old proxy pokes must 0 | **14 FAIL** (all left-foot source region) |
| Old proxy source retention >=95% | 98.963% |
| True material edge ratio [.92,1.08] | **.920125733–1.036047935**, zero outside |
| Individual true face area [.92,1.08] | **.922718514–1.059242452**, zero outside |
| Total actual/reference area within .1% | **1.001017598439 FAIL** (+.10176%, exceeding gate by .00176 percentage points) |
| Real body V/E/F samples, true body/nonadjacent-self/all other layer overlaps | all 0 |
| Actual sampled body/other-layer 8mm/6mm margin failures | all 0, minimum body signed clearance50.845 mm |
| Exact original cut supports | 0 mm error |
| True old-confirmed normal source rays >=95% | **8,330/8,388 = 99.309%** |
| Five actual old-covered view pixels | **100% (all 5,714)** |

All 21,611 old proxy samples and all 8,388 true prior confirmed rays remain in scoring. Fourteen left-foot proxy flags are a remaining failure even though actual visible coverage and genuine body/layer intersection results are favorable. The old gate was not replaced or relaxed. No claim of earlier time-step old proxy clearance; that full source gate was evaluated at static and this first material failure, as designed. No candidate wind, hold/stop, gait or moving-body result because exact early-stop requirement stopped the experiment.

## Remaining root cause and measured progress

At the final stage, true local material remains just above compression limit. After final local pair bend, min true edge .920308, total area 1.001162843. Global unconstrained area correction would return area almost to rest (1.000007013), but produces a new true edge/face violation. Even half proposal would return 1.000583172 with new material violation. Fixed guarded acceptance at fraction .125 gives area 1.001017597 in float64; exact float32 full check 1.001017598439. Last step had eight active aggregate corrections, six accepted; across completed 20 steps 53 active/33 accepted, max accepted vertex displacement .8122 mm. Actual contact zero during this limiting event.

This demonstrates that one scalar aggregate-area gradient plus guard is insufficient, because some nearly compressed edges oppose its unconditioned direction. It is incorrect to enlarge tolerance, add cloth, pretend spread folds are rest, or force the remaining left-foot source flags away. Next scientifically justified method is a **mass-weighted aggregate correction projected onto the feasible tangent cone of actual near-active compressed/stretched edge and face-area constraints**, or a local coupled membrane formulation that distributes needed area change to admissible material degrees of freedom. Check the old source proxy separately after genuine physical trajectory; no unilateral replacement with visibility. The local-pair and aggregate changes remain isolated research, not adopted.

[Scalar evidence](planar-chiton-aggregate-area-results-20261225.json) preserves all 20 step group and aggregate attempt records, five early material records, authored frames and full first-failure actual source/contact/view/33-phase record. No raw mesh/diagnostic image uploaded. Reproduce from exact verified fixture with Blender4.3.2 CPU/offline, `tools/diagnose_planar_chiton_aggregate_area.py` alongside exact distributed-fold source. The persisted loader verifies exact initialization blob and static pass. Actual run used the same checked static source in memory for independently labeled baseline and candidate; neither result is substituted. All production, main, workflow, dependency and assets unchanged.
