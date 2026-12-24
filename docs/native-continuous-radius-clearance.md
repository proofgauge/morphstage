# Independent finite-radius continuous span audit (research; old gate untouched)

In the 71-row actual sample after root transitions, 20 rows still fail the
existing contact gates. 17 proximal rows have a mathematical incompatibility
between the *old vertex-normal proxy* and the physical radius just beyond the
unchanged root exception; see the parent research branch and independent
review. That result is not clearance from the true triangles.

This new audit enumerates every span of the actual Blender-evaluated native
85-point POLY shaft/radius pairs read back from the explicit poly object.
No smoothing interpolation is guessed. Mesh is the same actual posed
head&skin triangle set used by the earlier BVH, promoted from its stored
float32 to float64; no private buffers distributed.

## Contract and analytic minimum

After the root's existing exception of arc length ≤2r₀, split the crossing
span exactly at that boundary. By continuity from above, the distance
minus radius limit at that boundary must be nonnegative. No added allowed
root extent or shifted origin. On each remaining segment, the centre and
radius are affine functions of t ∈ [0,1]. Every triangle whose axis-aligned
box overlaps the segment's box expanded by max radius +0.1µm is inspected.
Excluded triangles cannot be within that radius at any point of the span.

For each candidate finite triangle, enumerate its three vertices,
orthogonal projections onto the three finite edge interiors, and
orthogonal projection to its finite face interior. The projection's
edge parameter and face barycentric coordinates are affine in t; intersect
their feasible intervals with [0,1]. Any closest point on the triangle
belongs to one of these features. Within each valid interval the difference
vector to that feature is a+t b. Thus minimize

    f(t) = ||a+t b|| - (r_start + t dr)

at both feasible endpoints and its convex stationary point. Let
A=b·b, t_c=−(a·b)/A, rho=||a+t_c b||. When |dr|<sqrt(A), the unconstrained
stationary point is t_c + dr*rho / sqrt(A*(A−dr²)); clip to the permitted
interval. If |dr|≥sqrt(A), the endpoints suffice. Zero-direction and
collinear cases are handled. The relaxed *feature* parameter interval
epsilon errs conservatively toward a lower bound, not a larger clearance.

For every span a sufficient SAFE result needs all minima above 0.1µm;
a witness that might violate this band is independently evaluated with
float64 point-to-finite-triangle Euclidean distance (clamped edges and a
valid face projection), allowing a definite collision conclusion only
if real d−r < −0.1µm. Numerical near-touch, degenerate unresolved faces,
or an unverified witness stay UNCERTAIN (not accepted). This is numerical
conservatism, not a formal interval-arithmetic proof over rounding on all
possible meshes. The old contact gates are unchanged and reported alongside.

Centerline signs at actual dense vertices and all after-root spans'
radius-zero continuous contact are classified separately from finite
radius exposure. Exact line/triangle intersection witnesses are detected
in float64. The full first segment is checked for crossings including
the old 10µm root-ray region and actual source-face root coordinate
rounding events are explicitly reported, not counted as physically
certified strict clearance. Other first-segment triangles near contact
and radius-zero near-touches remain unresolved. The selected head surface
is not a certified watertight full-body mesh; no claim about global
inside/outside orientation outside its boundary, swept hair over time,
hair-hair or cloth contact, other lengths or Cycles rendering.

Seven synthetic geometry groups passed (interior face crossing, variable
radius, off-edge clearance, vertex stationary point compared to a dense
fixture reference, tangency, actual triangle witness/box exclusion,
and exact physical root split). Actual 71-row audit subsequently completed below. No main or
PR18 change, renderer or cosmetic conclusion.

## Actual native 71-row results — HOLD

Reconstructed the identical root-transition predecessor, read explicit
native POLY back from Blender 4.3.2 (71 rows × 85 points/radii) and verified
byte equality. All roots and every original radius retained; maximum measured
canonical barycentric root discrepancy 0.14403µm. Actual 24,820 posed
head-and-skin triangles, exact face set matching the previous BVH. Existing
discrete check totals independently reproduced: 13 negative centre samples,
6 crossing rays, 70 projected radius events, 61 old proxy events, zero
negative departure. The 20 old failing paths remain rejected.

| Stratum | Curves | Continuous radius-clear | Definite Euclidean radius collision | Uncertain-only | Clear / uncertain / collided radius spans |
|---|---:|---:|---:|---:|---|
| Old proximal residual | 17 | 0 | 17 | 0 | 1,408 / 0 / 20 |
| Old middle residual | 3 | 0 | 3 | 0 | 239 / 1 / 8 |
| Old discrete-pass | 51 | 37 | 14 | 0 | 4,267 / 0 / 14 |
| All | **71** | **37** | **34** | **0** | **5,914 / 1 / 42** |

The one uncertain span belongs to a path with other definitely collided
spans, hence uncertainty-only path count zero. Seven complete short initial
spans were within the unchanged root exception and not tested for finite
radius; the crossing spans were split exactly.

**Physical proximal results.** All 17 proxy-impossibility rows exhibit
a genuine finite-shaft radius collision under this more complete audit;
it would be wrong to declare those 17 physically safe merely because the
vertex-plane proxy has a proven geometric incompatibility. The most
negative independent Euclidean distance-minus-radius witness per proximal
row was −2.439 to −26.947µm, with every worst one at exactly 2r₀ (root
exception boundary, continuous limit from above). They all have zero
after-root centreline crossing and zero negative dense centre sign. Since
clearance is strictly negative at the split and continuous, the collision
persists for a nonempty exposed interval beyond 2r₀. No larger exclusion
has been used. There were 14 previously discrete-pass curves with newly
proven finite-radius contact (boundary deficits 0.149–12.326µm); their
negative centreline signs and after-root intersection counts remain zero.
Thus the sampling gaps involve not just the original proxy but the real
shaft geometry at emergence.

**Middle faults.** All three prior nonproximal rows exhibit true Euclidean
radius collisions and independent centreline intersections, and negative
dense centreline signs. Their minimum distance-minus-radius witnesses:
- pool row 243: 35.617mm arc, −33.440µm (two collided spans);
- pool row 5265: 38.509mm arc, −32.962µm (three collided, one uncertain);
- pool row 7679: 39.352mm arc, −20.885µm (three collided).
These are Euclidean tube-radius deficits, not the old signed penetration
depth; the latter measures different geometry.

**Root position and signs.** Separately, exact first-span line/triangle
tests detected source-face-only outbound microcrossings within 0.5µm
on 40 of the 71 rows (8 proximal, 2 middle, 30 prior discrete-pass).
This accords with tiny representational root-plane roundoff, not a missing
or relocated follicle. These events were not called physical PASS or
hidden within an enlarged radius exception. No other first-span crossing
was observed. Three middle rows also have after-root exact centreline
intersections and uncertain/near-zero centreline-span tests; no other
after-root intersection or negative dense-centre sign in this sample.
The 37 radius-clear rows are clear **only in that finite-radius spoke
condition outside the original root exception**, not complete physical
acceptance, nor approval of their existing visual quality.

**Decision.** HOLD 34/71 on definite exposed finite-radius contact,
including 14 previously passing discrete rows. Retain all old gate
failures and compare them in parallel: no proxy deletion, root movement,
exception widening, half-hidden strands, renderer change or 120k
revalidation. A future root reorientation must address the actual
finite-radius departure of the 31 proximal physical failures rather
than merely satisfying a misleading vertex-normal plane or relocating
discrete check samples. The three midshaft defects require independent
geometry work. This is a deliberately enriched small sample, not a
statistical rate for the full scalp or an artistic grade.
