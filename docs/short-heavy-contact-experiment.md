# Short-heavy torso / cuff interaction: diagnostic-only experiment (NO-GO)

Base: combined candidate `fd3324cd98b9078ffd7adaf19b2f8330a59366bd` (accepted sport source plus optional official morph-aware bind candidate; not a claim that the latter is already production). Official Google GNM Body 4.0 weights SHA256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`, source checkout `69a73d4e70c0daacdb2af9e71cc8e52260868781`. Read-only actual mesh evaluations using the verified regenerated runtime pack, no raw/derived pack data stored here. No dependency, solver, motion clip, threshold, source pattern, production model or main change.

## Root cause

The earlier joint-identity repair correctly eliminated extreme raised-arm cuff/shoulder overlap, but this short-heavy shape has a *different*, genuine medial **upper arm vs torso** overlap.

Short-heavy shape uses the existing studio-turntable base with height=.08, weight=.95, belly=.95, hip=.9, waist_hip_ratio=.9, chest_volume=.75, shoulder=.7, muscle=.35, limb_length=.2. Exact sport .22 cuff source IDs (38 per side), same source digest top `ed14340b002baf9ad8cba37c89749b2cf3f9f85a4a9994c5712ad4a7b929c08b` and bottom `902d3dc26981d5784c2cc36951eb5dfd92d5210457b5458483144aa6ea5e362a`. No wind/rain; walk at .36 s. Same 4/3 boundary loops and existing body/layer gates pass but the stricter face evidence does not.

- Four final cloth cuff sources signed inside: 1468, 11164, 11165, 11166; they already had no movement at the existing collision projection at this frame. Their actual nearest unique oriented torso-face distances are −16.603, −15.195, −17.086, −17.369 mm. The old source-normal gap misleadingly reports 18.97–19.28 mm.
- Two additional positive distance shortages under new bind: source1871 4.793mm and source11569 7.972mm. These are not new inside. The actual torso face normal opposes the own-arm source normal (roughly dot −.54 to −.81 at the principal contacts), and is largely aligned with the distal arm axis.
- The underlying *skin itself* is inside the other skin surface: source1468 −3.385mm, 11165 −2.045,11166 −3.511, 1871 −1.420,11569 −3.158 based on closest face interiors of the same-side torso. A cloth-only push would try to cover intersecting skin while moving through its own material constraints.
- Exact surface intersection oracle counts **pairs** of nonadjacent, strict segment-to-face interior crossings, either direction (no shared vertex, coplanar or boundary-only pair). 152 cuff-adjacent source skin triangles versus same-side 2658 torso-dominant skin triangles. Old fixed bind walk L26/R28 → fitted bind L23/R26. This is distinct from the earlier cuff/shoulder blended-support face test, which is zero under the corrected bind. Do not confuse the two witness sets.

## Rest-shape root and official direct identity comparison

Even no pose: short-heavy runtime bound rest cuff/torso L25/R30; neutral/default/tall-feminine 0/0; broad-muscular 0/7. The short-heavy combined official identity coefficients have L2=5.264 and max absolute coefficient 4.355 (several existing sliders feed the same body PCA dimension). This is an observed combination, not a medically valid cutoff or blanket prohibition on that body type.

Compare the official model evaluated directly at sum of the same identity endpoint coefficients, not the runtime sum of skin deltas:

| Profile | Runtime rest | Official direct raw | Direct single proportion warp | Direct warp+relief diagnostic |
| --- | ---: | ---: | ---: | ---: |
| neutral | 0/0 | 0/0 | 0/0 | 0/0 |
| default | 0/0 | 0/0 | 0/0 | 0/0 |
| short-heavy | 25/30 | 24/23 | 24/23 | 26/22 |
| tall-feminine | 0/0 | 0/0 | 0/0 | 0/0 |
| broad-muscular | 0/7 | 0/0 | 0/0 | 0/0 |

The direct warp/relief stages are diagnostic compositions, not replacement runtime proposals. Short-heavy is not repaired even by official direct raw generation. The broad-muscular additive artifact is a separate signal. No arbitrary identity clipping, substitution of body model, or hidden change to slider inputs.

## Rejected pose spacing experiment

Measured body-only additional arm roll for the existing walk frame:

| Added roll | L/R strict skin crossing pairs | L/R minimum cuff-source to torso distance |
| --- | --- | --- |
| 0° | 23/26 | 0.109/0.115 mm |
| 2° | 2/16 | 1.180/0.115 mm |
| 4° | 0/0 | 6.017/4.752 mm |
| 6° | 0/0 | 10.702/9.518 mm |
| 8° | 0/0 | 15.349/13.735 mm |
| 10° | 0/0 | 19.304/17.751 mm |

The last reaches the two facing 8 mm clearance shells' 16 mm geometric gap in these exact source witnesses. It is a diagnostic contact target, not physiological joint angle advice. Already-large left/right arm-axis angles from vertical down rise from 40.87/48.94° to 50.70/58.90°; that can worsen the existing A-pose appearance. The actual full production collision solver at roll0/10 (unchanged clearance, same scene) yields:

| Measure | Authored roll | +10° |
| --- | ---: | ---: |
| Legacy body/layer gate / front poke | pass/pass/0 | pass/pass/0 |
| All top boundary distance shortages | 14 | 1 |
| All top boundary confirmed inside | 4 | 0 |
| Two connected cuff rings patch 1072 vertex/edge-midpoint/triangle-center probes, distance shortages | 168 | 67 |
| Same patch confirmed inside | 74 | 0 |
| Minimum oriented signed patch distance | −19.354mm | +6.115mm |
| Patch maximum absolute material edge deformation | 26.003mm | 4.660mm |
| Patch maximum material length ratio | 3.682 | 1.127 |
| Patch p95 length ratio | 1.965 | 1.015 |
| Collapsed triangle area <1% rest | 0 | 0 |

New below-8mm samples58 / recovered159; no new confirmed inside; 74 local edge ratios increased >10% relative to prior compressed state. Solver's 8 mm criterion is not satisfied everywhere. Do **not** introduce additional roll into motion authoring or enlarge A-pose to obtain a favorable numerical score. The improvement isolates a contact cause; it is not a gait or garment fix.

## Rejected rest-only minimal soft-tissue attempt

A diagnostic compression moves only pure upper-arm skin near an actual same-side torso face witness; the neutral membership, fitted skeleton, torso, rest of body, source topology and pose are untouched. Seed each unique oriented closest-face contact with just the displacement to a 1 mm numerical skin separation (this is NOT a change to the 8 mm garment clearance), extend to the immediate two graph rings on the same soft tissue. Not a validated clinical tissue model.

| Measure | Left | Right |
| --- | ---: | ---: |
| Forced source vertices / touched | 27/92 | 14/66 |
| Max movement | 6.050 mm | 4.395 mm |
| Strict cuff/torso intersecting pairs | 25→2 | 30→11 |
| Changed arm/torso pairs | 53→32 | 43→30 |
| Edge ratio range | .871–1.100 | .943–1.071 |
| Minimum area ratio / face flips | .862 /0 | .917 /0 |

Residual intersections mean the vertex-only candidate fails. A bounded continuous step next uses the exact *intersecting torso triangle* planes, not a guessed nearest-vertex normal: for offending arm vertices require the same small skin margin, solve the active half-space corrections, taper just the adjacent soft tissue, and recheck. An engineering guard rejects flips, >10 mm displacement, edge ratios outside .75–1.25 or area ratio <.5. These are experiment stop criteria, not human tissue thresholds. One continuous step reached the following:

| Measure | Left before→after | Right before→after |
| --- | ---: | ---: |
| Strict cuff/torso pairs | 25→0 | 30→0 |
| All touched arm/torso pairs | 53→0 | 43→0 |
| All same-side arm/torso witness pairs | 53→0 | 43→0 |
| **Same-side arm vs other nonadjacent arm skin** | **2→7** | 0→0 |

158 moved vertices total; max9.515 mm, edge ratio .870–1.187, no flips, min area ratio .860. **Left self-intersections increase by five, so reject immediately.** No further cloth evaluation of this invalid skin patch; no point-count manipulation or hidden correction in the production renderer.

## Reproduction

With the exact verified official runtime pack regenerated on the parent candidate and the local official GNM source installed only for the optional direct model calculation:

```sh
python tools/diagnose_short_heavy_contact.py body
python tools/diagnose_short_heavy_contact.py rest
python tools/diagnose_short_heavy_contact.py roll
python tools/diagnose_short_heavy_contact.py cloth-roll
PYTHONPATH=/path/to/verified/GNM python tools/diagnose_short_heavy_contact.py direct-identity --weights /path/to/verified/gnm_body.npz
python tools/diagnose_short_heavy_contact.py soft-patch
```

The final mode is expected to exit nonzero (new self-intersection). Scripts print measurements only, no writes/network/model downloads. Exact body/cloth geometry and skin topology remain in the official source pack. Numerical checks are diagnostic, not whole-body certification or a visual rendering.

## Decision and next design

Hold; diagnostic branch only. The source shape at certain extreme combined sliders is invalid even before pose. The original linear shell follows overlapping skin and cannot legitimately satisfy arbitrary two-surface clearance by merely inflating cloth. A future solution should constrain actual soft-tissue contact smoothly over morph combinations without erasing the requested body shape, and create a separate coherent garment surface at the armhole where real supported cloth bridges and folds rather than duplicating the body surface. Maintain existing full body/garment/coverage gates, exact source identity for body-derived components, unchanged authored motion where feasible, and actual close/moving visual comparison. Do not make commercial anatomy, realistic walk or whole-body collision claims.
