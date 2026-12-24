# A small exact finite-contact and material feasibility bench

2026-12-25 JST. **Synthetic geometry, ours, all lengths in millimetres.** Independent CPU-only research after the rejected actual GNM lower-chiton [35-vertex union candidate](https://github.com/proofgauge/morphstage/blob/fbc2bf5a7430ac8b9fae41fd2b91c5c42bac1d31/docs/knee-material-union-rejection.md). No dependency, model, package, production/integration change or cost. No time integration of real cloth forces, no animation quality claim.

For context, the full measured [necessary material graph screen](https://github.com/proofgauge/morphstage/blob/fbc2bf5a7430ac8b9fae41fd2b91c5c42bac1d31/docs/knee-material-graph-region.md) was subsequently stronger than the earlier analytic two-hop bound: 28 mandatory rows, 16 outside original 19; connected union 35, isotropic radius at least six hops/152 rows or 377.065 mm of neutral-material graph distance/141 rows. No forced waist/hem rows; absence of a path contradiction was only necessary. That one union candidate still left 103.998 mm of support slack and new finite pair failures. Keep HOLD on the actual garment, not further trial expansion. This new bench is independent of that garment.

## Geometry and algorithm

Run only this stdlib Python script:

```sh
python3 tools/probe_finite_triangle_box.py
```

[Executed results](qa/finite-triangle-box-bench-20261225.json) use exact rational values (strings for fractions). Python `Fraction` implements integer/rational arithmetic; comparisons in the assertions are exact, except the displayed square root and wall time. The diagnostic knows the chosen restricted model, not all triangles and moving convex solids.

- Cloth rest triangle a=(-30,0,0), b=(30,0,0), p=(0,60,0). a,b fixed, p may move **only along z**, same x,y. Material stays the same three vertices/edges. Initial edge lengths 60, sqrt(4500), sqrt(4500) mm, reference area 1800 mm².
- Closed axis-aligned convex box: x in [-5,5], y in [40,47], z in [z_top-10,z_top]. Box top starts at -10 mm; all cloth is initially at z=0, with clearance ≥10 mm. It translates vertically, with exactly linear motion within the step; cloth candidate lift also linear over that same normalized step u∈[0,1]. No force/velocity history or time in physical seconds inferred. For the positive episode z_top ends at 4 mm; for the negative episode at 12 mm. Both use identical rest geometry and boundaries.
- Clearance requirement 8 mm, as in existing body-clearance tests (not measured fabric thickness), **not weakened**. For this new mathematical fixture only, require edge length and physical face area ratios in [1,27/25]. Thus squared ratio upper 729/625. This is a constructed test interval to exercise acceptance/rejection, **not** a change to any garment material gate, reported physical strain property or proposal to use 8% strain there.

**Continuous clearance certificate.** In the original XY projection, enlarge the box rectangle by the 8 mm gap in both axes and clip the triangle against it using exact barycentric halfplane clipping. Any point outside the expanded rectangle already has >8 mm horizontal coordinate separation from the solid box. All remaining cloth points lie in the clipped convex polygon. With the apex weight w at a polygon vertex and apex lift h(u), that point has z=w h(u); if w h(u)−z_top(u)≥8 for every polygon vertex and both u endpoints, the gap holds for the whole clipped polygon (affine in spatial barycentrics) and all u (affine in normalized time). As the rest XY and the rectangle's XY are fixed, the polygon itself is fixed throughout the step. This is sufficient finite Euclidean separation for the whole triangle against the closed box, not merely sample points, and not necessarily the minimum possible lift for the exact finite-distance problem. No sampling/custom float epsilon. The proposal is the smallest nonnegative h_end satisfying this particular sufficient certificate from all polygon vertices. If needed on an anchor w=0, reject blocked support.

**Continuous material certificate.** Each edge vector and twice-area cross-product vector is affine in u here (the latter follows from fixed XY of the triangle). For affine vector r+s·u, squared norm is convex quadratic, with maximum at an endpoint and minimum at endpoint or its stationary point inside [0,1]. This gives exact min/max ratio squared over the complete step, separately for every edge and the face. Both bounds must pass. No inferred strain modulus, no change in rest positions, no accumulated strain budget.

## Results and independent hand-checks

One final run of the same simple bench took 0.05003 s inside the script and 0.8701 s command wall time, exit code 0. Preliminary execution of the same algorithm completed in 0.00618 s; final record adds explicit fixture metadata and places the negative finite-obstacle witness strictly in the obstacle's footprint. No optimization/tuning loop or actual GNM replay in this branch. Final execution is below the 30-second bound.

| Check | Exact result |
| --- | --- |
| Positive candidate projected clip | 6 vertices, minimum apex barycentric weight 8/15 |
| Positive endpoint apex height | 45/2=22.5 mm, since required vertical separation at worst projected point is 12 mm |
| Entire positive trajectory | certified ≥8 mm, minimum bound 8 mm (not asserted exact true smallest distance) |
| Positive material over complete step | fixed base ratio squared 1, other edges in [1,89/80], area in [1,73/64]; all ≤729/625 |
| Negative sufficient-support proposal | lift 75/2 mm; clearance certificate applies but edges max²=21/16, area max²=89/64; rejected material |
| Negative **necessary** exact finite-box witness | material point (0,42) within actual box footprint, required apex lift ≥200/7 mm; other edges ratio²≥521/441, area ratio²≥541/441, exceeding 729/625 |

**Why negative is not just a failure of a conservative support plane.** For the tested model take fixed material barycentric weights (3/20,3/20,7/10): its XY position (0,42) lies strictly in the original box's footprint. It initially sits above the closed box, and with XY fixed must remain above the top by at least 8 mm during a continuous collision-free step; it cannot move through the box to the other side. At endpoint top=12 this implies (7/10)h≥20, i.e. h≥200/7. For a fixed-edge/XY triangle, edge squared ratio =1+h²/4500, area squared ratio=1+h²/3600. Both increase monotonically with h≥0 and at the minimum required height yield exactly 521/441 and 541/441. Both exceed the fixture interval's upper limit. Thus this *specific* boundary/fixed-XY/material-limit model is actually infeasible even for the finite convex obstacle (without the expanded rectangle sufficient condition). No conclusion for a garment with additional tangential movement, differently located anchors or different legitimate construction.

**Legacy seven samples miss finite contact.** Independent static cloth triangle (0,0,0),(100,0,0),(0,100,0), box [20,24]×[15,19]×[-12,12]. For ideal point-to-solid-box distance at the exact seven locations (three vertices, three edge midpoints and centroid), the smallest squared distance is 2633/9 mm², distance ~17.1043 mm. Every sample is >8 mm. But the material point (22,17,0) lies strictly inside *both* that cloth triangle and that box, actual distance 0. This disproves any finite-face clearance guarantee from the seven-point set even with exact point distances. It does not claim a particular old vertex-normal projection would return any specific values; no production test rerun.

**Endpoint blind spot.** A separate stationary root triangle XY at z=0, same box footprint, translates vertically from interval [-20,-10] to [10,20] mm. The minimum unsigned triangle-box gap is 10 mm at both endpoints (vertical separation, overlapping XY footprints); first 8 mm boundary is exactly u=1/15, and at u=1/2 the material point (0,42,0) is in the solid box. This rejects any claim that safe endpoints alone guarantee continuous separation. The fixed support-side certificate rejects this case as expected. The result is a known analytic crossing, not measured cloth phase.

Additional checks executed: horizontally disjoint clip, unchanged material ratios in an identity step, interior quadratic minimum of a changing edge/vector, exact fixed anchors. All passed. The positive candidate satisfies all **fixture** gates simultaneously; both negative cases fail the intended gate rather than relaxing it. Exact finite-contact positive guarantee follows from a conservative geometric proof, no broad unvalidated CCD claim.

## Boundaries and future applicability

The prior [finite triangle contract](finite-cloth-contact-validation-20261225.md) and C-IPC paper [§§5–7](https://ipc-sim.github.io/C-IPC/file/paper_small.pdf) distinguish initial feasibility, continuous non-intersection and constitutive constraints. Here we exploit a deliberately narrow analytic problem, not their solver or code. General moving/rotating/deforming triangle pairs, changing projection, tangential slip, contact normals, seams, multiple garment layers, collisions between free cloth parts and physical mass/damping/friction are outside this demonstration. With variable XY, the cross-product vector need not be affine and polygon topology can change; do not reuse the endpoint proof there. A general finite triangle CCD method and actual deformation/strain and continuity checks remain required.

**PASS: this synthetic geometry fixture only. HOLD: real GNM material shape, physical time response, knee-to-hem delay, wind, anatomy and artistic garment acceptance.** No existing code or actual 8/6 mm, log strain, area, meridian, hem, self/side/contact pair or other gates changed. The result does not license drawing/adopting a failed actual garment.
