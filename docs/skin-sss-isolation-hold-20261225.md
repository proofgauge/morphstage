# Fixed portrait: isolate subsurface scattering contribution to waxiness (HOLD)

25 December 2026 JST. Diagnostic only, no material proposal for live skin, no change to production, all eye/lid/skin/body geometry, pose, source, light, camera and non-skin materials byte/in-memory exact. One control disables the current skin subsurface branch only within an official exterior face mask. This deliberately does not repeat the previous regional albedo, roughness, bump amplification, normal field, or scalar normal LOD studies.

## Real observations and the exact source limitation

* Primary Ghosh et al. 2008 [paper](https://vgl.ict.usc.edu/Research/LFR/facereflectance_sa2008.pdf#page=1), section 4 and Figures 1, 3, 5, 7 and 8. Original [Figure 1](https://vgl.ict.usc.edu/Research/LFR/images/Top.png) and [Figure 3](https://vgl.ict.usc.edu/Research/LFR/images/David.png) actually viewed December 25, 2026. The captured photo exhibits local irregular cheek/forehead pigmentation and structure, distinct surface gloss, smoother reddish deep transport but distinguishable shallow scattering detail. Their method measures different reflectance layers and per-pixel detail independently using polarization and projected light patterns, including 1.2-mm stripe widths for approximate shallow/deep separation. Pattern width is not a pore wavelength, nor a fitted skin layer thickness. Their real capture is an appearance reference, **not** a matched photograph of this actor, or calibrated light/skin-color target. No model, texture, or photo copied. The paper also records a natural smiling capture; the quantitative comparison here is fixed neutral, not expression-render validation.
* Primary Weyrich et al. 2006 [149-person geometry and reflectance acquisition](https://visualcomputing.ist.ac.at/publications/2006/AnalysisOfHumanFaces/), read 2026-12-25. Spatially varying diffuse albedo, surface reflectance and subsurface transport are distinct measurements. The runtime transport numbers already refer to this study (mean-free-path proxy, not a fitted Blender random-walk BSSRDF): current RGB lengths 1.816/1.021/.645 mm; weight .18 is an established renderer approximation. Zero weight cannot be a realistic material.
* Primary Hsu et al. 2014 [13 subjects and six expressions, DIC major strain](https://pubmed.ncbi.nlm.nih.gov/25426394/), study abstract/figure captions read 2026-12-25. Mid/lower face strain concentration during expressions, variation by person and age; perioral lip-purse results compare 33.8% and 58.4% for age groups. Primary Afriat Staloff et al. 2008 [in-vivo natural skin displacement from cutaneous pores](https://pubmed.ncbi.nlm.nih.gov/18412553/), read 2026-12-25: skin displacement follows muscular movement and concentrated strain correlates with existing wrinkle locations. Neither study gives a fixed generic skin-noise amplitude or a calibration for this synthetic identity.
* Existing exact GNM source topology/weights from revision [69a73d4](https://github.com/google/gnm/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781), local weights SHA256 262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353, original authorized actual body pack SHA256 5cf2b9af94dd0eff17892407b3f2c7fbe4b4db9e4a7e355374a5b17516789cc7. Same current main b33712c8facedd6fec6c865a086f899a95612d4a and exact [prior portrait source fixture](https://github.com/proofgauge/morphstage/tree/d616a62d95c1991b4cba8e2bcf7afaa6fce4b650), independent official skin mask verification. This is a neutral human-scale rig, not measured pore texture.

Actual mask: 3024 eligible skin vertices, 2670 positive, 5702 eligible faces, 708 mixed boundary faces with zero intervention; zero excluded eye socket, eye, mouth/lip, ear or other non-target positive vertices. The fully positive-vertex submesh is 4984 faces, 7658 unique edges. Original raw GNM and exported neutral face core edge/area statistics are identical. Measured:

| fixed geometry | edge mm min / p10 / median / p90 / max | edges <=0.4 mm | edges <=1.2 mm | median area mm² |
| --- | --- | ---: | ---: | ---: |
| official raw and actual neutral asset | .6451 / 1.7310 / 3.2695 / 6.3562 / 11.2393 | 0 | 151 | 4.3235 |
| exact actual portrait runtime mesh | .5962 / 1.7505 / 3.3581 / 6.5857 / 11.6887 | 0 | 147 | 4.5684 |

Consequently this macro mesh alone does not identify measured meso/micro skin geometry. Earlier [procedural 0.4-mm normal field](https://github.com/proofgauge/morphstage/tree/565f4d848a02fa3d11d31af1ba105aa7a41caaaa) and [scalar roughness LOD](https://github.com/proofgauge/morphstage/tree/66120d15fc983bfb56f4a288950c7b5a2b7afa04) explicitly failed to solve the waxy appearance / directional reflection. Do not copy their micro/noise tuning.

Read-only check of **existing** authored smile corrective at its .2 weight (not an actual new mesh/pose or eye edit): official lower-face-region expression modes number 150, and no basis name contains smile. The exporter combines the first two lower-face regional modes as an approximation. On the exact old runtime neutral coordinates, the existing .2 endpoint has absolute edge strain p95 cheek 5.2329%, chin 4.1923%, zygomatic 1.3319%, forehead .12084%. This localizes more movement to the mid/lower face, qualitatively consistent with Hsu's observation, but edge strain at this authored coefficient is **not** major strain measured on a real participant, and the studied expression/lip-purse amplitudes are not a justified target for this actor. No render geometry changed, and no new expression coefficient was introduced.

## One isolated control, fixed compared conditions

Exact neutral actor from private already-validated fixed blink preparation (base 37105 vertices byte-equal to GnmScene readback); eye gaze fixed as before. Bald/no beard diagnostic to reveal skin; not a claim of completed character. CPU Blender 4.3.2, 640², 16spp, fixed two threads, seed47, no denoiser/adaptive stopping, existing opt-in soft_daylight 12-degree key, same 58mm camera, same 0.53m camera distance and 7/30-degree views, direct unmodified view pipeline.

Baseline copied graph only adds AOVs. Control copied graph keeps all old nodes, default socket values, old links, rest-coordinate micro bump, spatial roughness, coat/IOR, base color, subsurface radius/scale, and wetness. The *only* added control connection to an old Principled socket changes the subsurface weight to the previous value * (1 - fixed source mask). On fully weighted core the branch is disabled; old boundary fade stays, non-core points retain old weight. AOV-only observation includes exact mask, rest coordinates and actual SSS input. All scene object geometry, eye/lid positions, visibility, non-skin material graphs, lights and matched camera byte signatures checked before and after every render. Original source graph/attributes restored exactly. No render-generated texture, image edit or new dependency.

Evaluation fixed before rendering: (1) actual source-mask/rest AOV equality and actual SSS weight readback; (2) raw visually observed paired images at both unchanged angles, compare face surface variation, natural shape cues and perceived waxiness against the real author photographs, no color/contrast normalization or new texture; (3) actual raw linear Combined RGB MAE/RMSE and luminance, actual renderer Diffuse+SSS and Glossy pass mean values; (4) relative RMS image differences over neighboring pixels grouped by metric *rest-coordinate distances* [.12,.45], [.45,1.2], [1.2,3], [3,6] mm. This contrast measurement is not an optical transfer function, contains projected surface variation as well as Monte Carlo noise (especially with 16spp), and cannot be interpreted as measured skin pores. Cycles diffuse pass includes subsurface, so switching weight also changes diffuse lobe contribution; this is an isolation control, not an exact physical layer subtraction.

## Actual results, visual comparison, and decision

Four actual Cycles CPU renders: baseline-7 29.76s, control-7 17.65s, baseline-30 24.95s, control-30 29.70s (total 102.06s actual render time). Both complete raw PNG pairs were visually viewed without retouching on 2026-12-25. Source core/rest AOV arrays are byte exact in each matched pair, and other checked geometry/light/material signatures are exact. Core pixel coverage >.995 is 95,526 and 92,477; actual input .18 (roundoff <6e-8) becomes 0 to .000894 on these pixels (remaining values represent tiny partial boundary mix, not a nonzero core design).

The control appears slightly brighter and markedly less grainy in both views. The cheek, forehead, nose ridge and lower lip remain unnaturally uniform and softly sculpted, arguably smoother/waxier because sample variance is reduced. Compared conceptually to the real author Fig. 1 and Fig. 3 photos, there is no regained fine anatomical/skin coloration, pore-level differentiation or natural expressive structure. The different individuals and lighting rule out a pixel-by-pixel real-image match or an independent artistic pass score. The output still reads more as rendered mannequin than person to this observer. Nothing here supports adoption of SSS-off.

| actual mean linear pass luminance | baseline 7 | control 7 | baseline 30 | control 30 |
| --- | ---: | ---: | ---: | ---: |
| Combined | .04843225 | .04907579 (+1.329%) | .05217245 | .05308941 (+1.758%) |
| Diffuse+SSS | .03090971 | .03155082 (+2.074%) | .03581870 | .03673637 (+2.562%) |
| Glossy | .01752255 | .01752496 (+.0138%) | .01635375 | .01635304 (-.00436%) |

Actual ungraded linear RGB MAE/RMSE: 7 degrees .00334360/.00518026, 30 degrees .00368954/.00561927. Max single channel difference .078292 and .108679, respectively (includes path noise). The near identical Glossy pass means support a relatively isolated change in the diffuse/SSS partition, not preservation of individual light paths or a physical skin model.

Actual normalized RMS difference of Combined channel luminance between pixels whose source-rest spacing falls in each band:

| mm | baseline 7 | control 7 | baseline 30 | control 30 |
| --- | ---: | ---: | ---: | ---: |
| .12–.45 | .135272 | .069275 | .132010 | .060874 |
| .45–1.2 | .150009 | .094201 | .161266 | .110551 |
| 1.2–3 | .189359 | .148877 | .191212 | .150823 |
| 3–6 | .296641 | .272053 | .286799 | .260796 |

Removing SSS drastically reduces the small-distance variance rather than restoring anatomical information. These are noisy 16spp rendering statistics, **not** true microstructure contrast or a measured human optical transport kernel. Side-by-side image observation is decisive for the limited diagnostic: the appearance problem clearly persists even without nearly all core SSS weight, so that component is not a sufficient explanation. No attempt to infer a new optimal scattering weight or shrink the skin scattering length was made.

Worst remaining limitations:
1. Uniform macro skin shape/underlying albedo and lack of identifiable spatial anatomical skin features persist; the SSS-off control does not look more like the captured real reference.
2. The renderer approximates skin as one Principled diffuse/SSS layer with regional roughness and uniform base color. Real measured layered color/transmission and surface variation are not identified; no valid new material model follows from this diagnostic.
3. Static macro shape and read-only authored .2 edge strain do not establish dynamic wrinkles or natural expression timing. Real full-resolution motion/skin measurement and high-spp noise-separated validation are unproven.

**HOLD (diagnostic only).** Keep the original current skin and all other existing geometry, lighting and material behavior. This controlled investigation took approximately ten minutes including primary references, source/visual review, CPU rendering and exact readback. No cost, no main or PR. Do not repeat roughness/normal/amplitude tuning or disable scattering to make a uniformly smooth face. A future candidate requires identifiable regional multilayer reflectance and real spatial detail grounded in original authorized material data, plus natural expression-related tissue motion. This experiment does not supply them.

## Reproduce privately

Use the exact prior private authorized local GNM source, fixed actor open-eye base, and prior portrait fixture/mask sources. Their Git blob IDs are pinned in the new script. No network in this tool or data upload; the generated raw PNG/EXR files stay private. For an exact b33712c8 checkout omit lighting/scene archive overrides.
```sh
blender -b -t 2 --python-exit-code 1 --python tools/measure_skin_sss_isolation.py -- --runtime R --weights W --asset-dir A --render-base B --out OUTPUT --fixture-probe PREVIOUS_PORTRAIT_SOURCE --mask-probe PREVIOUS_FACE_MASK_SOURCE
```
