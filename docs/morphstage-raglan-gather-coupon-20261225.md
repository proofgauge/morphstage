# One gathered extra-material coupon beside the preserved raglan chart: geometric storage, not a physical seam

2026-12-25 JST. Follow d4bbd7575aa688f0e422e3e485384b931d79be8e (one full-panel seam continuation with a residual 0.078223936 mm graph contradiction), retaining cef4aa60's local 11-face proof and 4c8aab87's eight-face positive dart. One independent local upper-shirt gathered ribbon fixture; no replacement garment, body/pose changes, lower-cloth changes, added fabric property, production or main change. **HOLD**, both because it does not remove the original metric shortcut and because actual finite upper-cloth crossings remain.

## Actual garment sewing evidence

Observed primary sources directly, 2026-12-25:
- Horio 1999, [The Effect of Crease Recovery on the Shape of Loop After a Gathering Process](https://www.jstage.jst.go.jp/article/senshoshi1960/40/7/40_7_470/_pdf/-char/ja#page=4), pp. 470–474, especially Fig.6 measured gathered cloth side-view photographs and Fig.7 gathering process. Actual gathered surplus resides in distinct three-dimensional folds/loops. Materials with the same nominal gathering can form rounded loops or persistent, sharper folds, depending on recovery properties. We do **not** import their cloth type, crease-recovery equation, pressure/time, gather ratio, stitch pitch or dimensions.
- Aoyama and Shimazaki 2008, [A Study on Easing by a Variable Top Feed and Differential Drop Feed Sewing Machine](https://www.jstage.jst.go.jp/article/fiber/64/11/64_11_313/_article/-char/en), [Fig.2/Table 1 and actual sleeve cap photos Figs.3–4/Table 2](https://www.jstage.jst.go.jp/article/fiber/64/11/64_11_313/_pdf/-char/ja#page=5). The research allocates measured sleeve-cap surplus relative to the armhole across specified sewing subdivisions and tests multiple real fabrics. Similar sewn lengths do not guarantee equivalent visual fit: favorable shaping and unwanted puckering both occur because fabric properties and grain direction matter. Our model has no measured fabric, stitch-thread, differential feed or seam ease data; no quantitative real-world ratio transferred.
- These findings complement the earlier primary raglan and curved-fabric/sewing studies in 4c8aab87 and cef4aa60. They motivate a distinct, non-welded 3D material representation rather than erasing excess by collapsing material vertices, but they do not guarantee the one geometric fixture's fit or appearance.

## Fixed input, actual deficit, and why a purely additive layer cannot solve it

Same verified neutral official-derived C-pack (body.bin SHA256 `c8082e759d18659407215d3abd6ee993c0ae3e256f26d371957c89d6c1d8da3f`), Athletic morph, empty pose correctives, sport_set sleeve_length 1. Old top 7,468 vertices / 14,674 triangles; same 672 center-plane measurement split and same 2,372-face front-right material panel. No changes to the old top, body, lower clothing arrays (SHA256 before/after exact bytes), four physical openings, shoulder/source material topology, existing actual raglan contour (245.20517670657716 mm), earlier cuts or old source rest-edge lengths. Previous eight-face chart all 45 chord differences zero; positive dart mouth 7.608921814777 mm unchanged; previous two local charts 11 total faces, 15 flat corner identities, same metric and overlap result.

Reconstruct d4bbd7575's one completed raglan continuation and residual whole-cut graph witness exactly. Local flat chord between the source occurrences of 5939 and 5941 = 35.61993103804724 mm. Already available unchanged material path 5939→5898→5941 = 35.54170710200922 mm. Thus required increase or chord reduction is 0.07822393603802019 mm, beyond the pre-existing 0.01 mm comparison band.

**Proof by path inclusion:** retaining the original material path and simply adding any other material edges/cloth loops cannot increase the shortest material graph distance. The old edge and both endpoint identities persist even if the additional path is perfectly inextensible. An honest inserted patch must actually change the seam/attachment connectivity, or the relevant local chart/material metric must change with measured fabric data. Merely making a longer overlapping cloth layer cannot resolve the old strict shortfall. This one test explicitly retains the old graph and tests the **additive-only** idea rather than erasing the witness.

## One geometrically explicit gathered material coupon

Select the first measured shortcut edge 5939→5898, outside the fixed 11-face chart, not itself previously cut; both incident measured original source triangles lie outside those eleven faces (`[5898,5897,5939]` and `[5939,5940,5898]`). Actual interval chord `L=20.00791518984382 mm`. Need extra material arc `delta=0.07822393603802019 mm` (the known shortage if addressed along this interval, **not a material strain or accepted sewing allowance**). Width of this authored local geometric coupon = minimum of measured adjacent face altitudes 1.6512282673635486 and 3.6151337194780937 mm; min gives `w=1.6512282673635486 mm`. This narrow diagnostic width is not a manufacturing choice.

Represent a rectangular new material strip of developed rail length `L+delta`, width `w`, split once at the midpoint by a hinge across the width. For this particular symmetric one-fold construction the required out-of-line height is

```
h = 0.5 * sqrt(delta * (2*L + delta))
```

This follows from the Pythagorean length of each of its two equally long straight sides, not a lower bound for arbitrary wrinkling/curvature or an empirical stiffness model. Form a 3×3 mesh (3 stations along material, 3 across). The two planar subrectangles rotate as rigid triangular material patches into a three-dimensional ridge, maintaining all new flat material lengths and areas; there is no vertex stretching or collapse. Use the two adjacent source face normals to define the local coupon plane, orientation sign checked against nearest actual skin vertex only for choosing an exterior direction. True contact later uses whole finite triangles. The measured maximum adjacent source face outward projection is numerically zero within rounding. A single outward offset equal to that required half-space shift plus the pre-existing 0.01 mm **numeric comparison band** gives a strictly distinct nominal stitch-attachment pair. This offset is solely to avoid mathematically coincident material IDs in the coupon fixture, not a physically measured thread or cloth thickness. No increase/retry after collision measurement. The coupon long rail and original shorter rail are different material identities. Two endpoint links are nominal finite 3D stitch markers, not a point weld. They are not simulated threads: actual stitch-hole geometry, spacing, force, yarn angle, structure and material thickness unknown.

| Actual measured local quantity | Value |
|---|---:|
| Original measured source edge chord | 20.007915190 mm |
| Separate coupon flat length / retained 3D rail arc | 20.086139126 / 20.086139126 mm |
| Retained added length | 0.078223936 mm |
| Required height for exactly this single symmetric fold | 0.885482177 mm |
| Authored coupon width from neighboring source altitudes | 1.651228267 mm |
| Material flat area / developed spatial area | 33.16680070685305 / 33.16680070685249 mm² |
| Extra area vs same-width rectangle of short source chord | 0.129165574370417 mm² |
| New material edge / per triangle area max error | 1.266e−13 mm / 9.317e−14 mm² |
| Separate nominal endpoint link lengths | 0.0100000000 / 0.0100000000 mm |
| Maximum local outward offset + fold | 0.895482177 mm |
| Source or existing cloth stretching | none |

The new 9 points / 8 triangles are strictly distinct identities, every original point and material face untouched. Flat clipped overlap pairs zero; new coupon self-test sees no extra overlap or unrelated touch, but ordinary shared edge/vertex numerical contact classes are still unresolved physically because finite thickness is not modeled.

## Full actual neutral skin / layers / source top finite audit: FAIL

The coupon is tested alone, without overwriting the source top. Existing hardened swept static finite triangle diagnostic (d257e496) and original scalar fallback, same margin/geometry/uncertainty bands, no contact exclusion. Skin threshold 8 mm, lower-cloth threshold 6 mm. No AABB selected coupon pairs within expanded 8.010001 mm or 6.010001 mm respectively, which is a conservative lower-bound observation for these eight new triangles, **not a measured minimum distance or whole-garment clearance claim**. The original source-normal 14 mm contract is not reinterpreted as an unrelated finite-gap substitute or lowered. Original neutral outfit has known unresolved full-topology contact defects; prior material/body arrays are byte identical.

Against the actual entire **unchanged upper-cloth mesh** using zero unrelated-contact clearance plus the same conservative numerical distance band:
- 80 candidate pairs; 73 separated, **7 strict triangle interior crossings**, 31 separated but threshold-band unresolved, 42 diagnostic separated. Total 38 unacceptable/undecided pairs, not a pass.
- Actual crossing pairs `(new triangle, old upper triangle)`: (0,14302), (1,14302), (2,14302), (3,6966), (3,14302), (6,13087), (7,13087).
- The coupon clears the two directly neighboring source faces' selected half-space but not other actual upper fabric; a local plane offset cannot replace whole finite triangle contact. No corrective shift or threshold relaxation.
- Actual graph recomputation with the new independent long arc and each finite nominal stitch connector leaves the original shortest 35.54170710200922 mm path exactly unchanged and still 0.07822393603802019 mm shorter than fixed flat chord. This follows from path inclusion regardless of the measured physical crossings.

The mathematical coupon stores the extra arc and area in actual spatial geometry without weld or strain, which is a necessary distinction from fake gather from merged vertices. But a folded overlay is not an inserted seam: no full pattern with real surplus allowance, sewn load path, neighboring edges, calibrated stitch placement, or viable garment has been established. **Reject this single coupon as a garment solution.** No skin/upper/lower shape, silhouette, material parameters, shoulder/neck/openings, old branch or contact thresholds are modified.

## Remaining faults (worst first)

1. Old shortest material path persists, so adding an extra route by itself cannot correct the known fixed chart metric conflict even if the added material folds correctly. A genuinely changed load-path topology or a measured textile metric is required.
2. The single explicit 3D coupon crosses real existing upper cloth in seven finite pairs and there are 31 additional unresolved close pairs; actual sewn attachment, seam thickness/materials and natural crease response missing. Tiny geometric width and numerical offset cannot be interpreted as physically usable cloth/stitch geometry.
3. Full panel's 1,010 remaining intrinsic defects and original neutral/body contact failures, full-body fit, raised-arm behavior and realistic visuals remain unresolved. No lower cloth or body motion changes; independent lower-gather research is separate.

No further alternative height, width, offset or path is tested. Synthetic control verifies finite hinge metric, positive distinct nominal attachments, no nonadjacent coupon overlap, and the graph monotonicity counterexample; actual source exit 0, local CPU 4.138 s. Reproduce with same verified C-pack:

```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tools/diagnose_raglan_gather_coupon.py --c-pack /path/to/verified/c-pack --draw
```

Derived schematic 1200×560, SHA256 `3667d6768b10c33daaf32d016d56b846827736eb9097a7f5e2cad8683ab15c37`. Left actual neutral material panel and retained path; centre actual adjacent material / finite coupon projection plus outlines of the crossed source triangles, right exact folded rail profile. No full garment rendering, copied figure, raw body file, third-party material texture, or cutting pattern uploaded. Research evidence only, main unchanged.
