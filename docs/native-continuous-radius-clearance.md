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
and exact physical root split). Actual 71-row audit pending. No main or
PR18 change, renderer or cosmetic conclusion.
