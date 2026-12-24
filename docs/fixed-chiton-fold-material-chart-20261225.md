# Fixed morph-only Greek fold material chart: HOLD

2026-12-25 JST. Research candidate only, not proposed for integration. Parent [e112ca54](https://github.com/proofgauge/morphstage/commit/e112ca5414bd483caf6f9435cbaf43ac04f6b441) proved the same walk-rest lower cloth has an admissible setup on actual idle pose; it discovered a changing topology in `chiton_fold` at the first idle→walk knot. This branch verifies a stable material-chart proposal and the explicit source-coverage conflict, not physical cloth or a commercial art pass.

## Scope and one candidate

The actual old runtime computes body/skin/wardrobe on the same pose-corrected source geometry each time. Fold extraction re-tests skin source face centroids against wardrobe boundaries, so indices can change through poses. To distinguish membership from shape without removing anatomical pose correctives, this candidate passes an explicit morph-only reference (same character shape controls; extras/pose-correctives omitted) into the existing wardrobe builder **only for Greek chiton / youtube_safe's chiton_fold**. Candidate topology mask comes from the unchanged original centroid region on this reference; actual fold coordinates, weights, normal offset and existing procedural fold function still use corrected rest and actual skinning. Every other garment path stays the same. The direct wardrobe builder's default (no reference) stays unchanged; a changed character morph set is a different material-reference case, not certification for an arbitrarily changing morph slider.

Candidate production source blobs, no other runtime edits:
- `blender/lib/wardrobe.py` 4ec473eb0c61630851b1d1bda494c5f56059cf7d
- `blender/lib/character.py` 56b6a4a1db979d1d4eb53f76f7e6b6205d05b3fb

No new dependency. Existing honest source guard, official local GNM, actual body and wardrobe. Candidate modules loaded separately from the fixed old bd97-compatible runtime so source/metric comparisons use the same authorized model and inputs. No production files were altered on that runtime. Wind and the old appearance collision correction are disabled **only in the inherited geometric test fixture** to observe material/contact geometry; the candidate production sources do not change either of these. A whole production collision/renderer run is not claimed.

## Actual membership and continuity of identity

Matched old/new morph-only neutral geometry: every layer name and every field/array equal. All 40 old direct wardrobe-builder preset × modesty combinations with no explicit chart remain exact on the actual corrected walk rest. Other 39 preset × modesty combinations also byte-exact when the optional chart is provided; the conditional is therefore narrow. Same user body controls and actual authored `idle` .36 to `walk_cycle` t=0 blend samples u=0,1/8,...1.

Across all nine sampled body poses, candidate source face arrays are identical to the canonical 4,210-face sequence (2,247 vertices). Since `_extract_shell` uses the sorted unique source vertices and compact inverse remap of that exact source face sequence, this fixes the source vertex-to-index correspondence and compact index array at these samples. Every common source vertex position, joint indices and skin weights is exact against the old pose-corrected geometry at its own sample. All other layer fields are byte-exact 9/9. Separate actual candidate character evaluations at idle and walk confirm body, rest, body normals, joints, rotations, hair/hair indices, beard/beard indices and wind-force buffers exact; all other layers exact; the common fold source positions, joint weights and actual posed points exact at both endpoints. (The old evaluated layer result does not expose a separate skinned array; no identity claim for an absent field.) The actual idle fold is entirely byte-exact to old. The actual walking fold necessarily differs by source membership.

The **strict previous fold surface coverage** gate is not satisfied:

| Actual sampled pose | Previous fold V / T | Candidate fold V / T | Old faces absent from candidate | Candidate faces absent from old |
|---|---:|---:|---:|---:|
| 0 | 2247 / 4210 | 2247 / 4210 | 0 | 0 |
| 1 | 2248 / 4211 | 2247 / 4210 | 1 | 0 |
| 2 | 2248 / 4211 | 2247 / 4210 | 1 | 0 |
| 3 | 2249 / 4213 | 2247 / 4210 | 3 | 0 |
| 4 | 2250 / 4215 | 2247 / 4210 | 5 | 0 |
| 5 | 2250 / 4216 | 2247 / 4210 | 6 | 0 |
| 6 | 2250 / 4216 | 2247 / 4210 | 6 | 0 |
| 7 | 2250 / 4216 | 2247 / 4210 | 6 | 0 |
| 8 | 2250 / 4216 | 2247 / 4210 | 6 | 0 |

Union of old source-face memberships over these nine poses = 4,216 actual faces, canonical neutral = 4,210. Canonical is a subset of the union; 6 unique old source faces, 34 cumulative old-face omissions across the nine sample lists, no candidate-only additions. Therefore the three simultaneous conditions **exact previous neutral fold membership**, **one fixed source-face set across the sampled motion**, and **contain every previous fold source face at every sample** are incompatible on these data: first condition plus fixed identity dictates the neutral set, but third needs the strict superset. This is a set-membership obstruction for a clearly specified collection, not a proof that no physically valid garment can exist.

Additional observation, not hidden: the omitted 6 faces have at most 0.0002788884 m² (2.789 cm²) of old folded material surface area (sum of actual old triangles at the authored corrected rest). At all nine samples, every omitted fold source face is already present in the old **underlying chiton** source-face membership. The underlying layer itself was byte-exact. Thus these six changes do not remove source-face membership from the union of the two clothing layers at the sampled poses. This supports a narrower interpretation of **skin-source coverage**; it does **not** prove identical folded-layer material or optical/mechanical coverage under poses, visible boundary quality, body/layer finite contact, same-source shell 14mm clearance, or no altered silhouette. We retain the stricter original fold coverage gate and reject this candidate rather than quietly redefine it. No new chart union selected after seeing results. Deciding whether a true fixed neutral fold with only layer-union coverage is acceptable is a separate explicit research contract and requires its own visual/physical checks.

## Initial gate retained; continuous gate not attempted

Actual candidate idle scene is completely byte-exact to the previous prepared fixture, including entire 520-vertex connected-lower source geometry, actual body and all five fixed obstacles. Same 400-vertex walk-rest fit, pins and rest preserved. Running the old static external/material diagnostics again on the actual candidate returns edge ratio 0.946422–1.064926, face area ratio 0.946332–1.064877, total area ratio 1.000018734, exact pins, signed V/E/F 0/0/0, no finite 8mm skin or 6mm other-layer candidate/deficit. Previous exact initial self topology (5,769 certified candidates), exact edge/area/total material certificate remains applicable because the complete checked input geometry is byte-exact; not claimed as a new independent exact solver run. Source coverage fails at the *first* intermediate pose, so no further actual chord acceptance or CCD attempt under this rejected scope. **0/8**, no continuous trajectory claim, no dynamic/wind runs, no production integration. Actual body motion between stored samples remains nonlinear and uncertified.

## Three remaining issues and cost

1. Strict old fold coverage lost, up to six source faces; exact neutral, unchanged old animated fold coverage and single chart cannot all be satisfied for these measured poses. Need a consciously documented material chart/coverage contract, not an implicit change.
2. Actual continuous body/upper/cloth finite clearance, shared-source shell separation, and moving self topology are still unverified. Existing setup alone is not natural movement.
3. The cloth path remains a geometry research fit without measured textile properties, inertia or convincing visual evaluation. A stable chart is a prerequisite, not the user's target outcome.

Actual data: one CPU, Blender 4.3.2 exact asset/old source guards. Membership/compatibility run 15.74s after original walk source load; separate actual endpoint + source area/union diagnostics 9.26s after initial walking fixture was available. No claim of total process wall-time or speed benchmark. The initial endpoint diagnostic in one attempt raised on requesting an absent upstream 'skinned' field; the final matched run checks actual returned fields and exits with explicit HOLD, not relying on Blender exit code alone. Same candidate source throughout. No paid resources, no hidden material parameters, no visuals or raw geometry upload.

## Reproduction

Use the exact compatible old bd97 runtime with the existing authorized GNM pack as working directory, and this separate candidate branch checkout for the research scripts/patch files. Both probes verify old runtime source and candidate code blobs; script location provides the candidate patch files. The actual controlled read-only process loaded these bytes in memory. Do not run against an unverified replacement model. Example:
```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 timeout 120 blender -b --factory-startup --offline-mode --threads 1 --python <candidate-checkout>/tools/probe_fixed_fold_material_membership.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 timeout 120 blender -b --factory-startup --offline-mode --threads 1 --python <candidate-checkout>/tools/probe_fixed_fold_material_endpoints.py
```
Aggregate record: `docs/qa/fixed-chiton-fold-material-chart-20261225.json`. No body source IDs, coordinate arrays or protected files are published. Main untouched; keep this rejected research artifact on its own branch.
