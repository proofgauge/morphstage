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
permission, ordinary CI or dependencies. **The actual frozen-pose trial has now been run and is NO-GO.** The initial numerical/contact success is not a wearable shape pass.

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
load and the prior fine-only 24 sweeps took 72s. The actual coarse-to-fine runtime and failure are recorded below. Do not launch a full 60-tick interval on this state. The separate CPU reduced-resolver idea needs exact body,
joints, collision normals and pre-contact shape equivalence evidence
before it may reduce the full pipeline's internal sample cost.

## Exact formal one-pose result: NO-GO despite local material feasibility

The exact b66538d source on the prepared official-GNM repository was run
with the documented pytest command, in read-only mode with bytecode/cache
disabled. 1 numerical test passed, 1 actual test failed in 253.36s.
The verified model digest and full diagnostics are recorded in the
[scalar result](evidence/chiton-row-055-20261225.json).

The actual body capture took 226.74s; the coarse solver took 20.77s and
the fine check 1.72s. At sweep 0 the same pre-contact pose had maximum
material ratio 1.00175 and bad vertex/center/edge counts 3/7/10.
At coarse sweep 4 all three sampled contact counts were zero but maximum
strain was 1.08449. At sweep 8, **sampled body clearance and all material
upper-extension gates both passed**: 1.0790000000000002, exact fixed pins,
same-row circumference error about 5.55e-17m, no bad sampled vertices,
centers or edges. The fine solver accepted its initial guess at sweep 0.
This is a real improvement in the local feasibility constraints compared
with the rejected fine-only 24-sweep result.

It is not a wearable shape pass. Minimum garment height rose from
0.12710m to 0.37825m (about **251mm**), maximum row displacement was
285.33mm, and the mean pelvis-local forward hem coordinate moved from
+0.00603m to -0.09812m. The [cloth-only actual PNG](evidence/chiton-row-055-cloth-only.png.base64)
contains pre/static/coarse/fine front/side pairs; the sharp local spike
is gone but the lower garment has severely shortened and curled upwards.
The former maximum-extension-only constraint leaves a compression/
upward-displacement escape route. That shape must not be accepted.

The existing all-garment outside-body assertion passed; the existing
all-layer assertion failed on **chiton -> belt: 347 covered pokes**.
Both of these particular layers, the shared body/joints/asset and
their topology are unchanged by the candidate's lower-only replacement
(the test explicitly verifies other layer arrays exactly). Thus this
deterministic unchanged pair is an independent existing-pose problem,
not a new lower-material contact result. A separate full baseline gate
was not executed here. The waist/95%-coverage assertions after that
failure were not reached and no full safe image was emitted.

A next trial must prevent gratuitous vertical/compression escape:
coarse contact updates only through their actual horizontal normal
gradient in a bounded trust region, fine initialization with a
gravity/pre-shape objective and a bilateral structural length check
while preserving the original 1.08 maximum material extension, and an
explicit hem-drop/coverage gate independent of unrelated layer failures.
Do not redefine fabric rest to the shortened result, disable the
covered-poke pair, or infer dynamic lag from a frozen-pose solve.
