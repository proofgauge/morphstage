# Natural longitudinal brow density — rejected candidate, physical HOLD

Research only from exact shared groom lifecycle `e07c5e9b7a7714210ec0811decc5cc276972f675` (PR18 parent `34852fe00aba4349f7dcf2271cda7858a62fae16`), 2026-12-25 JST. **Do not integrate.** Existing brow, jaw, moustache, scalp, shared refresh and physical-contact rules remain unchanged. This wrapper is not imported by the ordinary runtime.

## Direct reference observation and one chosen change

- Yi Jung Lin, *Analysis of Asian Male Eyebrow by Trichoscopy for a Better Reference on Eyebrow Transplantation*, Hair Transplant Forum International March/April 2019, pp. 58–60, [Table 1 (PDF p.14)](https://ishrs.org/wp-content/uploads/2019/04/F2-2019.pdf#page=14), read 2026-12-25 JST. The primary authors' trimmed mean density figures are **110 (head), 126 (body), 95 (tail)** from a male Asian normal-brow cohort measured with trichoscopy. Only their *relative* distribution is used, not the published unit as a general density standard, nor an ethnicity or personal prediction. Individual measurements vary.
- Gupta et al., *The Science and Art of Eyebrow Transplantation by Follicular Unit Extraction*, J Cutan Aesthet Surg 2017, [Fig. 1 actual clinical image](https://cdn.ncbi.nlm.nih.gov/pmc/blobs/c3e4/5561712/f29351eacfbc/JCAS-10-66-g001.jpg), [article](https://pmc.ncbi.nlm.nih.gov/articles/PMC5561712/). Actual photo examined 2026-12-25 JST: medial individual hair heads rise separately; darker central body has dense overlapping lines; lateral region is tapered rather than a uniform block. No image/model/texture reused.
- Rajput, *Hair Transplant for Eyebrow Restoration*, 2021, [p. 2](https://www.thieme-connect.de/products/ejournals/pdf/10.1055/s-0041-1739253.pdf#page=2), read 2026-12-25 JST: longitudinal head/body/tail proportions and distinction between central dense body and tapering tail. These motivate the normalized profile anchors 0.075/0.45/0.875 (ours), not a claim of an exact geometric reproduction.

One source-bound **longitudinal density** candidate, not new flow/diameter/curvature style: apply a piecewise-linear 110/126/95 relative density field along each eyebrow's own positive medial-to-lateral neutral x extent. Same rules for both anatomical sides, with previous per-side strand count preserved. No new skin triangles, changed radius, changed source flow, offset from skin, or optical masking.

The source triangle masses use the integral of the vertex-linear field (area times mean vertex weight). Root samples within the triangle retain their existing barycentric bits; the density relation is a per-face mass distribution, not an exactly sampled continuous within-triangle PDF. For each side round each expected count to floor/ceil, preferring roundups that preserve existing root occupancy then fractional deficit and deterministic face order; this minimizes number of relocated original root rows subject to these quotas. Keep old low-density prefix rows first, pair surplus and deficit slots by deterministic greedy neutral triangle-center distance on the same side. This is a sparse one-shot redistribution, not a proof of optimal total travel, nor a skin clearance optimization. Source triangle identity changes for the moved rows intentionally at initial binding only, not during a same-binding live update. No root detach or geometry translation. Non-brow wrapper calls ordinary original binding.

## Actual real evidence (Blender 4.3.2 CPU one thread, exit 0)

Exact existing PR18 actor with shared-groom lifecycle helper, verified local formal official pack body.bin SHA256 `562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf`, all 21 verified official semantic groups. Same athletic preset idle t0, no scalp object, only native brows present. Reference .006m / #442200 and same medium .008m / #694B36; full density, zero/off states tested. Real source-equivalent in-memory script due read-only environment, 52 unchanged relevant PR18 source/schema blobs checked; exact common helper and research wrapper source hashes recorded. The experiment explicitly substitutes the research binding within its isolated diagnostic runtime only, not the ordinary application.

- 761 roots, 149 authentic cap source triangles. Exactly **13 migrated root face IDs** (source-neutral decision before candidate contact measurement), 748 unchanged, ID digest `dff44c5a5e1b1c723cf96bf7de3f4185cb445b100bb56d54bb3ce4aa82dad5c8`. Same left/right counts 379/382, full budget, root material barycentric and radius IDs, all flow and cap/neighbour geometry. Actual moved roots stay barycentric on valid source triangles within canonical error .157849µm; migration distance median 19.219mm, max 29.609mm, an intentional artistic dataset reassignment. **748 unchanged curves have complete actual native85 positions and radii bit-identical** at the same medium frame; all 761 radii unchanged.
- Expected-face count total absolute error 83.728→57.875, maximum candidate per-face quota error 0.99236 strands. Actual per-side source density in each face-centroid zone (computed from actual count/neutral face area in cm²):

| side | head before→after | body before→after | tail before→after |
|---|---:|---:|---:|
| −x | 101.227→101.227 | 100.255→101.434 | 100.033→95.684 |
| +x | 99.806→97.991 | 98.952→101.647 | 102.426→93.647 |

The profile is measurably closer to a denser body and laterally tapered tail, but modest: tail/body ~0.998→0.943 and 1.035→0.921; no geometric outer silhouette or transverse edge softening. Do not claim major visual improvement.
- Actual full old/new cornea guard roots_inside=0, segments_intersecting=0, enclosing-sphere margin unchanged 0.696108mm. Actual shared native lifecycle reference→medium uses same Object/Curves/material/modifier/group/binding, all canonical root bits/radii retained within candidate, shader colors changed correctly, nominal length median actual arc 6.094→8.126mm (old uniform medium 8.144mm). Half-density deterministic original-prefix count 381, nested migrated root-face prefix. Zero-density off, deterministic medium restore full native curve/radius bits, presence-off, and all cleanup return initial counts; jaw/moustache bindings on their original path unchanged.

## Strict actual contact rejects candidate

All 13 changed IDs (not a selected successful subset) inspected both before and after against actual posed full skin topology (63,496 triangles; conservative 24mm+radius+numeric bound leaves 4,757), exact native85 dense POLY readback as audit geometry only, not substituted display geometry, using unchanged hardened `native_continuous_clearance.py` exact 2r root exemption and existing 0.5µm canonical constraint. Actual cornea 1,536 and oral 1,332 faces with no root exemption. Unchanged 748 native curves were bit-identical on same surface and source; no transfer of prior physical pass or root relaxation.

| strict relocated sample | before | after |
|---|---:|---:|
| definite finite skin contact rows | 13/13 | 13/13 |
| definite finite-radius spans | 42 | **50** |
| uncertain radius spans | 1 | 0 |
| strict skin HOLD rows | 13 | 13 |
| strict root-status HOLD rows | 9 | 4 |
| centerline intersection rows | 0 | 0 |
| worst overall signed finite radius gap (µm) | −35.508 | −34.117 |
| definite or uncertain extra cornea/oral spans (each 1092 measured) | 0 | 0 |

**9 of 13 moved ID rows worsened on at least one existing hard metric** (8 individual worsening worst clearances, 4 definite/uncertain radius-count increases, 2 root storage crossing severity, 1 new root status/centerline uncertainty). The improvement in root rounding count or global worst gap cannot offset these regressions. Thus the measured distribution is not acceptable, and the ordinary existing brow binding remains untouched. Scalar witnesses and full aggregate in `docs/native-brow-density-results.json`. Old full-skin contact HOLD, scalp full120k HOLD, artistic and motion HOLD remain. No new contact threshold, no radius reduction, no fresh-per-frame fallback, no raw source asset saved.

Matched actual close-up render script attempted in an authorized local output folder, 1440×860 CPU1, 64 samples. The first render was terminated (exit 130, 6/64 samples, 109.36 s elapsed, 1050.20 s estimated remaining) after definite physical regression made the ~40-minute pair unjustified. Output folder verified empty; no image completed or visually compared. No lower-quality render used to manufacture a visual pass. The real source-photo observation and numerical density/contact result remain valid, visual acceptance HOLD.

## Reproduce

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_brow_density_research.py -- FORMAL_PACK OFFICIAL_LOCAL_WEIGHTS
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/render_brow_density_comparison.py -- FORMAL_PACK OFFICIAL_LOCAL_WEIGHTS AUTHORIZED_OUTPUT_DIR
```
No new packages, no paid service, no network access by executable tests, no source assets or rendered official materials transferred. This is a retained negative experiment, not production.
