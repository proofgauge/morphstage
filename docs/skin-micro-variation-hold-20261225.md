# Fixed 12° portrait: bounded spatial skin material variation (research; HOLD)

Reviewed 2026-12-25 JST. Based on exact main b33712c8facedd6fec6c865a086f899a95612d4a. This is a diagnostic of the persistent waxy/smooth appearance, not a production material option or new character asset. Existing 12° angular-diameter option is applied through the current main's real scene validator and lighting setup, never a painted light correction. Compare the same previously verified athletic idle/gaze-zero ocular-pivot portrait, old source pack pinned for identity, at yaw 7° and 30°. No retargeting or claim that the new knee-export pack was used.

## Primary evidence: material variation alone is not the whole answer

- Weyrich et al. 2006, [Analysis of Human Faces using a Measurement-Based Skin Reflectance Model](https://visualcomputing.ist.ac.at/publications/2006/AnalysisOfHumanFaces/): the measured-face model uses spatially varying albedo, specular BRDF, and diffuse subsurface scattering. The existing main already uses its regional reflectance and scattering-distance proxies. We do not refit or remove those proxies in this isolated test.
- Graham et al. 2013, [original Eurographics paper](https://vgl.ict.usc.edu/Research/Microgeometry/Measurement_Based_Synthesis_of_Facial_Microgeometry.pdf#page=4), especially Figs. 1, 3–5, 8–10 and section 5.1: measured facial surface samples and polarized specular lobes. Their fine microgeometry produces separated specular glints and breaks up the smooth-looking highlight; at the measured fine scale the fitted micro-BRDF differences are described as modest compared with mesoscale differences. Their approach actually synthesizes surface structure from scans and distinguishes the scales. Ours is only a modest material sensitivity with the original normal field **unchanged**, not their microgeometry method or a measured skin lobe.
- Ghosh et al. 2008, [primary author project, Fig. 3 and paper](https://vgl.ict.usc.edu/Research/LFR/): separate polarized specular, single, shallow and deep scattering components; high-frequency albedo/normals and lower-frequency regional BRDF. **Actually observed the author's Figure 3 source polarized facial photographs** at [this original author image](https://vgl.ict.usc.edu/Research/LFR/images/David.png) on the review date: the cross-polarized diffuse image shows nonuniform local warm/brown color and facial-feature variation independent of the white specular component. Also observed the original author [microgeometry acquisition photo](https://vgl.ict.usc.edu/Research/Microgeometry/images/capture.JPG). These are observation-only different subjects/lighting, no matched-person comparison, no sampled pixels, no image or texture used in our renderer. Graham's original PDF figure descriptions and numerical section text were reviewed; the PDF screenshot itself did not load, so no false claim of inspecting those exact image panels.
- Gomes, Nascimento and Linhares 2025, [Hyperspectral Imaging Database of Human Facial Skin](https://doi.org/10.1177/00037028241279323) ([original open PDF discussion, Fig. 7](https://pmc.ncbi.nlm.nih.gov/articles/PMC11823275/pdf/#page=11)): 29 faces, 400–720 nm hyperspectral images, local spectral/chromatic variation; the illustrated local variation from a reference can reach roughly 11 CIELAB units, or about 5 with luminance excluded. This is a particular measured local example, **not** a universally typical amplitude, our chosen noise frequency, or a target color assigned to this character. The component directions and modest amplitude below are ours. We neither copy a person's measurements nor infer age, sex, ethnicity, or skin physiology from the user's skin color.
- Nagano et al. 2015, [primary research](https://vgl.ict.usc.edu/bibtexbrowser.php?bib=ICT.bib&key=nagano_skin_2015): actual 10-micron skin scans under stretch/compression demonstrate why a fixed scalar noise alone cannot model dynamic microstructure.

## Candidate: one material-only sensitivity

Existing photoreal main skin has a uniform user-controlled scene-linear Base Color, regional Dry GGX roughness/IOR-Level attributes, fixed skin SSS proxy, wetness-dependent roughness and coat, and existing 20-micron bump using a meter-scale rest-coordinate noise (1200/m). Keep all those source parameters. Do **not** change geometry, normals, light, SSS, coat, or regional tone study.

The new reviewed helper is only called from the research driver on a copied skin material:

- Original GNM asset's exact official source triangle order and group membership. Limit to the union of official facial exterior groups, within head + skin + skin_exterior; exclude orbital regions, eye socket/interior/exterior, actual lips and mouth sock, teeth, gums, tongue, ears and nonface skin. A three-topological-ring inward smooth feather leaves every mixed/noneligible triangle entirely zero. No new skin texture, UV remap, painted highlight or photometric shadow, no texture downloads.
- Use **already existing** `MS_SkinRestMeters` point coordinate attribute, not posed/world/camera coordinates: two independently scaled small signed procedural color fields 160/m and 420/m, one roughness field 650/m. These scales are ours, inverse-coordinate noise scales rather than measured pore size or exact wavelengths. The existing micro-normal bump is exactly unchanged.
- Color directions in D65 Lab: [2, −.35, −.65], [−.2, 1.4, −.5]. Convert each to a symmetric *linear* RGB delta about the existing base by half of opposite Lab endpoint differences. Multiply centered noise by source mask and explicit strength. A common scale bounds all four linear corner sums inside RGB gamut and restricts the largest measured Lab corner difference to 3.2; no clipping or overall color replacement. Center sums are the original base exactly. On actual #5c3317 all color directions fit, max corner ΔE76 3.06935; linear RGB corners range [0.093170, 0.025628, 0.005305] to [0.120876, 0.040582, 0.011831]. These are theoretical endpoints, not the measured distribution of the rendered field. Numeric spot checks of another controlled tone #c68642 fit, while #ffffff/#000000/#00ff00 return common scale zero without clipping; no demographics attached to any tone.
- Roughness signed perturbation ±.03 (ours, conservative sensitivity) is inserted **before the existing wetness factor**. Original dry attribute bounds .547839–.588613 → theoretical trial bounds .517839–.618613. The helper explicitly refuses a non-dry material, not a general wetness/live animation solution.
- No production import, scene schema, UI, Studio or package changes. Strength 0 returns before touching anything. Existing actual material is copied and the mask added only during this private render. Original material remains unmodified and is restored, research attribute removed, exact graph/material/mesh readback checked. This opt-in research field is not integrated with live color updates.

## Technical proof: actual fixed Blender CPU

Official weights SHA/triangles pinned by helper; fixed old ocular pack SHA and exact current main source blobs pinned by driver. The original source body base 37,105 rows equals prior root independently generated portrait array bytes. Two actual current-main module source bytes (lighting/scene) were loaded in a local archived fixture checkout whose other pinned modules exactly equal current main. Current `validate_daylight_angular_diameter` and `setup_lighting` used with 12° explicitly; actual Sun angle .209439516 rad, energy 3.680000067. Existing soft daylight 12° root comparison is preserved exactly.

| Test | Actual result |
|---|---|
| Official eligible/positive facial vertices | 3024 / 2670 |
| All eligible source faces / mixed boundary faces | 5702 / 708 |
| Positive excluded vertex / mixed or noneligible face | 0 / 0 |
| Actual newly bound POINT weight bytes | exact local source readback |
| Strength 0 original graph and attribute list | exact unchanged |
| Candidate additional nodes | 16, old node socket values identical |
| Only old graph link replaced | Separate XYZ.X → existing dry Roughness Math input 0 |
| Existing old SSS, normal, IOR Level, coat, wetness etc. | same node state and existing links |
| Baseline material copy/original | original graph exact throughout; restored at end |
| All 9 actual mesh signatures (coords, topology, material indices, matrices), eye/other material graphs | identical across and after all comparisons |
| Lighting/world/view settings and camera matrices for each matched pair | exact; seed 47, CPU 2 threads, 24spp, no denoise |
| Actual earlier formal base 7° vs this baseline | identical RGB bytes, SHA f5293a07b1c7464f5f734791c0d951f63859cb661e27f7f1d7d73b8458f9c56c |

Four actual 800×800 Cycle CPU renders completed exit 0. Times in this shared CPU session: baseline 7° 112.58 s, baseline 30° 63.81 s, candidate 7° 61.43 s, candidate 30° 73.11 s. Total wall render time ~310.92 s; variable concurrency/CPU load means this is not a performance speedup claim. The candidate materially adds 16 small shader nodes and no geometry. No raw mesh, model, asset pack, reference photo, texture, render, or material cache uploaded into GitHub.

```sh
# Use exact b337 runtime checkout and pinned previously verified fixed-eye pack.
blender -b -t 2 --python-exit-code 1 --python tools/render_skin_micro_variation_probe.py -- \
  --runtime /authorized/b337-runtime \
  --weights /authorized/official-gnm/gnm_body.npz \
  --asset-dir /authorized/verified-old-eye-pivot-pack \
  --render-base /authorized/private-current-blink-poses.npz \
  --out /private/skin-test/renders
python3 tools/compare_skin_micro_variation_probe.py /private/skin-test
```

The optional driver `--lighting-source` / `--scene-source` accepts only exact current-main bytes to reproduce an archived fixture checkout without editing it. The comparison tool keeps original images pixel-exact and only places raw copies side by side; blurring is **for aggregate measurement only**, not image presentation or retouch. No new package installation.

## Actual visual comparison — HOLD

Inspected all four **raw images** at actual 800px and both fixed angles. Slight nonuniformity around the forehead and cheeks is present, but the skin still looks essentially too smooth/waxy. At neither angle can we honestly claim meaningful artistic progress. The forehead/cheek color modulation did not show an obviously offensive new stipple or large global tone shift; its small magnitude also means it does not materially repair the wax impression. Existing eye appearance, facial hair and fine anatomy/material issues remain. This is not a formal independent two-reviewer art pass.

Display RGB differences on declared face regions (units out of 255, not spectral reflectance or clinical colorimetry):

| Region | 7° raw RGB mean abs diff | 30° raw RGB mean abs diff | p95 absolute RGB diff, 7° / 30° |
|---|---:|---:|---:|
| Whole frame | .191519 | .202784 | 1 / 1 |
| Forehead | .739409 | .429756 | 2 / 2 |
| Lit cheek | .363923 | .457688 | 1 / 2 |
| Shadow cheek | .400539 | .531713 | 1 / 2 |
| Nose bridge | .758802 | .704636 | 2 / 2 |
| Fixed background ROI | 0 | 0 | 0 / 0 |

Whole-frame mean [R,G,B] shift is approximately [-.00021,.00134,-.00084] at 7°; [.00343,.00447,.00187] at 30°. The Gaussian-2 diagnostic low-frequency luma difference RMS in lit cheek is .552/.631 levels, and luma highpass standard deviation changes only 2.2164→2.2227 and 2.3549→2.3622. Forehead highpass changes 2.0923→2.1063 and 2.0915→2.1040. Monte Carlo sample differences may contribute; these are evidence of very small changes, not proof of microgeometry realism or a formal aesthetic score. The actual visually reviewed raw images remain local private and their exact RGB digests are:

| View | Baseline | Candidate |
|---|---|---|
| 7° | f5293a07b1c7464f5f734791c0d951f63859cb661e27f7f1d7d73b8458f9c56c | 8ca79ae966220801aa678117af90de6274f816e5bef1da1ae5e6fb8e6f0b273c |
| 30° | 637503bd356d830d69d6b04e77252ccf1b8acb1998cffab76ccd7a6edd5f09ef | adf76ad2d885f0219936566556f72f5b318af73b02cc1b454d44ae96af9188c4 |

**Decision:** technical pass for this isolated material sensitivity, artistic **HOLD**. Do not merge, exaggerate the noise amplitude, or claim a natural human skin material.

### Three worst remaining defects

1. Waxiness remains across both views. A small bounded color/roughness perturbation cannot supply missing pore/mesostructure and physically appropriate micro-normal/narrow-and-broad reflection behavior. The primary literature actually measures/synthesizes surface structure; the existing bump and broad BRDF scale have not been decomposed in this test. Investigate the existing normal slope/microstructure and lobe scale rather than blindly amplify noise.
2. Reflectance/color directions are an illustrative procedure rather than measured spectral spatial data or person-specific maps. No clinical chromophore or anatomy model, and Monte Carlo sampling variation plus simplified source facial/hair/eye appearance limits judgment of the small effects. No formal 7/10 × 2 independent score.
3. Fixed dry, one actor, one extended-light setting and two static views only. Not tested under animation, actual color changes, wetness, other actors/lights, other engines or live Studio. No new default, no general feature adoption.

Approximately 13 minutes of source review, implementation and CPU render/QA, render wall ~311 s at 2 threads shared, added cost zero. No new dependencies, no source assets or private output images in this branch, and no main/runtime changes.
