# Local two-leg inextensible bending candidate — five gravity steps PASS, not full motion (2026-12-25)

The prior global all-edge tangent projection retained material in the first actual step but was >81 s/step and all fixed-budget linear solves failed to converge. The [same flat-material distributed-fold topology](planar-chiton-distributed-folds-20261225.md), 960v/1,728 triangles, has independent exact static ten-gate PASS and 10.765 mm minimum ring edge. This experiment changes only the bend update, not the material pattern, bending rigidity, stretching modulus, mass, gravity, wind field, supports, true contact geometry, or acceptance gates.

## Local projection and exact material acceptance

For each curvature triplet with weights W=diag(inverse area masses) and two adjacent true leg length gradients J, project the curvature gradient G to G' = G − J^T (J W J^T)^+ J W G, a 2×2 PSD solve. Analytic inverse or rank-one Moore–Penrose limit, no damping or new stiffness. XPBD multiplier uses the same flat bend reference and compliance with projected gradient. Finite proposed displacement retracts those two edge lengths to within fixed 0.01% of **true rest leg length**, preserving exact reference cut supports. Independent explicit SVD oracle 3 cases, includes unequal weights, pins and rank1 collinear redundancy; max weighted displacement error 3.61e−16, tangent residual 2.50e−16, finite relative error 2.708e−5. Rejected updates do not change cloth or multipliers.

For **each disjoint bend group**, independently evaluate actual **all** structural edges and face areas after the finite trial (not just the two legs); connected edges between groups therefore cannot be hidden. Require no new original material-edge/area gate violation nor worsening existing one, no increase in global area error past previous error or the existing 0.1% extra limit, and no increase in total actual same-flat-reference bending energy. The trial uses one fixed halving schedule with finite limit, no per-material stiffness or force tuning. Explicit accepted/rejected groups and numerical errors retained. This is local constrained operator splitting, not a proof of globally integrated physical KKT solution.

## Actual early gate

All 5 actual gravity steps (1/120s each, eight iterations) on the exact distributed placement pass true material and actual body/other-layer contact gates:

| Step | True edge ratio | Face true area ratio | Total area ratio | Same flat bend energy J |
|---|---:|---:|---:|---:|
| 1 | .984024–1.007039 | .984160–1.007066 | .999058 | .019727 |
| 2 | .976178–1.015069 | .976440–1.015980 | .999000172 | .018817 |
| 3 | .961099–1.024058 | .961538–1.029900 | .999081 | .018551 |
| 4 | .944062–1.032838 | .944475–1.044523 | .999117 | .017222 |
| 5 | .932092–1.040361 | .932483–1.057904 | .999004 | .014865 |

Original edge [.92,1.08] failures zero, additional true area gates zero, actual body V/E/F samples, body/self/other overlaps, projected contacts and exact support error zero. Initial .020279131 J to .014865227 J: 26.70% energy decrease. 166 accepted/74 rejected group updates, maximum actual pair tangent residual 1.081e−15, finite retraction 6.998e−5, max accepted vertex move .915908 mm. Actual concurrent CPU wall 23.37 s for five checked steps (each bend sweep substantially cheaper than global tangent). This avoids the previous first-step raw bending compression; it does not establish sustained material bounds or commercially useful speed.

**Full source-ray, old proxy, views, wind and gait have not yet been evaluated by this first-five-step screen.** The candidate is not accepted into production. Only a full same-input gravity/pulse test with unchanged all-source/visual/contact gates can move forward. No main, workflow, asset, dependency or raw derived geometry transfer.

[Scalar evidence](planar-chiton-local-inextensible-early-results-20261225.json) preserves all 40 bend sweeps and 5 real steps. Reproduce on the fixed verified source fixture CPU/offline with `blender -b --factory-startup --offline-mode --threads 1 --python tools/diagnose_planar_chiton_local_pair_early.py`.
