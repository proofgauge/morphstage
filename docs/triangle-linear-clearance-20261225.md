# Linear moving triangle finite-clearance oracle

2026-12-25 JST. **Independent mathematical fixtures, ours; distances in mm; time u∈[0,1] is a normalized linear segment, not physical seconds.** This extends [the restricted triangle/box proof](finite-triangle-box-bench-20261225.md) by removing its fixed-XY and box assumptions. It is a **verifier**, not a cloth evolution/contact-response algorithm. No actual GNM geometry rerun, dependency, material properties, wind model, production change or cost. The actual failed chiton [fixed-material union trial](https://github.com/proofgauge/morphstage/blob/fbc2bf5a7430ac8b9fae41fd2b91c5c42bac1d31/docs/knee-material-union-rejection.md) remains HOLD.

Reproduction (Python stdlib only):

```sh
python3 tools/probe_triangle_linear_clearance.py
```

Final executed [machine-readable output](qa/triangle-linear-clearance-20261225.json): **24 expected decisions all matched** (9 whole-segment certified clears, 10 exact violation witnesses, 5 deliberate HOLDs), static argument symmetry and common-translation invariance controls also passed. Runtime inside script 0.45466 s, command wall 0.84983 s, exit code 0; this is a measured cost of these tiny fixtures, not a throughput claim for a full mesh. All known fixture coordinates and thresholds are exact integers/rationals. No approximate square roots or float epsilon in predicates.

## Finite spatial distance at one exact time

Let A and B each be the closed convex hull of three vertices, including their edges and corners. For disjoint triangles their Euclidean minimum distance is obtained by considering vertex–face nearest projections in **both** directions and all nine pairs of closed edges. For VF, use the exact projected barycentric coordinates if in the closed triangle; otherwise take closest point on each closed edge. Point-like/collinear triangles also have well-defined convex hull distance. For EE, the squared distance over the two segment parameters is a convex quadratic; consider the feasible interior stationary point (nonparallel directions), and endpoint-to-other-segment minima on all parameter-square boundaries. In the parallel/degenerate case, one boundary attains the minimum. This is all exact rational distance **squared**, not source vertex normals or fixed interior sampling.

The feature-distance formula needs an additional intersection test: an edge can pass through the opposite face with every vertex/face and boundary edge/edge pair at positive distance. Test every directed edge against the other actual triangle plane and exact projected barycentric domain; for coplanar triangles overlap is detected by zero VF/EE (contained vertex, crossing boundary edges or boundary contact). Degenerate edges/faces are covered by their closed segments/points. For disjoint hulls the closest pair is of VF/EE type: at relative interiors of two faces a nonzero minimizing vector must be normal to both planes, hence the planes are parallel and their projected overlap supplies a vertex/face or boundary-edge projected crossing; for an edge and a face interior, an optimizing parallel projected segment within the face either has an interior endpoint projection or exits through a boundary edge. Otherwise closest locations are already on boundary features. This is why the separate positive-gap formula cannot by itself detect all existing intersections. The output records the exact VF and EE minima and edge/face detection category when a violation is witnessed.

Static minimum distance is unsigned. This prototype checks pairs of triangles, not all enclosing surfaces, body inside/outside, intended seam exemptions, layer order or a physically valid trajectory from an already tangled full shell. Those other gates remain required.

## Continuous separation with a certified lower bound

All three coordinates of each of the six vertices may change independently and linearly across the step. For each triangle a material barycentric point has the same weights throughout its linear trajectory. Let A velocities (displacements per normalized step) be a_i and B velocities b_j. Subtract any common translation c from all six; code chooses their mean. Define the exact rational bound

M = max_i ||a_i−c||_1 + max_j ||b_j−c||_1.

For any such material-point pair the change of relative position has Euclidean norm bounded by M|u−v| (triangle inequality; every constituent Euclidean speed ≤ its L1 norm). Applying this to a minimizing pair at either time gives |d(u)−d(v)|≤M|u−v| for the minimum triangle separation itself; common translation cancels. M is possibly conservative, never an assumed fabric speed. The bound is valid even though the nearest feature or closest barycentric coordinates change.

On interval [l,r], for any u one endpoint is at most (r−l)/2 away. Therefore

d(u) ≥ min(d(l),d(r)) − M(r−l)/2.

For required engineering clearance g=6 or 8 mm with no numerical uncertainty in this synthetic rational-coordinate geometry, compare **both endpoint squared distances** to [g+M(r−l)/2]². If at least this, the entire interval has d≥g; actual equality is allowed for exact legal geometry. A positive sampled distance alone cannot certify the segment. This bound is in Euclidean distance (L1 only used to upper-bound relative speed), not a Manhattan approximated distance between surfaces. Check subdivided intervals under bounded deterministic depth and node count, memoizing exact samples. Any true sampled d²<g² is a definite violating witness; its sample time is **not earliest TOI**. If some interval cannot be proved due to budget, return HOLD, not an assumed safe result after the last sample. No mechanical impulse or remedy is produced by the verifier.

### Degeneracy and numerical uncertainty

Distance between degenerate convex hulls remains meaningful, but cloth acceptance also needs a nondegenerate surface. If at any exact sample a triangle has zero area vector, report HOLD except when there is already a definite separation violation. For each linear vertex interval, its oriented area (twice-area vector) is quadratic in the normalized local parameter. From endpoint and middle vectors c0,cm,c2, the quadratic Bernstein controls are c0, 2cm−(c0+c2)/2, c2. If any component has strictly one sign in all three controls, that component is never zero throughout that interval; hence the face cannot degenerate there. Otherwise subdivision is needed, and uncertainty at the finite bound means HOLD. This independently certifies only nonzero area, **not** no stretch, allowed area ratio, material orientation/inversion history or physical cloth behavior.

The script accepts only integer or Fraction coordinates; unknown floating input is HOLD. Exact rational conversion of a stored floating coordinate would recover a number, not physical/file/rounding uncertainty. A production checker must use justified interval/error bounds and actual continuous interpolation of the mesh in its native coordinates; no transfer from these exact test coordinates to a claim of exactness on empirical motion. Rational arithmetic can grow costly in large or near-degenerate problems; budget here is explicitly bounded for small fixtures. The current exact threshold examples are not a change to earlier 0.01 mm diagnostic bands; keep raw witness distance, uncertainty, and declared 8/6 mm existing gate separate.

## Executed controls and interpretation

| Control group | Verified outcome |
| --- | --- |
| Parallel static triangles 9 mm apart | Whole interval clear at 8 and 6 mm |
| Common 3-axis translation, exact 8/6 mm gaps | Both clear; relative speed upper=0 |
| Independently deforming triangles (all coordinates can vary) | 8 mm clear with 2 certified subintervals after 3 interval visits; M=11 mm/normalized step; 5 exact samples |
| Both endpoints (10,30 mm clearance) and middle (10 mm) appear clear, B travels from z=+10 to z=−30 | Both 6/8 mm violate at exact sample u=1/4, true d²=0; adaptive split identifies witness not earliest hit |
| EE-only closest features, z=7.9 mm | VF min²=42341/100 mm², >8², true EE min²=6241/100; at 8 witness FAIL, at 6 whole interval clear |
| Edge through other face's interior (directed EF) | VF min²=144, EE min²=225 mm², true d²=0; 8 violation |
| Coplanar crossing edges without contained vertices | VF min²=361, EE min²=0; violation |
| Identical coplanar overlap / vertex boundary touch / disjoint coplanar triangles | Violation / violation / clear (last d²=100) |
| Collinear separated triangle / degenerate point on face / interior face collapse | HOLD (d²=81) / definite violation (d²=0) / HOLD at u=1/2 despite d²=900 |
| Exact rational offsets g±10^-12 mm | Both 6/8 thresholds classified correctly on respective sides without epsilon or float rounding |
| Input with a float result (0.1+0.2) and no interval uncertainty model | HOLD before geometric sampling |
| Tangential contacting motion exactly 8 mm apart; stable positive gap but conservative M=2 | Deliberate depth-limit HOLD with interval [0,1/8], node-limit HOLD with interval [0,1/2]. The actual separated trajectories are not asserted to violate gap; insufficient proof is not pass. |

These controls exercise distinct cases: true finite-edge/face gaps, continuous crossing not caught at fixed sample times, degeneracy independently of contact, equality/precision, and algorithmic inconclusive outcomes. They do not demonstrate real anatomical cloth behavior.

## Limits and next possible bounded application

The prior [finite contact review](finite-cloth-contact-validation-20261225.md) identifies primary source mechanisms: Bridson et al. [2002](https://physbam.stanford.edu/papers/stanford2002-01.pdf) uses both VF/EE and swept collision processing; Li et al. [2021 §§5.3–5.4](https://ipc-sim.github.io/C-IPC/file/paper_small.pdf) motivates conservative advancement; Wang et al. [2021 §§6–7](https://continuous-collision-detection.github.io/tight_inclusion/CCD-benchmark-paper-350ppi.pdf) studies missed contacts/precision and minimum separation. The present algorithm is a narrow original verifier with elementary interval bounds, **not** implementation of those authors' solvers, copied code, benchmarking of the published datasets or formal proof that source code has no defects.

An actual fit candidate would first need valid initial nonpenetration and a declared actual piecewise linear body/cloth trajectory; nonlinear GNM interpolation, if used, must be bounded over the entire substep rather than replaced after the fact by linear playback assumptions. To range over full cloth/body/layer mesh, use conservative swept AABB candidate culling, topology/adjacency permissions, signed-body consistency, all required pairs and the existing exact finite-contact gates, retaining the earlier material boundary contract, edge/area/meridian and absolute/no-new-deficit checks. This oracle does not check material edge ratios or area upper/lower bounds; they remain separate and unaltered. Safe pair-wise gap alone cannot establish real fabric material/phase, especially for the previously infeasible fixed-boundary knee chart.

**PASS: these 24 synthetic verifier controls only. HOLD: actual chiton finite continuous contact, material safety, physical temporal cloth response and artistic garment quality.** No main change; no runtime import of this research script.
