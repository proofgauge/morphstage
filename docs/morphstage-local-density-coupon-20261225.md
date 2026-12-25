# Area-consistent mixed-density membrane coupon (2026-12-25)

**Limited numeric experiment; garment / real cloth / production HOLD.** No existing Morphstage implementation, asset, solver, collision threshold or main branch is changed. No new dependencies or paid computation. One small, independent NumPy fixture, not a full cloth implementation.

## Why this test

The user asked whether concentrating polygons can make clothes practical on CPUs. The distinction is mesh density vs material laws. More vertices alone must not add mass or change continuum constitutive stiffness; they may resolve shorter waves. A fine image mesh cannot demonstrate that a coarse mechanical mesh captured folds or contact.

Primary source: Narain, Samii & O'Brien, 2012, [Adaptive Anisotropic Remeshing for Cloth Simulation](https://jamesobrien.com/papers/Narain-AAR-2012-11/Narain-AAR-2012-11.pdf), accessed 2026-12-25, section 4.2. The actual method adapts triangles to curvature, compression and material velocity gradients. Efficient high-detail simulation depends on proper mechanics and dynamically changing resolution, not a blanket polygon cut; their code, constants or results were not copied. Our static centre refinement is much narrower and has no dynamic remeshing or anisotropy. Baraff & Witkin, 1998, [Large Steps in Cloth Simulation](https://publications.ri.cmu.edu/large-steps-in-cloth-simulation), accessed 2026-12-25, demonstrates why temporal integration stability is separate from vertex count. We use explicit velocity Verlet only in this limited coupon, not their implicit cloth solver.

## Contract / ours, not measured cloth

- Same 0.30 × 0.20 m planar material rectangle, all four perimeter edges fixed, initial transverse displacement/velocity zero. Same density 0.2 kg/m² (physical total 12 g), spatially uniform known isotropic **pre-tension** 12 N/m, gravitational acceleration 9.81 m/s², extra uniform normal pressure 6 N/m² on exact 0.1 × 0.05 m central rectangle. Full pressure patch is a predeclared union of triangles on every mesh. Total normal load 0.14772 N. No moving boundaries, contacts or wind.
- Linear out-of-plane displacement w(x,y). For each source material triangle e, area A_e, linear shape gradients G_e: lumped nodal mass per corner ρ A_e/3; transverse stiffness K_e = T A_e G_e G_eᵀ; uniform triangle traction per corner q_e A_e/3. Pre-tension is a prescribed boundary state, not derived or fitted cloth stress. Solve constrained static K w = f by diagonally preconditioned CG and undamped step-response M ẅ + K w = f by explicit velocity Verlet. Compressed COO and NumPy reductions only.
- In a separate plane-stress material patch, same synthetic 2D Young's modulus 400 N/m and Poisson ratio .25, prescribed affine displacement gradient. Energy integral uses triangle area, linear small strain and identical coefficients. This verifies invariant affine energy, not a calibrated fabric modulus nor a full nonlinear stretching law in the sag simulation.
- Meshes: coarse 12×8, uniform 24×16, reference 48×32 cells (two triangles each), and one locally refined mesh. Refine only predeclared 0.075–0.225 by 0.05–0.15 m source rectangle (48 base triangles, covers pressure support); edge midpoints shared across neighbors, 20 transition faces split once and 48 faces split four ways. No holes, duplicate material, nonmanifold edges, or internal hanging boundary. Same perimeter and domain area. Reference is itself finite, not exact analytical or measured truth.

## Geometry and material invariance

| Mesh | v / tris | Min angle ° | Area m² | Total mass g | Free mass g | Total load N | Core array bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| coarse | 117 / 192 | 45.000 | 0.06000000 | 12.000000 | 9.666667 | 0.14772000 | 37866 |
| local | 199 / 356 | 18.435 | 0.06000000 | 12.000000 | 9.666667 | 0.14772000 | 68206 |
| uniform | 425 / 768 | 45.000 | 0.06000000 | 12.000000 | 10.791667 | 0.14772000 | 146706 |
| reference | 1617 / 3072 | 45.000 | 0.06000000 | 12.000000 | 11.385417 | 0.14772000 | 577506 |

Area/total mass/load identical to machine precision; pressure area exactly 0.005 m². Measured four-mesh constant and affine tension patch tests: maximum free-node residual ≤2.23e−16 N, affine energy 0.0001476 J agrees to ≤7.6e−17 J. Independent affine small plane-stress energy 0.002144 J agrees to ≤1e−18 J and affine strain max component error ≤2.10e−16. Positive cases = all four. Fixed perimeter receives its share of physical mass/load; amount associated with *free nodes* varies with boundary discretization. Fine uniform and reference have finer boundary nodes than coarse/local, so acknowledge this as part of spatial discretization error, not a material-density change. No source-mass renormalization trick.

Negative controls (never used for dynamics): if one keeps the coarse per-vertex mass as a constant, total mass becomes 12.000 / 20.410 / 43.590 / 165.846 g. An unweighted equal edge-spring energy with same affine displacement and unchanged synthetic spring coefficient becomes 0.00307790 / 0.00312302 / 0.00293314 / 0.00286076 J. These controls do NOT imply all spring schemes fail, only that naive fixed spring/node values do not guarantee equivalent material. The measured area-scaled continuum patch preserves both uniform mass and affine metric energy.

## Numerical response / finite reference

Sample 651 common geometric locations (31×21), not vertex indices, with exact barycentric interpolation. Seven snapshots from 0 to 120 ms, errors over six nonzero-time snapshots. Full per-mesh parameters and numbers in the JSON. No fit to the reference. Static relative residual ≤9.88e−12. Max observed sample slope ≤.035 in the declared small-deflection regime; no finite-strain/contact claim.

| Mesh | Static center mm | Static RMS / max reference delta mm | Common step dynamic RMS / max reference delta mm | Mesh-own timestep RMS / max delta mm |
|---|---:|---:|---:|---:|
| coarse | 1.284751 | 0.015727 / 0.056728 | 0.049993 / 0.171987 | 0.043614 / 0.150070 |
| local | 1.274504 | 0.012211 / 0.032717 | 0.047862 / 0.160948 | 0.046293 / 0.158281 |
| uniform | 1.279706 | 0.003250 / 0.011718 | 0.014359 / 0.059008 | 0.012087 / 0.048206 |
| reference | 1.278879 | 0.000000 / 0.000000 | 0.000000 / 0.000000 | 0.000000 / 0.000000 |

Local mesh improves static RMS vs coarse by approximately 22.35% but retains more residual error than uniform. At common timestep dynamic RMS improves only 4.26% vs coarse, and is 3.33× uniform error. This does not prove comparable dynamic fidelity; load-focused spatial refinement misses propagating shape/velocity gradients elsewhere. All three complete runs had identical static and common-step errors, center histories and evidence image. The comparison is sampled, not a continuous bound. Coupon model has nonzero pre-tension, no bending or compression wrinkling; no cloth stiffness/length/volume validity for real sport/chiton garments follows.

Stability constraint uses Gershgorin upper bound for M⁻¹K; velocity Verlet stable dt bound = 2/sqrt(bound). Safety factor .75, steps rounded up to evenly divide the seven display samples. Common timestep .344828 ms (348 steps) for all; each mesh native conservative step: coarse 1.333333 ms/90, local and uniform .689655 ms/174, reference .344828 ms/348. Smaller elements in local patch constrain the *whole* explicit step just as in uniform fine mesh. Undamped energy-balance errors at common step ≤9.59e−5 relative (own step ≤.001278). No damping hides mesh error.

## Measured CPU performance (not a production speedup)

Current runtime x86_64, Python 3.12.16, NumPy 2.5.5, OPENBLAS/OMP=1. No GPU. CPU process_time() per full 120ms fixture integration plus per-step energy audit; excludes render, sample interpolation and sparse construction. Core arrays only, not peak RSS. Initial five repeat medians in mesh-order runs vary enough to reverse ranking. Preserve both:
- First common local 0.033706 s / uniform 0.057387 s.
- Second common local 0.045739 s / uniform 0.029164 s.
- Third run warm, alternating local/uniform blocks, 7 paired blocks × 8 identical integrations per block (56 integrations per mesh per time scheme):

| Time scheme | local median CPU s | uniform median CPU s | paired uniform/local median | paired range |
|---|---:|---:|---:|---:|
| common | 0.019210 | 0.024208 | 1.298 | 0.896–1.466 |
| own | 0.008390 | 0.010149 | 1.361 | 1.094–1.892 |

Local vs uniform: 53.65% fewer triangles, 53.51% lower listed core array bytes, and modest timing *tendency* under alternating run (common paired median 1.30×, own 1.36×), but two common paired blocks are slower; dynamic error higher. No claim of guaranteed speed, equal fidelity, whole 3D rendered workload, frame rate, or CPU savings on user's PC. Explicit local refinement doesn't reduce global finest-element step; adaptivity management/CCD/fabric state transfer/GPU-free rendering not timed. Whole third measurement CPU 5.484 s including grouped timings but not image. Evidence to analyze an adaptive mesh, not a promise to implement arbitrary resolution.

![conforming mesh and center history](evidence/local-density-coupon-hold.jpg)

Actual simulation color diagnostic (not a photograph), same scale. Diagram SHA-256 `9704935ca8c475badf23290fa087d6b46a0d5f591b653f627289211cc3c08557`. Finer region covers prescribed central load while wave propagates outside it.

## Reproduce / decision

```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B tools/diagnose_local_density_coupon.py --draw
```

NumPy core only; Pillow optional for diagram. Parameters in SI are all ours. Output structured values and optional encoded diagnostic; no filesystem writes. [JSON exact measured result](evidence/local-density-coupon-hold.json) includes two earlier timing runs and all third paired blocks.

**HOLD real garment integration.** (1) Local resolution has not achieved uniform mesh accuracy, particularly propagating velocity field. (2) No out-of-plane bending, seam, contact, nonlinear material, true material limits or temporal remesh transfer. (3) CPU timing varies, and visual render density is untested. To improve a real cloth mesh next, choose density from measured collision clearance, curvature, strain and velocity gradients while retaining area-consistent mass/energy and all fixed geometry/source correspondence; do not globally inflate/shrink mesh mass or loosen exact contact to obtain frame-rate improvements. Existing real garment branches and all gates remain unchanged.
