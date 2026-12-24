# Rejected semantic shape correction — actual GNM Body 4.0

**NO-GO** for runtime adoption, automatic mass correction, or a slider clamp.
This isolated diagnostic records an experiment against the official joint-aware
candidate `fd3324cd98b9078ffd7adaf19b2f8330a59366bd`, not a merged feature, a clinical body-shape model or a
claim of natural movement.

Official weights SHA-256:
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`;
official source revision `69a73d4e70c0daacdb2af9e71cc8e52260868781`.
Use the existing official asset preparation and license instructions. No raw
vertices, weights, images or substitute asset are included. With the fresh
official joint-morph pack in place, from the repo root:

```sh
PYTHONPATH=/path/to/official/source python tools/diagnose_semantic_shape.py --weights /path/to/gnm_body.npz --mode profiles
PYTHONPATH=/path/to/official/source python tools/diagnose_semantic_shape.py --weights /path/to/gnm_body.npz --mode fraction
PYTHONPATH=/path/to/official/source python tools/diagnose_semantic_shape.py --weights /path/to/gnm_body.npz --mode cycle
```

The script is a repackaging of the local read-only diagnostic, not a test
acceptance gate. Strict segment/triangle interior crossing is evaluated in both
directions for non-adjacent skin faces. Coplanar/edge/vertex contacts are not
certified. A spatial AABB broadphase exactly matched the prior brute-force
cuff witness (25/30 at short-heavy rest). This is a selected anatomical
scope and discrete frame samples, not whole body validity.

## Findings

- Existing authored belly endpoint shares global identity body_000 (1.8)
  with weight and has regional body_013 (1.2). The full endpoint reproduced
  the exported position and joint delta exactly. A region-only official
  endpoint was evaluated with identical exporter geometry scaling. Global
  subtraction removed unrelated volume; the alternative regional mask used
  neutral joint weights and spine height to preserve the abdomen.
- Neutral, default, athletic, tall-feminine, weight-only heavy and belly-only
  low-weight had zero scoped pairs at rest, walk .36 and orans .36. None
  warranted a correction. Broad-muscular had R17 rest/R39 walk; maximum
  suppression still left R10 walk pairs.
- Short-heavy rest L53/R43 and walk L57/R51 (orans 0) fell to zero at the
  three selected frames under the maximum regional suppression. Global
  suppression shrank abdomen width/depth 534.138×542.748 to
  473.180×465.322 mm; regional maximum preserved abdomen exactly but
  changed up to 37.78 mm of upper skin. This is not a validated semantic shape.
- First tested fraction reaching zero at those three frames: .5 (strength
  weight × belly × .5 = .45125). Chest 472.219×470.249 to
  448.649×452.092 mm; max displacement 18.888 mm. Abdomen, lower geometry
  and joint bind held unchanged. This **did not pass** broader safety.
- Rest guard: 13,854 materially moved vertices, 27,931 affected triangles,
  edge ratio .837–1.564 (p95 1.012), **2 inverted face-normal tests**.
  All affected faces vs all skin, canonical nonadjacent strict pair IDs:
  rest 1378→1166 total but **137 newly introduced** and 349 removed;
  walk .36 1360→1183 but **157 newly introduced** and 334 removed. Count
  reduction is not nonregression.
- Eleven cycle samples each: walk total1092→48, four residual frames;
  run1150→156, eight residual frames. Idle/reach/orans .36 zero.
  No full-cycle validity.
- Full sport short-heavy walk .36 on exact fd3324 wardrobe with fixed source
  IDs and source/index hashes: legacy body/layer checks passed and front
  poke count remained zero. Boundary strict 266-sample deficit 14→12,
  signed inside4→0. But cuff two-ring vertex/edge-midpoint/face-centroid
  patch (1072 samples) **distance deficit168→257**, inside74→6,
  175 newly deficient and 6 newly signed inside despite many recoveries.
  Closest-face signed classification is only for unambiguous interior
  face witnesses. Min signed −19.354→−2.305 mm; maximum absolute edge
  stretch26.003→10.655 mm, max ratio3.682→1.805, p95 1.965→1.201.
  Bottom rest and posed arrays were byte-exact; original garment clearance
  threshold was not relaxed. This was a direct local diagnostic of the
  original experiment, not a production modification.

## Decision

Discard both global and regional mass modifications. No automatic change
to a user's requested shape, pose, controls, wardrobe or radius.
Future preflight should report measured intersections in clearly stated
regions and sample times, and distinguish a clean scoped observation from
whole-body/motion/garment validity. Invalid sampled combinations should
be reported to the caller, not silently reshaped. Human shape and materials
require separate validation. 
