# Photoreal textile surface: dry authored color and wetness

Research only, pending complete CI and visual review. Existing main
297284c99670184f82c954fe0f65f0e49b57b79e. No clothing geometry, collision,
animation, rig, source assets, dependency, skin or non-photoreal rendering
is changed.

## What was actually wrong

Blender's cloth material was taking the wet-surface override even at
zero wetness: all fabric types had roughness .74, a small sharp coat .02,
default IOR specular .5, no authored sheen, and raw sRGB controls as if
linear. In the actual authored cotton scene this produced pale mint
rather than green and narrow white plastic-like highlights.
Studio already used authored dry roughness/sheen but its wet behavior
differed. The new photoreal textile path preserves the dry material
roughness/sheen in wardrobe.json, uses linear RGB, zero dry water coat,
dielectric metallic zero, and the existing weather model's absorbency
and specular endpoints as an approximation. The additional sheen
damping, .65 sheen roughness, .16 coat roughness and .12 floor are
artist assumptions, not physically measured parameters. All wetness
parameters are continuous; wetness does not move geometry. Existing
metal/leather/marble and non-photoreal art remain unchanged. Blender
updates the existing garment material on video frames; the Studio
material follows the same bounded parameter intent. Its BRDF
implementation is not identical to Cycles; material equivalence is
not claimed.

Research read 2026-12-25 JST: Irawan and Marschner, *Specular Reflection
from Woven Cloth*, ACM TOG 31(1), 2012,
https://www.cs.cornell.edu/~srm/publications/TOG12-cloth.html
(doi:10.1145/2077341.2077352). It establishes that actual cloth appearance
depends on directional fiber/yarn reflection and fine surface patterns;
this simple model deliberately does not claim to reproduce their BRDF
or measurements. Blender's documented Principled sheen layer is a
soft grazing textile response:
https://docs.blender.org/manual/en/4.3/render/shader_nodes/shader/principled.html .
No paper code/image/texture copied; references and original material
parameter assumptions only. The authoritative GNM pack remains the
official source; no raw source or derived image is stored here.

## Actual evaluation

Same authentic GNM athletic idle, same scene/camera/pose, CPU Cycles
768 x 768, 24 spp, material only modified for the top. The actual
before/after diagnostic set:
- old input #1f7a4d raw RGB (.12157,.47843,.30196), roughness .74,
  coat .02, specular IOR level .5, sheen 0;
- new same authored color linear (.013702,.194618,.074214), roughness .70,
  coat 0, specular IOR level .20, sheen .10 and sheen roughness .65.

Root visually checked both actual rendered PNGs: the hard white
streaks disappear, authored green and matte cotton-like reflectance
improve appreciably, but cloth is still smooth/sculptural and not a
photoreal textile. Diagnostic runtime total ~153 s on concurrent CPU.
No invented quality mark. Official artist photographs or measured BRDF
are not a texture source. Color correction and reflection correction
were tested together, not independently ablated.

Independent shared formal reference tests: Python 16/16; Studio
16/16; full TypeScript typecheck PASS. Reproduce actual Blender
native material exercise using the verified GNM asset preparation
and existing Python/bpy:
    python tools/diagnose_fabric_reflectance.py
It checks same existing material pointer, linear base color and
optical inputs on actual top geometry at wetness 0,.6,1,0 in order.
No new package. Browser and full CI not yet run.

Worst current deficiencies, worst first:
1. Sleeves, neckline/hem and torso still have conspicuous hard
   shell-like geometry, not free cloth drape or verified sewing.
2. Fine yarn/fiber structure is absent; no stable garment-surface UV
   or measured reflection fit, so this is a smooth matte approximation.
3. Other lighting, textile types and whole wet-motion visual
   behavior, browser look fidelity, full suite and visual review remain
   unverified. Do not call it final or use CI alone as an artistic pass.

Actual native diagnostic completed: 0 → .6 → 1 → 0 wetness, same material
pointer and input values within 1e-6 all four samples. Cotton roughness
.7/.5488/.448/.7, sheen .1/.0676/.046/.1, water coat 0/.189/.315/0;
actual linear RGB matches authored input attenuation and restores exactly.
Independent actual image reviewer confirmed the narrow white chest
highlights disappeared and the green moved from pale mint toward the
authored color. This is a material-only improvement, not a pass for
the garment silhouette. They additionally inspected Cornell's actual
CT/fiber reference
https://www.cs.cornell.edu/~kb/projects/ctcloth/proc-yarn-sig16-teaser.jpg
and Smithsonian cotton-knit shirt construction catalog
https://americanhistory.si.edu/ar/collections/object/nmah_881353
on 2026-12-25 JST (Smithsonian text only). Woven yardage research is not
a measurement of jersey knit. No source image or texture copied.
