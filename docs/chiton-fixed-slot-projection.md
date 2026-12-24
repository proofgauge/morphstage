# Fixed-slot collision averaging with certified sample projection: HOLD

The previous [causal diagnosis](chiton-collision-instability.md) demonstrated a finite active-count-normalization jump in the first `clear_triangle_interiors` average, not nearest switching as the initiating factor. The new isolated research question is whether an active-count-independent denominator avoids that jump **without** merely reducing a required clearance correction. No production code, cloth material, actual mesh, threshold, or non-target garment is changed.

One experiment only: athletic Greek chiton, ordered 24 fps frame 2, same official fixed neutral material, same body/pose/force and both previously compared inputs. Parent: `6afea18ab0b873f7f08429faf520e77f9668c59d`. Tested 2026-12-25 JST in the existing CPU environment with NumPy and previously installed SciPy; no new dependencies, costs, copied models, or raw geometry saved.

## Derivation and constraints

Retain the old numerator: signed residual `r_j = 8 mm - signed_j`; each original seven-per-face sampled push is `max(r_j, 0) n_j` at the previously selected nearest skin vertex. For each incident cloth vertex include **every** sample slot in the fixed denominator `D_i = 7*incident_face_count_i`, including zero correction, inactive and no-hit samples. The fixed-slot mean `mu_i = sum(max(r_j,0)n_j)/D_i` has no active-set-dependent denominator. At an unchanged nearest feature its zero-crossing correction is continuous. It alone can undercorrect (one isolated required 8 mm push becomes 1.142857 mm in a seven-slot example), so do **not** accept the mean unconditionally.

Freeze the same nearest feature normal for each actual hit in the first pass and the original seven barycentric sample coordinates. Include previously inactive hit samples as well as active ones, with their original negative or positive RHS. Require every sampled tangent halfspace
`a_j dot d >= r_j`, where `a_j` is the concatenated normal times each sample's barycentric coefficient on the incident vertices. Project the fixed mean toward the simultaneous feasible set, minimizing `||d-mu||^2/2`. The derived dual coordinate rule with nonnegative lambda uses `lambda_new=max(0,lambda_old+(r_j-a_j dot d)/||a_j||^2)` and updates `d` with the change of lambda along `a_j`. Method reference: Clifford Hildreth, “A quadratic programming procedure,” March 1957, pp.79–85, [publisher record](https://onlinelibrary.wiley.com/doi/10.1002/nav.3800040113), consulted 2026-12-25 JST. Only the publisher bibliographic record was accessible; the equation is derived here from the quadratic objective and constraints, no copied code or claimed reading of unavailable full text.

Before trying projection, solve one LP minimizing uniform nonnegative slack with all displacement variables free. This checks feasibility for the frozen tangent model only. No actual material elasticity law is invented. Do not relax constraint acceptance; if positive slack exceeds the already used 10 µm numerical comparison or the actual rounded projection fails a retained halfspace, stop before applying anything. The two numerical oracles pass: the isolated required 8 mm is restored by projection, and contradictory scalar halfspaces 8 mm <= x <= 6 mm have minimum 1 mm slack with matching nonnegative dual lower bound. Exact halfspace assembly uses the known mesh/sample topology and current original signed queries (with float32 rounding in the actual RHS), not a new body-distance estimator. Projection stopping is checked for feasibility and a small dual update; no unconditional optimality or continuity theorem across changing nearest features is claimed.

## Actual intermediate evidence

Both real input variants have 4,535 hit halfspaces, fixed denominators 21–42, and 20,160 total incidence/sample contributions. LP found zero minimum slack in the chosen frozen model. At 40 bounded dual sweeps the rounded displacement satisfies every original frozen sample inequality (max residual 0.000007264 mm and 0.000007767 mm). Fixed denominator mean alone had ~55.5867 mm worst linearized residual; the old active-count mean had ~56.0547 / 56.6238 mm worst linearized residual. The candidate projection does not simply lower the clearance threshold or average away required corrections. However, maximum first-pass movement is **196.424 mm** for both paths; this is a severe warning that sample-normal feasibility does not respect actual material.

The original first-pass pair max difference 6.662813 mm becomes **0.098553 mm** (equal to its incoming difference). After all subsequent unchanged existing collision passes and actual full garment evaluation, the input-pair difference is **0.684693 mm**, compared with 40.969577 mm in the original. That is a numerical sensitivity improvement only.

## Real full contact and material rejection

Both paths were fed through the exact original operator suffix (3 remaining averages and 6 seating passes) and all existing other solver calls. Actual neutral material arrays, topology, skin weights, body, FK, wind and **all non-target output layers** byte-exact within each comparison. Tests compare actual finite body and inter-layer triangles, self pairs, face reversals, signed moved samples, and edge/area strain relative to common neutral material. Existing criteria unchanged; old baseline already fails legacy waist/layer criteria and is not absolute safety.

| Unchanged-gates result | Fixed input previous | Fixed input candidate | Rigid input previous | Rigid input candidate |
|---|---:|---:|---:|---:|
| 8 mm body pair deficits | 212 | 253 (186 newly introduced) | 210 | 254 (191 newly introduced) |
| Strict body triangle crossings | 80 | 76 (73 newly introduced) | 80 | 76 (76 newly introduced) |
| Self crossings | 15 | 4 (4 new) | 15 | 4 (4 new) |
| Face reversals | — | 7 | — | 7 |
| Maximum absolute log edge strain | 1.466504 | 1.717094 | 1.502742 | 1.715564 |
| Maximum absolute log area strain | 2.391996 | 2.802257 | 2.377819 | 2.801482 |
| Newly deficient moved sample | — | 1 | — | 1 |

All existing rest comparisons and non-target arrays are exact; same hem perimeter within each path. 6mm other-layer pair checks have no new pairs, but that does not offset new finite body collisions, self crossings, reversals and worst stretching. Both full no-new-safety gates are **false**. Existing p95 improvements and numerical stability cannot justify ignoring new defects. Actual sampled frozen tangent constraints are not actual physical material constraints, finite distance or continuous contact. No render, pose expansion, production edit, integration, or artistic pass.

**Conclusion: retain the active-count root-cause evidence, but reject the one fixed-slot/projection approach as an actual solver.** An actual cloth solution must simultaneously enforce contact at the finite mesh, preserve material geometry and address temporal motion, rather than add another post-projection workaround. No second candidate or relaxation in this branch.

Reproduction:
```sh
python tools/probe_chiton_fixed_slot_projection.py --numeric-only
python tools/probe_chiton_fixed_slot_projection.py --accelerated-nearest
```
Use the verified original GNM pack. `--accelerated-nearest` invokes the prior diagnostic exact-nearest backend; omit for original grid. Aggregate evidence: `docs/qa/chiton-fixed-slot-projection.json`. Source code and metrics only.
