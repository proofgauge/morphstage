# Experimental surface-bound hair groom

The previous groom emitted opaque 16 mm-wide flat cards at vertices selected
by fixed world-height/face depth thresholds. In the genuine athletic GNM
example, 2,568 roots included 808 with dominant neck weights and only 932
root IDs in common with the neutral source. The head close-ups exposed a
receding frontal boundary, tile-like plates, and short hair growing down onto
the neck and shoulders. The old product's hair color alone cannot fix this.

This candidate keeps the existing `short_textured`, `medium_layered` and
`ponytail_bob` preset IDs, hair color and 0–1 authored density. For both
runtimes it uses the shared [neutral groom spec](../schema/hair-groom.json).
The immutable GNM neutral skin/head masks and head-joint weights, relative
eye/crown/head landmarks and ear-side exclusion define one scalp face subset.
The thin lifted surface follows the morphed skin; stable source IDs from
neutral spatial cells drive shallow elliptical tapered three-sided clumps with a
continuous up/back to crown-downward flow. Hashed native sources inside each
neutral cell break regular rows while preserving source stability. A bounded hash order creates repeatable length,
radius and gentle sideways variation, with nested density sampling. No per-frame
randomization, textures, external hair mesh, new dependency or model download
is added. The older flat-card helpers and their default runtime remain available unchanged.
The experimental native-detail Studio preview uses these clumps; offline native
detail uses the separate true-strand rest comb. Beard retains its existing card path.

The design draws on the distinction between a surface-bound groom, volume and
directional guides in [Disney's hair pipeline](https://disneyanimation.com/publications/disneys-hair-pipeline-crafting-hair-styles-from-design-to-motion/)
and [Blender's hair-curve interpolation documentation](https://docs.blender.org/manual/en/5.0/modeling/geometry_nodes/hair/generation/interpolate_hair_curves.html).
These sources inform the design only. No source model, texture, photograph or
implementation code is reproduced. The finite hairline, width, length and
weight thresholds are engineering design values, not measured human hair data.
The bob preset still does not implement a tied ponytail, physical parting or
hair self-contact.

At default density the local in-memory Python trial on the authorized official
GNM pack measured 15,663 vertices / 24,520 triangles per style vs the former
athletic 10,272 card vertices. Source/indices and free-tip weights were identical
across neutral, athletic and extreme morph settings for the short style. These
are array-level checks, not a benchmark or renderer acceptance. The new wind
path pins the substrate and first guide rings and varies only free tips using
progress-squared weights; the beard remains on the original card wind function.
No prior wind/plant/gait or garment collision behavior is changed.

The shared numeric fixture checks matching source IDs, indices and selected
positions, morph correspondence, density, root pinning and invalid wind inputs.
The authentic GNM regression checks head-supported skin, frontal and posterior
source bounds, exact topology/source stability after morph/pose correctives,
finite nondegenerate meshes and bounded geometry. Keep the complete existing
test suite and actual close-up front, oblique and back renders; compare the
hairline, scalp coverage, nape, ears, directional flow, strand size, taper,
silhouette, material appearance and movement across several morphs and all
three style IDs. An array gate or an attractive still alone is not proof of
natural hair, all-angle face/neck clearance, physical hair dynamics, render
speed or production quality. The groom has not yet passed those visual gates.


## Second visual candidate

The first real close-up comparison removed neck/shoulder scales and improved
hairline coverage, but the shiny exposed cap, rows of thin spikes and broad
posterior seam remained visually unacceptable. This second candidate preserves
the same 15,663-vertex / 24,520-triangle default budget and source-mask gates.
With a thinner scalp substrate, broader tapering low-profile clumps, stable
hashed roots within the same cells and a continuous flow from crown to nape, it
aims to reduce exposed cap and central convergence. These are intended geometric
improvements, not a claim of real individual hair count.

The same neutral color is used as before, now interpreted as sRGB and converted
to linear light for Blender hair (Three already handles sRGB hex colors).
Offline and Studio hair use a shared dielectric roughness/specular/coat
profile. Beard, skin, cloth and legacy body-only GLB output remain unchanged.
There is no fabricated shadow texture and no directional anisotropy claim:
mesh tangent mapping would be needed before attributing a directional
microfacet effect to the brush flow. The Smithsonian
[public-domain short-hair portrait](https://nmaahc.si.edu/object/nmaahc_2014.37.28.39)
is a visual design reference only; no image or likeness is incorporated.
The existing source/shape/mesh-count gates must be kept; repeat matched real
front/back/oblique images before judging the new appearance.
