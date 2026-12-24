# Knee-frame finite contact versus fixed material (HOLD)

2026-12-25 JST. One actual condition, one local phase-I candidate; not
a motion solver, not a production change. Based on the verified causal
study [ea376cb346b2c20949462996462a7499c18d5333](https://github.com/proofgauge/morphstage/commit/ea376cb346b2c20949462996462a7499c18d5333).
The continuous sport hem and rejected waist experiment are unchanged.

## Fixed actual input

Use the existing athletic Greek chiton (.88 hem, linen, youtube_safe)
at the third consecutive 24-fps sample, 2/24 s, not a fresh seek.
External wind strength/gust/turbulence are zero; the existing
relative-air calculation is unmodified. No new force, memory,
cloth property, cut, scale or rest coordinate. This reproduces 63
strict right-knee triangle crossings and 169 triangle pairs under
the unchanged engineering 8-mm body clearance. Six cloth faces are
involved; their one-ring material neighbourhood is 19 of 520 rows,
with 72 incident edges and 54 potentially affected faces. The other
501 cloth rows, all skin rows, all other garment rows, rest pattern,
indices and skin weights stay exactly fixed. The 8-mm and 6-mm
clearances are engineering targets, not measured linen thickness.

The local old posed/rest edge ratio already reaches 4.3321, with
local log-area magnitude 2.3488 (area ratio up to a very large
multiplicative deformation). Do not call this a material-quality
pass simply because the previous global p95 is lower.

## One candidate, with conservative constraints

For each of the six actual near/crossing cloth faces, use the
area-weighted geometric normal of the witnessed actual knee facets
that have consistent orientation. For a single unit direction **n**,
let `h = max(dot(n, q)) + 8 mm` over all vertices of the body
triangles witnessed by that cloth face. Impose
`dot(n, x_v) >= h` on all three cloth vertices. Convex
interpolation then separates every point of that cloth triangle
from those body triangles by at least the desired support-plane
gap. This is a **sufficient**, not necessary, finite triangle
distance condition. The selected plane can be conservative if a
large cloth triangle crosses near multiple body surface directions.

The reference material edge and face areas remain those of the
actual authored lower cloth. In addition to the earlier global
p95/max absolute log edge strain no-regression tolerance (1e-5),
the phase-I solve imposes the *stronger*, individual incident-edge
and affected-face area no-regression condition. For edge rest length
L and old posed length L0, the allowed interval in this experiment is
`L exp(−|log(L0/L)|−1e−5) <= Lnew <= L exp(|log(L0/L)|+1e−5)`.
This deliberate superset of exact current-length equality allows
recovery toward rest, and must not be interpreted as physically
permitting the pre-existing 4.33× edge stretch. Face area is
constrained analogously. No modulus or weight is inferred from it.
The old rest pattern is unaltered; the real posed material lengths
and seam lengths are checked afterward, separately.

One CPU phase-I SLSQP optimization minimizes the worst unmet
support-plane gap with hard local edge and area constraints and
all exterior rows fixed. The initial common slack is 142.63021 mm.
It reports converged after 42 iterations, but the slack is still
**104.12260 mm**. Numeric convergence is not contact feasibility.
The trial's maximum displacement reaches 48.98387 mm. The local
edge max decreases 4.33207→3.92427, still grossly distorted.
No second patch/candidate was tried; a repeated measurement only
adds the analytic witness, detailed physical lengths and exact
finite-pair checks to the same candidate.

## Necessary bound: impossibility for this supporting plane, not
## impossibility of a garment

For a fixed boundary vertex p, unit plane normal n, moved material
point x and any path of connected material edges from p to x,
the projection difference is at most the sum of their allowed
maximum lengths. This follows directly from the triangle
inequality and Cauchy–Schwarz; no optimization assumption is needed.

In the actual constraint for cloth face **614**, material vertex
**308**, fixed boundary row **311**, the existing material-edge
path 308→309→310→311 gives:

- Required normal reach from the fixed endpoint: 354.185642 mm.
- Sum of maximum permitted path edge lengths: 271.471753 mm.
- Incompatibility: **82.713889 mm**, even under the larger
  no-worsened-strain interval above.

Any feasible solution to these **particular** half-space
constraints under the chosen fixed boundary and allowed edge
lengths would have to violate this upper bound. Tighter exact
posed-length preservation cannot rescue these same constraints.
This is not a claim that all physically realistic chiton shapes
or finite-distance contact responses are impossible. The single
normal support constraint is conservative; a different exact
contact manifold, larger unlocked chart, different validated
rest pattern or properly refined discretization could behave
differently. No real fabric needs 82.7 mm extra material based
on this result.

## Independent check of the failed iterate after float32 storage

Finite triangles were compared by both vertex-to-face directions,
all nine edge pairs and strict edge-through-interior-face hits,
with AABB culling over the actual full body and affected cloth.
They are endpoint tests, not continuous collision detection or
a proof for all coplanar/solid-containment situations.

| Test | Old | Trial | Introduced or changed |
|---|---:|---:|---:|
| Right knee <8-mm pairs | 169 | 140 | 65 new |
| Right knee strict crossing pairs | 63 | 47 | 30 new |
| Affected cloth vs full skin <8-mm pairs | 207 | 215 | 109 new |
| Affected cloth vs full skin strict pair hits | 80 | 82 | 61 new |
| Cloth strict self crossings | 13 | 13 | 1 new |
| Target minimum triangle gap | 0 mm | 0 mm | still intersects |
| All other garment layers <6-mm/strict pairs on changed region | 0 | 0 | 0 |
| Reversed faces | 0 | 0 | 0 |

The separate existing signed sample gate over 181 material samples
also introduces two deficits and one inside witness. The exact
old/new hem perimeter is identical (1957.234753 mm). However one
meridian's posed material length changes by **42.18161 mm**;
the unchanged rest geometry is not sufficient to claim unchanged
posed lengths. The global p95 log strain is unchanged and max
reduces, but the float32 individual edge and area log-increase
are 1.03398e-5 and 1.03269e-5 respectively, both slightly beyond
the extra 1e-5 per-element no-regression limit. Never hide the
rounding residual or accept one unchanged aggregate instead of
checking individual contact identities.

**HOLD.** The exact affected region retains penetrations, adds
new contacts, and cannot certify fixed material. It never reaches
the user's required knee-push-and-lag condition. No render or
integration of the failed iterate.

## Physical implications and references (read 2026-12-25 JST)

The original independent lower layer is a coarse continuous
40×13 cloth chart, while its current solver reacts geometrically
to the posed body and carries no cloth state. It is not credible
to add inertial delay before repairing the anatomical collision
and existing severe rest/pose material distortions. One necessary
research path is a properly fitted/rest-verified panel and local
continuous contact/strain formulation. A global cloth solve needs
consistent material direction and reference area, measured stretch,
shear and bend behavior, mass per area, friction/contact thickness
and dissipation. None is supplied by this local geometric trial;
they must not be inferred from the existing geometric gaps or
from the observed lag of an animated silhouette.

[Bridson, Fedkiw & Anderson, SIGGRAPH 2002](https://graphics.stanford.edu/papers/cloth-sig02/)
distinguishes internal cloth dynamics from robust contact treatment
and includes [finite-feature/temporal collision tests](https://physbam.stanford.edu/papers/stanford2002-01.pdf#page=4).
The approach motivates explicit feature constraints and continuous
path checks, not importing their example thickness or strain constants.
[Bhat et al., measured video calibration](https://publications.ri.cmu.edu/estimating-cloth-simulation-parameters-from-video)
uses controlled material measurements; the prior [independent
hem experiment review](https://github.com/proofgauge/morphstage/blob/3c660e247cf88d833e3173302f32b939433a2bdc/docs/hem-causality-and-outline-validation-20261225.md)
shows the separate knee and clothing recordings cannot determine
a universal synchronized knee-to-hem delay. The [independent finite
contact contract](https://github.com/proofgauge/morphstage/blob/19f8e7b11b95f374a336b8cf519bbdffaf2bfa9f/docs/finite-cloth-contact-validation-20261225.md)
further distinguishes finite triangles, boundary/coplanar cases and
continuous collision detection (not certified here).

## Reproduce

```sh
python tools/probe_knee_constraint_feasibility.py  # intentional HOLD
```

A locally already-installed SciPy is used for this diagnostic
optimization and the verified optional nearest-vertex acceleration,
not added to production requirements. Only original code and aggregate
measurements are published. The run used the existing authorized
official morph-aware pack, CPU, no network/paid packages, no model
asset export. Exact evidence is in
[the numeric record](qa/knee-finite-contact-feasibility.json).
