# Hem-preserving frozen-pose relaxation: untested candidate

This is a separate continuation of the
[actual row trial failure](chiton-row-preconditioner-20261225.md), not a
replacement of the verified source or the failed rows branch. The formal
prior 0.55s trial reached simultaneous sampled-body/max-strain feasibility
(all structural/shear links max 1.079, sampled body counts zero) at coarse
sweep 8, but its skirt hem lifted about 251mm and curled up. The existing
all-garment layer gate also failed on the unchanged upper chiton/belt pair
with 347 covered pokes. The previous actual NO-GO and source/test modules
remain unchanged.

## Constrain the escape route rather than relax an existing test

The coarse initialization is still a contact-driven translation of complete
circumferential rows with actual lumped area masses and barycentric
contact coefficients. Its translational degrees of freedom are now XZ
only. For measured contact unit normal n, use horizontal gradient
`g=(n_x,0,n_z)` and denominator
`||g||^2 sum_r(w_r^2 invMass_r)`. This preserves the natural
vertical pre-pattern during the coarse solve, prevents using a large
upward translation to avoid the legs, and admits that a near-vertical
contact with no horizontal gradient can remain unresolved until fine
relaxation. Same-row circumferential link lengths remain unchanged.
Longitudinal and shear links use the original material references and
horizontal projected gradients. Complete true waist rows are fixed.

A numerical trust region is scaled by the measured initial actual
contact deficit `max(BODY_CLEARANCE, BODY_CLEARANCE - worst_sampled_gap)`.
Each horizontal row displacement is bounded by twice that amount; each
individual correction by half. A small return-toward-pre objective and
bounded row regularization prefer a minimal displacement across the rows.
These are numerical initialization controls, not new collision tolerances
or a measured fabric law. If the bounded solve cannot find a feasible
state, it reports failure; it must not push a row arbitrarily far through
a nearly singular horizontal gradient.

The original 1.08 maximum structural/shear and active-material extension
gates remain mandatory. In addition, true structural links (the original
stretch-compliance subset, including pinned-only links) must retain at
least 92% of their original material length. This symmetric 8% strain
envelope is a conservative extra quality gate for this frozen initial
pattern, not calibrated linen and not a relaxation of the upper bound.
Shear's existing maximum still stands. The inner solver targets
0.921–1.079 for structural links, preserving numerical margin.
Actual wrinkles should bend material out of plane rather than collapse
its rest links. The median hem's waist-to-hem vertical drop must remain
at least 95% of the same-pose pre-collision pattern; this extra geometry
gate catches a grossly shortened garment even when sampled body clearance
and maximum extension pass. The existing front/side 95% coverage and
continuity gates are also unchanged.

The fine stage keeps the original material definition. A small
deterministic proximity-to-pre regularization and downward
`g dt^2` objective bias the initial pose toward hanging fabric; actual
mass-weighted vertex/edge/center contact and bilateral structural
projections then reconcile feasibility. This is a bounded frozen-pose
gravity-biased projection, not a time-varying simulated fabric state or
calibrated settling. The fine stage checks after at least four sweeps,
so a contact-only coarse solution cannot immediately count as a
gravity-biased initial configuration. At most 24 coarse and 24 fine
sweeps; no full temporal sequence.

## Test and report

Prepare the verified official GNM pack using the existing authorized
process. From the exact candidate checkout, run the isolated diagnostic
(with cache disabled in a read-only environment):

`PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -p no:cacheprovider tests/diagnose_chiton_hem_equilibrium.py -q -s`

The numeric function tests the projected normal and blocked vertical
contact, measured trust cap, bilateral structural compression correction,
fixed supports and explicit hem-shortening rejection on the independent
nonhuman profile. The actual trial evaluates **one** actual 0.55s pose,
preserves lower source correspondence/pre-rest and actual waist support,
records both stages, and measures real body, layer, waist and coverage
checks independently. The unchanged baseline layer gate and candidate
layer gate are each executed, rather than suppressing or ending the
diagnostic early on the known upper chiton/belt pair. Every recorded gate
must pass for acceptance, including new material/hem and existing
coverage. The actual lower-cloth-only comparison may be emitted for
failure diagnosis; no full body-safe image is emitted on any gate
failure. No dynamic delay is claimed.

The candidate has **not been executed**. The read-only shell rejected
temporary-file creation for the attempted inline numeric invocation.
No alternate write path, package install, new model download or
permission bypass was attempted. A normal, separately prepared exact
checkout is needed to run the tests. Prior quantitative NO-GO records
remain valid and separate. The earlier row trial took 226.74s for one
actual full capture; CPU improvements require exact same-state capture
equivalence evidence before changing the actual input path.
