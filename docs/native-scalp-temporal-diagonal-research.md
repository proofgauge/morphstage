# Rejected fixed-root short temporal brush research (2026-12-25)

**HOLD; do not adopt this candidate.** Independent of the previous follicular
opening/direction HOLD at `55b3095c165fb378d4fcda51705fedcb42b1f0f3`.
No main or PR18 updates, production imports, dependencies, gate changes,
asset downloads, photographic copies, or new scalp geometry. The test uses
the authorized local official GNM pack; all rendered images remain local.

## Observed original photographs

Read and directly viewed on 2026-12-25:

- Wei, Ofek, Quan and Shum, *Modeling Hair from Multiple Views*, SIGGRAPH
  2005, [paper, p.4 fig.3](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/hair05.pdf#page=4).
  The left column shows two original photographs of the same short-haired
  man (a lateral profile and posterior oblique; the authors acquired 38
  photographs of this subject). These are real input photographs, not the
  rendered middle-column models. The supra-auricular flow follows back and
  down around the visible ear, the upper/side mass changes direction, and
  uneven directional reflections separate grouped strands. The real hair
  boundary is not a single uniformly dark rounded band. No 3D lengths,
  follicle positions, or numerical angle have been inferred from photographs.
- Paris et al., *Hair Photobooth*, SIGGRAPH 2008, [paper, p.1 fig.1(c)](https://people.csail.mit.edu/sparis/publi/2008/siggraphHair/Paris08_Hair_Photobooth_low.pdf#page=1).
  The held-out actual photograph, not its rendered neighbors, shows
  separate irregular directional highlight loci and sweep around the
  ear. This supports the appearance concern, not a prescribed haircut or
  absolute dimensions.
  
The comparison subject is not the GNM character and this is not an
attempt to reconstruct anyone's identity or copy a published model/photo.
The nominal 35 mm short-textured style and one diagonal down/posterior
source direction are our deliberately bounded research choices.

## Exactly one fixed direction candidate

The original PR18 source (`34852fe00aba4349f7dcf2271cda7858a62fae16`),
official local body.bin SHA-256
`562a49ffc63168213e45390561e5b7bbb3860f277ee603a49587bd36342ac8cf`
and source npz SHA-256
`262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353`
are held fixed. The official binary ears semantics identify 332 of the
2,463 existing cap guide vertices; 4,555 of the original 120,000 roots
are on ear-touching source triangles. **No such root is deleted or
reassigned.** This also means a direction-only experiment cannot make an
actual pinna-rooted strand anatomically scalp-rooted.
 
Use shortest neutral source-edge distance to those ear vertices, a compact
smoothstep over the original nominal 35 mm hair length, and blend the
original projected tangent toward the projected diagonal $(0,-1,-1)/\sqrt2$
in the Y-up anatomical coordinates. Outside the supported 530 guides the
entire guide paths are bit-identical (1,933 guides). The hair rest comb's
original nominal arc target, subsequent steering, collision proxy repairs,
child construction/radii, source binding, and material are unchanged.
No tuning after measurement; no change to the earlier guide temporal
roundoff candidates, previous ear-mask migration, or the original source
follicular opening assumptions. No claim that the diagonal equals the
actual subject's follicular angle.

## Actual motion and full native readback

Blender 4.3.2, CPU. Four real athletic walk poses at t=0,1/24,2/24,3/24;
all 2,463 guides measured, all original guide contact/arc gates pass.
Nominal guide arc bits are conserved, all roots fixed; nonetheless
371–373 guides per pose gain >12° adjacent-knot bending (worst +77.01°).
The unchanged strict research shape limits reject the candidate.

| Whole-guide local temporal measure | Original | Candidate |
|---|---:|---:|
| Max step, mm | 7.5400 | 13.6423 |
| p95 step, mm | .74872 | .79153 |
| Max angular speed, °/s | 1493.894 | 1602.868 |
| p95 angular speed, °/s | 836.968 | 847.464 |
| Max second difference, mm/s² | 5682.048 | 10678.184 |

Separate static t0 full native objects, each 120,000 genuine native curves
and 960,000 stored points, gave exact stored roots/radii, same original
4,555 ear-touching roots, same linear color and max canonical root error
0.200844 µm. 102,600 non-support children are bit-identical. 16,901 actual
children change position, and 3,153 violate the .98–1.02 old/new control arc
comparison (range .707129–1.373480); neither intentional hair shortening
nor a reduction in count/radius was used, but actual interpolated lengths
are not preserved sufficiently. Both old local control gates still pass
in the full t0 run. No full 120k continuous physical proof.

## Native actual 85-point and strict finite radius

Locked a 48-child sample before the finite radius comparisons: independently
hashed pool children, strongest incident children of worst old/new/delta
guides, original two known temporal examples, and separate six each
ear-touch/near-ear but non-ear-rooted strata. Same native objects are
updated through the existing common refresh research helper; actual 85
evaluated positions and radii read back, control knots match, original
canonical 0.5 µm gate, old 2r boundary, fail-closed source-plane and
continuous finite triangle radius gate all unchanged. Compare per-slot
grades, contact depth and source status separately. No extrapolation.

| Measure, 48 × 4 = 192 strand-frames | Original | Candidate |
|---|---:|---:|
| strict HOLD | 182 | 179 |
| definite finite radius spans | 187 | 179 |
| uncertain radius spans | 1 | 1 |
| root source status HOLD | 101 | 102 |
| post-root centerline intersection spans | 0 | 0 |
| eye/oral non-safe spans | 0 | 0 |
| maximum local step, mm | 6.41655 | 12.46421 |
| maximum local angular speed, °/s | 1022.153 | 1363.936 |

70 individual strand-frames are physically worse, and 16 fail the
unchanged shape comparison. ID 112479 frame0 originally had no finite
radius collision, then gains a 5.589 µm penetration. ID 39763 frame0
deepens from 40.768 to 47.495 µm with new root/centerline uncertainty.
The aggregate reduction in radius count or number of HOLDs **is not a
pass**: events moved and worsened on individual strands. Original
micropore evidence stays separate and unchanged.

## Actual paired visual inspection (not artwork acceptance)

Four locally rendered images at walking t0, full 120k, identical body,
hair shader #1e1510, camera settings, light and Cycles CPU seed47:
720×720, eight samples/no denoising, side 90° and rear-oblique 145° for
both old and new. The test explicitly draws the rejected research bundle
for diagnosis, not as an accepted renderer result. PNG SHA-256 evidence
and all scalar checks accompany this note. Images and third-party weights
are not distributed. Pose, framing and color remain the same.
 
All four were visually inspected. From the profile the helmet-like upper
silhouette remains virtually unchanged; the dark ear-adjacent tuft mostly
rotates downward, still covers the ear border, and is not the natural
separation visible in the real photograph. Rear oblique confirms no
credible cap or highlight separation improvement; far-side flyaways
appear more horizontal/extended. The lower source-rooted strip is still
a visible structural problem. At this intentionally small sample count
the images cannot establish final optical/fiber quality. Both art and
physical gates remain HOLD. No proposal to integrate.

Worst remaining faults, in order:
1. True proximal finite-radius overlap and source-ear root locations;
   direction alone cannot remove the anatomical error while keeping
   every root fixed.
2. Temporal shape/departure discontinuities and new child arc/curvature
   failures despite fixed nominal guide arcs.
3. Uniform rounded cap/hairline and ear bundles; insufficient separation
   of visible strand groups/highlights.

Measured partial timings under parallel CPU load: all-guide original
25.95 s/new18.71 s (not a speed benchmark), full native construction plus
two private renders original153.74 s/new147.80 s. Both final actual
diagnostics exited 0; an earlier render attempt stopped before drawing
because a local later GnmScene imported an absent newer asset helper.
The fixed PR18 GnmScene blob `464a90ba6375f4da631d6c55be86b56d72a9ee15`
was then pinned and both renders completed. The initial source mismatch
was not a geometry correction. Full combined wall time was not recorded.

Reproduce from this *research* commit using the previously verified local
official asset layout (the pack path `ROOT/assets/gnm`, exact official
npz at its scratch parent sibling `morphstage-official-gnm/gnm_body.npz`).
Run only where the official assets are already authorized:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 blender -b -t 1 --factory-startup --python-exit-code 1 --python tests/audit_native_temporal_diagonal_research.py -- FORMAL_PACK
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 blender -b -t 2 --factory-startup --python-exit-code 1 --python tests/render_native_temporal_diagonal_research.py -- FORMAL_PACK PRIVATE_OUTPUT
```

Expected verdict HOLD; the run's exit 0 means diagnostic completion only.
Evidence is scalar summary and per-row verdicts, never raw model geometry.
