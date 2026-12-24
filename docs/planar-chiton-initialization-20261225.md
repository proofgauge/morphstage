# Planar chiton material initialization: static feasibility PASS only (2026-12-25)

The previous one-ring post-deformation correction failed simultaneously on true edge strain, area, old proxy, and normal-ray cover. It is not adopted. This is a distinct, limited material-initialization experiment: **new planar pattern, same total material mass, actual same GNM pose and original 40 cut support positions, true body/layer clearance, old and new cover gates.** All 10 initial gates pass. No motion, production integration, or artistic-quality approval.

## Evidence for the construction

- The [Met Greek and Roman Art department's Ancient Greek Dress](https://www.metmuseum.org/essays/ancient-greek-dress) distinguishes comparatively light linen chitons, assembled from large rectangular cloth and usually fastened at the shoulders and waist, from peploi and heavier cloaks. The [Costume Institute's construction description](https://www.metmuseum.org/essays/the-chiton-peplos-and-himation-in-modern-dress) describes joining two rectangles along their sides to make a tube, closing portions of its upper edges at the shoulders. Thus a modeled chiton should not use a skin-loft surface as its material-cut coordinates.
- Original Greek sculpture [Met 03.12.17](https://www.metmuseum.org/art/collection/search/247004), late fourth century BCE, official [public-domain photograph](https://collectionapi.metmuseum.org/api/collection/v1/iiif/247004/537567/main-image) examined directly: narrow vertical folds visible at the ankle and upper waist differ markedly from the thick oblique folds of the separate himation. The sculpture is not a direct measurement of the textile or its mechanical properties.
- [Met 44.11.2, .3](https://www.metmuseum.org/art/collection/search/254508), ca. 320 BCE, official [public-domain photograph](https://collectionapi.metmuseum.org/api/collection/v1/iiif/254508/2017166/main-image) examined directly: gathered fullness around the waist, with long descending folds rather than a narrow tailored cylinder. The curatorial narration distinguishes draped woven cloth and fasteners rather than body-cut pieces.
- The [Acropolis Museum, Ακρ.165](https://www.theacropolismuseum.gr/en/statue-kore-15), ca. 500 BCE, identifies folds suggesting cloth pulled aside to permit a step. This supports an important *motion limitation*: a static hanging outline cannot verify walking or hand/body-assisted draping. The museum's written description was read, not its image reused.

No museum image or textile assets are included in the repository. These references establish construction and qualitative folds, **not** the exact panel width, height, weave, historical clothing class, stiffness, pigmentation, or movement. The candidate is a cropped lower witness: it is *not* an assertion that the historic chiton was a separate skirt, nor an implementation of whole continuous shoulder/neck/arm attachment.

## One predeclared matched-material construction

The genuine official GNM mesh, fixed source checkout, collision surfaces, idle pose (0.36 s), modesty mode and original lower witness are identical to the previous real tests: fixture `bd97aae1537e3a8d0f2148bd6bfaa051378fae8f`, official weights SHA-256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`, Blender 4.3.2 CPU/offline. The old crop has 400 vertices/720 triangles and genuine old source correspondence. Old rest ring circumferences vary 1.7565→1.9793 m. The old rest is not a plane pattern.

Rather than adding fabric or changing the test's support, set **new** flat height H to mean old genuine longitudinal material length, and circumference W = old total true area / H. This is a matched material-budget engineering comparison, not a claim of excavated historic dimensions. New pattern has two side-sewn rectangular panels, open top/hem of the crop, with width split at the actual cut ring's original two side-index positions. The new mesh's IDs are new; only the 40 explicit support correspondence points remain the same.

| Material measurement | Value |
|---|---:|
| Old and new true flat area (matched budget) | 1.140646868 m² |
| Areal mass assumption | .18 kg/m² |
| Total mass, unchanged | .205316436 kg |
| New height H | .607470763 m |
| New panel widths | 1.041246358 + .836452024 m |
| New total flat circumference W | 1.877698382 m |
| Existing cut support perimeter | 1.756526369 m |
| Gather ratio | 1.068983885 |
| 41 sampled body convex section maximum, 8 mm offset perimeter | 1.198227254 m |
| New topology | 800 vertices / 1,440 triangles / 2,240 edges |
| Top/hem open boundary count | 160 edges |
| Physical rest edge length range | 5.754–106.589 mm |

The 41 cross-sections supply a **sampled** actual body envelope, not a guarantee of complete clearance; the full actual triangle and sample clearance gates below decide.

For each exact neighboring old top support pair of separation d, assign new flat interval length l = W / support perimeter × d. A free middle vertex is placed outward perpendicular to the pair with amplitude sqrt(l²-d²)/2. This puts its two physical adjacent pieces at length l/2 without stretching the flat pattern. All 40 original support coordinates are preserved, and all 40 new midpoints remain unpinned in any future solver. Initial pleat amplitudes range 2.033–29.155 mm. The top gathered pattern is extended vertically to the free hem for this one **analytic starting placement**. The seam is welded topologically; u/v distance across the periodic seam unwraps in the plane. True rest lengths/triangle areas are computed in these independent flat material coordinates, not from any placed 3D shape. Exact area/mass conservation and the two open edge loops are verified.

This initialization intentionally uses nonuniform subdivisions to retain exact original support locations; it does **not** fix the short-edge conditioning issue. An actual solver may need a material-uniform remesh and barycentric sewing support constraint, with its own independent tests. Do not assume the vertically extended folds are gravitationally equilibrated or visually natural.

## Actual initial acceptance

| Independent gate | Authentic old initial | New planar initial |
|---|---:|---:|
| Old proxy pokes, must 0 | 0 | **0** |
| Old proxy source retention, >=95% | 100% | **99.218%** |
| True edge ratio, against its own genuine rest [0.92,1.08] | .999998–1.000002 | **.998344–1.002036** |
| Outside edge bounds | 0 | **0** |
| New true material face area ratio (within .92–1.08) | .999998–1.000003 | **.999987–1.000001** |
| Total geometric/true reference area ratio (within 0.1% of rest) | 1.000000004 | **.999995258** |
| Old body sampling vertex/edge/face failures | 0/0/0 | **0/0/0** |
| Actual body nearest signed sample minimum | 61.284 mm | **48.820 mm** |
| Body 8 mm and other-layer 6 mm sampled margin failure counts | 0 | **0** |
| Actual body, nonadjacent self, all 5 other-layer triangle overlaps | 0 | **0** |
| Original 40 reference supports displacement | 0 mm | **0 mm** |
| Prior confirmed true normal rays, >=95% | 8,388/8,388 | **8,324/8,388 (99.237%)** |
| Prior confirmed source-radial rays | 100% | **100%** |
| Each 5-view exact old-covered body pixel retention | 100% | **100% (all 5,714 pixels)** |
| Minimum hem y | .130940 m | .132290 m |

All 21,611 old proxy sources and all 8,388 old confirmed normal rays are retained as scoring populations. Sixty-four initially confirmed normal rays were lost (left foot31, left knee6, right foot19, right knee8); no eligibility removal or gate adjustment. The old proxy criterion and true body/layer constraints were not relaxed. All ten initial gates passed in the one actual run. Private actual 400×880 RGB view-depth cover raster computed in memory, SHA-256 `5c996967fa4ec0eac669e5c7b09f68b85e16e9e78c01c4ba5a88f95063849310`. No image or raw derived geometry persisted or uploaded. It is a technical depth-order check, not a subjective two-review visual-quality pass.

## Next, a separate limited physics test

The result demonstrates feasibility of a physically independent material metric **at the initial static time**, not dynamic feasibility. Advance this exact initial construction with genuine periodic material edge/area/bend constraints and area-mass cloth. Retain the prior air density 1.225 kg/m³, normal drag factor 1, 0.18 kg/m², 9.81 m/s² gravity, 2 m/s 40-degree wind pulse, fixed support and true contact. The straight flat fabric has zero natural bending curvature (including seam wrap), not the initial pleat curvature. Use the previous fixed membrane modulus 500 N/m, metric bending rigidity as prior (not recalibrated from a zero-curvature reference), fixed 1/120 s and eight iterations, and unchanged whole coverage/edge/contact gates. Test zero wind and the same pulse; preserve exact material/source mapping. Actual dynamic results, self-contact convergence, current wind response, safe support boundary, full shoulder/waist connection, route-relative cloth movement and natural appearance are all **unverified**. No production change or adoption until those independent gates are met.

## Reproduction

On the exact source checkout with the verified official GNM pack installed:

```sh
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  blender -b --factory-startup --offline-mode --threads 1 \
  --python tools/diagnose_planar_chiton_initialization.py
```

The script verifies exact source fixture blobs, pack source digest and Blender version, emits scalar evidence only, and touches no production files. Optional `-- --local-render-dir /already-authorized/private-directory` writes only the coverage raster to a precreated private mode-0700 directory outside the source checkout (exclusive mode-0600 file). No new dependency, download, CI trigger, full-body data transfer or raw mesh output. An exit success is diagnostic completion; inspect the explicit gate verdict. See [actual scalar evidence](planar-chiton-initialization-results-20261225.json).

For optional private *actual shape* projection (not merely depth cover), run `blender -b --factory-startup --offline-mode --threads 1 --python tools/render_planar_chiton_initialization_local.py -- --local-render-dir /already-authorized/private-directory` with the same environment. It writes `planar-chiton-actual-projection.png` (upper row old crop, lower row new pattern, views 0/90/-90/180/-35; identical real skin and other garments, 264×300 each, same fixed aperture and debug colors). Both rows intentionally omit the same upper part of the cropped witness; do not assess full garment continuity. This optional helper is prepared for private root-side visual inspection, not run in the read-only diagnostic turn.
