# Sport fitted neckline: dependent candidate, not standalone adoption

**Dependency:** exact accepted sport source `9112a3a4cc2c86e6ec606452be838d7771d9fc74` and the candidate with official identity-specific bind reconstruction `fd3324cd98b9078ffd7adaf19b2f8330a59366bd`. Do not cherry-pick the fitting changes onto a fixed-bind runtime. The base bind candidate remains subject to independent full real tests and unresolved short-heavy contact; this collar change does not claim to fix that. A loader with a legacy pack (no validated joint-morph endpoint table) retains its prior open shell and must re-export the verified official pack to enable the fitted binding.

## Actual problem and bounded design

In the athletic idle close render the wide uniform body-shell offset exposes a dark raised strip near both shoulders behind the neck opening. This is not a new decorative collar, black material replacement, or recut of the garment topology.

Identify garment boundary edges that border an excluded neutral head/neck face using the **same** classifier as the selected sport source pattern. The real .22 sleeve tee has 7980 triangles, 266 boundary edges; the collar is precisely one 110-edge, 110-source simple ring. The two 38-point cuffs and 80-point hem remain separate. Reject ambiguous/incomplete collar boundaries rather than guessing from current world height.

For each near-neck source, taper original shell ease/folds to a nominal 12 mm fit along a bisector of neutral and actual morphed geometric normals (8 mm existing body clearance + 4 mm fitting margin). Require consistent normal orientation and only shorten a longer original offset. Smoothstep along the neutral material mesh's geodesic distance, with width twice the original shell offset (20.4 mm shell gives 40.8 mm band). Every vertex outside that band is exactly unchanged at rest. No new source IDs, faces, skin weights, body geometry, joints, clip or collision threshold. The browser keeps only the most recent neutral fitting profile for an immutable asset and exact mask/source/index/width; morph changes use fresh geometric normals. Both implementations recompute only the original-order body triangles incident on the fitted sources; these give the same source normals as whole-body recomputation.

## Measured standalone old-bind evidence (NO-GO)

Read-only actual Body 4.0, verified SHA `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`, base sport source and unchanged solver.

- Athletic idle same body/source/loop: collar median true distance 19.950→12.001 mm, min 15.889→10.914 mm; vertical lift max 19.934→11.798 mm. 3742 patch vertex/edge midpoint/triangle center probes: min10.781mm, no new distance deficiency or signed inside. Fixed projected gap strip 7115.5→4404.5mm² (−38.1%); body/layers pass, front poke0. This strip is the projected geometrical bridge between corresponding skin and fabric edges, not a darkness or realism metric.
- Athletic walk/orans and short-heavy walk: no new strict patch distance/signed-inside sample or front poke in these measured cases. Short-heavy baseline other-boundary12 below threshold/4 inside remain (not hidden or declared passed).
- **Tall feminine orans on fixed bind fails**: broad band 92→106 patch below-clearance samples and front poke8→10, despite collar boundary itself >8mm and no new inside. Narrow 20.4mm band (335 vs 583 near-neck vertices) still 5→6 patch below-clearance samples and front8→10. The narrow idle rest patch edge ratios .830–1.333, no flipped faces. Narrowness alone does not solve body geometry.
- Exact existing front raster attribution: new 3 pixels, recovered1. Every new front-poke nearest outer triangle has all three blend weights zero and unchanged posed coordinates/true signed skin centroid distance −12.58, −14.06, −15.61mm. Their sources ([12218,12240,12703], [12230,12227,12228], [12782,12787,12231]) are shoulder/arm support, not the fitted collar. The old high-gap collar obscured already-intersecting shoulder fabric, and fitting exposed the problem. Retaining an unnatural raised collar to hide those crossings, changing the raster rule, or dropping the failing case is not an acceptable fix. Correct the binding geometry first.

## Actual dependent candidate evidence

Same authored scenes, .36s moving / 0s idle, same current official pack with identity-specific bind endpoints, same body/source mapping and thresholds. 110 collar sources, 583 fitted-band vertices, 3742 strict vertex/edge-midpoint/triangle-center patch samples per comparison; exact two source/index SHA256 top `ed14340b002baf9ad8cba37c89749b2cf3f9f85a4a9994c5712ad4a7b929c08b`, bottom `902d3dc26981d5784c2cc36951eb5dfd92d5210457b5458483144aa6ea5e362a`. 4 and 3 simple boundary loops retained. Body and band-outside rest geometry byte unchanged; no added distance shortage or confirmed inside in tested band, existing body/layer gates PASS for all four cases, existing front body-poke metric 0→0.

| Scene | Collar median distance old→new (mm) | Entire fitted patch minimum (mm) | Projected gap strip old→new (mm²) |
|---|---:|---:|---:|
| athletic idle | 19.956→12.001 | 10.793 | 7120→4406 |
| athletic orans | 19.624→11.978 | 10.564 | 6907→4258 |
| tall-feminine orans | 19.724→11.991 | 9.869 | 7291→4770 |
| short-heavy walk | 19.620→12.009 | 10.534 | 6596→4531 |

Short-heavy **other-boundary distance-deficient14 / inside4 remain unchanged**, a known strict hold of the base bind/skin contact problem. No threshold or selected sample set was weakened. Do not treat this table as a whole-body collision proof. Unique oriented nearest triangle witnesses provide signed distances; ambiguous ones remain ambiguous, physical distances are still measured. No source was removed.

Actual public-code Python and TS source helpers exercised against the same actual verified pack and athletic rest morph: canonical top source/indices and mask bytes matched exactly, 110 collar seeds and 583 fit membership exact, all blend float32 values byte identical, maximum final coordinate difference 0.000119 mm, outside-band coordinates unchanged. TS neutral topology profile cache and local normal computation do not modify the asset. Exact TypeScript 5.9.3 no-emit diagnostics (same installed Studio compiler/config, 43 root files, 12 source overlays in the read-only compiler host) reported zero errors. Exact new Python synthetic/three matched real case test functions passed in memory on the official fresh pack; the legacy guard and incident-face normals were separately verified, with optimization giving byte-identical Python fitting coordinates. Full clean-checkout CI, formal Vitest/build and real CPU Blender close-frame evidence remain required before adoption; a gap-strip reduction is not a proof that the visually dark strip has vanished.

The real tests exercise the synthetic three-ring closed collar, incomplete-cut refusal, old-pack fallback, and actual athletic idle / tall-feminine orans / short-heavy walk using the same 8 mm strict probes and existing legacy checks. They require the verified fresh joint-aware pack for the combined real gate. No extra dependencies or generated assets.
