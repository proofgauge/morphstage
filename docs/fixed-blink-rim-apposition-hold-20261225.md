# Fixed blink rim apposition sensitivity (research; HOLD)

**Scope:** one static peak experiment using the exact previously validated athletic, t=0, gaze 0°/0°, WINK138 amplitude 1, old ocular-pivot pack and 61-row proof. No new cache, source asset, renderer, runtime, timing, facial expression coefficient, material, eye or other joint changes. The prior verified 61 rows (including its peak) are not replaced. Research checked 2026-12-25 JST.

## Anatomical correction to the earlier premise

The earlier clock study's `0.289 / 0.434 mm` figures are *vertical components between paired material samples of the two source socket contours*, not a measured minimum lid-to-lid 3D clearance. A smaller number is not automatically more biologically normal, and zero cornea visibility is not proof of apposition.

Primary in-vivo evidence is particularly important here:

- Pult, Riede-Pult and Murphy 2013, [Ophthalmology 120, 1086–1091](https://doi.org/10.1016/j.ophtha.2012.11.010) ([PubMed](https://pubmed.ncbi.nlm.nih.gov/23399377/)): 30 subjects studied with simultaneous frontal and temporal-inferior high-speed imaging and central lower-lid dye. The dye remained after spontaneous blinks and required forced blinks to be removed; the authors observed sagittal overlap rather than complete central margin contact.
- Pult, Korb, Murphy, Riede-Pult and Blackie 2015, [Contact Lens and Anterior Eye 38, 173–180](https://doi.org/10.1016/j.clae.2015.01.012) ([author university repository abstract](https://orca.cardiff.ac.uk/id/eprint/87801/)): 15 subjects studied with high-speed/slit-lamp video and lid geometry. Their scaled model based on measurements showed upper-lid overlap >0.7 mm and a posterior height offset >0.7 mm; apparent complete closure can coexist with a space between margins. Reported median open central margin thickness 1.8/1.7 mm (upper/lower). The constructed model is not a universal person-specific contact target, and its coordinate measurements are not our mesh XYZ proxies.
- [Blinking and upper eyelid morphology, 2022, DOI 10.1016/j.clae.2022.101702](https://doi.org/10.1016/j.clae.2022.101702), 44 participants including 23 self-identified East Asian participants. Sagittal misalignment and incomplete habitual blinks occurred across eyelid morphologies; the dye was eliminated following maximal voluntary contraction rather than routine closure. Do not force a squeezed lid onto a spontaneous blink.
- Knop et al. 2011, [Journal of Anatomy 218, 449–461](https://doi.org/10.1111/j.1469-7580.2011.01355.x) ([primary histology/confocal paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC3077527/)): lid margins have distinct mucocutaneous/lid-wiper regions. The latter has a lip-like tissue elevation of roughly 100 μm and varies in width. GNM source group labels do not identify those biological tissue zones, contact mechanics or tear film.

Therefore we neither require zero central separation nor claim the previous fixture has anatomically correct contact. We measure source-geometric proxies of anterior/inner rims, retain the inner rim and sagittal offset, and run **one** small sensitivity experiment to determine whether local anterior clearance can be reduced without failures. This is not a clinical "ideal" closure design or measured muscle action.

## Exact source topology and measurements

Official GNM body source and verified prior optical pack, decoder, fixed pose, source identity, and old gates are reused exactly. The official 53 vertex groups have no explicit eyelid anterior/posterior margin, lash line, tear meniscus, lid-wiper or mucocutaneous tissue label. Actual source `eye_sockets` has 608 vertices. The geometric strip `eye_sockets ∩ skin_exterior` has **160 vertices and 160 skin triangles**. It is exactly the union of two disjoint pairs of 40-vertex-per-eye loops: the old outer eye-socket boundary (80 total vertices) and the skin-exterior boundary within the eye-socket/orbital mask (80 total vertices). All outer ring vertices are skin exterior; none belongs to the latter boundary. Each inner-loop vertex has degree two. Thus we can distinguish two exact geometric boundaries and the intervening surface, not claim clinical tissue identification.

Prior central three original material points at peak have mean upper minus lower XYZ [1.130, .289, .346] and [-1.138, .434, .438] mm in the two eyes. The paired X shifts alone are over a millimetre: this is why vertical component is not a distance. Inner ring central Y separations are 1.838/1.864 mm at the same peak. The two rim strips are separated in our sampled central region rather than simply an overlapping planar line.

Measure central three material points using the original seven-point (15–85% source contour) sampling, then actual nearest points on the **opposing source strip triangles**, each selected by nearest neutral upper/lower outer path and central 25–75% source horizontal extent. The central strips comprise 12/11 faces per eye, with no shared vertices between upper and lower. Point-to-triangle measurement checks the interior projection and all segments. The strip feature separation additionally checks both directions of vertex-to-triangle and all opposing edge-to-edge features, not just same-index paths or a vertical distance. Original strict/sensitivity triangle tests remain independently mandatory; this unsigned separation metric is not a force or intersection solver.

The old open source strip outer→inner nearest widths along the central three points are roughly .62–.73 mm (all four rims), substantially different from the clinical central margin thickness above and not the same landmarks; this further limits biological interpretation.

## One bounded sensitivity

Ours: on each upper outer boundary, choose central source-normalized X seeds (20–80% span), taper amplitude near ends, target nearest location on the actual lower geometric strip. Use at most half the in-plane distance, capped at .25 mm before float32 rounding. Preserve every Z coordinate. Remove inward component in the XY globe radial direction, never move the globe. Extend with a zero-Dirichlet harmonic displacement over at most 2 mm on the original source skin graph, only official movable orbital exterior, nearest upper path, taper and fixed support. Posterior/inner boundary, all lower rim, canthi and every source vertex outside eligible local support are byte-exact. Do not invoke a global constraint repair, change old thresholds, widen the mask, or tune the candidate after the gate. Both eyes use the same rule.

This tests geometric sensitivity only: not a command to achieve zero separation, apparent visible closure is insufficient, and no actual contact is certified by a near-distance threshold. The original 61 absolute coordinate rows are kept unchanged byte-for-byte; one static trial peak is separate. No interpolation or replacement of the prior peak in an animation.

## Reproduction

`tools/diagnose_fixed_blink_rim_apposition.py` takes exact prior adapter (blob aa35e889cf85a4a3a00c770306fcd630a235c6da), old verified 6dbea3ac… runtime, pin 9ec47b33… research scripts, original official source/weights and decoder, old verified eye-pivot pack and private root actual source open/closed fixture NPZ. See 71509212486e8319d1362899855afb8dcd622273 and f0afcb79feacddc81bcdd34fd34e89042b42e262 for exact previous proof and asset identity. Source branch base b33712c8, not a new pack export.

```sh
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
PYTHONPATH=/authorized/official-gnm/source python -u tools/diagnose_fixed_blink_rim_apposition.py \
  --adapter /authorized/diagnose_current_pivot_blink_margin.py \
  --runtime /authorized/verified-6dbea-runtime \
  --research /authorized/verified-9ec47b33-research \
  --weights /authorized/official-gnm/gnm_body.npz \
  --decoder /authorized/official-gnm/source/gnm/shape/data/semantic_sampler/expression_decoder_model.npz \
  --asset-dir /authorized/verified-old-eye-pivot-pack \
  --render-base /authorized/private-current-blink-poses.npz
```

No mesh, array, texture, photograph, render, or cached payload is uploaded. The source diagnostic prints aggregate metrics only.

## Actual result (local source execution, exit 0; candidate gate FALSE)

The original offline 61-row numerical geometry passed exactly again (maximum extra relative radial 1.3792271e-8 m; originally checked peak 18 resolution/angle/eye cases all zero visible cornea). The old peak bytes match the previously rendered private root source. The following are measurements of the one actual **rounded float32 sensitivity** versus that old peak; eye order follows the source diagnostic.

| Central rim proxy (mm unless noted) | First eye old → trial | Second eye old → trial |
|---|---:|---:|
| Paired outer vertical Y component | .289349 → .110107 | .433549 → .211483 |
| Paired outer Z component | .346046 → .346046 | .438430 → .438430 |
| Inner paired Y component | 1.838150 → 1.838150 | 1.863770 → 1.863770 |
| Outer six sampled points, mean actual distance to opposing strip | .420018 → .268214 | .544550 → .354456 |
| Strip minimum triangle-feature separation (vertex/face + edge/edge) | .256209 → .137107 | .189696 → .188269 |
| Source-strip opposing vertex/triangle nearest count ≤.05 mm | 0/27 → 0/27 | 0/27 → 0/27 |
| Upper outer three-point nearest distances, old | .411638/.354158/.425234 | .632785/.637105/.363294 |
| Upper outer three-point nearest distances, trial | .264513/.200844/.275994 | .440227/.430287/.205264 |
| Inner upper three-point distances to unchanged lower strip | 1.188746/1.293525/1.301152, unchanged | 1.287213/1.379195/1.190254, unchanged |

Both eyes' sampled 3D mean distances decrease by approximately 36% and 35%; this is **not** lid apposition and not a clinically identified improvement. The second eye's true central feature minimum barely changes. Seven outer upper seeds + 16 harmonic free source vertices per eye; 46 rounded source vertices changed. Continuous maximum seed displacement .202078/.250000 mm; the independent rounded coordinate comparison measures maximum .250046 mm (float32 output rounding). All Z, inner loop, lower rim, canthi, eyes/cornea and every coordinate outside this local support are bit-identical. No source data or old 61 rows modified.

The original full-source gate, not the central strip distance in isolation, decides the outcome:

| Original gate | Old validated peak | Rounded sensitivity |
|---|---|---|
| Strict nonadjacent skin intersections | 0 | **11, FAIL** |
| Sensitivity intersections | 0 | **11, FAIL** |
| Edge min/max ratio versus original open | .2994473 / 1.8502540 | identical extrema; 0 threshold violations |
| Area min/max ratio versus original open | .1945017 / 1.7528630 | identical extrema; 0 threshold violations |
| Relative radial extra deficit | 9.0633e-10 m, 0 failures | same, 0 failures |
| Outside original ocular support movement | 0 | 0 |
| Normal flips versus prior peak | 0 | 0, minimum dot .9871121 |
| Peak cornea exposure 3 resolutions × 3 angles × 2 eyes | 18 zeros | 18 zeros |
| Original 61 rows | validated | unchanged |
| Overall | old fixed proof remains | **FALSE** |

The old shape extrema happen to remain identical because they are located elsewhere; this is not proof that every local edge shape is unchanged. A separate recomputation on the exact cached prior peak, using the same candidate formula and rounded bytes, additionally examined only the 138 incident faces / 232 incident edges of the 46 changed vertices. Relative to the old peak, local edge ratios are .939947–1.298038 and local area ratios .914045–1.313130; the 88 boundary edges crossing from changed to unchanged vertices have ratios .976910–1.298038. That local stretch is significant even though the old broader geometric ratio thresholds still pass.

### Independent failure localization

The independent legacy predicate check re-executed the exact pinned `full_pairs`, `candidate_pairs`, `exact_hits`, and cell helper functions from the earlier research source (Git blob 8217b186f3efc2483f3e809402d407c2bf392443), on the same rounded trial assembled from the independently saved old peak. It found zero old pairs and 11 exact same strict/sensitivity new pairs. All 11 are in the second eye (source X < 0), between faces whose neutral centroids are closer to the upper and lower paths respectively. **Both faces in all 11 pairs are exterior skin outside the rim annulus**, and exactly one face of each pair contains a changed vertex. Hence the contact defect is in the neighboring external folds, not the measured central rim patches. No pair was hidden; no tolerance, allowed support, or shape threshold was changed. The 18 zero visibility results and lower annulus mean distances plainly do not establish a safe improved closure.

## Decision / worst remaining defects

**Reject this one candidate. HOLD for production and natural blink claims.** Save the failure rather than tuning toward zero contact, spreading the patch into other geometry, or using the new peak in a clock/cache. The original fixed 61-row proof and previously delivered 24-fps diagnostic video remain as they were.

1. Eleven actual new external skin intersections in one eye despite apparently improving the outer strip gap; no adopted correction. The local peak-edge/area strain also rises up to about 30/31%.
2. Geometric rim strips are not verified histological tissue regions, posterior/gland/tear film/contact force anatomy is absent, and central contact in normal spontaneous blink should not be presumed. No near-contact vertices at the .05 mm diagnostic gate and no proof of physiological lid apposition. Our preserved Z/depth offset and inner gap do not establish that the source is anatomically correct.
3. The candidate is a static one-actor one-gaze sensitivity only. No new time path, arbitrary pose closure, swept contact, clinical comparison, or live cache/Studio/Python acceptance. The original 61 samples have not been modified or substituted.

Approximately 8 minutes of source research, local geometric measurements, one exact old-gate sensitivity and independent failure classification in shared CPU cloud. No paid dependencies or assets, no image processing to conceal a fault, no workflow or main/runtime change.
