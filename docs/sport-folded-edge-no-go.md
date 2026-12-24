# Sport folded-edge thickness experiment — rejected

**NO-GO. Do not connect this branch to the renderer or Studio.** Exact
baseline candidate `dda02779e4da09800a5eca0f39a246d8a58ee55a` (the separate
joint-aware fitted collar candidate, not production main).

Primary reference: New Mexico State University Extension, [T is for T-Shirts
(C-210)](https://pubs.nmsu.edu/_c/C210/), finishing edges / self-binding and
sleeve hems; University of Kentucky Extension, [Sewing with Knit Fabric,
pp. 6–7](https://fcs.mgcafe.uky.edu/sites/fcs.mgcafe.uky.edu/files/ct-mmb-165.pdf#page=6),
folded ribbing and sewn hems. The latter diagrams were visually inspected.
The design follows the idea of a folded outside band, attached edge and inside
return, not pasted piping or a copied textile asset. The 12-mm neckline and
16-mm cuff material widths and 0–1.3-mm display thickness profile are this
experiment's engineering assumptions, **not** measured fabric constants.
No stitching, textile dynamics or specific manufactured shirt is claimed.

## Two rejected geometries

1. Full-shirt solidification, 0.65–1.55 mm outward, original solved shirt as
   inner surface. Athletic idle .36: original 7980 triangles→16492 display;
   strict body/shorts pairs all0, but 10 reversed face-normal tests, minimum
   area ratio .352. Strict display self-crossings from 314 old to 1753 new,
   774 pairs with no previous mapped face-pair witness. Rejected immediately.
2. Local folded return (exact experimental module in this branch):
   neutral material geodesic distance, shared original-edge isocuts at
   0/.15/.70/.85/1 of width. The existing posed shell stays physically
   unchanged; its outside presentation splits only in three bands and is
   raised locally, and an inner return on the original surface is connected
   at the cut opening. The return ends inside like a free seam allowance.
   The waist is untouched. No change to physical solver, asset, weights,
   source selection, cloth parameters, wind or other garments.

At fixed sport sleeve length .22 the neutral source/index hash remains
`ed14340b002baf9ad8cba37c89749b2cf3f9f85a4a9994c5712ad4a7b929c08b`.
Original loops L cuff 38 / collar 110 / waist 80 / R cuff 38. V2 render
mesh 10970 outside faces + 2417 return + 372 connecting faces; manifold
oriented four boundary loops [80,76,220,77] (waist and inner return ends).
3736/4121 original source rows remain byte exact on the outer display;
the inner return points equal the corresponding original refined surface.
Fixed V2 render topology SHA-256
`97a4a4ed35074431b50b06230636abd4e1012313ef7b0e759e9f5a663f71dec4`.

## Actual official GNM Body 4.0

Official source rev `69a73d4e70c0daacdb2af9e71cc8e52260868781`,
published weights SHA-256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
Fresh local joint-aware pack and exact baseline. Same pose/shape/pattern,
wind0 and rain0. Full closest-face distance on 11,274 old/new corresponding
vertex, edge midpoint, face centroid and wall samples, unchanged existing
8-mm threshold (1e-5 m tolerance). Signed distance only with unambiguous
interior witness. Nonadjacent strict face crossing tested both directions
and canonical pairs compared on the *same* refined outer topology, plus
fold return and actual walls. Legacy original body/layer checks passed in
all three evaluated cases; front-poke count zero in the two complete cases.

| Case, t=.36s | Strict shape/body/layer/return | Full clearance deficit or inside / missing | True min distance old→new |
|---|---|---|---|
| Athletic idle | 0 new crossings / 0 flips / min area ratio .941 | 0/0/0 both | 10.730→10.782 mm |
| Tall-feminine pray_orans | 0 new crossings / 0 flips / min area ratio .980 | 0/0/0 both | 10.491→10.672 mm |
| Neutral walk | **FAIL** new self pairs, see below; 0 body/bottom pairs, 0 flips | not evaluated after failure | not measured |

A conservative clearance acceleration was cross-checked on the same athletic
idle case: 5965 exact paired closest-face queries plus 5309 pairs with
no triangle AABB inside the 8-mm query cube. For the latter, both endpoints
have distance at least 8 mm and the original-to-new displacement <8 mm
(max observed 1.30015 mm), so no skin triangle can be crossed along the
path; their signed state is not independently classified. Near points use
actual skin source vertices as rigorous upper bounds to exact nearest
triangles. The deficit counts and detected new entry (both zero) agreed
with full measurement, subset minimum also matched; no missing near queries.
A lower bound is never called a measured global minimum.

## Decisive neutral-walk failure

The refined baseline band already had 101 nonadjacent strict self pairs:
51 across left cuff, 50 right cuff, **0 collar**. V2 outside 99 total,
but **28 introduced** refined pairs (17 left, 11 right), with **13 newly
introduced physical parent face pairs** even when subdivision witnesses
are coalesced. The original unrefined physical local mesh had 70 pairs.
V2 inside returns/walls had 94 pairs; **9 newly introduced** all involving
cuff opening walls (left5/right4), no collar. The numerical reduction in
total pairs is not a safety pass. Example left parent local faces 55×1492,
source IDs [632,629,628] and [3663,3661,3664]; right wall contacts near
original faces 7416 and 7934. The exact diagnosed contact is localized to
folded/overlapping original cuff geometry in the walk pose, not a skin
collision introduced by the collar. No visual A/B or production integration
was done; remaining five common-walk cases were not evaluated (athletic and tall-feminine were evaluated in other poses; default, heavy-weight-only and low-weight-high-belly were not evaluated in V2).

## Reproduction

Run from this branch with the official prepared pack and existing Python
dependencies. No asset download, no output writes:

```sh
python tools/diagnose_sport_folded_edge.py --shape athletic --clip idle --full
python tools/diagnose_sport_folded_edge.py --shape tall_feminine --clip pray_orans --full
python tools/diagnose_sport_folded_edge.py --shape neutral --clip walk
python tools/diagnose_sport_folded_edge.py --explain-neutral-failure
```

This script repackages the direct read-only diagnostic source and preserves
the deliberate fail/stop decision. The original individual experiments
were actually evaluated. The packaged script itself has not been run as
a branch checkout. A separate collar-only hypothesis is reasonable because
the new failures were entirely sleeve-local, but it needs its own full
multi-shape geometry and visual gates. Do not attach sleeve thickness to
this folded shell or compensate by weakening collision/coverage thresholds.
