# Standalone road/anchor planning preview (not actor motion)

Independent experiment based on validated pure route/footfall planner
`154fd692cfe32d609b0a2480d219ea56c0749bf7` and evidence/docs
`75973d73d5125aa9f5b0577e9a526d980896e349`. The existing planner and its
route/anchor regressions are unchanged. This branch is not an adoption of
actual walking, turning, running, cloth dynamics or path-following
animation. Prior actual GNM gait failure and inaccessible official CMU source
remain separate, unresolved problems.

## User-visible operation and independent input

In the Studio's right-hand panel, open **Road plan / 道の足配置（実験）**.
The panel is closed initially, calculates nothing on app startup, has its
own editable JSON and time slider and never takes or updates the actor's
scene, time, pose, GLB, camera or animation. Change inputs, press **Plan
anchors / 足配置を計算**, and scrub the independent time slider. Editing
invalidates the old preview rather than leaving stale anchor graphics.
Reset restores the sample, not the main scene. It is available even
before GNM model readiness because it is a two-dimensional plan, not a
fallback human rendering.

Example input (separate from `morphstage.scene.v1`):

```json
{
  "schema": "morphstage.route-preview.v1",
  "mode": "walk",
  "width_m": 0.8,
  "speed_mps": 1.2,
  "waypoints": [
    {"x": 0, "z": 0},
    {"x": 0, "z": 2, "stop": true, "hold_s": 1},
    {"x": 2, "z": 2}
  ]
}
```

- World XZ metres, Y=0, +Z upward on the map, +X positive right on the
  displayed paper (stage +X is anatomical left when facing +Z). **Full
  width_m**, not half-width, represents a finite planar corridor around
  the original ordered polyline; the existing footfall planner receives
  half-width. speed_mps is a positive walking speed cap, not constant
  velocity; each optional waypoint speed_mps overrides its outgoing
  segment (last point has no outgoing segment).
- Start and finish are stops; interior stop or positive hold_s requests
  stationarity. A sharp nonrounded turn uses the old deterministic stop-
  turn planner. Optional round_radius_m on an interior non-stop point
  requests a rounded corner, conservatively capped by available path
  geometry and corridor; positive radius with a stop/hold or endpoint
  is contradictory and rejected. If a rounded corner is not available
  under the actual planner, its actual fallback is shown.
- Existing tested timing: 1 m/s² acceleration/braking, 1.5 rad/s yaw
  limit, 1.5 m/s² lateral acceleration, .8 m nominal route phase;
  footfall constraints unchanged. Explicit .10 m lateral reference +
  .05 m margin are reserved within the half-width before route rounding.
  These are planning bounds from the successful synthetic fixture, not
  a measured human gait. No input permits run flight.
- Gray wide stroke renders the polyline's planar corridor, gray dashed
  centerline and green route reference; actual line/arc primitives are
  sampled, white dot and line show root reference and heading. Blue left
  and amber right dots show initial/actual planned touchdown anchors.
  Strong filled circles indicate current fixed support; hollow circle
  is next planned target during swing, not a moving shoe. The visible
  drawing is only a top-down plan; no actual road geometry, terrain,
  body/foot sweep, balance, heel/toe articulation or collision avoidance.
  Ordered self-crossing routes are permitted without claiming spatial
  actor safety. A no_plan result displays only the route reference and
  failure reason, no fabricated anchors. It means this bounded solver
  did not find a plan, not a proof that no human could traverse a path.

## Bounded data contract and scene non-regression

Strict complete top-level keys and known point keys; typed finite numbers
and Boolean stop only. Text JSON UTF-8 at most 16,384 bytes, 2–16 waypoints,
X/Z coordinates within +/-1000 m, consecutive points at least .02 m apart,
total authored path at most 30 m, speed cap .2–2 m/s, full width .1–10 m,
hold .0–30 s each/60 s total and radius .0–10 m. These are preview budget
limits, not release limitations for future actor walking. A geometrically
valid narrow or short route may receive an honest no_plan. Input rejects
unknown fields, actor/scene fields, wrong schema, run, invalid finite ranges
and malformed JSON; no code, URL, raw model import, plugin or dependency.
Both runtimes parse standard JSON (duplicate object keys have JSON parser
last-key semantics before strict normalized-object validation). Programmatic
input is copied/normalized; queries do not mutate input or prior events.

The isolated Python module `blender/lib/route_preview.py` and TypeScript
`packages/studio/src/motion/routePreview.ts` call the existing planner
directly, not a second simplified trajectory/placement algorithm.
`RoutePlanningPreview.tsx` uses only its local React state; existing
Studio App change is one import and one component insertion (after removing
those two lines the fixed-base App is byte-identical). Existing scene
schema, presets, controls, timeline, renderer, actor and save/import
functions have not changed. Do not serialize a pure plan as a usable
actor route or replace the existing movement until actual body/foot
contact/ROM/continuity, garment and wind coupling gates pass.

## Executed evidence and limitations

Fixed candidate before this note `e2b656d1982acc90c2466c19edb88575222adc04`:
all seven new/edited implementation/fixture/test files retrieved
byte-identical. Shared 7 cases plus 21 invalid fixture cases, text/range/
scene separation and UI static-render assertions. Python direct in-memory
exact-source tests **30/30 passed**, read-only no cache; separate TypeScript
transpilation/independent runtime checks **31/31 passed**, all seven
common document/route/event/21-sample SHA-256 digests identical, and
an additional exact final map SSR result passed: planned example 2 initial
anchors, 12 touchdown markers, 2 current support at t=0, one support and one
swing target during first swing; rejected narrow route map has corridor
and no anchor markers. Idle component SSR remains closed/no SVG/no computed
result. Final exact TypeScript overlay (all implementation/tests/fixture and
App against validated baseline, existing compiler/deps, Studio working
folder, read-only noEmit compiler API) reports **0 full Studio diagnostics**.
These are direct read-only harnesses, not formal file-based pytest/Vitest,
CLI build, browser screenshots or interaction.

| Case | Plan | Route distance | Touchdowns (pivot) |
| --- | --- | ---: | ---: |
| Stop / 90° turn / 1 s hold | found | 4.000 m | 12 (4) |
| Straight | found | 4.000 m | 8 (0) |
| Allowed round | found | 3.785 m | 11 (0) |
| U-turn | found | 4.000 m | 16 (8) |
| Ordered self-crossing | found | 7.657 m | 28 (12) |
| Full width .10 m | no bounded plan | 4.000 m | 0 |
| Short .10 m stop-to-stop | no bounded plan | .100 m | 0 |

Formal tests: `pytest tests/test_route_preview.py`,
`npm --prefix packages/studio test -- tests/route-preview.test.ts`
and full Studio typecheck/build using the existing authorized dependencies.
Preserve earlier exact route/footfall gates and existing scene tests.
Actual browser usability, visual rendering/interaction and integration onto
current accepted main require independent verification. No real source
acquisition, real actor motion or professional rendering is claimed.

### Independent root validation (2026-12-25 JST)

Exact source candidate a4ec853c2eb9d56394515d5728d6939966dc1192:
formal file-based pytest (route preview, trajectory, footfalls) **53/53**,
Vitest on the authorized existing 4.1.12 install **55/55**, full Studio
TypeScript typecheck passes. No browser interaction was run. The isolated
22-path patch applies onto accepted main 297284c99670184f82c954fe0f65f0e49b57b79e.
All 21 new paths were byte-identical to the source candidate before
this evidence note; the existing App differs from accepted main by only
the two expected import/placement lines. Dependency lockfile unchanged.
The same formal Python tests on the main overlay **53/53**; Studio
54/55 on first concurrent local execution, with the continuous route test
hitting its existing 5 s timeout while CPU render jobs ran (11.006 s
reported), no assertion mismatch reported. Do not relax timeouts
or cardinality. Retry with existing free CI and keep HOLD until full
evidence. The preview remains a planning-only experiment, not walking
animation and not user-ready without review.
