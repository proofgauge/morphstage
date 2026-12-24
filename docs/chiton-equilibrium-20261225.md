# Actual frozen-pose chiton feasibility: NO-GO

This branch is an isolated extension of the previous
[actual strain evidence](chiton-dynamics-smoke-20261225.md). It does not
modify the accepted static lower shape, production collision code, ordinary
CI, material rest dimensions, or quality thresholds.

The new diagnostic begins at the authentic pre-collision rigged lower
pattern at 0.55s, rather than the stretched post-static-solver free mesh.
The existing 80 supported vertices are fixed to the actual post-static
anchor positions. It measures a single frozen actual body, not simulated
time: XPBD material constraints, mass-weighted barycentric actual body
vertex/edge/center contact, then two unilateral extension-limiting sweeps
through the existing disjoint material-edge groups. The inner numerical
extension target is 1.079, while acceptance remains **1.08** for all
structural/shear and active edges. The cap is not a certification that the
whole nonlinear set of constraints is solved; later edge updates may
re-violate an earlier edge. At each checkpoint both strain and actual
sampled contact criteria must hold simultaneously. No post-contact
distorted mesh is used as a new rest configuration.

Run explicitly only in a prepared authorized actual-GNM environment:

`python -m pytest tests/diagnose_chiton_equilibrium.py -q -s`

This experiment is not included in the standard suite and is not a
production motion replacement. Its direct read-only run used the exact
candidate source and official pack; the existing solver, actual body,
all layers and official model source hash were not changed. The numeric
extension-limiter sanity test passed. The real frozen pose did **not**.

## Measured result

See the [full scalar checkpoint evidence](evidence/chiton-equilibrium-055-20261225.json).
At this actual pose the static post waist positions were **exactly equal**
to the pre-collision waist positions (80 pins, maximum shift 0). The
material starting shape had maximum strain 1.00175 but bad sampled
vertex/triangle-center/edge-midpoint counts 3/7/10. The original static
post shape had maximum material-link stretch 10.6253 and local
displacement 166.29mm.

| Reconciliation sweep | Max all material stretch | Bad vertex / center / edge | Max displacement from pre |
| ---: | ---: | ---: | ---: |
| 0 | 1.00175 | 3 / 7 / 10 | 0 |
| 4 | 1.52428 | 2 / 3 / 6 | 77.70 mm |
| 8 | 1.60465 | 2 / 4 / 4 | 91.00 mm |
| 12 | 1.66859 | 2 / 4 / 4 | 97.04 mm |
| 16 | 1.68504 | 2 / 4 / 4 | 101.34 mm |
| 20 | 1.68330 | 2 / 4 / 5 | 104.20 mm |
| 24 | 1.67453 | 2 / 4 / 5 | 106.30 mm |

The finite positions, zero pin error, floor and triangle-area conditions
hold, but neither the final 1.08 material gate nor the intersection gates
hold. Final worst signed vertex/center/edge gaps were approximately
-25.67/-15.66/-16.97 mm. This is **bounded solver nonconvergence**, not
evidence that every physically admissible cloth shape is impossible.

The [cloth-only PNG data](evidence/chiton-equilibrium-055-cloth-only.png.base64)
decodes into pre front/side, old static front/side, and relaxed front/side.
The very sharp old side protrusion is replaced by a broader smoother
bulge, but the actual numerical failure means no full-body safe image
was emitted and the relaxation was rejected. No timing response is
identified. One actual full body evaluation took 218.05s, and the
24-sweep one-pose relaxation plus checkpoint metrics took 72.00s in the
measured environment. Do not run a full animation from this state.

## Candidate next step: true-contact coarse-to-fine deformation

The problem is localized contact in a dense circumferential grid; the
exact old material has links around 14mm in the affected waist-to-hem
rows, but mesh samples can need over 50mm contact correction. A purely
local fine-grid correction distributes deformation too slowly and the
coupled nonlinear constraints conflict under the bounded sweep schedule.
Do not increase rest lengths to disguise that conflict or relax 1.08.

Investigate a coarser **whole-row translation** preconditioner for this
frozen actual pose (not a motion-follow or phase-offset trick).
For each actual contact sample, aggregate its triangle barycentric
coefficients by the corresponding circumferential row and use the lumped
area mass of each free row for its projection. This spreads a true
contact displacement across the connected ring without first stretching
its angular links. All rows within the real waist support remain fixed.
At the same time, constrain every original longitudinal/shear material
link between rows to the same maximum 1.08 via inverse row masses;
neighboring rows may move together to distribute the necessary material
bend over the free length. Contact on opposite sides of a ring may
conflict, so report nonconvergence rather than assuming a feasible result.
Then refine the full vertex grid with the actual body contact and material
constraints, preserving the original material rest and all original
topology. Reassess the same 0.55s pose and the same nonpenetration,
all-link strain, waist, all-layer and conservative coverage gates.
This proposal is unimplemented and untested. Its purpose is a
contact-driven *initial* material configuration, not a rigid-row model
of the later desired cloth inertia.

Separately, improve the actual input capture's CPU cost only after
same-state full and reduced-resolver capture of actual body, collision
normals, joints and pre-contact lower geometry is shown equivalent.
No production geometry simplification, output-FPS-dependent sampling,
unverified surrogate body, or fake temporal lag is authorized by the
observed slowdown.
