# Civil world route / footfall output contract v1

**Independent pure route technical candidate; human actor integration HOLD.**
Base exact `b33712c8facedd6fec6c865a086f899a95612d4a`. No change to
the existing route or world-footfall planner, their settings/defaults,
scene, Studio callers, actor, pose/plant, clothes, renderer, workflow,
or existing tests. No paid service, package, network, maps service or
body assets needed.

The prior [pure world-footfall contract](world-footfalls-prototype.md)
and [formal evidence](world-footfalls-formal-evidence-20261225.md) at
`154fd692cfe32d609b0a2480d219ea56c0749bf7` remain authoritative math.
This new separate consumer-facing wrapper supplies bounded input,
explicit units and detached output only. Current underlying source
blobs are unchanged:
Python route `adc3642beb476615c921bbec8e200dc4424acb3f`, footfalls
`02684e1c59bed05cab9acfa89db61f6b7b331d08`; TypeScript route
`912ab6fee7a0348ade78704757ff89e0e6310529`, footfalls
`43893d498a16c48285f769fa8b62a6085271b2ec`.

## Independent use

Input is ordinary JSON-compatible data: local world XZ **metres**,
flat nominal Y=0, yaw toward +Z, anatomical left local +X. The path
is supplied explicitly by a civilian scene author. Do not input
latitude/longitude, a turn instruction string, actual navigation
data or world slope without a future coordinate conversion/terrain
contract.

```json
{
  "version":"morphstage.civil_world_route.v1",
  "coordinate_space":"local_xz_m",
  "mode":"walk",
  "waypoints":[
    {"x":125,"z":-48,"speed_mps":1.2},
    {"x":125,"z":-46,"speed_mps":1.2,"stop":true,"hold_s":1.25},
    {"x":127,"z":-46}
  ],
  "foot_corridor_m":0.4,
  "route_settings":{"accel_mps2":1,"decel_mps2":1,"yaw_rate_rad_s":1.5},
  "sample_times_s":[0,1,2]
}
```

Standalone Python CLI (reads local file or bounded stdin; stdout JSON,
no file writes by the CLI):

```sh
python tools/plan_civil_world_route.py request.json > planned_world_footfalls.json
python tools/plan_civil_world_route.py - < request.json
```

From a Python process import `lib.civil_world_route.plan_civil_world_route`
with this repository's `blender/` on its module path. From TypeScript
import `planCivilWorldRoute` from `src/motion/civilWorldRoute`.
Both accept the same parsed data object and return the same
JSON-compatible record. They are independent of Studio and do
not automatically connect to any existing animation or actor.

### Versioned input

Only the following top-level keys are admitted; unknown fields are
errors, never silently ignored. Required version/coordinate_space/mode,
waypoints and explicit foot corridor.

| Field | Interpretation / conservative v1 limit (ours) |
|---|---|
| version | exactly `morphstage.civil_world_route.v1` |
| coordinate_space | exactly `local_xz_m` |
| mode | exactly `walk`; run/flight explicitly rejected |
| waypoints | 2–64 ordered points; each x,z in [-10000,10000] m; adjacent distance >= .01m, total input polyline <=100m |
| waypoint speed_mps | cap for outgoing segment .1–2m/s, default inherited 1.4m/s; no outgoing segment at terminal; actual terminal speed always zero |
| waypoint stop, hold_s | stop must be a boolean, default false; hold 0–60s, total <=120s; positive hold means stop |
| waypoint round_radius_m | optional desired maximum radius 0–5m; nonzero only at interior point with explicit corridor, no hold/stop; if no rounded primitive results the request fails, actual accepted radius is returned |
| foot_corridor_m | explicit half-width .15–5m, existing planner additionally checks actual reference reach/corridor margin; not actual road/foot width |
| lead_foot | left/right, default left |
| route_settings | only accel_mps2 .1–3, decel_mps2 .1–3, yaw_rate_rad_s .2–3, lateral_accel_mps2 .1–3, corridor_m 0–2; omitted values preserve original planner defaults |
| sample_times_s | 1–256 absolute finite seconds in the exact calculated [0,duration_s], default [0]; duplicates/backward order supported and preserved |
| calculated duration/event budgets | <=180 s and <=1024 planned foot events |

A too-short movement block, inadequate corridor/pivot/swing reach or
impossible rounding fails rather than inventing stance movement.
Route turn speed and acceleration come from the existing analytic
time law. The fixed original world-footfall settings are not opened
for arbitrary out-of-scope overrides by this version. Use the exact
unrounded returned duration when requesting the endpoint; do not
introduce a one-ULP overshoot by re-dividing/multiplying it.

Input validation rejects booleans as numbers, nonfinite/extreme
numbers, unknown keys including prototype keys, non-plain objects,
accessors or array holes (TS input), and oversized work before
calling the existing planner. The Python CLI independently limits
raw UTF-8 input to 65,536 bytes and lexical JSON nesting to 16,
rejects duplicate keys (including nested), malformed UTF-8/JSON,
NaN/Infinity and exponent overflow. TypeScript API expects a
JSON-compatible parsed object; raw text parser policies such as
duplicate keys belong to its caller. This is validation of data,
not a sandbox for arbitrary executable hostile JS/Python objects.

Errors: `CivilWorldRouteError.code` is `INVALID_INPUT` for wrong spec,
schema or sample time, `INFEASIBLE` for refused bounded plan, and
`INVARIANT` for invalid output contract (stop and investigate, no
partial path). CLI emits error JSON to stderr and exit code 2.

### Output

- `route`: exact total duration, length, actual analytic peak speed,
  normalized waypoints/settings/corner decisions, ordered line/arc
  geometry with positions/stations/headings/cap, and state/time/station
  intervals. Sharp corner means stationary turn, not curve; rounded
  corner has actual accepted radius/center.
- `footfall_settings`: existing pure planner contract and lead/mode.
  `footfalls`: immutable initial world sole references and alternating
  move/pivot events with lift/land absolute seconds, stationary material
  target references and route stations. The returned plain data is
  detached; any client edit cannot mutate a later call's plan.
- `start`, `end` and `samples`: route point/speed/heading and explicit
  support classification. Stance anchor unchanged until lift; swing
  has **from/target/progress only** (no invented in-between foot mesh,
  heel-toe roll or pose). End both stance on last immutable references;
  hold intervals stationary and both stance. A staggered end is
  not proof of balance. Use absolute time, not incremental simulation.
- Mandatory `scope` flags declare planned-world-reference only and
  actual GNM IK, human natural gait, terrain/swept body, garments and
  production integration **all false**.

## Actual local independent evidence, 2026-12-25 JST

Four shared synthetic map-like fixture cases at translated/negative
local coordinates, not actual road or GIS data:

| Fixture | Route distance m | Duration s | Peak m/s | Move events | Pivot events |
|---|---:|---:|---:|---:|---:|
| Straight sidewalk |4|4.533333333|1.2|8|0|
| Right-angle stationary pivot |4|7.304129660|1.2|8|4|
| Stop 1.25s and restart |4|6.983333333|1.2|8|0|
| Rounded 90-degree corner, actual radius .8m |5.656637061|7.870796327|.8|11|0|

All exact event lift and land boundaries plus dense absolute time
samples preserve previous/target anchor identity, world Y=0,
alternating explicit supports, stationary hold and pivot, and
detached re-query after modifying output. Same-time repeated and
backward seek identical. Separate geometric checks independently
test explicit polyline corridor, planned reference anchor distance,
straight-chord reference conservative distance bound, horizontal
sampled root-to-stance reach, two-foot stance span, yaw change
bounds, speed caps, acceleration/deceleration, stationary pivot
analytic peak yaw, and arc lateral acceleration/yaw cap. This is
only planned sole-reference geometry, no actual foot swept volume.

All four case descriptions and seven fixed sample requests each,
plus independent complete plan and 101 absolute normalized-time
samples each, produce matching Py/TS SHA-256 at 1e-7 numeric
canonical sorted-key quantization, exact scalar duration/distance/
speed equality in these fixtures. 18 shared invalid/infeasible
JSON rejection cases and further direct malformed/nonfinite/
prototype/accessor/budget cases fail as specified.

| Fixture | Full fixed-sample record SHA256 | Full 101-sample record SHA256 |
|---|---|---|
| straight_sidewalk |`591d26ea1c0ed87944a1db29bd9a8a1d561541cc889fd5bceb8fb02d581481dc`|`13cdc696e240b3c5dd5cd1cb7c4deedb4e4f0f16a710aaddbf68f45dbf48f4b4`|
| right_angle_pivot |`67971e3c0c8bb0db48512eb83cf2595e09b7a53757d58a1167cd4e2680be04a7`|`226c5dff4d0ffc0154919fa00b07c5a98c452772bd454dc7ca2d45caede327ce`|
| stop_and_restart |`d618efc01e7733e16f434065cd151579b6f9f698c1daef9a63067455a8de2011`|`6285b091aa7f5c4e1974f377548e370994f8dd28fe0df2019663b976b835ce04`|
| rounded_corner |`34ee515d5dc16dcec58a6b2b6073cf24cf4651f2bf771ef556b8133a67813310`|`2ad4812578a514c58c1211d302594b8c201a5b33882c079e7fa25f166721f80d`|

Actual six new Python test functions and five new TypeScript test
functions run directly through exact in-memory source (no unverified
mock of route calculation); actual Python CLI valid stdin returns 0
and duplicate keys returns 2. TS strict compiler on new source +
test + transitive prototypes using existing project compiler
settings reports zero diagnostics. Existing Python route/world-footfall
formal pytest 23/23, no code/test edits. Formal Vitest startup could
not rerun in this read-only environment because Vite attempted a
temporary config write (EROFS); do not claim a formal Vitest rerun.
The existing exact source prior formal evidence remains, and the
new TypeScript functions were actually executed in-memory with
the same runtime prototypes and test bodies. No CI job triggered
on this research-only branch; root independent CI/QA can run next.

Normal repro on a writable approved development clone:
```sh
python -m pytest -q tests/test_civil_world_route.py tests/test_route_trajectory_prototype.py tests/test_world_footfalls_prototype.py
cd packages/studio
npm run typecheck
npm test -- civil-world-route.test.ts route-trajectory-prototype.test.ts world-footfalls-prototype.test.ts
```
No new dependency or workflow edits. Previously installed
Python/TS used; no package download.

## Worst three outstanding limitations (HOLD for human integration)

1. Actual GNM articulated heel/sole/toe reach, whole-body balance,
   swing pose, natural pelvis/trunk/arm phase and actual human
   motion remain unverified. Earlier bounded GNM transfer and
   rest-arm/body intersection studies are separate HOLD evidence,
   not silently accepted by this wrapper.
2. Actual swept foot/body clearance, uneven ground, friction,
   obstacle avoidance, cloth/hair wind, skirt/sleeve contact and
   run/flight are outside this contract. The foot corridor is
   for reference points/chords, not real road or mesh clearance.
3. Bounded local segment only, no latitude/longitude conversion,
   GIS routing, geospatial topology or arbitrary-route guarantees.
   Infeasible routes are explicit refusals and the default shape/
   timing limits are engineering bounds, not personalized anatomy.

Pure route technical candidate for independent QA, not a claim
that the human renderer has learned to walk along a road. No main
changes. About 12 minutes development/reproduction and brief
CPU execution (2026-12-25 JST); source and shared fixtures only.
