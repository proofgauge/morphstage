# Fixed facial specular scale separation (research; HOLD)

2026-12-25 JST. Source-only branch based on exact main b33712c8facedd6fec6c865a086f899a95612d4a. A focused investigation of the persistent waxy reflection in the earlier fixed athletic idle/gaze-zero portrait under the real main soft daylight option (12°). No geometry, eyes, macro pose, source pack, lighting, camera, existing bump amplitude/noise, color map, runtime or workflow changes.

## Primary evidence and a falsifiable question

- Graham et al., 2013 [Measurement-Based Synthesis of Facial Microgeometry, original paper Tables 1–3 and Figs. 9–10](https://vgl.ict.usc.edu/Research/Microgeometry/Measurement_Based_Synthesis_of_Facial_Microgeometry.pdf#page=8). Their measured micro-scale two-lobe Beckmann fits are narrower than their meso-scale fits; their cross-validation filters measured high-resolution normal detail and observes broader fitted roughness. In Fig. 10 their micro-scale BRDF on coarse geometry alone is still too smooth; the combination with measured/synthesized microgeometry is the better visual result, under a directional/point-lit comparison. Their two individual subjects and meso/micro configurations are not the same as our actor/light. The original paper text and data tables were reviewed; the figure PDF image itself could not be loaded in our web tool. No measured texture, image, or subject data was copied.
- Nagano et al. 2015 [measured 10-micron skin deformation study](https://vgl.ict.usc.edu/Research/SkinStretch/): real stretched and compressed skin changes normal distributions. A static map or scalar random noise is not that behavior.
- Weyrich et al. 2006 [measurement-based facial reflectance](https://visualcomputing.ist.ac.at/publications/2006/AnalysisOfHumanFaces/) informs original main's regional Beckmann-to-GGX half-width proxy. Current main also adds a procedural 20 µm bump-distance field with 1200 m⁻¹ rest-coordinate noise and dry strength .45. These are renderer parameters, not the true measured height distribution.
- Blender 4.3 [Bump node manual](https://docs.blender.org/manual/en/4.3/render/shader_nodes/vector/bump.html) describes the sampled height-derived normal perturbation; [Cycles AOV/passes manual](https://docs.blender.org/manual/en/4.3/render/layers/passes.html) distinguishes the lighting and color passes used here.

Question: is the broad original measured-appearance roughness doubly counting a material amount of meso/micro slope variance already produced by the existing bump node? Separately, does a constrained mesoscale two-lobe residual distribution change the highlights without adding noise, without pretending to have microgeometry?

## Method: actual fixed scene and separate contributions

Use the prior source-only fixed portrait probe, exact prior helper for verified source-face mask, the exact original fixed-eye pack/pose and main b337 source pins including formal daylight angular-diameter validation. Earlier default 800²/24 spp root beauty is byte-identical to the seven-degree baseline of the previous micro-variation study. Here deliberately reduce render to **640×640, 16 spp, two CPU threads**, same fixed actor, seven-degree view, seed 47, 12° light, no new regional color material. Do not compare different resolutions as an exact beauty hash. Original material graph and point-attribute list are checked unchanged at strength 0, copied for research, restored at end. Nine geometry-object signatures, eyes, non-skin materials, lights/world and camera are checked across each render.

Render:
1. Original single Principled with original Bump, plus temporary AOV outputs that do not modify the Surface link.
2. **Bump-off diagnostic control only**, original normal link disconnected on a copy. Geometry/roughness/light unchanged. Compare the old bump's actual contribution and measure numerical floor for normalized-dot calculations. This is **not** another candidate or a recommended material.
3. At most one candidate below, after (1) and (2) pass the AOV measurement gate.

Official face exterior weight (3024 eligible, 2670 positive source vertices, 5702 full faces, mixed and excluded positive zero) matches the previous fixed probe. Other anatomy including eyelid/orbital region, lips, ears, eye and whole body stays original. For actual primary-ray shading samples under this view, AOVs record mask-weighted cosine between normalized Geometry.Normal and actual Bump output linked into the Principled normal, angle, and squared slope proxy

`tan²(theta) = (1 - dot²) / dot²`, with positive-denominator bound and reversed normal rejection.

This captures the actual existing bump evaluation on this visible surface, **not** anatomical microgeometry measurements, independent tangent-slope distributions for all viewing directions, or a calibrated scattering kernel. Sum mask-weighted squared slopes over sum of mask. Encode both normals into [0,1] and multiply by mask via color AOV. Measure neighboring normal angular increments of averaged/resolved pixels only where mask > .95; not physical micron-scale spatial spectra. Baseline and control use identical images of the underlying smooth geometry. Private compositor direct Image-to-Composite link; separate raw 32-bit linear EXR AOV files are read by Blender (no external packages). Diffuse/SSS and glossy light-pass contribution approximations use the documented color pass times total direct+indirect light pass, then luminance; the stated glossy share is only between these two estimated pass terms, not a complete material BRDF measurement or the total rendered radiance. The passes are never used to retouch beauty output.

## Actual baseline and diagnostic ablation

| Fixed actual Cycles AOV measurement | Original | Bump-off control |
|---|---:|---:|
| Full-weight face pixels | 99,503 | 99,503 |
| Mask sum | 122239.53733 | 122239.53733 |
| Mask-weighted average bump angle (degrees) | .19642548 | .00029847 |
| Pixel mean angle p50 / p95 (degrees) | .191956 / .292338 | 0 / .002142 |
| Sample mean squared tangent slope | 1.4926639852e-5 | 2.4514047765e-9 |
| RMS sample tangent slope | .003863501 | .000049512 |
| Neighbor macro normal RMS / p50 / p95 (degrees) | 1.098564 / .527359 / 2.082590 | identical |
| Neighbor shading normal RMS / p50 / p95 (degrees) | 1.110554 / .544738 / 2.093154 | 1.098564 / .527359 / 2.082590 |
| Original dry perceptual roughness range (visible mask) | .547862–.588612 | identical |
| Diffuse/SSS pass mean linear luma | .0312414602 | .0312429634 |
| Glossy pass mean linear luma | .0188153745 | .0188147645 |
| Glossy share of these two | .3758802 | .3758613 |

Independent raw EXR decoded-array check: baseline/control mask, macro normal and roughness AOV arrays are element-for-element identical; control macro and shading normals are identical. The baseline bump angular RMS proxy is about .221° (tan slope .00386). Actual raw baseline and bump-off image difference is only mean .075113 RGB levels out of 255 over the full image, .12–.16 over declared face ROIs (p95 one level), and zero background difference. Observed both actual raw images: essentially indistinguishable at the diagnostic size. The source's existing procedural bump therefore contributes very little apparent geometry detail in this condition.

Subtracting the measured numerical floor gives 1.49241884475e-5 as a diagnostic estimate of existing procedural slope-square contribution. In the current effective Beckmann proxy width range .2346009–.2719997 its proportion is .00020172–.00027116, **0.02017–0.02712%**. Thus substantial double-counting of the *current* bump is not supported as the main waxiness cause in this fixture; the existing bump is very weak relative to the broad specular shape. This does not rule out future double-counting if a genuine micro-normal field were introduced, or identify the actual morphological distribution of skin normals.

## One source-informed material sensitivity (no bump amplification)

Graham Table 2 describes mesoscale two-lobe Beckmann shapes in ten facial-region fits across two measured subjects; pool only their relative narrow/broad widths and the broad-lobe weights:
- averaged ratio `k = .603759018759` of narrow to broad widths;
- broad weight `w = .62`, narrow weight .38.

Do not assign the measured people, region absolute widths, or skin types to this actor. Do not use the much narrower measured **micro-scale** lobes on missing high-res geometry as if they were calibrated. Instead retain the current Weyrich-derived effective meso width and change its single-lobe shape by this relative mesoscale ratio.

Invert original main's exact Beckmann↔GGX perceptual NDF-half-width mapping; pure test against the actual existing function at 31 widths reproduced forward/inverse to maximum 3.23e-15 numerical absolute error. For current effective Beckmann slope proxy `m`, subtract the actual diagnostic bump slope-square `s²` (taking it as an approximate independent small-angle variance proxy); let
`m_b² = (m² - s²) / (w + (1-w)k²)`,
`m_n = k m_b`.
Do not clip if actual bump exhausts the original width. This preserves the two-lobe Beckmann second-slope-moment proxy plus the measured bump contribution; **not** an exact convolution/deconvolution or a GGX slope variance model (untruncated GGX slope variance is not finite). It is not the original paper's full optical fit. Convert both widths back using the exact existing half-width relation and bind as an immutable source-space research vector attribute. No additional procedural noise or normal displacement.

Actual one-candidate values:
- Original effective m .2346009–.2719997
- Broad m .2693316–.3122779, narrow m .1626114–.1885406; matching perceptual GGX roughness .5858189–.6288612 / .4574822–.4921506
- Maximum numerical Beckmann proxy moment error 4.1633e-17, candidate lobe POINT attribute byte-exact readback.

One copied material keeps all original Principled socket values/links, same bump, same IOR, same skin dielectric/specular level, diffuse/SSS Base Color and scattering inputs; two copies differ only in roughness and are mixed with a convex shader weight. A second Mix Shader uses the verified source-face feather to blend this trial with the original single Principled surface (exact original closure at mask zero). Eight added candidate nodes, only original link removed is the original Principled BSDF → Material Output Surface. Not reconstructed layered skin or pure independent specular-BRDF implementation: convex full-closure mixing can change the apparent diffuse/SSS pass slightly through renderer energy/transport.

## Exact result of one candidate

All three actual renders exit 0 (there was a small Blender shutdown memory warning after successful completion). 640²/16 spp, CPU two threads: original 29.27 s, bump-off control 26.64 s, one candidate 41.48 s (total actual rendering ~97.39 s; variable shared CPU load, no performance claim). Actual geometry/eye/non-skin/material/light/camera signatures checked unchanged; source bone/asset/material defaults untouched, original graph and research attributes restored.

Independently decoded actual AOV arrays: **all 7 baseline vs candidate arrays element-for-element identical** (RM_Mask, N0, N1, Angle, Slope2, BadDot and original roughness input). Therefore there is exactly no measured change to the underlying actual shape/shader-normal fields. Re-read the actual glossy contribution distribution:

| Actual linear pass measurement | Baseline | Bump-off control | Convex two-lobe |
|---|---:|---:|---:|
| Diffuse/SSS average luma | .03124146 | .03124296 | .03120322 |
| Glossy average luma | .01881537 | .01881476 | .01903550 |
| Glossy fraction of diffuse+gloss terms | .375880 | .375861 | .378901 |
| Full-mask pixel Gloss p50 | .01132353 | .01131975 | .01119135 |
| p95 | .05723978 | .05723360 | .05940783 |
| p99 | .07635761 | .07644939 | .08562185 |
| p99.9 | .10026364 | .10058959 | .11246738 |

There is a real change in concentration of the broad reflection (p99 about +12%; mean glossy +1.17%). Monte Carlo noise can contribute to high quantiles; these numbers do not prove individual microscopic glints. Visual raw images at actual size inspected: original and control essentially the same; two-lobe trial makes the forehead and nose highlight somewhat more concentrated/brighter but also shinier. The broad smooth/waxy impression remains, no convincing human-skin texture gain. The prior color/roughness trial is not layered into this comparison.

Raw display RGB mean absolute differences from unchanged original (units out of 255); fixed background zero in both:

| Region | Bump-off (control) | One candidate |
|---|---:|---:|
| Full image | .075113 | 1.131110 |
| Forehead | .155200 | 2.970220 |
| Lit cheek | .137450 | 2.156055 |
| Shadow cheek | .121170 | 2.495098 |
| Nose bridge | .161875 | 3.983678 |
| Nose bridge p95 | 1 | 11 |

Original RGB digest 6571f9ea627ceef16a0d6b2ed72be784b1237f87004c781ad534ac1194570c8e; control 63395f4f368fba7605fc73827d0347d51a6ad0c6598d438d32ee5d3208726a1f; candidate 7e6779de1fbc0734621397905db048e2141b88d40090dd789b69ddd2ea710427. All beauty differences are comparisons of raw actual renders, not processed beauty images.

## Reproduction / no asset upload

Use exact previous skin research helper/fixture driver from d616a62d95c1991b4cba8e2bcf7afaa6fce4b650 (checked blobs 28462a688cc2a5436fe4a5ce1970f3755eda7588 and d2b1bac4e45d9381275fdd1eff74f400bf797244). No network requests in tools; use local authorized official files and previous private fixed actor source. Earlier exact runtime modules main b337/source pins and old fixed ocular-pivot asset identity are reused, not a fresh latest-knee source export.

```sh
blender -b -t 2 --python-exit-code 1 --python tools/render_skin_lobe_scale_probe.py -- \
  --runtime /authorized/b337-runtime \
  --weights /authorized/official-gnm/gnm_body.npz \
  --asset-dir /authorized/verified-old-eye-pivot-pack \
  --render-base /authorized/private-current-blink-poses.npz \
  --fixture-probe /authorized/previous/render_skin_micro_variation_probe.py \
  --mask-probe /authorized/previous/diagnose_skin_micro_variation.py \
  --out /private/scale-test/renders
blender -b -t 1 --python-exit-code 1 --python tools/compare_skin_lobe_aov_probe.py -- \
  --renders /private/scale-test/renders --driver tools/render_skin_lobe_scale_probe.py
python3 tools/compare_skin_lobe_scale_probe.py /private/scale-test/renders
```

The optional byte-pinned lighting/scene module arguments for archived fixed source are inherited from earlier probe. All EXRs, raw render images, source arrays and comparison sheet remain private local files. Only source code and aggregate proof in this branch; no reference images or copied texture, packages, workflow, runtime, or production changes.

## Decision and three worst remaining defects

**Technical decomposition success; one candidate artistic HOLD.** Do not adopt, increase noise blindly, or describe the candidate as a human skin material. Approximately 11 minutes research/implementation/actual CPU QA, rendering ~97 s, cost zero.

1. Waxiness persists; the two-lobe trial adds somewhat stronger highlight concentration to a smooth surface, not genuine skin microstructures. The small procedural bump overlap is **not the main issue** in this actual fixture. The missing structural normal field at meso/micro scales, actual skin surface shape/detail, fine facial hair, and regional layered optical response are still major problems. Graham distinguishes true measured/synthesized microgeometry from a narrower BRDF alone.
2. The scale-moment formula is a Beckmann small-angle/independent slope proxy, not a physical GGX variance/deconvolution or a full measured two-lobe optical fit. Actual source mask and screen-space AOV data are geometric/renderer proxies under a single fixed extended light, not biological microtopography. Candidate uses two full closures and increases CPU work; no speed or energy-equivalence claim.
3. Only one dry static portrait/gaze/view/light/resolution, not arbitrary body shapes, dynamic normal strain, wetness, close-up capture, Studio or validated use. No new default and no formal independent artistic 7/10 pass. Future meaningful study would separately measure source surface scale/normal distribution with a defensible measured topography reference and calibrate meso/micro map plus residual lobes without double counting, not turn up random noise.
