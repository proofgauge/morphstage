# Minimal route-to-actor contract (design only)

## Exact local route test evidence

Root's local formal test record for the pure trajectory source
`73b7fe09cc6389c66490f30a7d0e2d777756b917` is:

| Check | Result |
| --- | --- |
| Focused Python pytest | 10/10 pass |
| Focused Studio Vitest 4.1.12 (patched local dependency lock) | 10/10 pass |
| Full Studio TypeScript typecheck | pass |

The local security-corrected dependency lock was used in the formal Studio
environment without changing the route source/fixture/tests. The independent
read-only numerical evidence (nine route cases and 660 reported
cross-runtime numeric fields, zero differences in that environment) is
already preserved in [route evidence](evidence/route-trajectory-v1-direct-20261225.json).
This local formal record does not assert a public full CI run or an adopted
main branch. It confirms the isolated motion-driver math, not any rendered
human actor, foot-contact or cloth/hair implementation. The current accepted
production base is `a5ad5be9e2f551050d459f0795e54a5322a9bc1b`; reparenting
and full integration acceptance remain separate.

## One canonical actor clock, not four independent animations

The integration adapter is deliberately deferred until natural walk/run
gait and real foot-contact readiness are established. It should own a
single immutable scene revision keyed by actor, route, body/morph/rig,
motion settings, garment/hair topology and weather configuration. A
fixed canonical physical tick is shared across route, gait, contacts,
hair, cloth and relative air. A 120Hz diagnostic tick has precedent in the
cloth experiments, but its production choice is subject to accuracy/CPU
evidence. A display request samples that canonical timeline, not another
physics step. A new scene revision invalidates incompatible state.

At tick t:

1. Sample the pure route: XZ position, continuous yaw, speed, arc distance,
   acceleration and stop/turn state. Preserve exactly one author of
   horizontal world root travel; do not also add elapsed-time gait root Z.
   Keep only supported local pelvis movement and actual pose, then apply
   world placement/yaw once. Route distance-phase is a nominal reference,
   not the old measured full gait stride. Use an explicit requested
   walk/run mode and a validated gait/stride scheduler with continuous
   accumulated phase across modes.
2. Determine actual stance/swing and support intervals; maintain
   world-space actual foot targets, inverse-transform for the real rig
   constraints, and validate foot reach/body/ground clearance. Root
   XZ/corridor and contact objectives must be mutually feasible. No
   teleport, local-space foot anchor carried along the moving route, or
   silent phase reset. The commanded full stop needs a reachable final
   planted step and supported transition; zero route speed is not a command
   to freeze an airborne foot. In-place yaw turns require real pivot/
   stepping behavior, not twisting the whole actor on locked feet.
3. Derive world translational velocity analytically
   `(v sin(yaw), 0, v cos(yaw))` from the same canonical route. The moving
   arc angular rate is `-sign * v/r` with the route's heading convention;
   the stationary turn differentiates its cubic smoothstep
   `delta * 6u(1-u)/duration`. Holds and straight sections have no yaw
   rotation. External world air, translation and any later physically
   modeled angular/local body motion use the same time. Subtract actual
   motion from external air, convert into the local deformation frame
   exactly once, and retain the existing documented force-scale policy
   until both runtimes agree on a validated change. Do not derive wind
   from the previous display request or reuse legacy clip-root travel.
4. Hair and cloth consume actual canonical posed head/body/attachments,
   relative motion and their own persistent material/contact state.
   They are not driven by the route phase alone. During a full stop,
   translation/step phase can stop while external wind, body turns,
   residual hair/cloth motion and their clock continue. Seek/repeat
   requires a canonical replay/checkpoint for these states; display FPS
   must not determine the physical history.

Render canonical snapshots only. If arbitrary-time interpolation is
later introduced, validate the interpolated foot/cloth contacts and
clearances; do not claim they match the validated tick samples by default.
Multi-actor state needs separate IDs, not the current shared preview
`hero` key.

## Hair length and count are real geometry inputs

The accepted parent's current source differs across runtimes:
Python `blender/lib/wardrobe.py:build_hair` selects scalp vertices with
a density-dependent integer step and has preset card lengths (short
0.028m, medium 0.072m, pony 0.055m or posterior 0.14m). Studio
`packages/studio/src/wardrobe/build.ts:buildHairCards` has no density
parameter, fixes step 2, uses its own root offset/direction and gives
pony cards 0.12m. Current visible card counts and lengths are therefore
not proven equivalent even before route motion. Existing scene
`hair_density` is a density setting, not an exact number of individual
physical hairs. Current wind card-tip offsets are not integrated
hair inertia.

Before claiming hair length/count control works, define which actual
geometry quantity the user edits (metre length, card/bundle count or
density, not an unverified number of individual strands), retain style
defaults, select stable scalp source IDs deterministically, and validate
rest geometry lengths/counts and root attachment in both runtimes.
A new count/length or topology creates an explicit new scene revision
or separately validated state transfer; no frame-by-frame reseeding,
geometry count changes from view/FPS, or floating roots. Actual moving
hair needs the same world/local relative air and canonical physical
clock as the body and cloth. Similar caution applies to footwear and
garment rest shape parameters; the actual cloth feasibility experiments
remain failed and must not be connected just because the route tests pass.

## Minimal implementation acceptance sequence

- Require validated actual walk/run gait and supported transitions
  first; the prior real IK contact and long-stride gates failed in
  PR10. Do not substitute the route's numeric success for that evidence.
- First actor integration candidate: one actual upright straight walk
  route, explicit start/stop, at least two real stride cycles. At
  selected canonical ticks record root position/heading, foot target
  and actual world sole positions, body/pose limits, and wind vector.
  Verify one root driver, no stance sliding/penetration, reachable
  stable stop, and identical repeated/query-order canonical outputs
  across 24/30/60 presentation requests.
- Then add actual supported sharp turn and rounded-route cases,
  walk-to-run and restart, varied true body morphs and stable state
  ownership. Check route root and actual body's permitted swept area
  against the supplied valid road/corridor; the sampler validates only
  the centerline path, not the full actor width or road surface.
- After those gates, connect deterministic hair geometry settings and
  actual moving-base secondary tests, then any separately proven cloth
  material/contact solver. Require full existing body/garment/coverage/
  visual/cost checks and cross-runtime fixed-tick evidence.

This is a contract for the next isolated candidate, not a schema change.
The input route remains finite ordered world geometry with caller-approved
corridor/units. No camera-to-world inference, road access decisions,
terrain height, obstacle navigation, external downloads, newly installed
dependencies or production entry-point changes are authorized here.
