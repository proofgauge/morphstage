# Independent ordered road trajectory prototype

**Scope:** a CPU-only mathematical path and elapsed-time sampler, not a new
human rig or gait. Existing scene schema, character/wardrobe/IK, rendering,
camera and Studio entry points remain unchanged. No external service,
additional runtime dependency, image-to-world conversion, asset download,
or new production permission is needed.

## Inputs and coordinate contract

The Python `RouteTrajectory` and TypeScript `RouteTrajectory` use the same
version-1 fixture ([route_trajectory_v1.json](../tests/fixtures/route_trajectory_v1.json)).
A waypoint supplies finite `x,z` in metres, optional outgoing
`speed_mps` (default 1.4), `stop`, `hold_s`, and `round_radius_m`. Settings
give positive acceleration, braking, yaw-rate and lateral-acceleration limits,
positive nominal stride length, and nonnegative centerline corridor width.
A true stop enforces zero speed; a positive hold adds stationary time.
Coincident successive points merge into one waypoint (hold sums, stop OR,
later outgoing speed), so they cannot cause division by zero. Repeated
locations later in the path are not merged. Nonfinite numbers, invalid
speed/settings, a zero-length route, overflow and segments shorter than
1e-9m are rejected rather than creating undefined motion.

Coordinates are world XZ, positive Y up, path at Y=0. Yaw zero means facing
+Z, positive yaw toward +X (matching the existing placement transform).
There is no implicit camera movement. The caller must provide a road
centerline in the actual world coordinate system. No projection from
screen pixels or inferred lane geometry is performed.

## Ordered geometry and corner policy

The primitive list is parametrized by accumulated arc length, not a
nearest-position search. It preserves which visit to an intersection is
intended, including out-and-back paths and genuine self-crossings.
`at_distance` / `atDistance` clamps to the ordered route endpoints and
uses the outgoing tangent at an interior piecewise-linear join.

By default the route remains exactly on the supplied polyline (up to
floating-point error), braking to zero at every noncollinear corner.
A stationary turn follows the incoming tangent into the outgoing tangent.
A true 180-degree turn chooses positive yaw in the deterministic tie.
The heading is unwrapped across multiple revolutions. Dwell and turn
do not advance travelled distance or the nominal distance-driven phase.

Only when both an explicit corner radius and a positive centerline corridor
are supplied can an interior turn of deflection angle θ below 120 degrees
be rounded. A programmed stop or sharper turn always stops and turns.
The circular inside fillet for radius r has tangent trim
`t = r tan(θ/2)` on each incident edge, arc length `rθ`, and maximum
nearest-arm distance `r(1-cos(θ/2))` at its midpoint. To derive the last
bound, each incident line is tangent to the circle at the tangent point;
the normal distance to that line increases as the circle's central angle
from that endpoint increases. The smaller of the two distances is maximal
halfway through the arc, where that angle is θ/2. The tangent locations
are interior to the two actual source segments because each trim is capped
at 45% of the smaller adjacent segment length. Two adjacent rounded
corners therefore leave at least 10% of their shared original segment.
The implemented radius is capped by the requested radius, the trim cap,
and the explicit corridor bound. Metadata exposes actual radius, trim,
deflection and deviation. A corridor is only a tube around the supplied
centerline, not evidence of the real road's width, obstacle clearance,
accessibility or legal route.

## Time, speed, yaw and nominal phase

An original edge's positive limit is its start waypoint's outgoing
`speed_mps` (for example walk then run speeds). A fillet's limit is no
greater than the two adjacent edge limits, yaw-rate times radius, and the
square root of lateral-acceleration times radius. At stopped route
boundaries the speed is zero. At other joins the speed starts bounded
by both adjacent limits; a forward pass uses
`v_next^2 <= v_prev^2 + 2 a L`, a backward pass uses
`v_prev^2 <= v_next^2 + 2 d L`. This yields reachable boundary speeds.

In each primitive of distance L with initial/final speeds v0 and v1,
the unconstrained triangular-profile peak squared is
`(2 a d L + d v0^2 + a v1^2)/(a+d)`, obtained by summing constant-
acceleration and constant-braking distances. Clamping to the primitive
speed ceiling yields triangular or trapezoidal timing. Every phase is
sampled analytically with `s = s0 + v0 t + a t^2/2`.
Speed is continuous across phase, waypoint and fillet boundaries,
including walk/run cap transitions. Acceleration is piecewise constant;
jerk is not bounded.

A sharp stopped turn changes heading using cubic smoothstep between the
unwrapped incoming and outgoing values. Its duration is
`1.5 abs(yaw_delta)/yaw_rate_limit` because the maximum derivative of
smoothstep is 1.5. Its position, speed (zero) and travelled distance stay
fixed. A positive hold follows the turn in the outgoing heading.
Initial and final holds are supported. Moving arc heading derivative is
speed divided by radius and is therefore also bounded. Angular acceleration
at line/arc joins is not claimed continuous.

`at(time_s)` clamps finite time to [0,duration] and returns position,
distance, speed, acceleration, continuous heading, stationary/moving state,
and nominal phase `distance_m / stride_m`. It never integrates a previous
sample. Seeking, repeating or presenting at 24/30/60Hz therefore cannot
alter its trajectory or phase. This phase is a reference for a future gait
scheduler, not a foot-contact lock or measured cadence. It is intentionally
independent of display FPS and contains no movement while stopped.

## Scope of tested evidence

The exact versioned fixtures cover an analytic 10m straight route
(2m/s, a=d=1m/s², duration 7s), sharp turn, bounded inside arc, changes
from walk to run and a 1.25s full stop, U-turn, self-crossing, coincident
hold, heading unwrapping to 5π/2, and adjacent oversized rounding
requests. The adjacent case caps both radii to 0.1125m on a 0.25m shared
edge, leaving a positive 0.025m line. The single 0.5m-radius 90-degree
fillet has deviation 0.14645m inside a 0.2m explicitly approved corridor.
Tests verify dense time samples (501 per route), acceleration/braking and
heading-rate bounds, displacement not exceeding accumulated path length,
path-corridor confinement, boundary continuity, stops, finite inputs,
ordered crossing arc length, FPS/query order and repeated time.

On the read-only environment the saved Python module and original test
functions (real pytest assertions, with the exact JSON provided through
the fixture read) passed all 10 focused checks. The exact TypeScript module
was transformed with Node 24.24.0's built-in transform and independently
checked against the same JSON/oracles; all 10 checks passed. These are
direct numerical executions, not formal pytest collection, Vitest or
TypeScript typecheck. The [numeric observation](evidence/route-trajectory-v1-direct-20261225.json)
records 9 routes, 660 compared numeric fields (route metadata and 7
selected times per route), and zero numerical differences in that
environment. Formal suite/CI still must run on the exact candidate:
 
`python -m pytest tests/test_route_trajectory_prototype.py -q -s`
 
From `packages/studio`:
 
`npm test -- tests/route-trajectory-prototype.test.ts`
 
Require normal full repository regressions and TypeScript typecheck before
any integration. This does not yet move a rendered character along a
road, solve anatomical gait/turns, control feet, account for grades/stairs,
solve stopping-distance hazards, constrain self-contact or cloth, infer
world geometry from an image, or provide obstacle avoidance/lane
following. The caller's waypoints and corridor must be validated against
the actual road; production route-length and input-size budgets still need
an explicit policy. The next step is a separate controlled experiment
connecting this deterministic distance/heading driver to an actual
validated gait/foot scheduler while preserving all existing pose,
body, safe clothing, visual and performance gates. No production entry
point or existing schema has been altered.
