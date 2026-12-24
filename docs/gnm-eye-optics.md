# Official GNM eye optics (photoreal renderer only)

**Separate source-preserving material change**, dependent on the
face-relief-scope geometry candidate. Geometry correction restored the
actual eye aperture, but the old Blender corneal exterior is an opaque
pale surface: blend_method alone does not transmit light. Studio uses
low alpha and tinted transmission. Both used the iris color on the
entire eye interior; Studio did not read the already exported iris mask.

The original verified GNM Body 4.0 supplies the following actual source
groups, independently read from the authorized local model:

- Eye interior: 770 vertices, 1,488 triangles; sclera group 480 vertices;
  iris group 290 vertices.
- Pupil group: 98 of the iris vertices, no new mesh or inferred circle.
- Eye exterior: 772 vertices, 1,536 triangles, a closed enclosing eye
  surface, not a substitute eyeball.

Export only the official pupil source mask as an optional appended v1
body chunk (the pre-existing chunks/offsets and part index arrays are
unchanged). Python and Studio validate its containment in the iris and
eye source; the structural checker allows the single optional extension
and validates binary containment and the fixed actual vertex count.
Legacy packs can still load and render sclera/iris; do not invent a pupil
when the old runtime lacks the pupil source group. The genuine source NPZ
and generated binaries are not committed.

Each existing eye-interior triangle receives one material by majority
of its three official source vertices; pupil takes precedence over iris.
Both implementations keep exact original connectivity and winding.
Python assigns material indices on the same mesh; Studio makes three
stable draw batches (one geometry, no per-triangle draw calls).
The verified official counts are 912 sclera, 384 iris and 192 pupil
triangles, total 1,488. Majority assignment also resolves mixed
source-border triangles; no duplicated or discarded faces.
Direct read-only Python and TypeScript fixture and actual source grouping
checks matched these counts. The parent regenerated official source and
verified the structural checker/license; formal targeted Python eye tests
passed 2/2. Independent exact local comparison of regenerated shape-only
vs combined optics pack found every existing chunk descriptor and payload
byte identical, only mask_pupil appended at offset 20,148,716 (37,105
bytes; 3 padding bytes). The 98 true pupil flags exactly match the official
local NPZ group, every pupil belongs to iris. rig.json, parts.bin, the GLB,
license and all other manifest fields are byte identical. The current old pack's omission of pupil
is tested via the 912/576/0 fallback.

Photoreal mode only: existing off-white sclera color, authored iris
color, near-black absorbing pupil on the official pupil source. Convert
these sRGB hex inputs to actual Blender scene-linear colors, as Three.js
color management expects. The actual exterior shell uses neutral
transmission (weight 1, roughness .04, approximate IOR 1.376), rather than
opaque blue or low-alpha tint. In Studio use physical transmission and
opacity 1 with 3 mm optical volume-thickness approximation. IOR is
an approximate corneal proxy, not a measured raytraced layered human eye:
[corneal refractive index review](https://pubmed.ncbi.nlm.nih.gov/31064697/).
[Blender Principled documentation](https://docs.blender.org/manual/en/latest/render/shader_nodes/shader/principled.html)
describes transmission separately from opacity. Preserve all existing
non-photoreal look behavior, existing skin material, face/eye geometry,
eye animation, teeth/tongue, hair/beard and clothing source. No fabricated
eye texture, geometry, iris image, external asset or new dependency.

## Acceptance and comparison

Official regenerate in an isolated checkout using the already verified
model/source/license and standard CI preparation. The optional pupil
chunk is appended; no earlier chunk offsets or original source
geometry have changed relative to the matched face-relief pack.
Run the actual pack checker, Python/Studio tests and original test suites.
The old static pack and GLB source-format scope remain compatible.

Render genuine same-scene/camera/light/pose comparisons:
1. Legacy shape + legacy optics (known skin occlusion).
2. Face-relief candidate shape + legacy optics (actual eye aperture,
   opaque exterior shell remains).
3. Same face-relief candidate + this eye material-only change.

The actual fixed-camera frontal comparison on the previously used actor
was independently inspected: the source shape-only result had white
opaque eyeballs but the combined candidate shows dark actual iris/pupil
and white scleral corners in the same aperture. This is a clear scoped
improvement; narrow slit, uneven lid seam, forehead and mouth depressions,
waxy skin and unrelated hair/wardrobe remain. No natural-human or
commercial face-quality claim. Further inspect both eyes at front/oblique,
high/low morphs, wet/dry and different authored iris colors. The eyelid seam should not show skin penetration,
odd refraction, dead highlights, sclera tint or invented pupils. This is
not a claim of completed physically accurate eye optics, correct
blink/eyelid closure, clinical iris, Studio or Eevee optical rendering
without actual backend verification. The existing peak blink opening
defect is deliberately untouched and must be solved in an independent
pose/expression candidate. No visual acceptance is claimed beforehand.
