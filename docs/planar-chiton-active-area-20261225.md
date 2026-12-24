# Final bounded active-area tangent trial — step30 material failure, stop this optimization family (2026-12-25)

**Not adopted.** The independent flat rectangular material and distributed-fold static ten-gate PASS are retained. This last active area candidate removes the previous aggregate-area and old-proxy failure at step20 and remains within all checked internal material bounds through step29. At step30 = .25 s (still no wind input) one true edge and two true faces fail; the trajectory stops. No gate has been lowered, no full wind or gait success.

## One fixed physically admissible tangent correction

Exact distributed 960v/1,728 triangles, two true planar widths and height/area/mass, original 40 cut-supports, actual GNM body and five genuine other wardrobe meshes, same flat-rest curvature D, K, fixed step1/120s/8 iterations, gravity and unchanged scheduled 40° wind. Same existing local 2-leg curvature projection. Only aggregate area update revised from the [step20 limiting candidate](planar-chiton-aggregate-area-20261225.md). Still activates only outside the original 0.1% total material-area limit. No new physical coefficient, fitting to body, geometry rescale, old source eligibility change, or final delivery correction.

Compute raw mass-weighted direction for aggregate area and exact full trial's actual blocked material edges / actual faces. Active set grows only from those genuine violations (both compression/extension, face area). Edge and face differential rows normalized by their own true rest length/area. Project the area gradient on the mass-weighted tangent to the active rows via a small PSD solve, then rescale in this permitted direction to move towards original area. Four fixed active-set rounds, maximum 128 active constraints, reject on CPU-budget exceedance rather than omit physical constraints. Finite active-only retraction (at most two small nonlinear solves) preserves the active current edge/face measures with 1e−6 relative numerical tolerance; the true original material metric and existing full bounds independently remain binding. Existing bounded halving/true edge/face non-regression checks and actual contact projection unchanged. This is constrained position splitting, not claimed converged physical membrane constitutive law.

Independent explicit pseudoinverse comparison with duplicate rows, nonuniform masses, fixed weights: exact numerical match, active tangent residual1.58e−18, linear area-target error0. Actual area derivative oracle12 finite differences 1.316e−9m. Real active projection employed on 39 proposals; max 4 edges/3 faces, no CPU-budget rejection. All 44 activated aggregate corrections accepted. Actual final step30 active projection had 3 blocked edges +2 blocked faces before projection, rank5, tangent residual2.17e−18, active retraction relative3.67e−11; full fraction accepted, .001807 initial area error reduced to .00002112 without new edge/face failure. This is the intended specific numerical correction, not a parameter search.

## Actual first-failure checkpoint

| Check | Actual |
|---|---:|
| Static ten-gate replay | PASS |
| Old proxy pokes = 0 | **0** (prior step20 variant had 14 left foot) |
| Old 21,611 source retention >=95% | **99.306%** |
| True old-confirmed normal-ray retention >=95% | **8,334/8,388 = 99.356%** |
| Actual view prior covered pixels, five views | **100% (all 5,714)** |
| Aggregate true area within .1% | **1.0000321696 PASS** |
| True edge [0.92,1.08] | **.914509699–1.042775882 FAIL**, one compressed/zero extended |
| Individual true face ratio [.92,1.08] | **.916057573–1.068448621 FAIL**, two outside |
| True body/self/other triangles and old V/E/F sample failures | all 0 |
| Actual 8/6 mm sampled margin | all 0; min actual body53.367mm |
| Exact original 40 cut support error | 0 mm |

All authored contact/frame checks to previous completed frames remain clear. No old proxy alteration: full score evaluated at static and first failed step30, not every internal sample. No full wind result; this is the gravity-only prefix and stops just at scheduled ramp start. Initial .020279131 J flat-reference bend potential → step30 .004403332 J. Coverage gates remain necessary and do not excuse either failed material gate. The source does not produce a walking or commercial-quality complete garment.

**Phase evidence changes the first failure mechanism.** At last step30 iteration7 true edge min .923378524 after edge, .921945217 after local bend, aggregate area .000030513 above rest, all pass. At iteration8 the old sequential **edge membrane projection** itself introduces a newly compressed true edge, min .914501202, and two face violations. Local curvature phase slightly repairs (.914508783) but insufficient; aggregate area is inactive (within its original bound), actual contact/support phase identical. Thus the remaining problem is sequential local distance-membrane coupling, not the prior sharp-pleat bend projection or global area direction alone. Further gate loosening, stiffness searches, or local patch/skin pinning are not justified.

[evidence scalars](planar-chiton-active-area-results-20261225.json) record 30 internal step group summaries/area constraints, authored states, exact initial replay and complete 33 phase records and full source/contact/view first-failure checkpoint. The corrected area is not falsely called a motion pass. No main, workflow, dependencies, full body assets, raw derived geometry or public image changed.

## Stop this family; a finite alternative physical cloth approach

Use a material-space triangle strain membrane with **coupled stretch and shear**, rather than a sequence of individually competing distance constraints plus a scalar aggregate repair. For each triangle's true flat 2×2 rest edge matrix Dm and actual 3×2 posed edge matrix Ds, form F=Ds Dm⁻¹. Use the physical metric FᵀF with coherent membrane strain/area limits (actual warp/weft directions from the flat pattern); solve its stretch/shear components jointly so a correction of one triangle edge cannot be mislabeled as validating an independently compressed neighbor. This is the direction developed in the primary [Strain Based Dynamics paper, Müller et al.](https://matthias-research.github.io/pages/publications/strainBasedDynamics.pdf). It is not a copied implementation or a proven result on this garment.

For CPU, a **projective-dynamics-style local metric projection + global implicit solve** with cached factorization for fixed material, mass, timestep and support can be evaluated against the existing series, rather than rebuilding a 2,240+ global normal-PCG solve for every bend. See the primary [Projective Dynamics, Bouaziz et al. 2014](https://users.cs.utah.edu/~ladislav/bouaziz14projective/bouaziz14projective.pdf). An equivalent sparse, compact implementation may benchmark NumPy baseline then C++17 CPU; do not assume reported paper speed or simply introduce unapproved dependencies. For correctness of strain constraints coupled to actual contact, use [Codimensional Incremental Potential Contact, Li et al.](https://ipc-sim.github.io/C-IPC/) as reference for true continuous contact, thickness and hard strain limits. C-IPC is a correctness reference, not a claim that a complete implementation meets the CPU budget.

One **separate** finite new-system validation plan, no parameter grid:
1. Small 8×12 flat regular material strip with explicit 2D rest metric, fixed supports, known uniform loading, rotation/rigid-motion and exact gradient checks; one fixed 120 Hz .5s zero/pulse pair, combined CPU budget 30 s on an otherwise quiet CPU. Test per-triangle strain and every true edge/area gate independently. Fail early if infeasible, no repeated tuning.
2. Only if analytic/synthetic metric gate passes, benchmark the existing genuine 960-vertex fixed distributed-pattern witness (same area, body, supports and old scoring domains), one fixed .5s zero/pulse comparison, CPU budget <=180 s per arm isolated. Preserve the current ten gates, authored body/self/other triangle tests, actual continuous collision where implemented, causal wind check, original width/area mass and all source evidence. Report actual wall/CPU context and stop on failed material, contact, coverage or budget.
3. Only after sustained physical feasibility, construct whole historical rectangle garment with actual shoulder/waist/seam attachment rather than rigid artificial cropped support ring. Compare genuinely moving GNM body with no stale static BVH/cache, route-relative airflow, knee displacement/hem lag, sleeve length, trailing foot/gait and visual silhouette. Root observed the current crop is still rigid/tube-like. This is why technical partial gate passes cannot be presented as natural garment quality. A full offline authoring comparator may additionally be Blender native cloth on truly sewn flat panels, with the same quantitative acceptance, before any Studio parity work.

No additional iterations of the current local numerical patch family are proposed before this physical model decision.
