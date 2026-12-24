# Independent audit of analytic continuous native radius clearance — HOLD

Reviewed 25 December 2026 JST. Source
[4b6d72aa](https://github.com/proofgauge/morphstage/commit/4b6d72aae8c6fe527f99bf6e49eb6ac347585232)
(`tests/native_continuous_clearance.py` blob e30d58e5…);
[486cfd2e](https://github.com/proofgauge/morphstage/commit/486cfd2e47676bbffa5568e0d1f8694c1ad53bf6)
adds only the producing researcher's real 71-row observations.
This independent audit is a new research branch, source plus small numeric
checks only. It did not repeat the 71 authentic curves, render, or test
120,000 strands. No main, PR, existing code, threshold, root exception or
previous verdict is changed.

## Finite feature minimization — mathematically sound in ideal arithmetic

For a static finite nondegenerate triangle, the closest point to any point
x lies on a vertex, an orthogonal projection to the interior of one
finite edge, or an orthogonal projection to the face interior. Edge
parameter and face barycentric coordinates of x(t) are affine in t; the
constraints u>=0, u<=1 and barycentric u,v>=0, u+v<=1 intersect into
closed intervals in [0,1]. Endpoints and adjacent features are retained.
On each interval the signed difference vector to that projected feature
is a+t b. Radius r(t)=r0+t dr is also affine. Thus its Euclidean envelope
gap is convex:

    f(t) = ||a+t b|| - (r0+t dr).
    A=b·b, tc=−(a·b)/A, rho=||a+tc b||.

For A>0, the two components of a+t b along and perpendicular to b are
orthogonal, giving ||a+t b||² = rho²+A(t−tc)². Differentiating and solving
for the zero slope when |dr|<sqrt(A) gives

    t* = tc + dr rho / sqrt(A (A−dr²)).

This expression has the correct sign for increasing/decreasing radius
and is dimensionless. Clamp t* to the exact feasible interval; evaluate
both endpoints and the interior candidate. If rho=0 the cusp at tc is a
candidate. If |dr|>=sqrt(A), f is monotone, possibly with a flat part, and
endpoints suffice. For A=0 f is affine. The implementation follows these
cases. In ideal arithmetic, the tiny-direction cutoff A<=1e-24 m²
permits endpoint overestimate no more than sqrt(A)<=1e-12 m. Similarly
when the positive denominator sqrt(A*(A−dr²))<=1e-24 m² but A>1e-24 m²,
the possible endpoint overestimate is bounded by sqrt(A)−|dr|, less than
approximately 1e-12 m using A−dr²; these limits are far below the current
0.1 µm band. This is **not** a total numerical-error bound including all
projection and arithmetic operations.

The axis-aligned candidate cull is correct in exact arithmetic: at any t
a sphere of radius no greater than max(r0,r1) extends no further in any
component than the segment AABB expanded by max radius+EPS. A triangle
excluded on at least one axis cannot touch this sphere within EPS.
The slight feature-parameter expansion (1e-9, dimensionless) is a
conservative superset for SAFE; the 1e-15 direction cutoff in the affine
restriction is smaller than that expansion. It does not replace interval
rounding analysis on ill-conditioned features. Areas/norm² (m⁴) and edge
length² (m²) have separate degeneracy tests. Degenerate included triangles
are UNCERTAIN unless a collision witness is independently confirmed.
The independent distance reevaluation of the selected lower-bound point
uses finite clamped edges and admissible face projection; an unverified
relaxed projection is not itself reported as collision. If it chooses a
too-low relaxed candidate and misses another negative witness, it stays
UNCERTAIN rather than SAFE.

The exposed-arc split in `inspect_continuous` preserves the original
exception exactly: skip completed spans whose arc end<=2r0, and split
the crossing span by its cumulative-arc fraction. The interpolated
radius at that fraction is correct. The exposed boundary closure is a
valid conservative test: strictly negative distance-minus-radius at
2r0 implies negative values in a nonempty interval immediately above
2r0, by continuity along the polyline. It does NOT apply a new
exemption to centerline intersections.

## Independent small positive and negative numerical controls

Reproduction (existing NumPy only):

```sh
python tests/audit_native_continuous_clearance_independent.py
```

The diagnostic deliberately exits 1 for the demonstrated stricter-gate
defects below. No source body or Blender is used. An independent
point-to-finite-triangle distance evaluator (least-squares face projection
and finite clamped edges) was used with bounded convex 1-D minimization,
not the tested stationary-point formula.

| Analytic finite-radius case | Computed envelope gap (µm) | Result |
|---|---:|---|
| Face, growing radius | -20.000 | collision |
| Face crossing, endpoints alone insufficient | -30.000 | collision |
| Vertex, variable radius stationary t=0.551031 | +189.897949 | safe |
| Same vertex, bigger radii | -60.102051 | collision |
| Edge stationary t=0.515076 | +98.496231 | safe |
| Finite edge interval clipping | +100.000 | safe |
| Positive radius slope above speed (end) | -216.904811 | collision |
| Negative radius slope above speed (start) | -261.483519 | collision |
| Zero movement, growing radius | -100.000 | collision |

32 seeded small-scale random finite-triangle cases: maximum absolute
deviation and maximum overestimate from independent oracle both
8.674e-13 µm; zero verdict disagreements outside the ±0.1 µm band.
A real candidate whose AABB intersects only midspan, not endpoint
spheres, was correctly classified as a -5 µm envelope hit. An included
degenerate line triangle, offset clear by +162.132 µm, was UNCERTAIN;
a definite near-line hit -42.929 µm was collision. Near-area-threshold
nondegenerate sliver tangency remained UNCERTAIN. These controls support
the feature enumeration and candidate culling; they are not a proof of
all numerical cases or actual visual hair contact.

The nominal decimal ±0.05 µm and zero cases were UNCERTAIN, ±0.11 µm
classified outside the band as expected. At nominal +0.10 µm a floating
difference of +0.10000000000000243 µm caused SAFE, and -0.10 µm analogously
caused collision. These are near-equality arithmetic observations, not a
large-distance geometry failure; exact binary inputs differ infinitesimally
from nominal decimals. Formal ±0.1 µm uncertainty needs outward rounding
or a conservative arithmetic error bound. For SAFE require certified
lower clearance > EPS plus numerical error; for collision require a
verified upper clearance < -EPS minus numerical error, with all other
cases HOLD. The smaller projection tolerance does not establish that
bound for arbitrarily ill-conditioned triangles. Do not shrink EPS
or change any old gate.

## Blocking stricter centerline and input-validation findings

**1. Actual synthetic root-contact false negative.** Source triangle in
the z=0 plane has vertices (in µm) (0,0,0),(1000,0,0),(0,1000,0).
The stored centerline is p0=(1,200,0), p1=(-4,200,0), p2=(-4,200,120);
radii (25,25,20) µm. The first 5 µm segment travels *on* the actual source
triangle for its first 1 µm before exiting its finite edge; it has an
extended tangential centerline contact beyond the root. The remaining
segment travels away. The actual tested algorithm nonetheless returns
radius_spans=[1,0,0], root_other_hits=[], root_storage_crossings_um=[],
negative_dense_signed=0, centerline_uncertain=0, centerline_intersection_spans=0,
source_departure_dot=0. The exact plane-normal proxy fixture supplies no
substitute body. The source is missed because root_hits excludes parallel
and coplanar cases when its denominator is too small, the 10 µm-tail
test is skipped for this short first segment, and the remaining first
segment candidate check excludes the declared source triangle. The
returned departure dot is not a veto. This is a false negative for the
new strict centerline contract even though the exposed radius envelope
is clear. The existing old gate is not redefined by this observation.

**2. Source rounding must itself be a HOLD for strict acceptance.**
For the same real finite source triangle fixture, p0=(200,200,-0.3) µm
and subsequent p1=(200,200,120), p2=(200,200,200), radii unchanged, the
new diagnostic reports root_storage_crossings_um=[0.3] but zero other
centerline flags and exposed radius spans=[2,0,0]. The point lies on the
wrong side initially, and the intersection is beyond t=0. The original
actual diagnostic explains that storage roundoff is not a physical PASS,
but its final aggregation tests root_other_hits, negative signs,
intersection/uncertainty and radius events **without checking the
root_storage_crossings_um list**. Thus the additional strictness is not
fully enforced. This does not invalidate the observed overall HOLD, since
the real run already failed old and radius checks. It also does not
authorize treating the whole genuine 40-row roundoff observation as newly
certified safe.

**3. Missing input guards.** Direct span calls with a NaN center coordinate
or negative endpoint radii both returned SAFE (no AABB candidates).
The genuine producer used validated native curve buffers, so this is not
a claim of an actual invalid GNM asset. A reusable certificate must
validate finite coordinates, finite nonnegative radii (allow zero only
for centerline checks), finite nonempty triangle set and expected shapes
before candidate culling; reject malformed and overflowed arithmetic.
The AABB bound must use an outward-rounded expansion including coordinate
error. For numerically suspect/degenerate feature intervals, return HOLD
rather than omitting candidates. A collision witness can use an actual
finite barycentric/edge point to bound distance from above; a conservative
lower bound on all triangles is needed for SAFE.

**Required next independent research contract.** For the entire first
segment, including all sub-10 µm portions and its declared source face,
verify robust segment/finite-triangle contact. Coplanar/tangent or
near-parallel/edge/vertex ambiguity must be explicitly UNCERTAIN unless
a rigorous finite intersection predicate resolves it. The root itself
is the only permitted centerline contact; verify actual source barycentric
membership, orientation and outward departure with robust arithmetic.
At shared edges account for all potentially incident source faces.
`root_hits` currently returns a list of ordinary intersections, not a
separate uncertainty result despite its comment. All root storage
crossings and unresolved departure conditions must veto strict clear
until a representational-error certificate establishes the permitted
source point only. No new centerline exception, shifted root, radius
reduction, smoothing change or deleted old failure is permitted.
After-root unsigned distance alone does not certify global exterior
inside a solid; this posed head/skin triangle subset need not be watertight.
Use a separately verified exterior/centerline proof and limit the
claim to the actual rendered POLY centerline/radius envelope. A swept
ball is a conservative containing envelope, not necessarily the exact
perpendicular tube or smoothed Cycles primitive; envelope overlap is
a conservative contact failure, envelope disjointness a sufficient
surface-clearance result for that representation.

## Genuine producer's result and decision

The producing researcher has already reported the 71 real rows on
[486cfd2e](https://github.com/proofgauge/morphstage/blob/486cfd2e47676bbffa5568e0d1f8694c1ad53bf6/docs/native-continuous-radius-clearance.md):
actual 24,820 posed head-and-skin triangles; all existing 20 failing
curves retained, including the prior 17 proximal. Newly evaluated
radius-envelope result 34/71 overlaps, 37/71 radius-clear by that
condition only; 5,914 safe / 1 uncertain / 42 overlapped spans.
All 17 proximal residual rows have distance-minus-radius witnesses
-2.439 to -26.947 µm at the exact exposed limit; 14 of 51 previously
discrete-clear paths newly exhibit deficits -0.149 to -12.326 µm.
Strictly negative boundary witnesses persist beyond the exception
by continuity. The three middle residual paths also have centerline
intersection evidence. Source-only outbound microcrossings were
separately observed on 40 rows; maximum canonical storage discrepancy
0.14403 µm. These are the producing researcher's results, not an
independent rerun by this auditor.

**HOLD.** The analytic radius-feature calculation is a meaningful advance
in finding missed sampled contacts, not a replacement pass for old gates.
The scalar plane-proxy incompatibility from the previous audit did not
prove any affected root physically clear; the new envelope witnesses show
the opposite under this conservative geometry. Keep old failures
explicitly, and address the stricter centerline/finite-input/numerical
issues before any independently certified clear classification. No full
scalp repeat or visual/production acceptance.

## Independent follow-up on hardened research code 55feaab

The producing researcher subsequently fixed the four demonstrated
limitations in
[55feaabad](https://github.com/proofgauge/morphstage/commit/55feaabad59c14e75e854be64f22007efc40aa4a).
This is an independent candidate, not the code parent of this audit branch.
I read its exact updated source and re-executed **the same independent
audit script** above against that exact module in memory. No original
test case or threshold was changed. The independent script now exits **0**.
Its nine analytic cases, 32 scalar-oracle comparisons, degenerate
and middle-candidate controls, and sliver tangent control remain
consistent. Both nominal ±0.1 µm cases are now UNCERTAIN. NaN and negative
radius inputs reject. The 5 µm source-coplanar example returns
source_tangent_inward_or_near_parallel and centerline_uncertain=1;
the 0.3 µm outbound source-crossing example returns
source_inside_then_out, root_storage_crossings_um=[0.3] and
centerline_uncertain=1. The new continuous_hold explicitly includes
these root statuses/storage events, so the exact prior four
demonstrated limitations no longer pass.

The source-plane sign now uses exact rational determinants of the stored
binary coordinates. An all-first-span finite distance check covers
non-source candidate triangles; no old 10 µm skip grants safety.
The hardened guards separately validate finite/magnitude-bounded inputs,
expand the cull and uncertainty band by a conservative numeric margin
(minimum 0.001 µm), and flag ill-conditioned triangles. This is suitable
as **research-level fail-closed engineering**, not formal arbitrary-
precision certification of all distance arithmetic or global exterior.

One API-contract dependency remains explicit. The hardened source status
permits a root positively outside the declared plane followed by
outward motion, relying on the genuine entry-point canonical barycentric
root tolerance (max error <=0.5 µm). In a separate synthetic call solely
to the lower-level `inspect_continuous/continuous_hold`, a root 5 mm
above the declared source triangle and moving farther out returned
source status outward / hold=false. This is not a genuine-pack failure:
the actual entry point would reject it by its unchanged canonical-root
check. It demonstrates that the lower-level predicate alone must not be
used as a new source-attachment certificate. Any reusable gate must
carry that canonical identity/proximity test as a required invariant
(and a finite bounded unit source normal/finite angular comparison).
Keep the physical root/ID and all prior exceptions unchanged.

No 71-row reconstruction was repeated against the hardened implementation.
The original 34/71 envelope overlap witnesses and 20 old failures remain
HOLD; no actual label is upgraded by the successful independent small
regressions. No visualization or full-groom approval.
