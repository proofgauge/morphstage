# Fixed-scene facial exposure and virtual gray-card calibration — measured, art HOLD

**HOLD, no integration.** 2026-12-25. The previous material-only test `116043c405bd0891671249dc9ce480585b92c21e` rejected radial roughness .48→.60, but proved the actual pigment input reached the image and the old facial lighting had substantial scene-linear HDR. This study tests exactly one independently gray-derived exposure for the same unchanged actor and lighting, **not** a new material, contrast curve, geometry, or a post-hoc artistic exposure search. The prior 96/96 strict finite facial skin contact HOLD and all scalp/root/face shape restrictions remain.

## Real references and why calibration is separate from appearance

All read 2026-12-25:
- Kodak's [How to Use a Gray Card](https://www.kodak.com/en/motion/page/gray-card/) gives neutral gray 18% reflectance and black/white reference 3%/90%. It recommends metering close to the subject's key-light condition, with card orientation considered. [Kodak Cinematographer guide](https://www.kodak.com/en/motion/page/for-the-cinematographer/) recommends a sufficiently large reference in the image. These are real manufacturer reference reflectances; not every photographed human has an 18% albedo.
- He et al., *Development of an image-based measurement system for human facial skin colour*, Color Research & Application, 2021, DOI [10.1002/col.22737](https://onlinelibrary.wiley.com/doi/10.1002/col.22737); [author archive full article](https://eprints.whiterose.ac.uk/id/eprint/178851/). Primary 60-person face study, RAW and JPG under controlled illumination, color charts imaged at the same physical face position, actual skin measured by spectrophotometer at five locations (forehead, both cheekbones, nose and chin; 300 values). This is why a calibration reference is spatially fixed and skin's regional colour remains independently evaluated. The study is not a universal facial RGB target, nor a clinical judgment about the simulated actor.
- Stephen et al., *Facial Skin Coloration Affects Perceived Health of Human Faces*, 2009, [primary methods](https://link.springer.com/article/10.1007/s10764-009-9380-z). 51 living participants, controlled D65 source, Munsell neutral surroundings and 24-patch calibration (reported mean ΔE2.44). Their cue was controlled calibrated representation; we do not adopt the study's aesthetic/health-preference results, manipulate demographic appearance, or assert a numeric colour match. The actual figure image endpoint was not accessible; no photo-inspection claim for that source.
- Cooksey, Allen and Tsai, *Reference Data Set of Human Skin Reflectance*, NIST 2017 [paper and physical measurement method](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=922388), [dataset record](https://www.nist.gov/publications/reference-data-set-human-skin-reflectance). One hundred traceable spectral reflectance measurements, 250–2500 nm; actual subjects' inner forearms selected to reduce hair and sun damage effects, 8°/hemispherical integrating sphere, not facial-camera radiance. The authors explicitly describe variability. No replacement of scene-linear render radiance with this reflectance, no inferred actor skin ethnicity or calibrating skin to fixed brightness.
- *Polarization properties and Umov effect of human hair*, Scientific Reports 2023 [primary study](https://www.nature.com/articles/s41598-023-50457-x), [open article](https://pmc.ncbi.nlm.nih.gov/articles/PMC10764807/), including actual human hair samples and outdoor people. Reported dark hair lower albedo and higher polarization in measurement geometry. In one example living subject's black hair under sky DoLP ~0.39, not a reflectance value. Strong specular highlights can coexist with dark pigment. The reference is not a direct mapping from hair material colour to this portrait exposure. Prior direct real-person references [Janif et al. same man's beard progression](https://cdn.ncbi.nlm.nih.gov/pmc/blobs/3087/4013690/ef88dda2a5aa/rsbl20130958-g1.jpg) and [Gupta et al. clinical eyebrow photograph](https://cdn.ncbi.nlm.nih.gov/pmc/blobs/c3e4/5561712/f29351eacfbc/JCAS-10-66-g001.jpg) previously visually reviewed; no photo/model copied or uploaded.
- [Blender 4.3 scene colour management](https://docs.blender.org/manual/en/4.3/render/color_management.html), including scene-linear OpenEXR, display mapping, exposure multiplier, AgX highlight treatment. Image display transfer is not physical material reflectance.

## The one virtual calibration contract, before looking at the result

Fixed exact prior short B native face scene, authentic GNM Body4.0 formal pack body.bin SHA-256 `562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf`, official groups source NPZ SHA-256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`, same 21 source masks and 52 pinned PR18 relevant source files, e07 shared refresh and same original geometry/material. All 7,342 real native85 curves, root/source/radius/ID hashes and object/Curves/refresh/material identities; all non-target body, eye, cornea, teeth, tongue, old legacy scalp and upper/lower garment mesh arrays and identities checked. Original actor materials' input/link/node signature and identities verified before temporary AOV and after restoration. No surface graph path changed, no hair material variation, no shadow or highlight tricks, no body/eye/garment material or shape modification.

Same lights (50W and 18W area lights at exact original positions/areas, warm and cool tints) and world, same camera front/oblique, CPU Cycles16 samples, seed2718, 640×640, no denoise, original AgX, gamma1. The actor's visible RGB PNG for both views exactly reproduces previous parent (all actual 640x640 RGB pixels, max code difference0). Raw EXR floating RGBA arrays **also bit-identical** to prior full fixed baseline in both poses (front `1cdfb8abee884cb847452d43fb98f96f9c737239fefe8b9f79e16bdaaeb54bb8`, oblique `43cdbc2f9ceb52b38fee6cb367ba20ca3a0836d563c41b83ba67208f742132da`), independently read. File container SHA can differ from pixel data. Added diagnostic shader AOV outputs only, not connected to surface, to measure actual native-face regions, skin, eye/cornea, legacy scalp and visible garments.

A temporary ideal diffuse Lambertian plane (our 90×90 mm virtual equivalent, not a physical calibrated card) located at exact face center used for the prior portrait (Blender world [0.0004342, −0.1248317, 1.6814563] m) with normal [0,−1,0], projected area 17.365% of frame; central 64×64 pixels measured. All original actor render objects temporarily hidden **only** for the reference-plane render, then restored/plane removed. This isolates incident light on that point/plane; it does not reproduce every curved face normal, self-shadow, interreflection, or general portrait exposure. The reference material Diffuse BSDF roughness0 with reflectance neutral RGB equal to .03/.18/.90 in same location and orientation (3 actual reference frames, not three candidate settings). No change to lights, camera, sample budget, or actor materials. Reference median scene-linear Y and channel values, no image curves or clipping.

Our explicit engineering calibration **one scalar only**: set (E=\log_2(0.18/Y_{gray})). This establishes a scene-linear mid-gray convention; not the Kodak camera metering calibration equation, not ISO/exposure compensation in a real camera, not measured absolute reflectance of the face, not a white balance (warm/cool light mix preserved). First require 3%/18% and 90%/18% measured ratios within 0.5% of the physical ratio. Apply E only in AgX display export of same actor linear files; no new scene render with E, no curves, clamping, saturation, gamma, paint or manual location-dependent edits.

## Actual virtual reference — quantitative calibration PASS, portrait art still TBD

| Reflected fraction | measured raw scene-linear Y median (original EV0) | exposure-scaled linear Y | calibrated AgX encoded Y' median |
|---|---:|---:|---:|
| 3% | 0.96227195 | 0.0300000034 | 0.16442275 |
| 18% | 5.77363104 | 0.1800000000 | 0.45937415 |
| 90% | 28.86815724 | 0.9000000642 | 0.75657968 |

Linearity errors vs physical target ratios1.143e−7 and7.135e−8; each actual reflectance response proportional in this ideal planar virtual setup. Median gray linear RGB [5.862858,5.765738,5.592196], not white-balanced. Uncorrected gray reference visibly looked white. Sole calculated exposure **−5.003410 EV**, factor0.0311762215, meaning the original incident illumination yielded a ~32.08× brighter gray readback than our mid-gray convention, with no statement about real-world lux. Reference exports use exact same existing raw EXR arrays, no rerender; calibrated black, gray, white all directly visually inspected, clear separation, no channel >=254/255 or all channels <=1/255 within reference mid-card ROI. Highlights not deliberately flattened.

## Actor exposure-only comparison

Actual same-buffer EXR display save 0EV and calibrated EV; raw float32 pixel hashes identical before/after each export. Use same display-export route for both, not an encoding difference. Raw (Y=.2126R+.7152G+.0722B); reported exposure-scaled Y is a scalar analytical rescale, **not a change to renderer radiance or material reflectance**. Encoded display (Y') is the same weighted sum of 8-bit display codes normalized [0,1], not physical luminance. AOV facial and other region coverage>=.5, skin>=.9 excluding face/other coverage; eye includes cornea, not separate sclera and iris. Quantiles and threshold counts exact from actual measured pixels. No garment coverage at .5 in front crop, oblique 1429 pixels; whole garment geometry and material preserved even where not visible.

| region, front view | matched pixels | original raw Y median → scaled | display Y' median original→calibrated |
|---|---:|---:|---:|
| brows | 915 | 2.5610→0.07984 | .8701→.2905 |
| jaw | 9470 | .7690→.02397 | .7272→.1383 |
| moustache | 555 | 1.8881→.05886 | .8365→.2412 |
| skin | 224770 | 1.1918→.03716 | .7734→.1762 |
| eyes incl. cornea | 2885 | 2.4556→.07656 | .8701→.2888 |
| legacy scalp | 66364 | .3909→.01219 | .6181→.0848 |

| region, oblique | matched pixels | raw Y median→scaled | display Y' median original→calibrated |
|---|---:|---:|---:|
| brows | 867 | 2.6237→.08180 | .8713→.2942 |
| jaw | 4446 | .6368→.01985 | .6971→.1204 |
| moustache | 456 | 1.6894→.05267 | .8245→.2253 |
| skin | 197825 | 1.0237→.03191 | .7565→.1611 |
| eyes incl. cornea | 2263 | 2.5100→.07825 | .8722→.2927 |
| legacy scalp | 29647 | .4646→.01448 | .6495→.0966 |
| visible garments | 1429 | .04993→.00156 | .2172→.00673 |

Global exposure scales same raw rays; eyebrow/cheek/jaw relative brightness **does not change**. Fixed near-skin comparator front eyebrow hair/skin median Y ratio1.304740, jaw1.198872, moustache .937946, all mathematically identical under scalar exposure. Oblique ratios1.267976/1.059025/.892930 similarly invariant. Absolute grey/white shafts get darker, but the basic failure of hair-brighter-than-skin remains for brow and jaw.

No highlights artificially removed: near-white display fraction (any channel≥254/255) in eye front .9012% and oblique2.0769% falls to0; p99−p95 encoded Y' in eyes expands .03179→.10904 and .02044→.10082. Forehead/face skin as region front p99−p95 .01402→.02771, oblique .01822→.04064; brow and jaw similar wider high percentile separation. AgX uses original tone mapping; no data values deleted/clipped to erase white hair. But increased near-black display pixels (all channels≤1/255) in eye front0→7.556%, oblique .0884→8.705%, legacy scalp front3.051→11.160%, visible oblique garment2.449→41.078%, indicates severe loss of low-level detail at this single calibration point. Skin front near-black .222→.743%. These are visual encoded shadow thresholds, not proof that the underlying HDR scene-linear values were lost. No arbitrary additional exposure to rescue them.

## Visual diagnosis and decision

Both matching front and oblique actor pairs directly inspected: original extremely pale apparent skin, obvious white reflective eyebrow/hair/jaw and bright eyes. Gray-calibrated portrait preserves colour variation better and reduces high-end glare, but is too dark overall for this specific close-up; large eye/garment/legacy hair shadow losses and grey hair streaks still bright relative to skin. Apparent dark skin alone is **not** a flaw; poor contrast/texture, shadow information and pale shaft-relative-to-near-skin are. Oblique cheeks/jaw boundaries and uniform face geometry still unnatural, legacy scalp cards obvious. Doesn't match strong natural dark hair and facial shading in previously reviewed real-person photos. The calibrated gray-card output itself is valid and demonstrates the incident light problem. Requiring all actors to use this exposure in production would be unjustified because the reference plane and actual curved skin/materials differ. **Calibration PASS; exposure-only global portrait HOLD, no integration.** Further lighting/material work must be separate and based on measured light/shadow/controlled real-person references; no second EV tuned here. No art reviewer score; old finite 96/96 HOLD unaffected.

Worst remaining problems: (1) physical skin contact and unnatural individual tuft/eyebrow coverage; (2) bright shaft relative to adjacent skin despite normalized exposure and simultaneous dark detail loss; (3) unnatural eye shading/legacy card pieces, waxy/noisy face due unchanged geometry/materials and lighting. 

## CPU time and preservation

Blender4.3.2 CPU fixed two threads. Actual measured rendering+readback process CPU / wall seconds: reference3%=5.279/3.183, 18%=7.365/4.192, 90%=5.065/2.798; front actor70.977/36.572, oblique64.821/33.062. Main measured stage after initial actor lock (includes reference, both actor renders, output exports and verification): process CPU160.183s / wall85.822s. Independent calibrated reference display exports CPU0.919s / wall0.920s. Actor display-only exports total CPU approx1.782s/wall1.352s; no per-view rerender for calibrated EV. Overall task development/map setup total not measured, no estimate. Actual main and reference export exit0; final restoration matches all actor geometry/material signatures/input parameters/native geometry bits and visibility flags. Temporary compositor setup isolated in process; no scene production file saved.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 blender -b -t 2 --factory-startup --python-exit-code 1 --python tests/diagnose_native_facial_gray_calibration.py -- FORMAL_PACK OFFICIAL_LOCAL_WEIGHTS PRIVATE_OUTPUT > PRIVATE_OUTPUT/run.log
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/export_native_facial_gray_reference_display.py -- PRIVATE_OUTPUT
```

Existing authorized pack/weight hashes only, no raw asset/photo/image transfer or packages. [Scalar evidence](native-facial-gray-calibration-evidence.json) contains all actual regional quantiles, exact source geometry hashes, calibration arithmetic, all local image/EXR hashes and time. Branch research only. No main/PR18 modification and no charge.
