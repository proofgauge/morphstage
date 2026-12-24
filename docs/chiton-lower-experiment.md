# Greek chiton: experimental independent lower garment

**Not yet executed or accepted.** This candidate isolates one geometry change
from da42f130. It does not implement cloth inertia, restore a complete
historical chiton, change any other wardrobe preset, or change CI.

The existing Greek chiton takes triangles and skin weights from the body
surface. The lower part therefore follows the individual legs like trousers.
The Met's [structure description](https://www.metmuseum.org/essays/the-chiton-peplos-and-himation-in-modern-dress)
and [photographs of object 03.12.17](https://www.metmuseum.org/art/collection/search/247004)
show the relevant principle of a continuous hanging fabric, with fine
vertical folds rather than separately fitted legs. No source images or
specific sculpture geometry are reproduced here.

## Scope

- Preserve the source-based upper `chiton` shell, neckline, safety fold,
  belt, sandals, materials, hem/drape parameters and existing Greek
  floating-trim exclusion. Cut only the lower end of that shell at
  hip height minus 35 mm. The new `chiton_lower` has an upper opening at
  hip height plus 40 mm, overlapping the existing belt region rather than
  replacing the upper garment or exposing a seam.
- The independent lower annulus uses a shared [pattern specification](../schema/chiton-lower-experiment.json):
  40 vertices per periodic ring, 13 rows, outward-facing triangles, a
  single open hem and an open waist. Use actual morphed lower-body skin
  sections (selected by bind skin influence) to measure directional
  support, maintaining a common hip/knee envelope and fabric ease.
  Adjacent support-line intersections loft a nonuniform perimeter and
  coherent nonnegative fold relief adds vertical fabric gathers.
- Use normalized hip/lower-spine weights, tapering to the hips below the
  gathered waist. There are no per-leg weights or body source IDs on the
  lower garment. It uses the existing non-shell vertex/triangle clearance
  path with the same garment rank. The existing drape wind path is still
  an instantaneous visual approximation, not simulation. The Python
  legacy switch is internal to the matched test, not a scene/API option.

## Required gates

1. Keep all existing wardrobe, body/triangle collision, covered-layer and
   raster regression tests. Both runtimes also test the independent
   cross-section oracle, outward winding, periodic boundaries, matching
   numeric pattern samples, connectedness and normalized non-leg weights.
   Require actual official-body upper source triangles to be the exact
   retained subset of the old shell, with the other safe/rest layers
   unchanged.
2. Additional genuine GNM tests cover two shape settings, two hem lengths,
   and safe clothed standing/walking. Require clearance for non-shell
   vertices and triangle centers through the existing body gate and
   genuine upper/lower waistband overlap with the same existing layer
   clearance. Missing waist samples or a failed gap are not accepted.
3. Inspect the emitted same-scene old/new front and side images. The new
   lower garment must have a continuous projected interior (at least 95%
   of sampled rows) and retain at least 95% of the previous lower garment's
   projected mask in both views. This is a silhouette coverage proxy,
   not proof of full safety in every pose. The full safe layers remain in
   the actual visual comparison; isolated garment masks are numerical
   diagnostics only. Check natural folds, waist/belt attachment and the
   absence of a trousers-like split, tearing or severe bulging.
4. Verify all actual gates and compare CPU/memory costs before acceptance.
   Do not relax a failed threshold. Arm/waist overlap, extreme morphs,
   body contact that pushes the fabric toward the inter-leg gap and
   dynamic self-collision remain risks. A later free-cloth dynamics
   integration is separate from this static shape experiment.

Tests are prepared but unexecuted; no geometric, visual, performance or
temporal improvement has been established by saving this branch.
