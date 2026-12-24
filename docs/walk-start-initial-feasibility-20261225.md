# Whole reference-band initial walking feasibility — HOLD (2026-12-25 JST)

**No simulation/adoption.** This constrained diagnostic addresses the
user's real knee/hem motion goal, not a rear patch that avoids the knee.
It follows the complete actual source strip in the prior
[Blender reference](blender-cloth-reference-20261225.md) and
[resolution HOLD](blender-cloth-resolution-20261225.md),
`d5b901f67fae3d61f3fe91140d1e44cb73fcc2ed`, rather than selecting a prettier initial pose, shortening
the garment or running another stiffness/time-step search.

## Fixed actual geometry, material and initial condition

Prepared authorized source fixture `bd97aae1537e3a8d0f2148bd6bfaa051378fae8f`
with ten relevant source blob checks, Blender 4.3.2 single CPU thread,
offline. Official GNM source weights SHA-256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`,
37,105 source vertices/74,000 triangles/64 joints. Same original
studio turntable character, Greek chiton, `youtube_safe`, linen.
Same full-width prior bounded band: original lower rows 3–12,
authored procedural vertex IDs 120–519, 400 vertices/720 triangles,
1,120 genuine edges and all 40 original top cut supports. Not the
complete 520-vertex garment. Actual skin part is compacted without
dropping any of its 63,496 triangles; five existing other garments
(upper chiton, fold, belt, both sandals) remain actual.

Predeclared first **walk_cycle** authored position at t=0, 24 fps;
no selection of a favorable phase, no changing knee or pose clip.
Disable the old procedural wind-vector evaluator for this geometry
reference only (verified force exactly zero), to avoid double
counting appearance-driven relative-air displacement in an eventual
physical solver. Observe authentic pre-contact posed geometry, not
post-solver stretched material. The actual old sampled body
vertex/mid-edge/mid-face checks are retained. Original true edge
ratios [.92,1.08], per-face area [.92,1.08] and total area ±0.1%
all retained; finite triangle body 8 mm and separate unrelated-layer
6 mm clearance, including unresolved/threshold-band as not clear.
A separate signed source-shell gate is not replaced here and no full
garment acceptance is claimed. No continuous trajectory or self or
interlayer ordering certification. No raw coordinates, source images,
or model arrays exported.

### Material evidence, not numerical tuning

The [prior material identifiability study](https://github.com/proofgauge/morphstage/blob/42efcace1b9fa301e85de21cdfd42b184efbb6fe/docs/cloth-material-identifiability-contract-20261225.md)
and [native material limit](https://github.com/proofgauge/morphstage/blob/a28b3c8e8d252276970bf68198e676607b271ee0/docs/triangular-native-material-limit-20261225.md)
remain in force. For example [Ying Li, Massey University,
2006, Table 3.1](https://mro.massey.ac.nz/server/api/core/bitstreams/422777c7-001e-484d-b212-1a65355d235a/content)
reports a specific plain linen C at 121.1 g/m², .268 mm and measured
39.8% static drape coefficient, not all its bending/shear/damping curves.
[Bhat et al., 2003](https://homes.cs.washington.edu/~seitz/papers/bhat-sca03.pdf)
measured cloth motion and fitted fabric-model parameters; fitted linen
drag differed across trials and cannot be directly assigned to
Blender. [Matsudaira & Zhang 1996](https://doi.org/10.4188/transjtmsj.49.12_T324)
measures bending vibration and hysteresis on a different experimental
apparatus. These sources were reviewed in the preceding study on this
date; neither specimen is the actual chiton. Previous .18 kg/m²,
bending .5, damping slider and wind force magnitude were **our**
assumptions in the Blender reference, not measured historical textile.
They are not adjusted or even used in this static feasibility experiment.
A physical dynamic test needs a valid initial condition and material
identification before interpreting lag as real cloth.

## 1. Initial actual walking state cannot start a cloth simulation

| Gate | Actual walk t=0 band |
|---|---:|
| Edge ratio min/max | .99999831 / 1.00000234 |
| Face area min/max | .99999790 / 1.00000247 |
| Total area ratio | .99999996 |
| Sampled V / E / F body penetrations | **3 / 11 / 9** |
| Worst sampled face depth | **52.20 mm** |
| Full-skin finite candidate pairs | 3,451 |
| Strict interior triangle crossings | **126** (252 primitive witnesses) |
| Body 8mm deficits | **576** |
| 8mm threshold-band unresolved | **2** |
| Other-layer finite non-clear pairs | 0 |

All 19 distinct clothes faces in the strict crossings are in the
fixed 400-vertex reference band. Independent scalar classifier on
one actual crossing of procedural band face 371 matches the
accelerated classifier's strict crossing, zero distance, two primitive
witnesses and deficit. No official body triangle coordinates or
indices are published. The body contact failures exist before a new
wind or inertia law. There is no safe starting state to integrate.

## 2. The previous idle geometry cannot be silently substituted

Re-evaluate the actual previous idle .36 s source once, with the
same true-zero-force capture, original crop and its own true
material coordinates. It has zero sampled penetrations, zero
expanded finite body candidates at 8 mm, and no 6 mm other-layer
bad pairs. Its own lengths/areas pass. But the reference material
is **not identical** across idle and walk:

- Max material vertex difference 4.059925 mm; max true material edge
  difference 3.949705 mm.
- Walk rest area 1.140549216 m²; idle rest area 1.140646868 m²,
  ratio 1.000085619 (total area much less sensitive than local edge).
- Source builds garments from `rest=apply_morphs(asset,morphs,correctives)`
  after pose solve, so the rest envelope includes pose-specific
  corrective geometry. This is consistent with the prior
  [fixed-identity material reference](https://github.com/proofgauge/morphstage/commit/7b40d5f0b5b825dc6eb4202c5a2f32db162b8b05);
  that experiment also failed strict contact in its own scope.

An initial harness stopped on exact material identity check rather
than pretending the idle source was the same cloth shape. It was
not transferred. The final feasibility experiment instead fixes
the **walk t=0's own rest coordinates and all of its true edges**
throughout. No corrective pose is defined as a new rest each frame.

## 3. One material-preserving initial placement, no tuning

Apply one proper rigid transform (Kabsch) to that fixed walk t=0
rest using ALL 40 actual cut support positions, not selected knee
points. The in-plane support span singular values ~1.8823,
1.3219 m² are nonzero, i.e. an actual non-collinear support array;
three exact non-collinear anchors determine a proper rigid placement.
As represented float32 coordinates are nearly but not mathematically
exactly congruent, this is a measured best fit, not a proof of
perfectly exact arithmetic. Max support distance discrepancy
between material and targets 0.04979 µm and fit residual 0.07151 µm;
det(R) = 1.0000000000000004. This is within the explicitly stated
1 µm storage-numeric support check, not permission to move supports.
Re-evaluate after conversion to float32:

| Gate | One rigid fit |
|---|---:|
| Maximum difference from original walk posed coordinates | 0.12301 µm |
| Maximum true material edge absolute change | 0.05604 µm |
| Edge ratio | .99999900–1.00000081 |
| Face area ratio | .99999883–1.00000106 |
| Total area ratio | .999999994 |
| Sampled V / E / F body penetrations | **3 / 11 / 9** |
| Full-skin candidate count | 3,451 |
| Strict crossings | **126** |
| 8mm deficits / threshold-band | **576 / 2** |
| Other-layer finite non-clear pairs | 0 |

The rigid candidate is effectively the existing raw walk configuration.
Aggregate failure counts are the same (no claim of all pair identities
identical). Its 52.20 mm sampled penetration is orders of magnitude
larger than the support/fit storage residual. Repositioning whole
cloth rigidly while retaining those cut supports cannot be regarded
as a contact-free starting placement. This diagnoses the limitation
of rigidly transported cloth, not a no-go theorem for bending fabric.

## 4. Conditional whole-band reachable geometry, not a false certificate

For each material edge, upper length = 1.08 × its **unchanged** true
rest length. Dijkstra from each of the 40 cut supports gives shortest
upper-bound material path length D(j,v). For any feasible configuration,
`n·x_v ≤ min_j(n·anchor_j + D(j,v))` for a unit normal n, by the
triangle inequality. This uses every interior vertex as movable; no
arbitrarily small repair patch. For the 19 actual strictly crossing
cloth faces, group only the genuine intersecting skin faces. Form
one area-weighted outward normal from their actual skin normals and
use a local support halfspace beyond those genuine faces by the
unchanged 8 mm clearance. Conditional separating constraint
`n·x_v ≥ max(n·obstacle_vertices)+.008` for all three vertices of
that cloth face. Check each against all fixed-anchor path bounds.

- 400 material vertices, 1,120 true edges, 40 fixed supports.
- 19 crossing-cloth faces, all 57 plane-vertex tests, zero cancelled
  vector normals. Max fixed-anchor graph excess 0 m.
- **No positive reach infeasibility witness**; maximum conditional
  required-minus-available projection −48.989 mm.

This is a necessary reach test for the specified local halfspaces,
not a simultaneous solution even of those halfspaces, no guarantee
of lower edge bounds, area preservation, self/contact ordering or
nonlinear body exclusion. The planes are one local outward separation
strategy and may be replaced by sliding around an obstacle; this does
**not** prove a global cloth cannot fit. It does show no individual
support-reach obstruction was found when the entire free band is
allowed to flex, unlike trying to correct only a tiny neighborhood.

## Decision and reproduction

**No accepted initial placement; zero-wind and wind-on native dynamics
NOT RUN.** A time sequence starting already inside the real knee
would only demonstrate response from an invalid condition. Neither a
favorable force, rest recut, nor a picture overrides the independent
initial gates. Next work should seek a simultaneous nonrigid
initial configuration of the whole material band with the actual
support constraints, both edge/area limits and exact finite body/layer
contact. Only then move actual pin targets and colliders together
through authored 24 Hz frames for independent zero/pulse controls;
there is no physical hem lag evidence from this static study.

Reproduce with the existing authorized exact bd97 runtime/pack and
archived finite diagnostic helper files in this branch:

```sh
# From exact prepared bd97 runtime root:
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
 blender -b --factory-startup --offline-mode --threads 1 \
 --python /path/to/research/tools/diagnose_walk_start_initial_feasibility.py
```

The archived finite diagnostic code is exact from
[b055524](https://github.com/proofgauge/morphstage/commit/b055524bd4228aab26761a9c1f0f4a2fa5fc4177)
and [b65614](https://github.com/proofgauge/morphstage/commit/b65614bc454a2409e080d87d163f6aaa64b71d2e),
not a changed solver. The original read-only run loaded the same
verified helper blobs in memory; the published script verifies and
loads those same files locally. Syntax check passed. Only scalar
logs/allowed procedural cloth IDs are published; actual finite
skin triangle IDs and all coordinates remain local. Actual finite
body queries ~0.67/0.29/0.50 s for walk raw/idle/rigid on shared CPU;
full process time was not separately instrumented. No disk cache,
no new packages, network or budget. Main unchanged.
