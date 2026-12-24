# Continuous chiton: proposed construction and acceptance gate

**Design only; not implemented or tested.** Fixed starting point:
`e58bc9c794653032bb47cbac842879bcd6189a56`. This note does not change the
renderer, presets, schemas, test suite, or CI.

## Reference and problem

- The Met's [garment-structure essay](https://www.metmuseum.org/essays/the-chiton-peplos-and-himation-in-modern-dress)
  describes a chiton constructed from front/back rectangular cloth, joined
  along the sides and at shoulder points, leaving openings for the neck, arms
  and hem. The [Greek dress essay](https://www.metmuseum.org/essays/ancient-greek-dress)
  describes light linen and waist girdling.
- The official photographs of [Marble statue of a woman, 03.12.17](https://www.metmuseum.org/art/collection/search/247004)
  were visually inspected ([whole figure](https://collectionapi.metmuseum.org/api/collection/v1/iiif/247004/537567/main-image),
  [detail](https://collectionapi.metmuseum.org/api/collection/v1/iiif/247004/537568/main-image)).
  The fine continuous lower pleats and gathered upper cloth contrast with the
  broader, heavier folds of the separate himation. The advancing foot does not
  divide the skirt into two fitted trouser legs. Use these observations as
  design principles, not a copy of the statue or a claim to reproduce its
  specific original textile. No reference images are included here.
- Both `blender/lib/wardrobe.py` and
  `packages/studio/src/wardrobe/build.ts` currently extract Greek chiton
  triangles from the body surface down to the hem. They therefore inherit the
  separate leg topology and skin weights; changing color or fold textures
  cannot solve the trousers-like silhouette.

## Proposed isolated implementation

Experiment only on `greek_chiton` on a separate candidate branch; leave
`roman_tunica`, `roman_toga`, shared shell builders and all other costumes
unchanged. Keep the existing preset ID, hem length, drape/fold-depth,
materials, accessories and modesty controls.

1. Construct one connected cloth surface from front/back panels. Weld the
   side edges below the underarms; below the waist use a common periodic
   perimeter enclosing both legs, with one unstitched hem. Split front/back
   above the underarms and connect their top edges only at the two shoulder
   attachment regions. Leave a neck opening and two arm openings. Do not
   put a cap through the body, split the lower garment at the crotch or use
   a plate/simple cone as a substitute.
2. Measure horizontal skin sections of the actual morphed bind body. A
   direction-dependent support envelope of both legs, with cloth ease and a
   lower fullness derived from the waist/hip envelope, prevents the skirt
   narrowing separately around either thigh. Use a smooth nonuniform
   loft and coherent narrow vertical gathers that continue below the belt,
   a small amount of upper blousing and bounded nonnegative fold relief.
   No random frame-to-frame shape changes. Start with a modest perimeter
   and row resolution, subject to actual collision cost and shape QA.
3. Use normalized local joint blends: matching shoulder and upper-spine
   support at each attachment; smooth spine-to-pelvis transition at the
   waist; mostly pelvis/lower-spine control below it, **not individual leg,
   knee or foot weights**. Let the lower cloth move around the legs through
   collision, rather than attaching it to each leg. Preserve the existing
   body/triangle/hem clearance solvers and their thresholds.
4. Attach the wind freedom of this garment to its cloth coordinates (zero
   at shoulder fastenings, increasing toward the free hem); do not alter
   other garments' wind. Apply its fold field only once, including in
   Studio's add-layer path. Use the same mesh pattern, vertex/face ordering
   and weight convention in Python and TypeScript.
5. Maintain the existing `youtube_safe` additional fold layer and
   coverage. Its current equal collision rank means separation from the
   new cloth is not automatic; explicitly verify it instead of removing
   the layer. Keep belt/sandals. The current Greek preset omits its detached
   hem ring; only reintroduce a new attached trim if it follows the
   new hem rather than floating inside or outside it.

## Acceptance before integration

- Independent numeric pattern tests: finite arrays, valid indices, consistent
  winding, no degenerate or non-manifold faces, one connected cloth component,
  and four intended boundary loops (hem, neck, two arm openings). Check a
  single continuous lower silhouette and the absence of independent lower
  leg weights; normalized skin weights, shoulder attachments, hem/drape
  bounds and matching Python/Studio topology and numeric geometry.
- Use the verified official GNM body, not synthetic substitute human meshes.
  Keep every existing true-body and garment regression unchanged, including
  body clearance, outer/inner layer separation and raster pokes. Add
  chiton cases for standing, walking/running, raised arms and kneeling,
  different morph proportions, hem lengths and wind. Measure cloth-body
  intersections, self-intersections, excessive triangle stretching,
  shoulder attachment drift, free-hem motion and accessory alignment.
  In safe mode, compare front/side/back clothing coverage against the
  existing mode at matched poses; do not approve reduced coverage or layer
  interpenetration.
- Compare old and new **actual** clothed figures from front, oblique, side
  and back under the same camera, material and lighting. Require the
  continuous cloth silhouette over both legs, visible vertical folds and
  gathered waist, naturally shaped shoulders/arm openings and a coherent
  hem, without simply hiding the body with a flat slab or uniform cylinder.
  Check temporal stability in representative movement. No reference imagery
  is copied.
- Measure CPU time and peak memory on the same scenes; the non-shell
  triangle clearance path may cost more. Keep only improvements that pass
  the existing and additional gates. Differences in Python/Studio collision,
  extreme poses, fixed bind-joint morph approximations and same-rank safe
  layers remain risks. A visually improved still does not establish full
  motion, historical accuracy or production cloth simulation.

Implementation and test runs are deferred. The existing verified full
suite took roughly 18 minutes in a standard runner; allow for a separate
visual/temporal experiment and potentially multiple full regression runs.
