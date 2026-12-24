# Folded sport neckline — geometry candidate, visual HOLD

**Independent, opt-in prototype; not connected to production or Studio.**
Depends on the separately fitted/morph-aware sport neckline candidate
`dda02779e4da09800a5eca0f39a246d8a58ee55a`, not the current main.
Full-shirt and cuff thickness failed strict nonregression and are preserved
in [the rejected experiment](https://github.com/proofgauge/morphstage/tree/774eda05a7102d1792a26ac38598c24456f9f739).
Every sleeve and waist opening remains exactly as before. Do not confuse
this narrow collar gate with the quality of the whole garment.

## Design

Actual reference observations: New Mexico State University Extension,
[T is for T-Shirts (C-210)](https://pubs.nmsu.edu/_c/C210/), self-fabric
binding and sleeve finishing; University of Kentucky Extension,
[Sewing with Knit Fabric pp. 6–7](https://fcs.mgcafe.uky.edu/sites/fcs.mgcafe.uky.edu/files/ct-mmb-165.pdf#page=6),
folded knit bands, seam allowance and stitched hems (diagrams visually
inspected). This uses the physical concept of a folded band around the
existing opening, attached to an inside return. It is not a decorative
pipe, a copied material, or a measured commercial textile. The 12-mm
neutral collar band width and 0–1.3 mm thickness profile are our
engineering display assumptions. No thread stitches, material stretch law
or fabric simulation has been added.

The collar is the real neutral anatomical boundary. Fixed neutral graph
distance defines shared-edge iso-line splits of the outside display triangles;
the outside profile rises at the fold, then blends to the unmodified
surface. An inside return from the original solved/interpolated surface
connects at the actual neckline and ends at a free interior seam allowance.
Only the neckline is thickened. The real solved shell, sources, physical
indices, skin weights, wind/collision and shorts are never changed. The
display shape evaluates from the same posed shell, so it does not add
another simulation layer.

Observed on the same default sleeve length .22:
- Original top 4121 vertices / 7980 faces, source/index SHA-256
  `ed14340b002baf9ad8cba37c89749b2cf3f9f85a4a9994c5712ad4a7b929c08b`;
  bottom SHA-256 `902d3dc26981d5784c2cc36951eb5dfd92d5210457b5458483144aa6ea5e362a`.
  Both preserved exactly.
- All 7540 unaffected original outside faces (including original vertex ids
  and positions) and 3901 unaffected original rows byte-exact. Physical top
  and bottom posed/indices unchanged. L/R cuff loops 38 each and waist 80
  remain the original open edges. The 110-source collar has a connected
  folded return; display boundary loops [38,80,38,220].
- Display mesh has 11398 faces and one stable topology SHA-256
  `804488da688f9dd88d9d6a332adb5f242972e396fa4542eeab34076d6275218f`
  across all audited cases.

## Actual official asset gate

Official GNM Body 4.0 with verified weights SHA-256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`
and official source rev
`69a73d4e70c0daacdb2af9e71cc8e52260868781`. Same athlete preset scene
template and garment, fixed t=.36, wind/rain zero, actual Python body,
cloth, and fitted collar. Six shapes previously without observed
arm/torso/shoulder body crossings in the limited shape-fit preflight;
this is not a claim of whole-body anatomical validity.

Each paired audit: 6612 vertices, edge midpoints, face centroids and fold-wall
samples. Existing 8-mm clearance threshold retained. A closed triangle AABB
test certifies that a sample with no overlapping 8-mm query cube has
distance greater than 8 mm. Otherwise an exact triangle-radius search
enumerates all such AABB candidates; a valid finite skin seed and no hit
beyond the conservative radius certify the same bound. For any pair within
the radius, both actual closest faces are queried using a rigorous skin
source-vertex upper bound. No radius hit occurred in the six common-walk
cases. Both endpoints have distance >8 mm, and movement <1.301 mm, so
no skin-face crossing can occur along the old-to-new sample path.
Absolute signed inside state at these clear points is not newly classified.
The bound is **not** a measured global minimum. Exact full-distance
audits of the preceding all-edge experiment and exact-near repeats of
athlete idle and tall orans agreed with the new bounded test. The tiny
single-triangle radius oracle also gave the expected measured 6-mm and
8-mm distances and no hit at 12 mm.

| Common walk shape | AABB-certified far pairs | Additional exact-radius far pairs | Minimum new/old oriented-area magnitude ratio | Strict newly introduced collar crossings / deficits |
|---|---:|---:|---:|---:|
| Neutral | 1311 | 5301 | .8145 | 0 / 0 |
| Default | 906 | 5706 | .9731 | 0 / 0 |
| Athletic | 927 | 5685 | .8605 | 0 / 0 |
| Tall feminine | 527 | 6085 | .8518 | 0 / 0 |
| Heavy weight only | 855 | 5757 | .9409 | 0 / 0 |
| Low weight, high belly | 926 | 5686 | .9715 | 0 / 0 |

All six actual common-walk cases finished successfully (39,672 corresponding
sample pairs total), legacy body/layer gates passed, no new deficit or
detected entry, no missing qualifying exact witnesses, no new body, shorts,
outer self, inside return or wall strict face pairs; original and new
checked collar self pairs zero. No face-normal reversal or new degenerate
face, all old/new front poke counts zero. Exact stable original garment
source SHA and stable display topology in every case.

Two extra actual poses passed the same scope: athletic idle and tall-feminine
pray_orans, .36. Exact-near observations in the same collar prototype
5522+1090 and 5284+1328 pairs respectively (exact closest plus disjoint
AABB-certified far); observed exact-subset minimum distances
10.730→10.782 mm and 10.491→10.672 mm. These are **subset** measured
minima, not the exact global minimum. The six common-walk audit has the
more conservative threshold proof only. Common-walk wall times summed
about 233 s in a concurrently used CPU environment; not a throughput claim.

## Reproduction and actual visual test

Already prepared official pack only; no render, downloads or output writes
from the diagnostic.

```sh
python tools/diagnose_sport_folded_collar.py
python tools/diagnose_sport_folded_collar.py --shape athletic --clip idle --exact-near
python tools/diagnose_sport_folded_collar.py --shape tall_feminine --clip pray_orans --exact-near
pytest tests/test_sport_folded_collar.py
```

These scripts repackage the exact actually evaluated local diagnostic and
the synthetic shared-edge refinement area/manifold oracle (pass);
the new packaged standalone pytest and diagnostic branch checkout still
need formal execution. No existing workflow is changed.

To assess the actual appearance, render old and new with identical scene,
camera, material, lighting, render seed and unchanged original solver output:

```python
from lib.sport_folded_collar import build_edge_pattern, folded_edge_surface

top = next(layer for layer in evaluated["layers"] if layer["name"] == "top")
pattern = build_edge_pattern(evaluated["asset"], top,
                             evaluated["wardrobe"]["sleeve_length"])
display_vertices, display_faces, _ = folded_edge_surface(top["posed"], pattern)
# Pass display_vertices and display_faces.ravel() only to the visual mesh.
# Never alter top["posed"], top["indices"] or source/skin/cloth arrays.
```

**Do not adopt if the matched front/three-quarter/back view does not
show a natural collar-edge improvement.** A future runtime connection
needs fixed-pattern caching by neutral source topology and matching Studio/
GLB display behavior, plus motion-frame and complete CI validation.

## Residual faults (not concealed)

1. The original sport sleeves still overlap in neutral walk (left/right
   cuff strict self crosses; original local physical 70 pairs in the
   rejected V2 diagnostic). No sleeve shape or cuff thickness change is
   made; the rest of the shirt outside the collar is unchanged. Neither
   sleeve geometry, hem lag, natural gait nor cloth movement is solved.
2. The old raised neckline gap and dark underside may remain; the actual
   artistic improvement and thread/material structure are unverified.
   A finite edge is not proof of a natural sewn-looking shirt.
3. Only discrete official poses and the stated local contact scope were
   checked; no whole-body/continuous/cloth-realism guarantee, all slider
   combinations, other sleeve lengths, other presets, Studio or GLB parity.
   The invalid short-heavy/broad-muscular body-shape cases and short-heavy
   14-distance/4-inside residual garment boundary issue are not fixed.
