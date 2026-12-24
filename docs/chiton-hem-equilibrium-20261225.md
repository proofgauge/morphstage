# Hem-preserving frozen-pose relaxation: measured NO-GO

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

The first inline numeric invocation was blocked by a read-only temporary-file
restriction and no alternate write path or permission bypass was attempted.
Root subsequently prepared a separate exact a384dec checkout with the already
verified official pack. The formal read-only test below used that checkout,
existing dependencies, and no bytecode/cache writes or new download. Prior quantitative NO-GO records
remain valid and separate. The earlier row trial took 226.74s for one
actual full capture; CPU improvements require exact same-state capture
equivalence evidence before changing the actual input path.

## Actual frozen-pose test results

[Full scalar evidence](evidence/chiton-hem-055-20261225.json) from exact source
`a384dece1149b96c5b91ecab661b9e895b058023` using actual official GNM Body v4.0:
**1 passed (numeric), 1 failed (actual) in 388.72s.** One actual same pose
at 0.55s only, no temporal dynamics. Full body input 199.15s, coarse
60.29s, fine 106.60s. True 80-waist-pin shift remains zero.

| Measurement | Coarse final (24) | Fine final (24) |
| --- | ---: | ---: |
| Max all material extension ratio (limit 1.08) | 1.184213 | 1.572091 |
| Min structural ratio (limit 0.92) | .936184 | .908390 |
| Bad sampled vertex/center/edge | 2 / 6 / 9 | 1 / 4 / 6 |
| Median hem drop / actual reference | 1.0 | 1.011257 |
| Garment min Y | .127103m | .120535m |
| Maximum displacement from original pre | .059633m | .095747m |

The original reference drop was .772807m, new fine drop .781506m.
The coarse horizontal trust passes, vertical offset stays exactly zero
and same-row link delta remains floating-point noise; the prior 251mm
hem lift and 285mm row escape are absent. The fine candidate's genuine
waist gate passed; both front/side old lower projection retention
.964218/.973826 exceeded the unchanged .95 gate, and both continuity
values were 1.0. These are important observed gains, not an overall
acceptance decision.

Every independent existing gate was executed at the same actual pose.
Baseline all-body passed; baseline all-layer failed **chiton -> belt
347**. Candidate all-layer independently failed on that exact same
pair; candidate all-body failed on its one bad lower vertex
(signed gap -18.387mm). The additional fine center/edge checks reported
worst -16.272/-15.078mm. Candidate material/contact/hem joint acceptance
remains false despite passing the hem part, because both the upper
strain and bilateral structural compression thresholds and the actual
contact gate fail. No full safe character image was emitted.

The [actual cloth-only image](evidence/chiton-hem-055-cloth-only.png.base64)
shows pre/static/coarse/fine front/side pairs. The sharp static spike
becomes a gentler side deflection and the lower garment retains its
length, instead of the previous curled-up hem. It is not evidence of
body-safe dynamic cloth or measured temporal lag.

**Stop here; no full motion run.** Multiple bounded local feasibility
solvers have now demonstrated a geometry/contact tradeoff. Before
more coefficient changes, measure the same actual body pose(s) in
pelvis-relative cross sections and compare the original material ring
length/area to the clearance-expanded actual lower-skin support hull
perimeters. This is a same-height-plane geometric diagnostic, not a
general proof that all draped configurations are infeasible. If there
is insufficient material ease for the measured leg range, design one
immutable broad fabric cut with appropriate waist gathering/fold slack
from the real pose envelope, not an inflated rest mesh every frame or
the previous distorted post-solver lengths. If the material is
sufficient, investigate a genuinely coupled global contact/material
optimization instead of increasing local projection passes. First prove
the reduced-resolver actual input equivalence to make more than a single
sample affordable. The independently confirmed unchanged upper chiton/
belt pair needs a separately scoped physical layer repair with its
existing clearance criterion preserved.
