# Static anatomical scalp-root transition research (2026-12-25)

**HOLD: preserve the anatomical/visual and root-following findings; do
not integrate this candidate.** One parent-authorized static placement
experiment, not a second temporal-direction or material attempt. Its
root-density improvement is real, but the unchanged old individual arc
and hardened finite-contact comparisons reject it. Earlier ear-direction,
primary-glint, ear-migration and micro-follicular-opening HOLDs remain
independent. No production import, main or PR18 change, raw model/weight
distribution, paid dependency, or network use by the code.

## Primary anatomy and density evidence, read on 2026-12-25

- Shapiro & Shapiro (2013), [*Hairline Design and Frontal Hairline
  Restoration*, original clinical article](https://shapiromedical.com/wp-content/uploads/2019/08/article_hairline-design.pdf#page=2).
  The authors directly observe normal frontal transition hairlines,
  describing the anterior 0.5–1 cm as gradual/irregular and a broader
  2–3 cm frontal region. The author's [actual non-transplanted
  hairline photograph, Fig.3 on original clinician site](https://shapiromedical.com/wp-content/uploads/2025/02/properties.jpg.webp)
  was directly viewed: thin intermittent fringe/gaps and a less
  uniform boundary than the existing GNM cap, with a more defined
  region behind it. This is original clinical observation and photo,
  not a measured individual 3D follicle map.
- Chang et al. (2023), [*Mapping the hair density, thickness, and volume
  in normal and androgenetic alopecia subjects with the digital
  microscope*, Tables 1–2](https://onlinelibrary.wiley.com/doi/full/10.1002/jvc2.86).
  Of the non-alopecic healthy volunteer controls 23 men were studied.
  Frontal 1 cm above the defined hairline (LF/MF/RF) 116.5/126.8/115.0
  shafts/cm², temporal 1 cm above each auricle apex 81.1/73.7,
  occipital 1 cm above the rear hairline 84.9, and the largest reported
  normal male mid-parietal value 138.6. We use ratios between these
  measurements, not their absolute densities or a claimed measured
  continuous field. The temporal measurement landmark is not the same
  as every point one cm inward on a modeled cap.
- Bao et al. (2018), [Study on Hair Distribution in Healthy Males for
  Hair Restoration Design](https://pubmed.ncbi.nlm.nih.gov/30277939/).
  The authors measured 1,000 healthy male subjects; anterior hairline
  and temporal region show different follicular-unit structures, with
  75.90% and 56.39% single-hair units respectively. This supports
  regional differences, not a numerical per-person follicle template.
  The original experiment intentionally does not create thin vellus
  hairs or new follicular-unit clustering because radius/count are
  fixed by the request.
- Wei et al. (2005), [Fig.3 p.4 actual same-person lateral/rear photographs](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/hair05.pdf#page=4):
  the short scalp hair follows a separate visible auricular outline.
  Previously directly inspected photos. Our exclusion specifies scalp
  hair, **not** a claim that every human external ear has no fine hair.

The source GNM official semantic groups are conservative anatomical
admission constraints for this character, not a precise biological
hairline scan. No source photograph/model was copied.

## One fixed static layout rule

Original PR18 source `34852fe00aba4349f7dcf2271cda7858a62fae16`,
official local body.bin SHA-256
`562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf`,
official npz weights SHA-256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`.
52 unchanged source files pinned for actual runtime and PR18 exact
GnmScene `464a90ba6375f4da631d6c55be86b56d72a9ee15`.
No previous rejected direction or Coat material is used.

Exclude every original source triangle which touches a binary official
ears or facial `hockey_mask` vertex. On this exact scalp the latter
intersection equals the official forehead region (136 faces, 2635
roots). The ear exclusion is 600 original faces, 4555 roots touching
ears, including 3618 on triangles with all three vertices ear-tagged.
Remove all such hair roots from these surfaces, not merely the all-ear
subset. Both excluded sets are disjoint. No new source faces added;
new cap derives solely from surviving original skin triangles.
  
Define nonnegative graph geodesic distance to the new cap boundary via
neutral source mesh edges. Our one explicitly fixed density field:
- Smoothstep from zero at the mathematical cap boundary across 10mm,
  with normal regional density ratios at the 10mm transition scale:
  frontal mean / parietal max = .861712; temporal mean / parietal max
  = .558442; rear / parietal max = .612554. Blend using the existing
  continuous neutral frontal/rear channels (not a new direction rule).
- Smoothstep from this relative value to 1 over 10–30mm. Normalize
  the summed area-weighted density to exactly 120,000 strands.
  Use symmetric three-point face quadrature of the interpolated graph
  distance field. This is an artistic/engineering density prior
  constrained by the cited measurements, not a medical density map.
- Allocate whole counts deterministically with error <2 against
  the **new weighted** target, retaining at least one root in every
  admitted source face (original representation requirement).
  Four faces have zero weighted requested target but keep one root,
  explicitly reported; no face is silently ignored.
- Preserve the maximum possible original source-face assignments given
  these fixed face counts. For overloaded faces, deterministic weighted
  hash selection favors deeper roots; move remaining IDs in hashed
  order to the deficits. All 120,000 ordered strand IDs, all numerical
  barycentric values (also of moved IDs) and all radii remain bit-exact.
  The 15,651 moved IDs change source face once at the neutral binding
  creation, not during animation. No original guide direction function,
  radii function, user color or nominal length control changed.
  Derive the normal/neighbor frame from the now-filtered cap topology
  using the original convention; consequently some guide geometry at
  surviving vertices can change and is measured, not assumed invariant.
  
Analytical density interpolation uses normalized copies of the existing
binary32 barycentric weights to avoid a convex-field overflow at
1+4.47e-8 (first diagnostic stopped on this). Actual stored weights,
source attachment and geometry remain exact original bits, not
normalized or lifted. The fixed field/targets were not tuned after
observing the results.

| Original / new static population | Result |
|---|---:|
| Original / new guides | 2463 / 2062 |
| Original / new cap faces | 4720 / 3984 |
| Original / new neutral area | 613.894 / 577.059 cm² |
| Original ear-touch / face-touch roots reassigned | 4555 / 2635 |
| Additional density-redistributed roots | 8461 |
| Same ordered source triangle and barycentric root | 104349 |
| Static source-changed roots | 15651 |
| New ear or face-source roots | 0 |
| Full ordered ID count | 120000 |
| Max weighted face count error | 1.0 |

The original unweighted uniform-area rule is deliberately not satisfied
by this authorized density research: max deviation 69.953 roots from
uniform, recorded independently as old uniform guard fail. The new
weighted allocation is not passed off as an old-stratification success.
The geometric/shape/finite physical gates are unchanged.

The actual assigned root densities in exact triangle area fractions
under the piecewise-linear graph distance (not centroid-binned faces):

| Distance inward | Source old valid roots/cm² | New roots/cm² |
|---|---:|---:|
| 0–2.5 mm | 197.315 | 10.464 |
| 2.5–5 mm | 193.971 | 52.476 |
| 5–10 mm | 194.097 | 126.502 |
| 10–20 mm | 196.387 | 171.172 |
| 20–30 mm | 195.207 | 215.139 |
| ≥30 mm | 195.493 | 230.721 |

Absolute interior density rises due to the specified complete count
and smaller supported area; not a claim of matching the measured
population's absolute density. Full ordered ID correspondence is
old ID → same ID, with changed-category/sample mapping and fixed
root-map SHA-256 in scalar evidence. No raw source mesh export.
The same binding hash
`db87c116de298bc05fbf53c211cd97ac27df579578eefc6028e19b092d43ecda`
was reproduced in the standalone, actual full native and actual
stratified diagnostic runs.

## Full actual native geometry and individual length guard

Original and candidate use length control .035 m and short_textured
profile, color #1e1510, original radius distribution and original
guide/child functions; each actual native object is read back at t0
with 120,000 curves and 960,000 stored points. All 104,349 retained
actual root bits match the original; all radius bits match across all
120,000. Color unchanged; previous rejected Coat still 0.
  
Old/new aggregate median control arc 32.693 → 33.381 mm. The aggregate
is insufficient to pass: the destination changes the original guide
position-dependent lengths. The already used .98–1.02 actual old/new
per-ID arc comparison is not loosened:
  
| Same-ID type | Arc-ratio failures | >12° new adjacent-control bend |
|---|---:|---:|
| 104349 retained | 7 | 1 |
| 4555 ear reassigned | 4388 | 1392 |
| 2635 face reassigned | 2629 | 1604 |
| 8461 density reassigned | 8140 | 2955 |
| Total | 15164 | 5952 |
  
Maximum old/new arc ratio 5.898 (face redistribution); moved root static
displacement can be as large as 200.158 mm around the prior/new scalp.
These are not physical motion displacements; a new static layout is
selected once. The existing style length parameter is not changed,
but individual length preservation is **not established** and is a
rejecting fault. Given new source target counts and old per-ID
length populations, any further length-compatible assignment or
geometry contract must be investigated separately; no second layout or
length retuning was attempted here.

## Actual complete new-root follow over four walking poses

Same candidate full native object/curve-data/modifier/material identity
at t=0,1/24,2/24,3/24. For each frame update the actual Blender skin
mesh to the pinned evaluated body and read back its vertices, as well
as native stored points/radii and actual native evaluated endpoints
through Blender Curve to Points COUNT=2. Both endpoints are exact
against real authored controls on this source: 240,000 evaluated
endpoints and 120,000 roots/frame, root radius bits exact, tip/tip-radius
error zero. Source face assignments/barycentric/IDs/radius fingerprint
stays fixed throughout.
  
| Pose | Max actual canonical root error µm | Root motion residual µm |
|---|---:|---:|
| 0 | .200844 | — |
| 1/24 | .198315 | .347780 |
| 2/24 | .202669 | .337667 |
| 3/24 | .200740 | .343532 |

Root displacement as large as 55.058 mm in the walking body motion;
the candidate root-follow residual is <.348 µm for all 120,000
roots, including all 15,651 statically reassigned roots. This is an
actual four-sampled-pose attachment proof, not the inter-frame
continuous contact or full trajectory simulation. No root floating
or physical source-plane tolerance change. Old guide/control radius
gates pass at all these full poses.

## Actual native85 finite contact, fixed stratified sample

Locked before physical comparison: six each from ears reassigned,
face reassigned, extra density reassigned, retained boundary (<10mm),
retained interior (≥30mm), and four previously fixed IDs; 34 unique
children × four poses = 136 strand-frames. Exact same radius bits
old/new, retained same source/root bits, actual per-child 85-point
evaluated position/radius, same old canonical 0.5 µm and hardened
continuous finite-radius/centerline contract, same root 2r boundary
and independent eye/oral tests. No wider root exception, no old gate
relaxation. All sampled local old control gates pass both.
  
| Strict actual measures | Original | Candidate |
|---|---:|---:|
| HOLD strand-frames | 133 | 136 |
| Definite radius spans | 148 | 140 |
| Uncertain radius spans | 0 | 0 |
| Source root status HOLD | 80 | 71 |
| Post-root centerline crossing spans | 0 | 0 |
| Eye/oral non-safe spans | 0 | 0 |
| Max attached local point step mm | 4.770 | .536 |
| Max attached local angular speed °/s | 1022.153 | 278.954 |

66 strand-frames individually worse, 80 fail unchanged actual 85-point
shape comparison. Two retained strata (24 strand-frames each) have
zero worse/shape failures in this sample, but their original strict
HOLDs remain. Moved ID 98985 at t0 deepens -6.65→-11.33 µm, 18527
-6.66→-14.35 µm, among other hard vetoes. Aggregate radius count
improvement or lower local step cannot be treated as acceptance when
individual contacts/lengths deteriorate. No full 120k finite-contact
certification and no transfer of any previously passed sample.
  
## Actual independent visual comparison

All six matched front 15° / profile 90° / rear-oblique 145° images
rendered on CPU Cycles Blender 4.3.2 at t0, same actual body/material,
900×900 virtual image and 522×486 head crop, 16 samples, seed47,
no denoising. No change to optics. All six images directly inspected.
  
The original front view showed prominent symmetrical tufts apparently
growing directly from the ears and the repeated jagged, cap-like
forehead edge. In the candidate front view, both obvious ear tufts are
gone and a sparse gradual band defines the forehead edge; side view
shows the external auricular shape distinctly and separates scalp hair
from the ear. Rear oblique confirms the far-side protruding ear bundle
is gone and the near ear no longer has the original dark tuft.
These are conspicuous visual/anatomical improvements at the same full
root count. They are not simply shaved or thinned shafts. The overall
tight rounded fleece-like cap and overly even narrow nape/upper surface
remain. The natural intermittent clusters/part/optical grouping visible
in original photographs are not reproduced; neither natural hairline
quality nor overall hair realism is accepted yet.
  
Most consequential faults:
1. The static relocation under the existing location-based hair length
   function fails 15,164 individual arc comparisons and some retained
   curvature comparisons; don't adopt or silently change length limits.
2. Hardened actual native finite-radius/source-root gate remains HOLD,
   with 66 individual worse strand-frame comparisons even though
   some aggregate scores and local motion improve.
3. Ear/forehead improvements are genuine but uniform cap silhouette,
   insufficient realistic group structure and overly smooth hairline
   remain; source mask/taper alone is not final art.

Measured render timing for five views captured (175.74 s); baseline
front duration was truncated in an earlier tool response. Full combined
wall time not recorded. Both final full and contact diagnostics exit 0;
the initial analytical diagnostic rejection and its correction are
recorded. Exit 0 means completed diagnostics, **not** candidate pass.

All source, scalar metrics, per-row sample verdicts and the six private
PNG hashes are saved in this research branch. The images and official
assets stay in the authorized local review environment. Reproduce using
the verified local official asset layout: `FORMAL_PACK` at
`ROOT/assets/gnm` and the exact authorized
`morphstage-official-gnm/gnm_body.npz` in its scratch parent sibling.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/audit_native_static_density_contact.py -- FORMAL_PACK
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 blender -b -t 2 --factory-startup --python-exit-code 1 --python tests/render_native_static_density_research.py -- FORMAL_PACK PRIVATE_OUTPUT
```

No changes to primary source production or PR18. HOLD.
