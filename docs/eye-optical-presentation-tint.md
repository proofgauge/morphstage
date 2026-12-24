# Optional Studio eye presentation tint — research HOLD

25 December 2026 JST. Parent exact `aefa999b73b5e55db1fac19558203a3a5ab02999`;
[static lifecycle audit](https://github.com/proofgauge/morphstage/blob/e599b3b6584c172ee5581324827d97d5e0752723/docs/eye-optical-studio-lifecycle-audit.md).
This changes only the optional Studio boundary shader and its small
presentation integration. No Python/Blender code, GNM pack, shape,
indices, original optical threshold/weights, authored palette,
roughness, other looks, cornea, ordinary eye materials, GLB export,
workflow, PR or main change.

In the parent, optional optical fragment assigned the mixed palette
directly to diffuseColor.rgb. That ignores the ordinary diffuse tint
used by Humanoid's silhouette traversal. Here it multiplies the stock
diffuse RGB by the **same** mixed palette. The original optical base
material is white, so normal mode's input is exactly (1,1,1) and the
palette multiplication by 1 preserves its previous linear values. No
new eye texture, pattern, material parameter or light model.

Use a weak identity set only for materials constructed by the optical
helper. At the frame's existing presentation boundary, reset just such
an optical material's ordinary diffuse tint to white. The existing
silhouette pass then multiplies by 0.22 once. This avoids accidental
accumulation with successive animation frames and restores the normal
white multiplier when leaving silhouette. The original authored iris
uniform remains separate and unchanged. Shadow-only still uses the
existing material colorWrite/depthWrite flags. A regular or legacy
three-material array is not registered as optical and the helper does
nothing; original cornea and darker-look material logic isn't touched.
The revised static shader code has an independently versioned custom
program cache key (v2).

## Bounded independent evidence

Pinned Three r172 standard ShaderLib onBeforeCompile controls preserve
the vertex-local optical lookup, original endpoint color uniforms and
roughness .18/.22/.28. The new test checks white-normal linear color
identity, five consecutive synthetic silhouette traversals (each exactly
0.22 rather than exponential accumulation), restoration to normal
white, original authored iris uniform untouched and all three
ordinary legacy palette/roughness values exactly unchanged. The revised
shader source multiplies rather than replaces the standard diffuse
input; no geometry/group paths were changed.

Actual targeted Studio four test files **15/15**, full TypeScript
typecheck exit 0, existing local dependencies only. No package added.
The earlier root Blender formal optical pack and real matched 1024²
render were byte-identical and remain unaffected (Blender code/data are
unchanged). This is a numeric and actual stock ShaderLib assembly
test, not WebGL compile/link, browser rendering or a visual acceptance.

**HOLD.** Browser binary / official download unavailable; exact live
Studio silhouette/normal switching and image comparison remain
unverified. The old general material/geometry ownership leak and old
nonoptical presentation accumulation are independent existing issues,
not modified by this candidate. No new runtime pack/authored asset,
cost, renderer/production integration or main/PR change.

### Exact independent actual-render recheck (producing root)

A newly executed formal pinned-source export with
`--eye-pivots --eye-optical-boundary` produced body SHA-256
`0a8de1ebe2754836e1a366d9128bede8a19c4f735db9e3207b3cc9f9dca854da`,
exactly matching the earlier locally appended pack. Formal structural
and duplicate copy checks passed. Root rendered the actual new Blender
GnmScene material, with no diagnostic extra node intervention, at
1024×1024, 24 samples, three CPU render threads, matching scene, camera,
seed and fixed gaze. Every RGB pixel was byte-identical to the earlier
continuous-boundary research prototype; actual direct review showed
the intended circular pupil boundary. This tint candidate changes no
Blender source or optical package data, so that evidence remains
applicable to Blender. The local Chromium wrapper had no executable
binary and the official Playwright download was denied; no other
browser service was substituted. Neither a Studio WebGL compile nor a
Studio frame has been observed for the tint candidate.
