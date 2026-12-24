# Route-to-character coupling audit (design only)

Audit base: accepted character source
`a5ad5be9e2f551050d459f0795e54a5322a9bc1b`; independent route source
`73b7fe09cc6389c66490f30a7d0e2d777756b917`.
The route sampler's nine numerical cases were demonstrated directly in both
runtimes. A character, stance foot, garment or renderer has not been connected
to it. No schema or production code is changed here.

| Boundary | Existing behavior and remaining risk | Proposed separate acceptance |
| --- | --- | --- |
| Distance and pose phase | Python `motion._gait` and Studio `motion/engine` use elapsed time divided by period (walk 1.08s, run 0.70s). Their nominal step distances 0.56/0.82m imply full cycles 1.12/1.64m, not the route fixture's 0.8m nominal distance. They also add time-driven root Z travel. Applying both that travel and route world position would double locomotion. | Define one world root driver and preserve only validated pelvis-local bob/sway and articulated gait from the pose. Derive a continuous actual gait phase integral from travelled distance and validated stride length as a function of gait/morph, not a discontinuous switch of `distance/stride_mode`. The route phase is nominal, not a measured foot cadence. Validate world root XZ and full-cycle/step conventions independently. |
| Foot anchor and route turns | Python `plant.plant_locomotion` and Studio `motion/plant` hold a bind-selected stance-foot sole using a time-dependent half-cycle and prior sampled anchor. Final Python placement/yaw is applied later. Local anchor plus moving/rotating route placement is not a world-locked foot; a sampled-time anchor can change after seek, and pelvis shifts may take the root off the path. | Establish each stance/contact interval on the canonical gait schedule, hold its actual **world** target through turning/moving, and solve reach/joint limits in the corresponding inverse root transform. Route ground and pose contact are one coherent world frame. Check sole height, world tangential drift, penetration, reach, permitted root corridor, alternating contacts/double support and pose continuity on real GNM across multiple strides and turns, not a pose-local equality. A failed reach must inform an explicit route/gait feasibility choice rather than silently move the root through the corridor. |
| Stops and restart | Route's zero speed and constant nominal phase during hold/turn are mathematically correct, but freezing an arbitrary gait phase can stop a midair swing foot. The existing plant resets when support is not walk/run; simply changing clip when speed reaches zero would discard anchors. | Plan the final step/weight transfer and a stable supported stop before the scheduled zero-speed event, and plan deliberate pivot steps for in-place turns. No scripted root teleport, instantaneous planted-foot twist or arbitrary phase reset. Preserve actual feet through walk/run transition, stop, hold and restart. Verify the real gait can satisfy the commanded stop distance; if it cannot, explicit motion/route adaptation is necessary. |
| Relative wind and secondary motion | Python `character.evaluate_character` estimates velocity by prior `pose.root` samples, caps it at 3m/s and hands it to `wind_vector` before final placement. Studio `Humanoid` currently calls `windForce(wind,t,[0,0,0])`. Neither is a general route-directed world relative velocity; sample-order dependence already exists. | The route gives analytic translational velocity `v*(sin(yaw),0,cos(yaw))` in world XZ for moving phases and zero translation while stopped/turning. Subtract that from the world air vector with the existing documented scale/cap policy, transform once to the actual local deformation frame if needed, and avoid a second yaw or subtracting old clip travel. Turning may still create local rotational air/body motion; true garment inertia needs its own previous-state/contacts, not a phase shift or force reset. Verify Python/Studio world/local axes, stationary external wind, still-air travel, curved route, stop/restart, fixed-tick secondary state and replay. |

The route sampler's direct report contained equal numeric geometry and timing
in both runtimes; that alone does **not** prove path following, actual
foot-ground contact, stop balance, fast turning, collision with actual road
terrain, physical cloth, or camera alignment. The combined PR10 actual
GNM tests recorded failures in the distinct IK real walk/contact comparison
and long-stride/playback-order gates, so there is no justification for
claiming actual foot IK solved from this mathematical driver.

## Minimal integration handoff

Keep the route versioned and immutable during each test; canonical inputs
are route distance, speed, continuous heading and time. An adapter should
explicitly choose a gait/stance schedule, then produce one root transform
and actual world-space foot contact targets per canonical sample. Only
after the stationary/turn/straight real-GNM foot and anatomy gates pass
should running, curved routes, winding roads and cloth be connected.
Cross-runtime frame-rate and seek samples must reproduce canonical body,
foot anchors and relative wind, not merely the stateless route record.

The route corridor is caller-supplied in world XZ, not extracted from
image pixels. Road height, obstruction, foot clearance and root reach
remain separate validation inputs; no routes or animation movement are
authorized from untrusted external geometry. Validate finite values and
bound actual production route size/sampling before connecting an editor.
No new dependencies or external calls are required by this design.
