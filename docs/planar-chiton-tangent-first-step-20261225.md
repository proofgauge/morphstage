# Global tangent-constrained bending: one actual step, CPU NO-GO (2026-12-25)

A previous authentic planar rectangle-material initialization passed all ten static tests, but its sequential bending phase broke the true 5.754 mm ring edges on the first gravity step. This single isolated diagnostic tests a physically explicit material-tangent projection, **not another stiffness search**.

## Method

Same exact two-panel flat material and pose, 800 vertices/1,440 triangles, 2,240 true edges, same true rest flat curvature zero, area mass .205316436 kg, original 40 supports fixed, same bending rigidity, membrane modulus, gravity, wind field, time step 1/120 s and 8 iterations. Exact initial fixture/pattern source is reconstructed from genuine GNM and checked source hashes. Static full source/visual ten-gate PASS remains the prior fixed result at `e2777ef5e85adf0b88b69831d3458893a10e9e10`, not separately rerun in this deliberately short phase screen.

The prior physical bending proposal delta is calculated from the same raw XPBD D/rest/weights (on a copy). Let J be the full edge-distance Jacobian, W the inverse mass diagonal including zero fixed weights. Project using delta' = delta - W J^T (J W J^T)^+ J delta. NumPy matrix-free diagonal-PCG for the PSD/rank-deficient normal operator; no new dependency or arbitrary damping/stiffness. Independent small explicit SVD oracle with seven redundant edges, fixed support, nonuniform masses: max projection error 2.91e-16 m, idempotence and rigid translation invariance passed. Actual graph has 2,240 edges and may not converge in the fixed budget.

Finite displacement can cause second-order stretch: use nonlinear retraction onto current lengths with relative tolerance <=0.0001 of each **true material rest length**. This numerical 0.01% tolerance is separate from the unchanged physical [.92,1.08] edge gate. It neither redefines current lengths as rest nor excuses an already failed edge. Each bending update must also avoid any new edge or face-area gate violation, never worsen an existing material failure, keep total area error no worse than prior or the existing 0.1% strict extra gate, and not increase original flat-rest bend potential energy. Backtrack only the finite trial (fixed halving schedule, not coefficient tuning), reject without changing positions/multipliers if no admissible step. Accepted raw multipliers are scaled by accepted fraction; this is an **operator-split experimental proposal, not a converged full nonlinear cloth KKT solution**.

## Measured first completed step (prior exact raw comparison)

| Value | Prior raw sequential step 1 | Global candidate step 1 |
|---|---:|---:|
| True material edge ratio extrema | .783741–1.008005 | **.990097–1.006326** |
| Compressed/extended edges | 179/0 | **0/0** |
| Actual true face area ratio | prior fail | **.989205–1.006477** |
| True total area ratio | prior fail | **1.000721** |
| Actual old body V/E/F, body/self/other triangle overlap, contacts, support error | all zero | **all zero** |

All eight projected bending updates obeyed the nonlinear numerical length limit, vs the raw first bend creating 131 violating edges. All accepted fraction 1/16: actual length-relative error 0.0000817–0.0000952. Each update decreased the actual same flat-reference bending energy, e.g. last .03277656→.03275091 J. But **none of the eight full linear tangent solves converged** (actual relative residual 0.002424–0.002987 against 1e-5 goal); nonconvergence is explicit, not hidden by the later smaller admissible displacement. Total 60,416 PCG iterations for one 1/120 s time step on actual geometry. Elapsed **81.0416 s wall** for the first completed step under the concurrent CPU environment. This is not a practical CPU motion solver; the expensive complete 0.5 s zero/pulse and gait experiment was intentionally **stopped**, process exit130, after the first completed passed early material/contact step. No dynamic full source-ray/proxy/pixel or wind/gait result exists. This is not a failed physical coverage claim, nor a passing inextensible production simulation.

The numerical result supports projecting bend corrections subject to true structural metric, but global iterative normal solves and retraction at this mesh scale are unacceptably costly and fail the prescribed linear convergence target. It is not worth tuning this one solver repeatedly. A separate real material initialization with short intervals assigned no forced sharp fold, and broader distributed folds on longer intervals, can use the same exact width, height, area, support positions and mass while avoiding artificial 5.75 mm subdivisions. A separate block/local constrained hinge design may also be justified, but is not measured here.

## Evidence

Source `tools/diagnose_planar_chiton_tangent_first_step.py`. Run in verified fixed fixture on Blender 4.3.2 CPU offline; all geometry private in memory, no paid processing, no new dependency or asset download. The source declares at most five early steps; the measured run was stopped after step1 (not a complete five-step run). [Scalar evidence](planar-chiton-tangent-first-step-results-20261225.json) preserves all eight bend projections, oracle and first completed step, including unsuccessful solver residuals and wall time. No main/production/workflow/asset change.
