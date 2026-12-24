# Photoreal skin: authored color and measured-scale scattering

**Scoped material correction, not a new texture or human-skin fit.**
Compare after the separately verified face geometry and eye optics
candidate, with the exact same GNM body, pose, camera, lighting and scene.
No change to the official model, body/face morphs, eye materials or
animation, GNM files, hair/brow/beard, clothing or non-photoreal looks.

## Color management

The skin palette/optional custom skin hex is an sRGB color control.
[Three.js color management](https://threejs.org/manual/pages/color-management.html)
converts hex colors into its Linear-sRGB space automatically.
Blender shaders use scene-linear values, but the existing helper passes
the normalized sRGB bytes straight to Principled. It makes the skin much
lighter and changes relative channel energy. For example, the authored
deep color `#5c3317` is mistakenly (.3608,.2000,.0902) linear; proper
scene-linear color is approximately (.107023,.033105,.008568).
Convert only the final resolved photoreal skin hex to linear in Blender,
exactly once. Studio retains the existing authored-hex color contract
and gains a regression test; it does not double-convert. The already
verified photoreal eye color conversion is moved to a common pure helper
with identical numeric behavior. All other material color paths
unchanged. No arbitrary brightening or exposure compensation is applied.

## Scattering units

[Weyrich et al. 2006, facial reflectance study, Section 5.2/Table 1](https://www.merl.com/publications/docs/TR2006-071.pdf)
measured facial appearance in 149 subjects. Their reported mean
forehead/cheek effective transport coefficients, RGB in mm^-1, are
0.5508, 0.9791, 1.5497. The corresponding diffuse mean free paths
are approximately 1.816 mm, 1.021 mm and 0.645 mm (inverse coefficients).
GNM actor works in meters. The actual Blender 4.3.2 Principled
socket defaults observed locally are Radius (1,.2,.1), Scale 0.05 m.
Our old skin shader set Subsurface Weight 0.18, but kept that default
scale: effective RGB radius parameters 50, 10, 5 mm. This excessive
length is a plausible contributor to waxy, broadly scattered skin.

Map the measured mean free path scale into the Principled artist
controls: scale 0.00181554 m, normalized RGB radius (1,.56256,.35542),
in meters. The `Subsurface Radius` and `Subsurface Scale` are described in
[the official Blender Principled shader manual](https://docs.blender.org/manual/en/latest/render/shader_nodes/shader/principled.html).
This is a plausible diffusion-length approximation, **not** a calibrated
Random Walk mapping or a measurement of this fictional actor. A single
uniform skin parameter cannot model spatial reflectance, pores, layered
tissue, oil distribution or every individual. No invented human texture
or surface repaint is included.

Older Principled variants with no Scale socket use absolute radius
lengths in scene units, rather than retaining the default centimeters.
Preserve exactly the original skin weight 0.18, authored wetness/darkened
color, dry/wet roughness, coat, coat roughness, IOR and metalness. Neither
the spectator camera nor lights nor grading are changed. Studio
MeshPhysicalMaterial is still a preview approximation without the
Blender volumetric scattering parameter.

## Isolated comparison and gates

1. Use the same fixed actual official GNM face-relief/eye-optics source
   pack and the same original close-up actor, CPU render, light, camera,
   exposure, view transform, sample count and pose.
2. Compare previous skin shader vs candidate only, dry and wet at the
   same specified wetness, with the same authored color. Check deep,
   pale and custom controls. Do not compensate for expected proper
   linearization by changing the palette or scene exposure.
3. Look at nasolabial/eyelid edge, nose shadow softness, forehead highlights,
   outer ears and overall natural shade. This cannot fix actual forehead
   depressions, eyelid seam geometry, old clothing cuts, hair or a
   separate incorrect blink; do not claim it did.
4. Verify Principled socket values in actual supported Blender; legacy
   non-photoreal skin and all other material paths stay unchanged.
   Compare dry/wet behavior and CPU cost. Adopt only after visible
   improvement and independent existing CI regression checks.

Direct pure Python tests of the exact candidate confirm the numeric
transfer function, mm→m values, identity of eye color conversion, and
that all pre-existing wet/roughness/coat/SSS weight/IOR inputs are left
unchanged (including mock old/new Scale sockets). Direct Node using the
existing project's actual Three.js `Color("#5c3317")` returned the same
linear RGB to 1e-6 and round-tripped the same hex. Actual candidate
Blender render, formal backend and full CI are separate pending checks.
