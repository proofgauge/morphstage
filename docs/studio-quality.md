# Studio readiness and reference-led visual acceptance

Baseline inspected on 2026-12-24: `3cafbfeeea99224ab1cbeaf635543f79d58617c6`.

## What can be checked in this checkout

The public runtime folder `packages/studio/public/gnm/` and source asset folder
`assets/gnm/` contain `body.json`, `rig.json` and the GNM notice, but not the
binary mesh pack (`body.bin`, `parts.bin`, `gnm_body.glb`). The baked asset and
HDRI folders contain placeholders, not rendered character assets. We did not
download GNM weights, generate substitute character geometry, or observe the
current human, garment, or lighting renders. The previously reported torn
hems, protruding cloth, block-like hands and overly glossy skin in
[DESIGN_HANDOFF.md](../DESIGN_HANDOFF.md) are the handoff's observations, not
newly verified images in this review.

The studio's availability gate keeps the actual viewport subtree, Play and
body GLB action unavailable while a required asset load is pending or has
failed. The scene can still be edited and its JSON imported/exported. The
error text offers an actionable route to regenerate the official runtime pack
and retry; it must not present a fabricated mannequin as a successful GNM
preview. The loader remains the single authority for validating its assets.
This UI candidate relies on the asset-loader failure/retry contract being
integrated: a mock load in the Node tests is not proof that a missing file can
be replaced and loaded in a real browser. In the old loader, a rejected load
could remain cached until reload; save the JSON before reloading if needed.

The browser's current GLB path exports only a static morphed body mesh, not a
dressed, animated, rigged character or the full scene. A successful download
request is not confirmation of a saved or validated delivery file. Asset
availability also does not establish WebGL availability, scene correctness,
or render quality.

## Official references viewed

We viewed the Metropolitan Museum of Art's own display images of these
clothed classical figures on 2026-12-24. The collection records mark the
images Public Domain; see the Met's [Open Access image policy](https://www.metmuseum.org/policies/image-resources).
The repository contains no copies, tracings, extracted colors, or reconstructed
mesh data from the photographs.

- [Marble statue of a woman](https://www.metmuseum.org/art/collection/search/246994),
  Roman, 1st or 2nd century CE, marble, object 03.12.10a.
  [Primary image](https://collectionapi.metmuseum.org/api/collection/v1/iiif/246994/503667/main-image).
  In the photograph, the broad diagonal folds of the outer wrap sweep across
  the torso and hip. Finer and more vertical inner folds remain readable
  between the outer layers. The hanging fabric over the arm has a continuous
  edge, changes direction around its support, and reads as overlapping volume,
  not as a collection of detached blades. The museum record distinguishes
  three layers of dress. That arrangement motivates separate large and fine
  fold scales, continuous hems, and respect for attachment points.
- [Marble statue of a draped seated man](https://www.metmuseum.org/art/collection/search/248141),
  signed by Zeuxis, Roman, 1st century BCE, Pentelic marble, object 09.221.4.
  We viewed [one display photo](https://collectionapi.metmuseum.org/api/collection/v1/iiif/248141/1420350/main-image)
  and [a second view](https://collectionapi.metmuseum.org/api/collection/v1/iiif/248141/534892/main-image).
  The seated figure shows broad rounded cloth over a supporting knee, tighter
  folds and compression around the lap, and longer gravity-oriented folds
  from the shoulder. The differently lit images reveal broad diffuse surfaces,
  fine surface variation, shadow-filled fold valleys and a grounded cast shadow.
  Ancient damage to the marble is not evidence that a generated cloth hem
  should tear, spike, or intersect the body.

These visual observations are qualitative. A carved stone garment is not a
measurement of fabric thickness, elasticity, velocity, collision behavior,
or material parameters. A collection photograph cannot determine a calibrated
light rig, absolute material roughness, or hidden geometry.

## Acceptance after the licensed runtime pack is available

1. Obtain and export the official GNM assets under the upstream license, keep
   their provenance/notice, and confirm actual file availability. Test Studio
   loading, failed loading, asset replacement and retry, JSON editing/round-trip,
   and actual GLB export where supported. Test on the supported local browser
   and operating system without a substitute mesh.
2. Begin with a clothed standing and seated reference-inspired scene. At fixed
   dimensions, pose, camera, source asset and lighting, inspect front, oblique,
   side and back views. Compare the silhouette, continuity of hems, support
   at shoulders/waist/knee, layering, localized fine folds and large fold shapes.
   Inspect multiple motion frames and wind settings for spiking, intersections,
   layer reversal, foot sliding and false contact. A static photograph or a
   mathematical collision test alone cannot establish this.
3. In matched material and lighting studies, inspect diffuse light, localized
   highlights, readable shadow valleys, grounding and separation among skin,
   fabric and the intended sculpture material. Use the museum images for
   study rather than copying their composition or deriving undocumented
   calibrated parameters. Compare actual rendered pixels and timing, not a
   preset name or a screenshot of the interface.
4. Require independent before/after visual review with the same legitimate
   source assets, resolution, pose, camera and settings, and retain no-regression
   tests for editing, loading, animation, export, and error recovery. Technical
   success does not guarantee historical fidelity, photorealism, monetization,
   or commercial acceptance.

## Verification status

This asset-readiness candidate adds Node tests with simulated loader success
and failure, static markup checks for the loading/error/ready viewport boundary,
retry eligibility and guarded export requests. These tests require no real
GNM mesh, WebGL or browser downloads, and must be executed in the existing CI
on the exact candidate. Actual browser interaction, real-asset retry/GLB
contents, mesh/wardrobe motion, lighting, and full rendered visual comparison
remain unverified at candidate preparation. No artist or museum image is
included as a test fixture.
