> Standalone proof record. For the subsequent explicit scene integration and its known motion-frame rejection, see [native scalp controls](native-scalp-controls.md). Default rendering remains legacy.

# Experimental true-strand scalp groom (offline Cycles, opt-in only)

This diagnostic helper is separate from the default scene renderer and Studio
preview. It makes **120,000 independent native Blender Hair Curves** at full
density, not cards, clumps reported as individual hairs, or one Blender object
per hair. The verified GNM neutral scalp subset (2,463 source vertices and
4,720 faces) has approximately 619.385 cm² surface area: 120,000 roots represent
about 193.74 hairs/cm². Each strand has eight control points and a 50–100 µm
base diameter, with tapered tips. These ranges are consistent with, not a
clinical model of, reported human scalp density and shaft size:
[clinical trichoscopy/histopathology study](https://pmc.ncbi.nlm.nih.gov/articles/PMC9113037/),
[hair microstructure study](https://pmc.ncbi.nlm.nih.gov/articles/PMC10744986/),
[anatomy overview](https://www.ncbi.nlm.nih.gov/books/NBK513312/).
Individual density/diameter varies with region, person and method.

## What this experiment implements

- Surface-area-stratified sampling over the same verified, immutable scalp
  subset, stable hashed barycentric triangle coordinates, full-density 120k
  independently positioned roots. Lower legacy density is a deterministic
  nested subset; the existing 0.45 density floor is intentionally maintained.
  "Density" is not an off switch.
- Each frame accepts both morphed rest and **final same-frame posed** genuine
  body arrays. Local tangent frames transfer the guide flow onto the moved
  scalp, including actor placement, expression, and head rotation. Each strand
  root is exactly a barycentric point of its original posed skin triangle.
  The 2,463 guide paths interpolate in bounded 8,192-strand blocks. Wind only
  deforms the free guide ends. No per-strand skin/constraint simulation.
- The optional `length_m` is a continuous nominal length between 0.01 m and
  0.30 m. Native root-level length and shaft-level variation preserve edge
  trimming, styling and taper; actual strand arc lengths vary around the
  nominal setting. Approximate gravity bends longer guide tips down; the
  long-hair result is not collision-safe, and is not accepted as a production
  groom, ponytail simulation, or body/cloth contact solution.
- Blender 4.3.2 native Hair Curves with one datablock per actor, bulk array
  position/radius assignment and Principled Hair BSDF direct color in linear
  light. Update validates actual curve counts/point offsets and fails loudly
  rather than retaining stale hair. It uses existing Blender and NumPy only.

## Real verification scope

Read-only in-memory actual GNM on the athletic walk at t=0, .125, .25: every
frame had 120,000 distinct root positions, all 4,720 scalp faces sampled and
max root-vs-current-skin error below 0.25 µm (float32 coordinate error).
At t=.25, requested nominal lengths .01/.10/.30 m produced median arc
lengths .00955/.09509/.28599 m. Full payload arrays occupy 15.36 MB; measured
binding 0.229s, strand generation 0.088–0.480s for the three walk frames
(parallel workload, excluding body evaluation and actual render).
Native Blender 4.3.2 allocated 120,000 curves / 960,000 points in memory and
the same-frame update read back exact transformed positions and radii.
This is not proof of render throughput, artistic quality or dynamics.

## How to run the isolated renderer experiment

Use the existing genuine asset-backed evaluator, then add the native object
to a scene that does not also show the preview scalp mesh:

```python
from lib.character import evaluate_character
from lib.hair_strands import prepare_scalp_binding, build_scalp_strands, make_native_hair_object, update_native_hair_object
e = evaluate_character(scene, time)
binding = prepare_scalp_binding(e["asset"], density=1.0)
v = build_scalp_strands(e["asset"], e["rest"], e["body"],
                       length_m=.035, binding=binding, wind=e["wind_force"])
obj = make_native_hair_object("ExperimentalScalp", v, e["colors"]["hair"])
# On the next evaluated frame, regenerate v from current rest/body and the same
# binding, then update_native_hair_object(obj, v). Density change -> new binding
# and explicit new native topology. This code does not save or render files.
```

Existing scene schema, beard renderer, eyebrows, GLB, default hair clumps and
Studio renderer are unchanged by this experiment. Future opt-in user controls:
separate scalp presence, density, continuous nominal length, color and detail;
explicit count display for native offline curves, lightweight clumps in Studio
using the shared scalp roots/style/material rather than a false equal-count
claim. Grow/remove controls for beard and eyebrow should be independent, with
their own stable expression-following anatomical masks and scales (not 120k
scalp assumptions), independent color and safe eye/mouth clearance. Absolute
long-hair/contact limits and full existing tests plus real aligned short/long
front/back/motion frames are required before production adoption. No new
external assets, downloads, textures or dependencies, no reproduced photos.
