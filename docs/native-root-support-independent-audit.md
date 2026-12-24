# Independent root-plane support audit — HOLD

Reviewed 25 December 2026 JST. Exact research parents:
[15fca402](https://github.com/proofgauge/morphstage/commit/15fca4023435ab1a01ed0f8ccaeb4d7e6792dadd)
(actual root transition) and
[c2cdbacd](https://github.com/proofgauge/morphstage/commit/c2cdbacd9d601083ddb2043207b16e6fb82f9190)
(all-possible-nearest-plane proof). This note changes no solver, thresholds,
root exception, source data, renderer, tests, controls, CI, PR or main.
No 120,000-strand rerun, new geometry, image or asset is included.

## Verified scope of the mathematical claim

Read the exact source of
[`native_root_support_math.py`](https://github.com/proofgauge/morphstage/blob/c2cdbacd9d601083ddb2043207b16e6fb82f9190/tests/native_root_support_math.py),
[`diagnose_root_support.py`](https://github.com/proofgauge/morphstage/blob/c2cdbacd9d601083ddb2043207b16e6fb82f9190/tests/diagnose_root_support.py),
[`native_dense_contact_math.py`](https://github.com/proofgauge/morphstage/blob/c2cdbacd9d601083ddb2043207b16e6fb82f9190/tests/native_dense_contact_math.py),
[`hair_rest_comb_adaptive.py`](https://github.com/proofgauge/morphstage/blob/c2cdbacd9d601083ddb2043207b16e6fb82f9190/blender/lib/hair_rest_comb_adaptive.py),
[`hair_triangle_contact.py`](https://github.com/proofgauge/morphstage/blob/c2cdbacd9d601083ddb2043207b16e6fb82f9190/blender/lib/hair_triangle_contact.py)
and the actual Blender dense POLY readback. The tested head-surface proxy
uses **all posed vertices satisfying both the head and skin masks**, not
only the sampled scalp cap. Normals are recomputed area-weighted vertex
normals over the source topology, not source-face normals. Candidate
vertices are bucketed with CELL=SEARCH=0.024 m; this includes every vertex
within the search radius. The old dense inspection checks the nearest
vertex's signed plane gap only for stored control points with cumulative
arc length >2r0. It does not check every location on that arc.

Let root p be fixed, original read-back root radius r0, and let s=2r0+1e-6 m.
Any curve centre x at this arclength satisfies ||x-p||<=s, by the triangle
inequality along the path. If vertex j can be nearest to x, relative to a
root-nearest vertex i,

    ||p-vj||^2 - ||p-vi||^2 <= 2 (x-p)·(vj-vi)
                             <= 2 s ||vj-vi||.

For distinct vertices, dividing by 2||vj-vi|| gives the perpendicular
signed distance from p to their bisector in metres. This only gives
a **necessary** condition; including candidates with inaccessible
complete Voronoi cells is conservative. The implemented all-plane test
includes coincident vertices, ties and an extra 1e-10 m^2 candidate
inclusion margin. It uses all actual proxy vertices. For any possible
vertex j, Cauchy–Schwarz gives

    g_j(x) = (x-vj)·n_j <= (p-vj)·n_j + s ||n_j||.

Both terms are metres (the normal is dimensionless). Taking the maximum
over the superset handles nearest-vertex switching, including distinct
normals. This avoids relying on the earlier single-plane argument for the
one row whose Voronoi boundary is inside the ball. Norm lengths need not be
assumed exactly 1. The code requires the maximum candidate distance from
p plus s to be <SEARCH=24 mm, so near=False cannot evade the hypothetical
condition. This is stronger than checking just the current owner. It also
requires distance(root, fixed knot 24) >s+1e-7 m. Since arc length to that
fixed knot cannot be smaller than the chord, x cannot lie beyond the
first 25 evaluated points. With the existing fixed, linearly interpolated
POLY radius samples, r(x)>=min(r[0:25]). The code accepts an impossibility
certificate only when upper+1e-7 m<r_floor. Units and comparison direction
are correct. The original scope of fixed root, fixed knot 24, exact radii
and linear POLY interpolation must remain in any reuse.

The actual source-face normal was computed by the cross product of the
posed barycentric source triangle, normalized. This is distinct from the
proxy vertex normal and is not part of the shape-independent support
bound. The earlier angular support is conditional on link lengths and
angles; it is not used to strengthen the general theorem. Reported
three-point circumcircle radius uses abc/(4A), correctly in metres
before conversion to millimetres; it is a local discrete curvature proxy,
not a continuous curvature bound.

## Independent arithmetic check of supplied measured scalar rows

The producing researcher supplied the following rounded scalar values,
without any source mesh, positions, curve buffers or personal data.
All quantities below except candidate count/index are micrometres.

| Pool row | Planes | s | Support cap | Shaft lower | Deficit |
|---:|---:|---:|---:|---:|---:|
| 640 | 1 | 93.427 | -82.226 | 46.159 | 128.385 |
| 1152 | 1 | 96.745 | -38.023 | 47.829 | 85.852 |
| 1280 | 2 | 70.910 | -67.829 | 34.916 | 102.745 |
| 1352 | 1 | 74.205 | -74.797 | 36.598 | 111.395 |
| 1536 | 1 | 90.801 | -103.469 | 44.739 | 148.208 |
| 1792 | 1 | 57.151 | -83.945 | 28.047 | 111.992 |
| 1920 | 1 | 95.205 | -34.853 | 47.045 | 81.898 |
| 3840 | 1 | 84.391 | -118.333 | 41.656 | 159.989 |
| 4480 | 1 | 89.970 | -5.131 | 44.433 | 49.564 |
| 4970 | 1 | 85.672 | -175.821 | 42.331 | 218.152 |
| 5248 | 1 | 89.620 | -28.766 | 44.262 | 73.028 |
| 6912 | 1 | 93.989 | -75.399 | 46.449 | 121.847 |
| 7040 | 1 | 95.461 | -40.985 | 47.174 | 88.159 |
| 7296 | 1 | 69.773 | -42.202 | 34.344 | 76.546 |
| 7680 | 1 | 71.627 | -108.570 | 35.192 | 143.762 |
| 7936 | 1 | 81.050 | -241.215 | 39.979 | 281.194 |
| 8064 | 1 | 52.769 | -144.039 | 25.861 | 169.900 |

Independent arithmetic from the rounded records: 17 distinct rows, 16
single-candidate and one two-candidate; max discrepancy in (shaft lower
minus support cap) against the reported deficit 0.001 µm (rounding).
The derived root radii are 25.8845–47.8725 µm, in agreement with the source
record. The minimum deficit is 49.564 µm; even after the explicit 0.1 µm
upper-bound safety slack it is 49.464 µm, and the maximum is 281.194 µm.
All support caps are negative even before subtracting a positive radius.
This is substantial local **proxy-plane offset**, not simply a question of
tuning the radius margin. The code's near-search and fixed-knot guards
were inspected; the numeric per-row guard margins are not in this scalar
table. This independent arithmetic and static proof audit are not an
independent real-geometry rerender.

**Precise finding:** under the stated assumptions, the continuous
interpretation of the old plane condition at the single common arc location
s is unattainable for these 17 roots (as sampled by the original researcher).
A discrete inspection may pass if its stored vertices happen not to
sample s. Therefore the theorem is NOT a proof that the old discrete
checker can never pass, and deliberately moving stored knots to omit the
difficult location is not a contact fix. Nor does the bound show that
actual triangle clearance is unattainable or already satisfied.

## Do not conflate signed projected triangle gap with physical distance

The current `TriangleSurface.gap` obtains a closest triangle point co and
face normal n from a Blender BVH, then returns signed
`(point-co)·n` and separately its Euclidean distance d. The old dense
gate compares the **projected gap**, not d. At a closest point in the
interior of a nondegenerate triangle, the displacement normally is
orthogonal to the face, so |gap|=d; at an edge/vertex or ambiguous
nearest triangle, this need not hold. A projected-gap failure is not
automatically a physical finite-radius intersection, nor automatically a
false positive. The 13 proximal rows / 18 triangle-radius samples are
therefore correctly retained as triangle-derived projected-gap gate
failures pending independent distance and outside-side verification.
The 6 ray events and negative-center evidence in the middle-shaft problem
also remain failures. The head/skin triangle subset need not be a closed
body volume; globally claiming "outside" from a nearest-face normal alone
is not sound.

## Proposed stricter independent continuous certificate (research only)

1. Use the actual evaluated native **POLY** curve points and per-point
   radius attributes, verify preserved roots/IDs and all fixed knots and
   radius values. Limit the study to the residual 17 curves. The native
   smoothed curve and other poses require their own representation bound;
   straight sampled chords do not certify an arbitrary spline.
2. Preserve the original exception exactly: radius-envelope checking is
   required past arc length 2r0, not an enlarged distance. Split the
   actual linear segment at that arc location if necessary. Check all
   centreline segments including the exempt root interval; only the
   prescribed source-root contact point is permitted. A robust double
   segment/triangle intersection test must consider tangency, coplanarity,
   coincident edges, degenerate faces and numerical uncertainty. The
   existing ray casting intentionally starts 10 µm past the root (other
   rays omit up to 0.1 µm); preserve it but do not treat that omitted
   interval as a continuous proof. Verify the source barycentric root
   and actual outward departure relative to incident source faces.
   If source faces/side or intersection status are ambiguous, return HOLD.
3. Use **unsigned Euclidean point-to-triangle-set distance** d to the actual
   posed head/skin triangle union, independently verified (e.g. double
   point/face, edge and vertex distance with conservative AABB culling).
   If using BVH acceleration, establish a lower bound d_lower after
   numerical error and ensure excluded triangles are further than the
   bound. Do not substitute the signed projected face gap. A conservative
   swept-ball envelope of radius r(t) contains a circular shaft; proving
   this envelope disjoint proves surface nonintersection for the tested
   polyline/radius geometry, not vice versa.
4. For an actual poly segment x(t)=a+t(b-a), linear radius r(t), and
   subinterval [l,h] (dimensionless), the distance function to a fixed
   closed triangle union is 1-Lipschitz. Hence d(x(t))-r(t) has Lipschitz
   constant L=||b-a||+|r(1)-r(0)| in metres. At midpoint m, certify the
   entire interval if

       d_lower(x(m)) - r(m) > L*(h-l)/2 + error_bound_m.

   Otherwise bisect, retaining the actual radius at each queried point.
   If an independently bounded upper distance is less than radius, record
   an envelope-contact witness. Tangency, unresolved subdivisions,
   nonfinite values, collision ambiguity or finite-budget expiration are
   HOLD, not pass. This is strictly stronger than a finite set of
   quarter-point checks. Independently check the exterior centreline
   condition: a distance-positive centreline can be wholly inside a closed
   body, and a partial head/skin mesh cannot by itself certify a global
   solid exterior. Limit claims to the verified surface and scope.
5. For each location/interval record the original old proxy verdict
   separately. An exact sample-specific false-positive witness needs old
   proxy failure **and** independent radius-envelope clearance at that
   same location, with verified exterior/centreline condition. A complete
   curve-level assertion additionally needs all relevant intervals,
   root emergence and no centreline crossing. Even a proven clear sample
   is not grounds to remove the existing old-gate failure. No threshold,
   exception, root, shaft width or original failure count changes.
   Additional intersections with other body/cloth/hair and artistic
   evaluation remain outside such a head-surface-only proof.

## Decision

HOLD. Original actual result remains 20/71 failing whole paths,
17/71 proximal, whole negative centres/rays 13/6, projected triangle
radius / old proxy events 70/61, proximal 0/0 negative/ray and 18/43
radius/proxy. The 17-row impossibility proof motivates a separately
stronger validation contract, not a permissive replacement. The finite
swept-radius and exterior proof above has NOT been executed by this
independent audit. Do not adopt a root-shaft alternative until it reports
the original failures as well as exact newly certified evidence, and do
not run the full 120,000-strand pool merely to repeat the known result.
