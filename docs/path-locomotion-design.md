# Road/path locomotion — proposed contract and staged acceptance

**Design only; not a shipped feature.** Goal: deliberately walk, run, stop,
restart and turn along an authored road or route, independently of camera.
Do not build this by translating/rotating the present walk clip each frame.
The real gait acceptance remains open, including the failed legacy
comparison recorded by PR 5 and original IK PR 10. The weighted-contact
prototype and fixed-world A/B preview are experiments, not adopted gait.

## 1. One root trajectory and one phase/contact plan

The path sampler is a separate pure module. Its input is an **authored finite
world XZ path in meters** (GNM/Studio +Y up, forward +Z; Blender conversion
once, (x,-z,y)). A polyline is suitable for authoring, but no moving actor
takes its instantaneous vertex tangent. Use an arc-length table over bounded,
rounded C1 joins or a smooth spline and validate that the derived curve stays
inside the authored road corridor. Sharp/cusp, ambiguous reverse and
unreachable corners are rejected or require an explicit stop-and-turn; never
silently cut across a road, teleport or rotate a planted foot. V1 is a
single level, known-height road; grade/steps/uneven terrain, road detection,
traffic, avoidance and automatic camera tracking are separate features.

Provisional sampler interface (agree with shared Python/TS sampler first):
`sample(distance_m) -> {position_xz, tangent_xz, curvature}`.
Single authored monotonic time plan `s(t)` specifies acceleration/deceleration,
cruise, stop/restart and endpoint hold. Compute speed `ds/dt` and signed
curvature/heading analytically or from a validated bounded interpolation.
Speed and acceleration limits, turn rate and curvature-speed bound are
configured, finite, explicit and shared; `v² |curvature|` limits turns.
Forward/backward feasibility passes must brake before an impossible corner
or endpoint. Do not apply fixes based on render-frame delta. Cache immutable
plans by path/rig/morph/clip inputs, not by last sampled time. Recompute when
the user changes an input.

Gait planner consumes `(t, s, v, heading, curvature, desired mode)` and
produces a frozen event list: left/right lift, planned landing distance,
foot heading, heel/sole/toe contact intervals, swing and flight intervals.
Phase follows **traveled distance / stride length**, not render frame count
or a fixed clip clock: use the integral of ds/stride(v, mode, leg length).
Stride/cadence are bounded and calibrated from the actual actor. Plan a
feasible final shortened step, transfer weight to both feet and finish in
an idle-compatible stable stance; freeze locomotion phase at zero speed,
not with a foot left mid-air. Restart from those same anchors, not clip
phase zero. Run remains a separate contact/flight mode; transition through
a physically reachable step without equating walk double support and run
flight. Walking generally needs at least one support throughout; do not
force both feet planted in running. No retreating root or hidden foot slide
to compensate a bad schedule.

## 2. Feet actually stay in the world

Plan each left/right **landing** from the route position and its own future
tangent, with lateral step width, turn-facing toe yaw and actor-specific
sole geometry. Heel/toe/flat contact patch uses the calibrated actual GNM
morphed foot references and per-source LBS correctives. Freeze its world
anchor/orientation upon landing for its contact phase, even while the
parent pelvis turns. Switch the contact patch from heel to forefoot as
roll transfers load; the ground remains fixed. The swing changes heading
smoothly *before* touchdown, with continuous clearance and zero touchdown
velocity relative to ground. Inner/outer step geometry around turns differs;
only change the next unplanted anchor (not a planted foot) when steering.

Refactor the isolated straight solver into one function that takes explicit
world pelvis proposal, each foot's planned target/yaw/roll/contact state,
and the current segment tangent/knee bending plane. Reuse the existing
weighted finite-iteration contact residual callback, actual joint lengths,
correctives, rig ROM and full foot mesh; generalize its straight +Z target
construction and sagittal solve, **not** just add a final rotation. Solve
reachable root/leg constraints together; reject unreachable targets or
unconverged contacts, never silently clamp bone lengths. A turning pivot
needs a separately tested contact contract. The current weighted straight
experiment has not proven this 3-D turn solve and the pose still needs
natural pelvis/arm counter-motion. Review those independently before
coupling them. Use one authoritative root translation, orientation,
velocity and resulting joint transforms to deform body, garments,
accessories, hair and collision normals; no second `plant_locomotion`,
no independent scene-group motion. Derive relative wind from the same
deterministic world velocity, not previous render frame or camera.

Root implementation points at fixed main bd97aae:
- `blender/lib/motion.py` and Studio `motion/engine.ts` currently expose
  straight `locomotion_travel` / `locomotionTravel` and clock-based poses.
- `blender/lib/character.py` and `humanoid/Humanoid.tsx` skin and plant whole
  body and garments. The former's static `_xform` placement is not an
  animated ground-contact solve (returned joints/normals are not all
  placement-transformed); Studio applies legacy plant and zero-velocity
  wind separately. Path integration must make these world spaces coherent.
- Camera helpers currently use nominal straight travel. Introduce a
  separate actual root sample as a camera *input* only for explicit
  follow mode; an authored fixed camera never affects contact or phase.

## 3. Opt-in, versioned contract

First make the sampler/planner, contact events and synthetic data fixtures
standalone, with no production call sites. Proposed optional
`animation.locomotion` object in both JSON schema and Studio SceneDocument
only after the independent stages pass (not live yet): explicit coordinate
space, path points/control data and corner policy, nominal distance/time
plan or speed/mode/stop intent, named actor and endpoint policy. Define one
canonical JSON representation, validate bounded lengths, finite values,
monotonic times/distances and mutually exclusive keys. First iteration
supports only one actor, ordinary walk/run/idle, identity placement,
static morphs and no conflicting sequence/BVH/pose keys or arbitrary
joint overrides; reject rather than ignore conflicts. Later explicit
composition can handle placement, multi-character, morph edits and
externally authored poses. All current scene.v1 documents without
locomotion must be unchanged in both runtimes. Older clients must not claim
to render an unsupported path. No external animation assets or paid APIs.

## 4. Explicit staged gates (pass all before main)

1. **Math sampler**: shared exact JSON fixtures for straight, smooth left/right
   arc, sharp/cusp rejection, duplicate points, bounds, acceleration,
   stop/restart, endpoint and curvature-limited speed. Strict arc-length,
   bounded tangent change, no corner/corridor shortcut, no NaN.
2. **Root/gait planner**, synthetic only: deterministic common ticks at
   24/30/60 FPS, reverse and random seeks; unchanged same-time coordinates,
   heading, phase, contacts and step events; static stop at non-loop phase
   with two supports for several seconds; restart from same anchors; path
   start/end exact world coordinates, no overshoot or extra step. Validate
   requested duration infeasibility; no silent rescaling. Test left/right
   symmetry, lateral reach, very short segments and high curvature.
3. **Actual official GNM contact**: compare straight legacy and isolated
   weighted solve using same actual morphs; require exact actual sole/full
   body correspondence, no penetration beyond prior numerical tolerance
   (2e-5 leg lengths), world contact target residual within existing strict
   gates, no XZ contact skate or yaw slip; heel/toe pairs and sliding
   velocities, knee/ankle ROM/leg length, true swing clearance, root
   velocity/jerk, stance transitions, cadence and travel. Add L/R curve,
   approach-stop-restart and explicit endpoint fixtures; track before,
   through and after every turn. Preserve all old measured failures and
   separate anatomical, physically planned-contact and legacy comparative
   metrics. Never lower a failing threshold merely to pass. Running
   separate flight/landing/clearance gates; unsupported mode stays rejected.
4. **Actual images/motion**: same GNM asset, actor, outfit, lighting, scene,
   fixed world camera in both cases, genuine 24/30 FPS (no interpolation).
   Side + front/oblique + overhead route view; static snapshots and
   several complete cycles before/during/after turns and stops. Inspect
   body/arms/feet/clothing/hair at original rate. Verify shoulder/hip natural
   counter-motion, heel-off, balance, no obvious snaps/skate or garment
   clipping. Numerical contact success cannot substitute for motion quality.
   Human gait context: [van der Zee et al. (2022)](https://www.nature.com/articles/s41597-022-01817-1)
   speed/step-modulated measured motion/force, and
   [Fukuchi et al. (2018)](https://pmc.ncbi.nlm.nih.gov/articles/PMC5922232/)
   speed-specific healthy gait. They are reference evidence, not measured
   validation of this artist's rig; no copied raw assets.
5. **Integration**: Python/TypeScript shared fixtures, official asset CI,
   existing test suite and real bake pass; scene import/export roundtrip
   including unknown/invalid rejection; all old no-path renders unchanged
   under exact same input. CPU profiling under existing limits and no new
   dependency. Adopt only independently verified non-regression and
   visible quality; retain failed experiments off main.
