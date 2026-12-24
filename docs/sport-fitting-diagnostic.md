# Sport tee / shorts neutral pattern regression

The athletic `sport_set` preset authors short sleeves (`sleeve_length=0.22`).
The previous Python absolute-Y selector instead caught lowered hands and
fingers as garment vertices; the shorts had the same defect, and the upper
Y cutoff dropped shoulder vertices after height/shoulder morphs. Studio
used a different sleeve-Y approximation. The replacement is limited to
`sport_set`; the business, classical, and other garment patterns retain
their existing behavior.

## Actual official GNM source evidence

Prepared official GNM Body 4.0, 37,105 vertices / 74,000 triangles / 64 joints,
actual `athletic_walk.json` morph settings. Read-only numerical evaluations
at time 0.36 s; the ordinary body/garment solver and clearance constants
remain unchanged.

| Measurement | Old athletic idle source pattern | New neutral sport pattern |
|---|---:|---:|
| Tee vertices | 9,527 | 4,121 |
| Tee left/right hand-dominant vertices | 1,417 / 1,318 | 0 / 0 |
| Tee left/right finger-dominant vertices | 830 / 732 | 0 / 0 |
| Tee shoulder-dominant coverage (eligible neutral sources) | 275 / 788 | 788 / 788 |
| Tee head-mask vertices | 10 | 0 |
| Tee boundary loops | 8, including individual finger openings | 4: collar, two cuffs, hem |
| Shorts vertices | 5,015 | 1,773 |
| Shorts hand-dominant vertices | 3,345 | 0 |
| Shorts boundary loops | old height-based selection | 3: waist, two thighs |

The stable tee and shorts topology includes 236 shared neutral waist
sources, avoiding an exposed waistband gap when the collar/cuffs are fixed.
The tee cuffs obey authored bind-chain sleeve progress (left max 0.219344,
right max 0.219868 with default 0.22). Neutral thigh-axis shorts cut at
80% of the upper-leg length gives two connected leg openings, instead of
a hand-contaminated global-Y cut. Both new garments have one connected
component, no non-manifold edge, and simple-loop boundaries (degree two).
The source pattern and index ordering are unchanged across checked clips
and morph variations. Body geometry and joint coordinates were identical
in the old/new same-input actual walking comparison. The old source set
changed between idle and walk (+2/−12 tee vertices).

## Cross-runtime and geometry verification

Exact same real neutral GNM source ordering plus local triangle indices
computed in Python and in the actual Node 24 type-stripped TypeScript
selector; SHA-256 of concatenated int32 source IDs and uint32 local indices:

- Tee: `ed14340b002baf9ad8cba37c89749b2cf3f9f85a4a9994c5712ad4a7b929c08b`
  (7,980 triangles).
- Shorts: `902d3dc26981d5784c2cc36951eb5dfd92d5210457b5458483144aa6ea5e362a`
  (3,400 triangles).

Shared synthetic fixture mask comparisons at sleeve lengths 0, 0.22 and 1
also agreed. The real walking, running and raised-arm static evaluations
passed the existing body and inter-layer clearance assertions, with
unchanged source/index hashes, and the walking front-view interior body
poke count for both garments was zero before and after. The exact
candidate Python integration source tests also passed in read-only memory,
including real pose/morph source stability and all checked topology gates.

The independent actual static comparisons are not a sewn cloth simulation,
continuous temporal motion acceptance, Blender production-render approval,
or whole-body anatomical validation. Formal repository CI must still run
on the isolated candidate; no other outfit is changed to obtain a pass.
