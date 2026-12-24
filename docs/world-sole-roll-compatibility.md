# Can rigid 2D sole rolling transfer to actual GNM world support? — HOLD

2026-12-25 JST. Read-only measurement of the independently prepared official GNM Body 4.0 pack, recorded source weights SHA-256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`, original 37,105 vertices. Exact prior static roll/leading world-reach source [a2b7e265](https://github.com/proofgauge/morphstage/tree/a2b7e265c5d7ab244ebce906f1e86cd57d15c141), exact original default studio turntable scene, local original LBS source matched; separately verified fitted bind runtime [fd3324cd](https://github.com/proofgauge/morphstage/tree/fd3324cd98b9078ffd7adaf19b2f8330a59366bd) (remains unadopted). Scope neutral/fitted in default identity, left/right. Both source selection and original static rolled offset exact. No motion solve, proposed placement, changed garment/hair/pose, new asset, output mesh, recording, render, new package, fees or production integration.

The tested reference concept is user's existing 2D civilian gaitwalk `grounded_walk`, a rigid support roll with actual original drawn-shoe outline, exact sagittal-plane material contact station derivative. The original opt-in and one attempted time-clock repair remain HOLD: [2D support-clock trial](https://github.com/proofgauge/gaitwalk/blob/752757a7fcfe7558d1beb42a74d7dc11685d794f/docs/grounded-support-clock-hold.md). The following separates the rigid geometric law, polyhedral support-vertex switch temporal effect, and *nonrigid* actual weighted 3D foot.

## 1. Coordinate and contract reconciliation

Gaitwalk forward x, up y, pitch positive toes up; ground support `h=min((Rc).y)`, no-slip material rolling `dT_x/dtheta=h`. Morphstage original +Z forward, +Y up, +X lateral, Rx positive is **toes DOWN**: `y'=y*cos(theta)-z*sin(theta)`, `z'=y*sin(theta)+z*cos(theta)`. For a fixed ankle-local rigid material point, `dz'/dtheta=y'`. Therefore the corresponding sagittal rigid transport must have **dT_z/dtheta = -h** (sign reverses); vertical ankle height floor-h. Original floor 0.012 m unchanged. This is not a terrain/3D yaw/body guarantee.

The accepted pure world-reference planner [formal evidence](https://github.com/proofgauge/morphstage/blob/75973d73d5125aa9f5b0577e9a526d980896e349/docs/world-footfalls-formal-evidence-20261225.md) specifies immutable reference stations, not actual foot contact. Old static roll operator chooses the current minimum weighted foot vertex i and sets ankle offset so it is aligned to that vertex's **flat** station relative to the flat low-patch base. Analytic integration of moving support on a *rigid* sole is a different physical constraint from pinning a fixed flat patch or independently resetting the currently lowest source to its old flat position. No station, route, support event, gait clock or source mesh was altered here.

## 2. Rigid control using actual finite 3D foot surface

Both feet have 1,431 actual neutral foot-mask skin vertices and 2,824 actual triangle faces wholly in the subset; all 1,431 vertices belong to those faces, including each active lowest point. For a piecewise linear finite triangle mesh against a horizontal plane, its minimum y is achieved at a vertex. Thus the selected source's vertical geometric support is genuine—not a joint or AABB proxy. We do not claim the other body mesh is clear.

Rotate the original *weighted flat configuration* as a mathematical rigid control about the ankle (not actual joint-LBS movement). Build sagittal convex hull, analytically integrate the piecewise support sinusoid. Audit 161 pitches on -12°…+20°. Same touching material vertex horizontal residual <2.8e-11 m/rad for all four cases. This verifies sign and rigid theory on actual source geometry.

| Bind / side | Rigid internal support switches | Largest ankle-height slope jump per rad (m/rad) | Conditional largest height velocity jump in existing source pitch clock (m/s) |
|---|---:|---:|---:|
| Neutral left | 7 | .185621 | .139912 |
| Neutral right | 8 | .178352 | .111349 |
| Fitted left | 7 | .185621 | .131424 |
| Fitted right | 8 | .178352 | .098250 |

Because h is min of smooth vertex sine/cos curves, it is continuous but has slope jumps at genuine polygon support-vertex switches. If angular velocity is nonzero, ankle-height world velocity changes at those switches, despite exact floor and material horizontal rolling. The conditional rates multiply measured slope jumps by the existing planned stance quintic pitch rate at the corresponding angle (original support event durations). This is a static-source necessity observation, not a full 3D gait speed/jerk measurement. It is the same polyhedral support issue as 2D and must not be hidden by rounding or moving the ground.

## 3. Actual existing weighted ankle and toe roll: not one rigid sole

Use verbatim existing static source LBS with anatomical flat angle, ankle Rx(theta) and toe rotation Rx(theta+toeRelative), original neutral heel/mid/toe regions, actual morphed source points and caller bind. Original `roll_geometry` offset and actual region reproduced exactly at heel -12°, flat 0° and toe +20° counter -20°. No selectivity for a flattering pose. For each of 641 pitch samples compare actual ankle-only and actual toe-counterroll against rigid rotation of the same weighted flat source. Both feet have 396 vertices with some non-ankle/toe influence in the full 1,431-source foot mask, none within the original **calibrated flat low** patch (600 left, 596 right, y<=min+.016). Thus separate that low sole patch rather than exaggerating all ankle-border deformation.

| Bind / side | Actual low patch ankle-only departure from rigid (max mm) | Toe counterroll low patch departure (max mm) | Actual low patch edge log strain max | Toe-command lowest region |
|---|---:|---:|---:|---|
| Neutral left | .0000239 | 22.283269 | .188355 | mid |
| Neutral right | .0000305 | 21.173647 | .197524 | mid |
| Fitted left | .0000325 | 23.363254 | .193925 | mid |
| Fitted right | .0000280 | 22.255804 | .199783 | mid |

This isolates true ankle-only nearly rigid **low support patch**, numerical LBS rounding, versus materially nonrigid articulated toe counterroll. Entire foot mask rigid departure ~30.1–30.6 mm even in ankle-only mode from other weights near the ankle. In the actual full toe roll, the toe joint counterrotation changes even the low patch by ~21–23 mm. Existing intended toe contact is not the actual lowest region. No new anatomical region assignment proposed.

Differentiating actual weighted source in pitch (central finite difference 1e-4 rad, float32 LBS), ankle-only forward support law residual max .000077–.000086 m/rad (small numerical error). With actual counterroll, applying even the vertical support integral law based on **actual** minimum y leaves active-material horizontal velocity residual max .01407–.01423 m/rad, not the rigid-control zero. Lateral pitch-only residual is zero. A changing nonrigid material point need not obey `dz_i/dtheta=h`, and different contacting material points may require different translations; a single rigid rolling offset cannot be assumed to pin an actual weighted contact patch.

| Bind / side | Validated old lowest-source switch pairs | Max old flat-station anchor XZ jump at equal support (mm) | Actual weighted conditional ankle-height velocity jump (m/s) | Rigid-law residual * actual existing pitch-rate max (m/s) |
|---|---:|---:|---:|---:|
| Neutral left | 5 | .156544 | .064117 | .166302 |
| Neutral right | 4 | .024959 | .111365 | .125098 |
| Fitted left | 5 | .156552 | .057148 | .157813 |
| Fitted right | 4 | .024959 | .098265 | .109348 |

Each reported old offset switch is verified at a bracketed shared near-minimum source identity (unchanged existing .02 mm finite comparison); old offset XZ formulas evaluated on the same actual pose. Height-slope jumps estimated from two corresponding material derivatives with exact prior stance pitch clock. At 60 fps schedule samples away from boundaries, applying the indicated rigid-law transport estimates **0** active-point samples exceeding existing .30 m/s slip gate in this bounded static diagnostic. This is *not* a full patch or continuous contact pass; point residual being below the gate does not show motionless sole, no internal height velocity jump or correct toe contact. Retain all original world-contact gates.

## 4. No direct transfer or new gait

- Pure 2D support integral formula's **coordinate sign and rigid control are valid** on actual source flat foot projection. Do not reuse it as if actual ankle/toe LBS sheet were rigid or as if polyhedral support height was C1. An actual articulated contact trajectory must resolve per-material weighted derivatives and support changes in time, with the full finite source surface.
- Current 3D static rolled-reach remains NO-GO: existing prior results neutral/fitted stance-height interval failures 286/110 at unchanged measured legacy height bands (and actual toe lowest is mid). We did not lower the pelvis, translate stations, or rerun a new solver to hide this. Prior [world flat bridge](https://github.com/proofgauge/morphstage/blob/11d5b08e6b9dc9335c7fb25c4d50a4d08a5da365/docs/world-ik-bridge-real-evidence-20261225.md) failed real reach/root excursion; independent [HOLD source route attachment](https://github.com/proofgauge/morphstage/blob/dc1065401a9e8074bc42c6355fb702da8c75178a/docs/hold-world-route.md) demonstrates straight coordinate invariance but curved tangent contact slip. The present diagnostic covers only sagittal pitch, no yaw/route turns, multi-support root dynamics, knee real articulation, skin corrective motion, cloth or image quality.
- User's natural walking/foot/cloth goal unchanged: keep source contact identities, actual FK/skin positions, heel/forefoot mechanics, realistic root motion and contact continuity. No gait/garment/hair/art change and no new placement.

Reproduce with the exact verified original GNM data and prior branch sources:
```sh
python tools/diagnose_world_sole_roll_compatibility.py --local-only --fixture tests/fixtures/world_footfalls_v1.json --bind neutral
```
For fitted or both, use the already independently verified joint-aware runtime and data (fd3324cd, local `gnm_io.py` blob a394c15806a16a05baf466c0547df5e07fc686b5); the diagnostic explicitly refuses unavailable fitted binding. Observed exact source replay used both in the read-only CPU environment. QA `docs/qa/world-sole-roll-compatibility.json`; no raw asset or coordinates committed.
