# Root emergence feasibility under the actual proxy (HOLD)

This is a follow-up to the rejected 71-curve actual dense-poly experiment and
its root-transition result (20/71 remaining: proximal 17, middle 3).
Same fixed real source pack:
`4653de8455f695a63054072c2cb59fa110da983afae12b0ef65b835eb3524295`,
new 120k source coverage, athletic morph in idle t=0, Blender 4.3.2.
This work does not distribute private mesh/curve buffers or change
the source sampling, renderer, primitive radius or contact tolerances.

## 1. Separate physical emergence from coarse vertex-plane proxy

On the 17 proximal rows:
- Real native root radius 25.885–47.873 µm. Actual first departure angle
  10.479–27.968° relative to the source triangle tangent plane.
- 13 paths had a triangle-normal projection radius-sample event at stored evaluated points or
  intervening quarters (18 events altogether), with no negative centre or
  ray event. The measured worst missing projected clearance per affected
  path was 0.019–24.325 µm. For those worst points, the actual nearest
  triangle normal agrees with the source face normal to float precision.
- All 17 paths failed the original nearest-vertex plane proxy. At their
  worst proximal points, the missing proxy clearance was 91.273–308.982
  µm; original shaft curvature at those points, measured via the
  adjacent-three-point circle, had radius 1.411–31.319 mm. Proxy plane
  normals were close to the source face normals (dot 0.9731–0.9993), but
  the planes' offsets were different. A follicle on the actual source
  triangle was not placed on the old proxy plane.
- With the original stored link lengths, original +30° departure and
  ≤60° maximum departure, and at most 12° additional turn per dense knot,
  a generous local fixed-plane angular-support calculation fails to
  reach the worst proxy witness on all 17 rows. This is conditional on
  retaining those link lengths and the witness plane; it is not a global
  impossibility theorem by itself.

## 2. Shape-independent upper bound at a common physical location

The *existing* root contact exception is arc distance ≤2r₀. For a stricter
and same-location diagnosis, use `s = 2r₀ + 1µm`, just beyond that exception.
This does **not** expand the root exception. For these real radii, s ranges
52.769–96.745 µm. Every possible curve centre at arclength s must lie in
the Euclidean ball B(p,s) around the **unchanged actual root** p, no matter
its shape, departure angle or amount of bending. Fixed native knot two
is farther from p than s; therefore the physical radius at s cannot be
below the minimum of the original first 25 evaluated radius samples.
Interpolation is linear between these samples in the explicitly dense
native poly representation.

For original nearest head vertex v₀ and another vertex vⱼ, the signed
distance from p to their nearest-distance bisector is

    Dⱼ = (||p-vⱼ||² - ||p-v₀||²) / (2 ||vⱼ-v₀||).

If min Dⱼ > s, v₀ stays the nearest vertex everywhere in the ball.
At most the original proxy plane gap g₀(p) plus s||n₀|| can be reached
at arclength s. With explicit numerical safety margins and verified normal
identity for coincident vertex positions, this upper bound fell short of
the minimum physical radius by 49.564–281.194µm on **16/17** proximal rows.

The seventeenth row has a smaller Voronoi-cell boundary, so the fixed-plane
proof does not apply. The generalization does not assume the nearest vertex
is unchanged. Any vertex j that can be the nearest within B(p,s) must
satisfy Dⱼ ≤ s relative to v₀. Conservatively enumerate **all** such possible
planes (including coincident vertices and a numerical inclusion margin);
even planes whose full Voronoi cell is actually inaccessible are included.
Each has support bounded by gⱼ(p)+s||nⱼ||. The maximum over this superset
is an upper bound for the moving nearest-vertex proxy. The search-radius
and fixed-knot conditions are also checked.

A separate actual reconstruction of the identical 17 selected native rows
verified this generalized certificate on **17/17** (16 rows have one
possible nearest plane; one row has two). The last row's conservative
deficit was 102.745 µm. Global range 49.564–281.194 µm. This lower bound
on missing clearance holds even for a vertical shaft, without assuming
the departure or curvature constraints. No follicle displacement, radius
reduction or extra exclusion length is allowed.

**Scope of proof:** the old plane-proxy condition at this fixed physical
arclength position is unattainable for those 17 original follicles and
radius profiles. It is not a demonstration that the true triangle
clearance is unattainable. The existing discrete proxy checker only tests
stored points; its absence of a check at this precise arclength would not
contradict the proof. Moving knots to skip the failing region is not a
credible contact correction. The earlier original discrete failures are
preserved and still veto integration.

## 3. Single analytical upward-transition family, native readback

Instead of an amplitude grid, derive a smooth local upward lift from
measured triangle and proxy half-space witnesses; solve for a lower bound
on the lift slope and cap it by the original departure and first-knot
bounds. Use at most three monotone exact-contact relinearizations and
return the original shaft when infeasible. The first 1mm is additionally
sampled at 100 common arc positions beginning at 2r₀+1µm to prevent a
change in parameter sampling from masquerading as a fix. No new permissive
criterion. Prior 16 impossible certificates reject immediately; the
seventeenth row's measured minimum lift slope was 3.254, above the
candidate family's 0.969 departure upper bound. General moving-plane
certificate above subsequently rejected that last row as well.

Actual Blender dense-POLY position and radius readback was exact over
all 71 rows, all roots and original nonproximal knots retained. No new
shape was accepted. The original whole and proximal event totals were
unchanged:

| Existing actual gate | Prior | After |
|---|---:|---:|
| Whole failing rows | 20 | 20 |
| Proximal failing rows | 17 | 17 |
| Whole negative centres / rays | 13 / 6 | 13 / 6 |
| Whole radius samples / old proxy | 70 / 61 | 70 / 61 |
| Proximal radius / old proxy | 18 / 43 | 18 / 43 |

The added fixed-arc first-mm diagnostic over 17 residual proximal rows
found 69 true radius sample events, 775 proxy events, zero negative centres;
unchanged in the candidate. All earlier retained shape bounds are exact:
original-native arc 0.995535–1.001267, maximum added turn 11.25155°, maximum
first internal knot movement 0.48389 mm, no additional geometry change.

## 4. Independent middle-shaft measurements (no modifications)

The three remaining whole-curve failures outside the proximal set are
different problems. Their worst triangle-normal projected radius witnesses were:
- 37.596 mm from root, true signed gap −324.352µm, shaft radius 31.073µm:
  clearance deficit 355.426µm, local curvature radius 16.459mm, actual
  witness normal dot root normal 0.1148.
- 39.029 mm from root, gap −130.394µm, radius 32.348µm: deficit 162.743µm,
  curvature radius 47.749mm, normal dot 0.5214.
- 39.660 mm from root, gap −48.814µm, radius 20.631µm: deficit 69.445µm,
  curvature radius 44.711mm, normal dot 0.5041.

These are real centre/shaft samples along the fifth/sixth original spans,
not a first-millimetre emergence problem. Root-specific modifications
were not applied to these rows.

## Decision

**HOLD**. No change to main, PR18, contact thresholds, root position,
hair radius, renderer or public controls; no further full-120k audit.
The mathematical result motivates a separately designed, fully validated
source-triangle clearance representation that distinguishes vertex-normal
proxy error from genuine shaft contact. It does not authorize deleting or
loosening the current proxy gate. Future physical acceptance must also
solve the true proximal radius errors and three middle-shaft failures,
and ultimately test actual geometry/render and motion, not just sampled
static contacts.

Reproduce: `tests/diagnose_root_support.py` with Blender 4.3.2 CPU and
the specified locally exported verified pack. This deliberately returns
failure while any actual contact condition remains unresolved.

**Independent distance clarification.** The earlier triangle BVH helper's
`gap` returns (point − nearest surface coordinate) · face normal, not
the Euclidean point-to-finite-triangle distance. These projected radius
events (and measured signed gaps) are therefore not independently sufficient
to prove finite-radius physical collision near edges/vertices. The separate
continuous exact-feature audit enumerates all span features and calculates
Euclidean distance minus linearly interpolated radius; see
the research branch `quality/morphstage-continuous-native-radius-proof-20261225`.
It preserves the conclusions of this proxy-support proof without conflating
the two metrics.
