# Coarse row contact preconditioner: isolated preparation

This extends the deliberately rejected
[one-pose feasibility experiment](chiton-equilibrium-20261225.md).
At actual 0.55s the old static repair produced material stretch 10.625 and
a localized 166.3mm spike. The previous 24-sweep fine-only relaxation
improved the appearance but failed: all material stretch 1.6745 versus
the unchanged 1.08 ceiling; 2 bad vertex, 4 center and 5 edge samples
remained. Its failure and underlying observations remain in this branch.

This candidate changes no existing source or production entry point,
scene/asset data, actual material reference, quality threshold, workspace
permission, ordinary CI or dependencies. **Only the independent numeric
sanity function has been run; the new actual frozen-pose trial has not.**

## Coarse initialization, not rigid-row animation

Use the same actual pre-collision 520-vertex connected annulus and actual
complete waist rows as the earlier experiment. A row owns a translation
vector `T_r`, with inverse effective mass zero for any supported waist
row and `1 / sum(vertex relative mass)` for a free row. The actual
sample position is `sum b_i (pre_i + T_row(i))`. Aggregate the sample's
vertex barycentric weights `b_i` by row to get coefficients `w_r`.
For unilateral contact deficit `d` along the actual nearest-body normal
`n`, the row update is

`Delta T_r = invMass_r w_r d n / sum(invMass_k w_k^2)`.

Each complete row translates together, so that row's pre-contact
circumferential material-link lengths cannot be stretched by the coarse
projection. Contact can now propagate across a ring instead of placing
the full local 50mm correction at a pair of neighboring 14mm links.
If a row has incompatible body contact constraints on opposite sides,
the nonconvergence must be reported.

Every original structural/shear edge spanning two rows is still constrained
by its unchanged material reference and mass-weighted unilateral extension
projection. The numerical target is 1.079, not a relaxed acceptance gate.
The two deterministic forward/reverse sweeps use row effective masses.
A modest row-offset second-difference regularization improves distribution
across adjacent rows; this is a coarse solver preconditioner, not
calibrated fabric bending. Floor and all pinned rows remain constrained.
The original per-vertex solver and rest pattern are then used unchanged
for the fine stage; the coarse shape is an initial position guess, never
a replacement material length or a way to drive the hem over time.

This preparation does not implement true folded-pleat constitutive
behavior, continuous collision, clothing self-contact, temporal
lag, or an improvement to the actual displayed character.

## Verification and bounded next actual trial

The direct read-only numeric test of the saved source passed on the
existing independent nonhuman profile: one-row and two-row contact
projections matched the mass/barycentric oracle; every row preserved
its original circumferential lengths to 1e-12; supported rows stayed
fixed; bounded cross-row extension sweeps reduced a known stretch
perturbation. This is neither a formal pytest collection run nor evidence
of actual clothing feasibility.

Run explicitly only after the official GNM pack is prepared and approved:

`python -m pytest tests/diagnose_chiton_row_preconditioner.py -q -s`

The diagnostic performs only the same single actual 0.55s full-body
evaluation, captures the true pre-collision lower pattern, and preserves
true post-static waist anchors. Run at most 24 coarse sweeps then the
same at-most-24 fine material/contact relaxation sweeps. Check all
material and active extension <=1.08, original sampled actual vertex and
triangle-center criteria plus edge-midpoint criteria, finite and
nondegenerate triangles, exact waist anchors and floor. Preserve all
existing body, waist overlap, other-layer and conservative 95% projected
coverage/continuity gates; only when the joint material/contact test
passes can the full safe character result be examined. A failed
geometry emits only an actual lower-cloth comparison (pre/static/coarse/fine,
front and side, no human body). No temporal simulation, synthetic body
replacement or hidden threshold/edge rest changes are permitted.

The prior full actual single evaluation took 218s under that observed
load and the prior fine-only 24 sweeps took 72s. Actual coarse-to-fine
runtime remains unmeasured. Do not launch another expensive actual
evaluation or a full 60-tick interval merely because the numeric oracle
passes. The separate CPU reduced-resolver idea needs exact body,
joints, collision normals and pre-contact shape equivalence evidence
before it may reduce the full pipeline's internal sample cost.
