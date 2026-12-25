# Native facial white-line colour diagnosis — material candidate HOLD

**Reject the additional material candidate; preserve the evidence.** 2026-12-25. Parent `496f303042926bf24dd62bc63be8b7bafecfba29` retains the unchanged short facial anatomy/lifecycle diagnostic and its **96/96 actual skin finite-contact HOLD**, not a render-quality or production pass. This is exactly one material variation plus independently controlled pigment/display diagnostics. No changes to root allocation, authored length, radius, count, curves, geometry, old contact gates, official assets, head/scalp research or production. No new dependency, paid service or raw-image upload.

## Source mechanism and chosen one candidate

Official sources read 2026-12-25:
- [Blender 4.3 Principled Hair BSDF](https://docs.blender.org/manual/ko/4.3/render/shader_nodes/shader/hair_principled.html) (official alternative language site) describes direct colouring, roughness, radial roughness and default keratin IOR. [Source v4.3.2 node declaration](https://github.com/blender/blender/blob/v4.3.2/source/blender/nodes/shader/nodes/node_shader_bsdf_hair_principled.cc), exact blob `223198ca75981f0f7efc2b610f5ad34f20a4ae2a`, confirms default Chiang and the Color input's Direct Coloring mode. Its Huang reflection scale is intended to stay 1 for physical correctness; no R-lobe attenuation, IOR manipulation or matte diffuse substitution is used.
- [Cycles v4.3.2 Chiang implementation](https://github.com/blender/blender/blob/v4.3.2/intern/cycles/kernel/closure/bsdf_principled_hair_chiang.h), exact blob `3b4183f7b025f2402c3feec6e7f4f82bdaa2eda2`. Attenuation R uses Fresnel scalar independently of pigment transmission, while TT/TRT carry absorption. At original IOR1.55 normal-incidence Fresnel is ~0.04652 (grazing is not equal to that). Darker pigment therefore cannot remove physical specular reflection. Original model from [Chiang et al. 2016](https://www.disneyanimation.com/publications/a-practical-and-controllable-hair-and-fur-model-for-production-path-tracing/) is energy-conserving and has intuitive colour mapping, not a guarantee of display colour matching regardless of lighting.
- [Studies of light scattering from ethnic hair fibers, 2004, PMID15037920](https://pubmed.ncbi.nlm.nih.gov/15037920/) and [Marschner et al. 2003](https://www.cs.cornell.edu/~srm/publications/SG03-hair-abstract.html), primary measured human fibres. The former relates broadening of specular peak to lower luster; optical scattering includes colour-independent surface and pigment-bearing interior components. These studies are **not calibrated measurements of this actor's eyebrow/beard cuticle**, so the numerical candidate is ours, not a medical/ethnic roughness value.
- [Blender 4.3 colour management](https://docs.blender.org/manual/en/4.3/render/color_management.html) and [4.3 Cycles passes](https://docs.blender.org/manual/en/4.3/render/layers/passes.html), [AOV Output](https://docs.blender.org/manual/en/4.3/render/shader_nodes/output/aov.html). Scene-linear EXR and display PNG are distinct. AgX compresses/desaturates highly exposed colours. Glossy Direct/Indirect and Colour pass composition is a Cycles labelled-path diagnostic, **not an exact Chiang single-R-lobe decomposition**.

Existing actual shader CHIANG/COLOR, original Roughness=.38, Radial Roughness=.48, IOR=1.55, Coat=0, Random Roughness=.12; Random Color socket unavailable in direct-colour mode. Actual output's Surface link, active mode, unlinked input, native evaluated material slot and same original material pointer verified. One candidate: set only Radial Roughness=.60, everything else unchanged, including actual requested colour. In official Chiang nominal azimuth scale mapping, formula (s=(.265r+1.194r^2+5.372r^{22})\sqrt{\pi/8}), .48→.60 changes s .252103→.369045 (1.46387×). This is one valid shader test of peak broadening, not a measured anatomical parameter. Direct-colour internal absorption parameterization is roughness-dependent, so this is **one input change**, not an isolated optical R-only intervention. No second candidate after failure.

## Reproducible fixed actual scene

Authentic formal GNM verified body.bin SHA256 `562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf`, source NPZ SHA256 `262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`, 21 official group masks, 52 unchanged pinned PR18 source/schema files, shared e07 scoped lifecycle. Same parent short B pose, all 7342 native face strands at full density; brows6mm jaw4mm moustache4mm, source colours `#694B36`, `#614531`, `#51371E`. Old legacy scalp remains visible unchanged. Actual native 85-point positions/radii, control knots, root/source ID/barycentric hashes, object/Curves/material/modifier/binding identities, 8 non-target mesh geometry/identity remain exact on each material/colour state and at restoration. Maximum canonical material root error ~.18μm; this is not exact source-plane incidence. No new contact check or relaxation; previous fixed 96/96 HOLD persists.

Same parent camera rig and actual light powers/positions/sizes, 640×640 CPU Cycles16 samples, seed2718, no denoise, AgX exposure0/gamma1, front and oblique. Baseline both views reproduce the previous parent PNG **all visible RGB pixel values exactly** (both max/mean error0, fraction1.0), despite PNG metadata/encoding differences. Fixed rendering AOVs only add diagnostic unlinked output variables to the existing surface nodes; their RGB values label brow/jaw/moustache coverage, and separate skin coverage. Output compositor links the original Image to Composite without edits and writes float32 linear Combined, coverage AOVs, Cycles glossy and transmission passes as separate EXRs. No replacement of visible hair materials by emissive mask or geometry modification. The actual AOV coverage arrays across all paired images are bitwise equal in measured channels (maximum absolute difference0). Existing material and diagnostic marker state restored; compositor pass setup is isolated to the temporary research process, no .blend/runtime persisted.

A/B palette control uses the **prior A colours only** (`#442200`, `#332211`, `#221100`) on the exact B geometry under each of the two materials. This is a color-causality control, not a proposed change to the user palette and not a second material candidate. Two full material pair views, one dark-palette control per material in front = six actual renders. Registry optional inactive Random Color socket readback was corrected before actual rendering, no parameter tuning.

## Causal evidence — original white/reflection problem is not a missing colour parameter

AOV coverage>=.50 matched front pixels, n=915 brow/9470 jaw/555 moustache. Scene-linear (Y=.2126R+.7152G+.0722B). Display (Y') is the same weighted sum of **encoded PNG code values**, not physical luminance. Chroma is ((\max RGB-\min RGB)/\max RGB), descriptive in each encoding, not a colourimetric metric invariant across transforms. Nearby skin from fixed 2–8 pixel neighbourhood, skin coverage>=.9, no face coverage<.01. AOV exact across control.

| Region | original B → darker A actual linear Y median | display Y' median | pixels linear Y>1 B→A | B median nearby-skin linear Y |
|---|---:|---:|---:|---:|
| brow | 2.5610→1.7990 | .87125→.83001 | .9596→.8612 | 1.9628 |
| jaw | .7690→.5242 | .72894→.66520 | .3384→.1240 | .6414 |
| moustache | 1.8881→1.2659 | .83851→.79200 | .9802→.7441 | 2.0130 |

The requested pigment values demonstrably change actual output at the same roots/camera/lighting, not merely the node's input. However under the original palette the median brow and jaw pixels are brighter than neighbouring skin (linear ratios1.305/1.199), most eyebrow/moustache pixels lie above 1 scene-linear even with darker palette, and display compresses visibly. Initial brow/moustache linear chroma medians .6936/.7248 vs encoded display .1172/.1472. Renderer pass reconstruction median glossy contribution / Combined linear Y ratios .789/.905/.754; these are broad path-labelled measures, not unique physical R energy. Transmission-labelled ratio median zero is not proof that the internal TT/TRT mechanisms are absent; renderer labels can combine closure contributions. Combined with the known pigment-independent surface R term, this is evidence of strong reflected radiance plus display compression, not evidence of a broken colour binding nor proof of a single exact R fraction.

Independent display-only causal check: apply standard AgX exposure 0 and −2 stops to the **same pre-existing raw front EXR** (linear pixels SHA256 `1cdfb8abee884cb847452d43fb98f96f9c737239fefe8b9f79e16bdaaeb54bb8` unchanged after both exports). No re-render, no material change and no candidate. Exposure0 file export differs from original compositor PNG by at most2 8-bit codes (mean .515 codes), so use the identical-export pipeline comparison only.

| Same-buffer direct display check | Y' median 0→−2 EV | display chroma median 0→−2 EV |
|---|---:|---:|
| brow | .8701→.6958 | .1167→.2315 |
| jaw | .7272→.4664 | .1627→.3235 |
| mustache | .8365→.6398 | .1478→.2947 |

The visual −2EV diagnostic shows a substantially darker skin/face, greater retained colour contrast, yet pale/white-grey individual reflective lines remain visibly bright relative to the skin. Thus an exposure change alone cannot fix optical/material appearance either. This is the diagnostic distinction; do not integrate a dimmer scene as a material victory. The repeatable display-only script independently reproduced both PNG hashes and masked numerical values without re-render.

## One candidate result — reject

Declared numeric requirement before comparison: each nonempty region/view at coverage>=.25 must have both lower linear Y median and p90, no meaningful (>1%) coverage reduction; visual acceptance separately required. All coverage actually identical (max delta0). Actual original .48 radial roughness to candidate .60, original palette fixed:

| View/region | matched pixels | linear Y median old→candidate | linear Y p90 old→candidate |
|---|---:|---:|---:|
| front brows | 3765 | 2.3545→2.3255 | 3.5427→3.5023 |
| front jaw | 22089 | .7342→.7144 | 1.4229→1.3908 |
| front moustache | 2598 | 1.8289→**1.8333** | 2.7149→2.6948 |
| oblique brows | 3077 | 2.4455→**2.4497** | 3.6572→**3.8392** |
| oblique jaw | 16442 | .5711→.5529 | 1.2734→1.2648 |
| oblique moustache | 2007 | 1.9256→1.8683 | 2.8545→2.7576 |

At stricter .50 coverage, oblique brow p90 also worsens3.8923→4.0793. The dark-palette control remains causally responsive under candidate (front .25 linear medians brow2.3255→1.8113, jaw.7144→.5271, moustache1.8333→1.3862). Numerical condition **fails**, not an excuse to tweak a second candidate. All original shader values restored after the test and all 7342 actual native curves remain exact.

Direct individual inspection of both baseline/candidate front/oblique PNGs plus the two dark-palette controls: still clearly pale reflective facial hair, no convincing dark naturally distinct brow shape or varied beard coverage. Candidate only minor brightness differences, with the oblique brow even retaining concentrated glare. Earlier actual reference photos were directly inspected: [Gupta clinical photo of natural brow](https://cdn.ncbi.nlm.nih.gov/pmc/blobs/c3e4/5561712/f29351eacfbc/JCAS-10-66-g001.jpg) and [Janif et al. same person stubble progression](https://cdn.ncbi.nlm.nih.gov/pmc/blobs/3087/4013690/ef88dda2a5aa/rsbl20130958-g1.jpg). Real brow dark compact central ridge and real stubble regional dark/gradual coverage not matched. Unchanged geometric cutoff/legacy scalp-card artifacts are separate flaws. No independent art score, visual **FAIL**. Root/attachment and skin contact are not improved or reclassified; physical HOLD remains.

Three worst unresolved issues: (1) pale/white face-hair optical appearance despite correct pigment response; illumination/AgX compression plus strong glints demonstrated, no accepted physically grounded material fix; (2) hard face follicle contact and artificial brow/cheek directions/coverage from previous anatomy diagnosis; (3) weak hair visual detail/noisy light and unchanged legacy head card disruptions. Recorded six render times 32.55+30.39+46.24+52.52+39.18+43.08=243.96 seconds (includes EXR readback). Total development wall time not measured; no fabricated timeline. Actual completed main test and display-only repeat each exit0 (diagnostic success, not quality pass).

## Reproduce

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 blender -b -t 2 --factory-startup --python-exit-code 1 --python tests/diagnose_native_facial_material.py -- FORMAL_PACK OFFICIAL_WEIGHTS PRIVATE_OUTPUT > PRIVATE_LOG
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/diagnose_native_facial_display_exposure.py -- PRIVATE_OUTPUT
```

Actual authorized local folder contains the renders, float32/coverage passes and detailed log; no raw GNM assets or reference/derived pictures exported to repository. Full scalar actual renderer metrics, per-region hashes, image/pass hashes and controls in [native-facial-material-evidence.json](native-facial-material-evidence.json). No main/PR18 modification or claim of production/adoptable quality.
