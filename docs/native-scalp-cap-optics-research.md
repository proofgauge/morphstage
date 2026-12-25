# Native short scalp: separate root layout, ray coverage and sheen (HOLD)

2026-12-25. This is a **rejected optical-only research comparison**.
It does not retry the previously rejected temporal direction candidate
(`6e2fb2fb3a97c7c7edb92889c03ef0dc320d0cec`) or move, delete, rebind,
shorten or thin any shaft. The follicular opening/contact HOLD remains
independent. Main and PR18 are not changed by this work, production imports
are unchanged, and no dependencies, external image copies, or raw source
geometry/render files are distributed.

## Primary evidence studied

Read and directly viewed on 2026-12-25:

- Wei, Ofek, Quan, Shum (2005), [paper fig.3 p.4](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/hair05.pdf#page=4).
  The two photographs in the left column are actual original photographs
  of the same short-haired man, lateral and rear-oblique; the other
  columns are reconstructions. The hairline has region-specific
  irregularity, the ear outline separates visible skin from grouped hair,
  and the reflected light follows separate natural hair groups. It is not
  a uniformly dense cap lit as one glossy shell.
- Paris et al. (2008), [paper fig.1(c) p.1](https://people.csail.mit.edu/sparis/publi/2008/siggraphHair/Paris08_Hair_Photobooth_low.pdf#page=1).
  The held-out original photograph shows separate short-hair highlights,
  not the surrounding reconstructed images.
- Wortmann, Schulze zur Wiesche and Bierbaum (2003), [J Cosmet Sci 54:
  301–316, original PDF](https://pure.manchester.ac.uk/ws/files/46274231/2003_FJW_Hair_Shine_1_JSC.pdf).
  Viewed SEM Fig.3 (p.304) and read Table I (pp.309–310). At incidence
  40° relative to shaft normal, the group's 12 dark-hair readings at
  1 cm from the root give mean primary reflection FWHM 10.3°, and mean
  cuticle angle 2.13°. The paper sampled specific volunteers, so these are
  a narrow experimental scale, not a universal value or a distribution
  of every scalp's hairs. Their confidence intervals describe mean
  uncertainty, not individual fiber heterogeneity.
- Chiang, Bitterli, Tappan and Burley (2016), [original paper, section
  4.1 and 4.2](https://benedikt-bitterli.me/pchfm/pchfm.pdf#page=5).
  Longitudinal roughness affects highlight width; azimuthal effects and
  absorption affect volume color and softness. The model's isolated
  primary lobe is not the complete experimental photogoniometer.
- [Blender 4.3 Principled Hair manual](https://docs.blender.org/manual/en/4.3/render/shader_nodes/shader/hair_principled.html)
  and [Cycles 4.3.2 closure setup](https://github.com/blender/blender/blob/v4.3.2/intern/cycles/kernel/svm/closure.h#L779-L792),
  [Chiang implementation](https://github.com/blender/blender/blob/v4.3.2/intern/cycles/kernel/closure/bsdf_principled_hair_chiang.h)
  blob `3b4183f7b025f2402c3feec6e7f4f82bdaa2eda2).
  Confirmed actual Blender node configuration and that its Coat input
  only remaps primary longitudinal roughness before the variance map.
  Existing random roughness, radial roughness, absorption/Color, cuticle
  angle and other lobes remain as before.

No photographed likeness, texture, measured individual root map or
other third-party asset has been copied.

## 1. Original root region (actual official native baseline)

Blender 4.3.2 CPU, PR18 exact original hair source from
`34852fe00aba4349f7dcf2271cda7858a62fae16`; 52 pinned unchanged source
files, including the previous verified guide/evaluator code, plus the
pinned PR18 GnmScene blob `464a90ba6375f4da631d6c55be86b56d72a9ee15`.
Original official local body.bin SHA-256
`562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf`
and source npz SHA-256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
At the fixed original athletic walk t0 pose, all 120,000 native curves
and 960,000 authored positions/radii read back; canonical max root
error .200844 µm. No direction candidate was used.

| Neutral source face region | Faces | Area cm² | Actual roots | Roots/cm² | Actual 8-knot median arc mm |
|---|---:|---:|---:|---:|---:|
| Entire cap | 4720 | 613.894 | 120000 | 195.473 | 32.693 |
| Original cap edge faces | 198 | 17.373 | 3382 | 194.666 | 14.384 |
| Other cap faces | 4522 | 596.521 | 116618 | 195.497 | 32.877 |
| Any ear-tagged vertex | 600 | 23.335 | 4555 | 195.200 | 25.273 |
| All three ear-tagged | 540 | 18.543 | 3618 | 195.112 | 23.930 |
| No ear-tagged vertex | 4120 | 590.559 | 115445 | 195.484 | 32.879 |

The edge region is defined by incidence-one undirected cap edges
(204 edges), not an arbitrary post-render mask. All 4,720 source
faces have roots. The density is essentially unchanged from boundary
to interior (<.43% difference); there is already a length taper,
but not a root-density taper. Ear geometry is populated at essentially
the same density as the non-ear cap. This distinguishes anatomical
root layout from appearance. Removing or reallocating these roots,
or introducing a density gradient, would require a separate explicitly
authorized root-layout research contract; neither was done here.
  
## 2. Actual projected native shaft/skin coverage, independent of shading

Same native object, same curve/radius geometry, fixed 90° profile and
145° rear oblique cameras. Actual Cycles ray-rendered 16-bit Raw RGB
diagnostic masks encode hair first-hit coverage R; visible original cap
triangles G; visible skin triangles whose three source vertices have
official ears tag B. A source triangle can have both G and B. All other
scene geometry still occludes but contributes zero mask color. Mask-off
temporarily hides the native object **only to count unobscured reference
area**, not as a proposed haircut. No diagnostic emission/painted lighting
enters the actual appearance renders.
  
| Actual pixel-equivalent coverage | Profile | Rear oblique |
|---|---:|---:|
| Hair projection | 35025.24 | 43168.99 |
| Visible cap, hair absent | 34264.88 | 39551.75 |
| Visible cap, original hair present | 2066.02 | 1090.14 |
| Cap occluded by original hair | 93.970% | 97.244% |
| Visible strict ear, absent | 3241.63 | 1954.25 |
| Visible strict ear, present | 2421.25 | 1252.13 |
| Strict ear occluded by original hair | 25.307% | 35.928% |

Both mask views contain all hair, no positive red on crop edges,
zero newly visible green/blue pixels with hair present, and R+G/R+B
mutual-exclusivity excess at most one 16-bit quantization step.
Fractional antialias pixel weights are measured, not nearest-color
segmentation. The ear mask excludes the ambiguous any-ear-but-not-all
source boundary faces. This is visible-area fraction for these two
views/pose, not a measurement of all possible viewers or biological
follicle prevalence. Direct viewing shows jagged cap edge and cap/ear
overlap even in mask-off. This is a structural source problem.
  
## 3. One actual optical material candidate

No curve direction, density, binding, control position or radius edit.
The original node uses Chiang/Direct Coloring, roughness .38,
radial roughness .48, random roughness .12, default cuticle offset 2°,
Coat 0. Invert the Chiang longitudinal M-only width at measured 40°
incidence, using the published variance map and numerical half-height
of the relative lobe. This derives primary beta .094801946 and Coat
.75052119484 (actual float32 .750521183), model width 10.3° instead
of 64.946° at the old nominal beta. Retained existing per-fiber random
roughness implies model primary widths 8.95–11.68° across its nominal
factor range. This is an isolated model-width proxy, not a full optical
validation of real fibers; there was no render-driven parameter fitting
and no change to the other optical lobes or authored color. Do not infer
a patient's fiber angle distribution from this numeric model. 
  
Same full 120k actual native object/data/modifier pointers and all
960,000 positions/radii bit-identical. All other shader inputs and the
linear authored color #1e1510 are exactly unchanged; existing color
setter #785332 then return to original succeeds with Coat stable.
All old local guide/radius/arc gates pass but are not a finite-contact
proof.
  
Separate fixed 16-strand sample, same original real source and actual
Blender 85 evaluated centers/radii before/after, same object identity
and actual point/radius bits. Hardened strict triangle finite-radius
and root/centerline comparisons are exactly invariant, including
per-row scalar results: 13/16 HOLD, 15 definite radius overlap spans,
0 uncertain radius spans, 9 source-root-status HOLD, 0 eye/oral non-safe
spans. Max canonical root error .120441 µm; full geometry had already
retained every root/point/radius bit. Thus no physical improvement and
no new physical relaxation. **13/16 remain HOLD.** This is not a
full 120k continuous-contact test. Prior full guide 4-frame negative
evidence remains valid for unchanged geometry; no new motion solve.
  
## 4. Actual optical image comparison, separated from projection

Original fixed two-angle views and lighting/Cycles path tracer, original
geometry and color, 900×900 virtual image with same 522×486 head crop,
16 samples, no denoising, 8-bit graded appearance PNGs. Old seeds 47/48
in both angles establish a repeat noise level; the one material candidate
seed 47 in both angles. Raw masks described separately use 8 samples.
All ten local images actually completed; no image copies distributed.
  
Display-referred luminance (decoded display RGB after unchanged grade)
is not radiometric scattering. Use unchanged solid-hair condition
R≥.95 at **every** pixel of each tile. Quantified spatial tile mean
luminance, not a subjective claim of separated visible fibers:

| 8×8 tile result | Profile | Rear |
|---|---:|---:|
| Fully covered tiles | 105 | 57 |
| old 47/48 coefficient of variation | .815/.811 | .709/.711 |
| candidate 47 coefficient of variation | 1.205 | .998 |
| baseline repeat RMS of tile means | .003402 | .002210 |
| candidate pair RMS of tile means | .031304 | .007413 |
| RMS effect / baseline repeat | 9.20× | 3.35× |

This demonstrates a spatial brightness change above the measured
baseline repeat level. It does not certify the candidate's own
repeatability or attribute changes specifically to separate hair bundles.
The candidate was not rendered again at another seed after visual
failure. At the same unchanged solid-mask gate 16-pixel tiles gave 2/1
valid and 32-pixel tiles 0/0: explicit HOLD, no extrapolation. The initial
analysis stopped on this insufficiency; final reporting retained the same
threshold and returns a HOLD for insufficient scales instead of dropping
the valid 8-pixel data. No geometric or shading edit in that reporting fix.
  
Directly inspected both original and candidate profiles and rear oblique,
as well as the diagnostic geometry masks. The old optical appearance
resembles dense fleece or a rounded cap. The narrower calibrated
primary highlight makes one strong, nearly contiguous vertical band on
the profile and a shiny ring toward the rear; it emphasizes the same
uniform rounded geometry and ear-root tuft. It has a wet/plastic
impression, not the separate naturally irregular hair group highlights
in the real photographs. The hairline and ear boundaries remain the
same. The candidate is **visually rejected** and not adopted.

Most consequential faults:
1. Root population is nearly uniform at cap boundary and even ear surface,
   and the visible cap is >93% covered by hair; optical inputs cannot
   solve this anatomical coverage problem.
2. Strict finite radius/source-root HOLD including true proximal contact
   remains unchanged; no geometric/motion improvement.
3. A physically motivated narrower first highlight creates a strong
   contiguous shell-like sheen, not convincing differentiated groups.

Actual partial timing: nine of ten render durations captured, total
178.75 s; the baseline47 profile per-render timing was truncated in
the first tool log and the full combined wall-clock time was not
recorded. All final Blender and numeric diagnostic processes exited 0.
The supplied scalar evidence includes SHA-256 for every private PNG,
no raw pixels/mesh/weights. No paid dependency or network activity in code.

Reproduce from this isolated research commit using the authorized
verified local official asset layout (`FORMAL_PACK` at
`ROOT/assets/gnm`, official npz at the scratch parent sibling
`morphstage-official-gnm/gnm_body.npz`):

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/audit_native_cap_optics_contact.py -- FORMAL_PACK
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 blender -b -t 2 --factory-startup --python-exit-code 1 --python tests/render_native_cap_optics_research.py -- FORMAL_PACK PRIVATE_OUTPUT
python tests/analyze_native_cap_optics.py PRIVATE_OUTPUT
```

Diagnostic completion is not acceptance. Preserve the original and all
prior HOLDs; do not import this change into production or PR18.
